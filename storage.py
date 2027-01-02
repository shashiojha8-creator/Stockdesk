"""
SKJ StockDesk - MongoDB Atlas Repository Layer (storage.py)
Single source of truth for users, sessions, godowns, item_master, daily_stock, physical_recons, audit_logs.
No automatic local fallback (prevents split-brain/data drift).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import smtplib
import time
import urllib.request
import uuid
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.errors import PyMongoError

DEFAULT_DB_NAME = "skj_stockdesk"
DEFAULT_GODOWN = "Dhanbad"
INITIAL_GODOWNS = ["Dhanbad", "Guwahati", "Bokaro"]
DEFAULT_DNS_SERVERS = ["8.8.8.8", "1.1.1.1"]
ALLOWED_ROLES = ("admin", "manager", "operator")
ALLOWED_LEDGER_TYPES = ("IN", "OUT", "MISC", "PURCHASE", "SALE")
RATE_AMOUNT_MISSING_LABEL = "Rate / Amount not added"

DEFAULT_SEED_USERS: dict[str, str] = {
    "admin": hashlib.sha256("stock123".encode("utf-8")).hexdigest(),
    "operator": hashlib.sha256("entry123".encode("utf-8")).hexdigest(),
}

_CLIENT: MongoClient | None = None
_DNS_CONFIGURED = False


def _candidate_env_paths() -> list[Path]:
    paths = [
        Path(__file__).resolve().parent / ".env",
        Path.cwd() / ".env",
        Path("/storage/emulated/0/Stock dhanbad/.env"),
    ]
    unique: list[Path] = []
    seen: set[str] = set()
    for p in paths:
        key = str(p.resolve()) if p.exists() else str(p)
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def _load_dotenv_if_present() -> None:
    for env_path in _candidate_env_paths():
        if not env_path.exists() or not env_path.is_file():
            continue
        for raw_line in env_path.read_text(encoding="utf-8-sig").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
                v = v[1:-1]
            if k and not (os.environ.get(k) or "").strip():
                os.environ[k] = v
        if (os.environ.get("MONGODB_URI") or "").strip():
            break


def _get_dns_servers() -> list[str]:
    raw = (os.getenv("MONGODB_DNS_SERVERS") or "").strip()
    if not raw:
        return list(DEFAULT_DNS_SERVERS)
    servers = [s.strip() for s in raw.split(",") if s.strip()]
    return servers or list(DEFAULT_DNS_SERVERS)


def _configure_srv_dns_if_needed(uri: str) -> None:
    global _DNS_CONFIGURED
    if _DNS_CONFIGURED or not uri.startswith("mongodb+srv://"):
        return
    try:
        import dns.resolver  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "mongodb+srv:// requires 'dnspython' on Android/Pydroid 3. "
            "Install dnspython or use a standard mongodb:// URI in MONGODB_URI."
        ) from exc

    resolver = dns.resolver.Resolver(configure=False)
    resolver.nameservers = _get_dns_servers()
    resolver.timeout = 5.0
    resolver.lifetime = 8.0
    dns.resolver.default_resolver = resolver
    _DNS_CONFIGURED = True


def get_mongodb_uri() -> str:
    _load_dotenv_if_present()
    uri = (os.getenv("MONGODB_URI") or "").strip()
    if not uri:
        raise RuntimeError("MONGODB_URI is missing. Set it in .env or environment variables.")
    if not (uri.startswith("mongodb://") or uri.startswith("mongodb+srv://")):
        raise RuntimeError("MONGODB_URI must start with mongodb:// or mongodb+srv://")
    return uri


def get_db_name() -> str:
    _load_dotenv_if_present()
    name = (os.getenv("MONGODB_DB") or "").strip()
    return name or DEFAULT_DB_NAME


def get_client() -> MongoClient:
    global _CLIENT
    if _CLIENT is None:
        uri = get_mongodb_uri()
        _configure_srv_dns_if_needed(uri)
        _CLIENT = MongoClient(uri, serverSelectionTimeoutMS=8000)
    return _CLIENT


def get_db():
    return get_client()[get_db_name()]


def ping_db() -> bool:
    try:
        res = get_client().admin.command("ping")
        return bool(res.get("ok"))
    except PyMongoError:
        return False


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _norm_item_name(val: Any) -> str:
    return re.sub(r"\s+", " ", str(val or "").strip())


def _norm_unit(val: Any) -> str:
    clean = re.sub(r"\s+", " ", str(val or "").strip()).lower()
    return clean or "pcs"


def _safe_float(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool) or str(val).strip() == "":
        return default
    try:
        num = float(val)
        if not math.isfinite(num):
            return default
        return round(num, 3)
    except (TypeError, ValueError):
        return default


def _parse_optional_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool) or str(val).strip() == "":
        return None
    try:
        num = float(val)
        if not math.isfinite(num):
            return None
        return round(num, 2)
    except (TypeError, ValueError):
        return None


def _resolve_rate_amount(
    rate_raw: Any,
    amount_raw: Any,
    qty_raw: Any,
) -> tuple[float | None, float | None, str]:
    rate = _parse_optional_float(rate_raw)
    amount = _parse_optional_float(amount_raw)
    qty = _parse_optional_float(qty_raw)

    if amount is None and rate is not None and qty is not None:
        amount = round(rate * qty, 2)
    if rate is None and amount is not None and qty not in (None, 0.0):
        rate = round(amount / qty, 2)

    if rate is None and amount is None:
        return None, None, RATE_AMOUNT_MISSING_LABEL

    r_txt = f"{rate:.2f}" if rate is not None else "Not added"
    a_txt = f"{amount:.2f}" if amount is not None else "Not added"
    return rate, amount, f"Rate: {r_txt} | Amt: {a_txt}"


def _normalize_ledger_type(raw: Any) -> str:
    t = str(raw or "OUT").strip().upper()
    return t if t in ALLOWED_LEDGER_TYPES else "OUT"


def _normalize_master_list(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    deduped: list[dict[str, Any]] = []
    index_by_key: dict[str, int] = {}
    for item in items or []:
        name = _norm_item_name(item.get("name"))
        key = name.lower()
        if not key:
            continue
        raw_unit = str(item.get("unit") or "").strip()
        unit = _norm_unit(raw_unit)
        min_raw = item.get("min_stock", 10.0)
        try:
            min_stock = max(0.0, round(float(min_raw), 3))
        except (TypeError, ValueError):
            min_stock = 10.0
        sub_wt = _safe_float(item.get("sub_wt", 0), 0.0)
        note = str(item.get("note") or "").strip()

        entry = {
            "name": name,
            "unit": unit,
            "min_stock": min_stock,
            "sub_wt": sub_wt,
            "note": note,
        }
        if key in index_by_key:
            existing = deduped[index_by_key[key]]
            if raw_unit:
                existing["unit"] = unit
            existing["min_stock"] = min_stock
            existing["sub_wt"] = sub_wt
            if note:
                existing["note"] = note
        else:
            index_by_key[key] = len(deduped)
            deduped.append(entry)
    return deduped


def ensure_indexes_and_seed() -> None:
    db = get_db()
    db.users.create_index([("username", ASCENDING)], unique=True)
    db.sessions.create_index([("token", ASCENDING)], unique=True)
    db.sessions.create_index([("expires_at", ASCENDING)])
    db.godowns.create_index([("name", ASCENDING)], unique=True)
    db.item_master.create_index([("godown", ASCENDING)], unique=True)
    db.daily_stock.create_index([("godown", ASCENDING), ("date", ASCENDING)], unique=True)
    db.physical_recons.create_index([("recon_id", ASCENDING)], unique=True)
    db.physical_recons.create_index([("godown", ASCENDING), ("date", ASCENDING), ("status", ASCENDING)])
    db.audit_logs.create_index([("created_at", ASCENDING)])

    for g_name in INITIAL_GODOWNS:
        db.godowns.update_one(
            {"name": g_name},
            {"$setOnInsert": {"name": g_name, "active": True, "created_at": _utc_now_iso()}},
            upsert=True,
        )

    for username, pwd_hash in DEFAULT_SEED_USERS.items():
        db.users.update_one(
            {"username": username},
            {
                "$setOnInsert": {
                    "username": username,
                    "password_hash": pwd_hash,
                    "role": "admin" if username == "admin" else "operator",
                    "godown": DEFAULT_GODOWN,
                    "active": True,
                    "created_at": _utc_now_iso(),
                }
            },
            upsert=True,
        )


# --- Users & Sessions ---

def hash_password(password: str) -> str:
    raw = str(password or "")
    if len(raw) < 6:
        raise ValueError("Password must be at least 6 characters.")
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def get_user(username: str) -> dict[str, Any] | None:
    clean = (username or "").strip().lower()
    if not clean:
        return None
    return get_db().users.find_one({"username": clean, "active": True})


def list_users() -> list[dict[str, Any]]:
    docs = list(
        get_db()
        .users.find({}, {"_id": 0, "password_hash": 0})
        .sort("username", ASCENDING)
    )
    for d in docs:
        d["role"] = str(d.get("role") or "operator").lower()
        d["active"] = bool(d.get("active", True))
        d["godown"] = str(d.get("godown") or DEFAULT_GODOWN)
    return docs


def get_user_record(username: str) -> dict[str, Any] | None:
    clean = (username or "").strip().lower()
    if not clean:
        return None
    return get_db().users.find_one({"username": clean}, {"_id": 0, "password_hash": 0})


def create_user(
    username: str,
    password: str,
    role: str = "operator",
    godown: str = DEFAULT_GODOWN,
    actor: str = "",
) -> dict[str, Any]:
    clean_u = re.sub(r"\s+", "", (username or "").strip().lower())
    if not clean_u or not re.match(r"^[a-z0-9_.-]{3,32}$", clean_u):
        raise ValueError("Username must be 3-32 chars (letters, numbers, _, ., -).")
    clean_role = (role or "operator").strip().lower()
    if clean_role not in ALLOWED_ROLES:
        raise ValueError(f"Invalid role '{role}'. Allowed: {', '.join(ALLOWED_ROLES)}.")
    pwd_hash = hash_password(password)
    clean_g = (godown or DEFAULT_GODOWN).strip()

    db = get_db()
    if db.users.find_one({"username": clean_u}):
        raise ValueError(f"User '{clean_u}' already exists.")

    doc = {
        "username": clean_u,
        "password_hash": pwd_hash,
        "role": clean_role,
        "godown": clean_g,
        "active": True,
        "created_at": _utc_now_iso(),
        "updated_at": _utc_now_iso(),
    }
    db.users.insert_one(doc)
    log_audit(actor=actor, action="create_user", meta={"username": clean_u, "role": clean_role, "godown": clean_g})
    return {k: v for k, v in doc.items() if k not in ("_id", "password_hash")}


def update_user(
    username: str,
    role: str | None = None,
    active: bool | None = None,
    godown: str | None = None,
    new_password: str | None = None,
    actor: str = "",
) -> dict[str, Any]:
    clean_u = (username or "").strip().lower()
    if not clean_u:
        raise ValueError("Username is required.")
    db = get_db()
    existing = db.users.find_one({"username": clean_u})
    if not existing:
        raise KeyError(f"User '{clean_u}' not found.")

    updates: dict[str, Any] = {"updated_at": _utc_now_iso()}
    if role is not None:
        clean_role = role.strip().lower()
        if clean_role not in ALLOWED_ROLES:
            raise ValueError(f"Invalid role '{role}'.")
        if clean_u == (actor or "").strip().lower() and clean_role != "admin":
            raise PermissionError("You cannot demote your own admin account.")
        updates["role"] = clean_role

    if godown is not None:
        updates["godown"] = (godown or DEFAULT_GODOWN).strip()

    if active is not None:
        next_active = bool(active)
        if not next_active:
            if clean_u == (actor or "").strip().lower():
                raise PermissionError("You cannot disable your own account.")
            if existing.get("role") == "admin":
                other_admins = db.users.count_documents(
                    {"role": "admin", "active": True, "username": {"$ne": clean_u}}
                )
                if other_admins == 0:
                    raise PermissionError("At least one active admin must remain.")
        updates["active"] = next_active

    if new_password:
        updates["password_hash"] = hash_password(new_password)

    db.users.update_one({"username": clean_u}, {"$set": updates})
    if updates.get("active") is False or new_password:
        db.sessions.delete_many({"username": clean_u})

    log_audit(
        actor=actor,
        action="update_user",
        meta={
            "username": clean_u,
            "role": updates.get("role", existing.get("role")),
            "active": updates.get("active", existing.get("active")),
            "password_reset": bool(new_password),
        },
    )
    return get_user_record(clean_u) or {"username": clean_u}


def create_session(username: str, token: str, expires_at: float) -> None:
    get_db().sessions.insert_one(
        {
            "token": token,
            "username": username.strip().lower(),
            "expires_at": float(expires_at),
            "created_at": time.time(),
        }
    )


def get_session(token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    doc = get_db().sessions.find_one({"token": token})
    if not doc:
        return None
    if time.time() > float(doc.get("expires_at", 0)):
        get_db().sessions.delete_one({"token": token})
        return None
    return doc


def revoke_session(token: str | None) -> None:
    if token:
        get_db().sessions.delete_one({"token": token})


# --- Godowns ---

def list_godowns() -> list[dict[str, Any]]:
    return list(get_db().godowns.find({"active": True}, {"_id": 0}).sort("name", ASCENDING))


def upsert_godown(name: str, active: bool = True, actor: str = "") -> dict[str, Any]:
    clean = (name or "").strip()
    if not clean:
        raise ValueError("Godown name cannot be empty.")
    db = get_db()
    db.godowns.update_one(
        {"name": clean},
        {
            "$set": {"name": clean, "active": bool(active), "updated_at": _utc_now_iso()},
            "$setOnInsert": {"created_at": _utc_now_iso()},
        },
        upsert=True,
    )
    log_audit(actor=actor, action="upsert_godown", meta={"godown": clean, "active": bool(active)})
    return {"name": clean, "active": bool(active)}


# --- Item Master ---

def list_master_items(godown: str) -> list[dict[str, Any]]:
    clean = (godown or DEFAULT_GODOWN).strip()
    doc = get_db().item_master.find_one({"godown": clean}, {"_id": 0})
    raw_items = list(doc.get("items", [])) if doc else []
    return _normalize_master_list(raw_items)


def save_master_items(godown: str, items: list[dict[str, Any]], actor: str = "") -> list[dict[str, Any]]:
    clean = (godown or DEFAULT_GODOWN).strip()
    normalized = _normalize_master_list(items)
    get_db().item_master.update_one(
        {"godown": clean},
        {"$set": {"godown": clean, "items": normalized, "updated_at": _utc_now_iso()}},
        upsert=True,
    )
    log_audit(actor=actor, action="save_master_items", meta={"godown": clean, "count": len(normalized)})
    return normalized


# --- Daily Stock & Server-Side Formula ---

def _parse_misc_qty(row: dict[str, Any]) -> float:
    raw = row.get("misc_qty")
    if raw is None or raw == "":
        raw = row.get("misc", 0)
    return _safe_float(raw, 0.0)


def _normalize_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in rows:
        name = _norm_item_name(row.get("name"))
        if not name:
            continue
        opening = _safe_float(row.get("opening", 0), 0.0)
        inward = _safe_float(row.get("inward", 0), 0.0)
        outward = _safe_float(row.get("outward", 0), 0.0)
        closing = round(opening + inward - outward, 3)
        misc_qty = _parse_misc_qty(row)
        adjusted_closing = round(closing + misc_qty, 3)
        out.append(
            {
                "name": name,
                "unit": _norm_unit(row.get("unit", "pcs")),
                "opening": opening,
                "inward": inward,
                "outward": outward,
                "closing": closing,
                "misc_qty": misc_qty,
                "adjusted_closing": adjusted_closing,
                "sub_wt": _safe_float(row.get("sub_wt", 0), 0.0),
                "note": str(row.get("note", "") or "").strip(),
                "misc": str(row.get("misc", "") or "").strip(),
            }
        )
    return out


def _normalize_ledger(ledger: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for entry in ledger or []:
        name = _norm_item_name(entry.get("name"))
        if not name:
            continue
        entry_type = _normalize_ledger_type(entry.get("type", "OUT"))
        qty = _safe_float(entry.get("qty", 0), 0.0)
        party_name = _norm_item_name(entry.get("party_name") or "")
        bill_no = _norm_item_name(entry.get("bill_no") or "")
        note = str(entry.get("note", "") or "").strip()
        rate, amount, rate_label = _resolve_rate_amount(
            entry.get("rate"),
            entry.get("amount"),
            qty,
        )
        out.append(
            {
                "id": str(entry.get("id", "") or "").strip(),
                "time": str(entry.get("time", "") or "").strip(),
                "name": name,
                "type": entry_type,
                "qty": qty,
                "sub_wt": _safe_float(entry.get("sub_wt", 0), 0.0),
                "party_name": party_name,
                "bill_no": bill_no,
                "rate": rate,
                "amount": amount,
                "rate_amount_label": rate_label,
                "note": note,
            }
        )
    return out


def _reconcile_rows_with_ledger(
    rows: list[dict[str, Any]],
    ledger: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """If ledger has entries, align inward (IN+PURCHASE), outward (OUT+SALE), misc_qty, sub_wt."""
    if not ledger:
        return _normalize_rows(rows)

    agg: dict[str, dict[str, Any]] = {}
    for entry in ledger:
        key = _norm_item_name(entry.get("name")).lower()
        if not key:
            continue
        bucket = agg.setdefault(
            key, {"inward": 0.0, "outward": 0.0, "misc_qty": 0.0, "sub_wt": 0.0, "notes": []}
        )
        qty = _safe_float(entry.get("qty", 0.0), 0.0)
        wt = _safe_float(entry.get("sub_wt", 0.0), 0.0)
        etype = _normalize_ledger_type(entry.get("type", "OUT"))
        if etype in ("IN", "PURCHASE"):
            bucket["inward"] = round(bucket["inward"] + qty, 3)
        elif etype in ("OUT", "SALE"):
            bucket["outward"] = round(bucket["outward"] + qty, 3)
        else:
            bucket["misc_qty"] = round(bucket["misc_qty"] + qty, 3)
        bucket["sub_wt"] = round(bucket["sub_wt"] + wt, 3)
        label_parts = [
            str(entry.get("party_name") or "").strip(),
            f"Bill:{entry.get('bill_no')}" if str(entry.get("bill_no") or "").strip() else "",
            str(entry.get("note") or "").strip(),
        ]
        merged_note = " | ".join([p for p in label_parts if p])
        if merged_note:
            bucket["notes"].append(merged_note)

    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in _normalize_rows(rows):
        key = _norm_item_name(row.get("name")).lower()
        seen.add(key)
        b = agg.get(key)
        if b:
            row["inward"] = b["inward"]
            row["outward"] = b["outward"]
            row["misc_qty"] = b["misc_qty"]
            row["sub_wt"] = b["sub_wt"]
            if b["notes"]:
                row["note"] = b["notes"][-1]
        row["closing"] = round(row["opening"] + row["inward"] - row["outward"], 3)
        row["adjusted_closing"] = round(row["closing"] + row["misc_qty"], 3)
        out.append(row)

    for key, b in agg.items():
        if key in seen:
            continue
        opening = 0.0
        closing = round(opening + b["inward"] - b["outward"], 3)
        out.append(
            {
                "name": key.title(),
                "unit": "pcs",
                "opening": opening,
                "inward": b["inward"],
                "outward": b["outward"],
                "closing": closing,
                "misc_qty": b["misc_qty"],
                "adjusted_closing": round(closing + b["misc_qty"], 3),
                "sub_wt": b["sub_wt"],
                "note": b["notes"][-1] if b["notes"] else "",
                "misc": "",
            }
        )
    return out


def get_prev_closing_map(godown: str, date_str: str) -> dict[str, float]:
    clean_g = (godown or DEFAULT_GODOWN).strip()
    prior_docs = list(
        get_db()
        .daily_stock.find({"godown": clean_g, "date": {"$lt": date_str}}, {"_id": 0})
        .sort("date", ASCENDING)
    )
    if not prior_docs:
        return {}

    closing_map: dict[str, float] = {}
    has_opening_seed: set[str] = set()

    for doc in prior_docs:
        for row in doc.get("rows", []):
            key = _norm_item_name(row.get("name")).lower()
            if not key:
                continue
            opening = _safe_float(row.get("opening", 0), 0.0)
            inward = _safe_float(row.get("inward", 0), 0.0)
            outward = _safe_float(row.get("outward", 0), 0.0)
            misc_qty = _parse_misc_qty(row)

            if key not in has_opening_seed:
                closing_map[key] = round(opening + inward - outward + misc_qty, 3)
                has_opening_seed.add(key)
            else:
                closing_map[key] = round(closing_map[key] + inward - outward + misc_qty, 3)

    return closing_map


def get_item_stock_insights(godown: str, up_to_date: str = "") -> dict[str, dict[str, Any]]:
    clean_g = (godown or DEFAULT_GODOWN).strip()
    query: dict[str, Any] = {"godown": clean_g}
    clean_date = (up_to_date or "").strip()
    if clean_date:
        query["date"] = {"$lte": clean_date}

    docs = list(get_db().daily_stock.find(query, {"_id": 0}).sort("date", ASCENDING))
    insights: dict[str, dict[str, Any]] = {}
    seeded: set[str] = set()

    for doc in docs:
        d_str = str(doc.get("date") or "").strip()
        for row in doc.get("rows", []):
            name = _norm_item_name(row.get("name"))
            key = name.lower()
            if not key:
                continue
            opening = _safe_float(row.get("opening", 0), 0.0)
            inward = _safe_float(row.get("inward", 0), 0.0)
            outward = _safe_float(row.get("outward", 0), 0.0)
            misc_qty = _parse_misc_qty(row)

            info = insights.setdefault(key, {"name": name, "current_stock": 0.0, "last_entry": None})
            if key not in seeded:
                info["current_stock"] = round(opening + inward - outward + misc_qty, 3)
                seeded.add(key)
            else:
                info["current_stock"] = round(info["current_stock"] + inward - outward + misc_qty, 3)

            if inward != 0 or outward != 0 or misc_qty != 0:
                etype = "MISC" if (misc_qty != 0 and inward == 0 and outward == 0) else ("IN" if inward >= outward else "OUT")
                qty = misc_qty if etype == "MISC" else (inward if etype == "IN" else outward)
                info["last_entry"] = {"date": d_str, "time": "", "type": etype, "qty": qty}

        for entry in doc.get("ledger") or []:
            name = _norm_item_name(entry.get("name"))
            key = name.lower()
            if not key:
                continue
            info = insights.setdefault(key, {"name": name, "current_stock": 0.0, "last_entry": None})
            etype = _normalize_ledger_type(entry.get("type", "OUT"))
            info["last_entry"] = {
                "date": d_str,
                "time": str(entry.get("time") or "").strip(),
                "type": etype,
                "qty": _safe_float(entry.get("qty", 0), 0.0),
            }

    return insights


def get_daily_stock(godown: str, date_str: str) -> dict[str, Any]:
    clean_g = (godown or DEFAULT_GODOWN).strip()
    prev_map = get_prev_closing_map(clean_g, date_str)
    doc = get_db().daily_stock.find_one({"godown": clean_g, "date": date_str}, {"_id": 0})
    master_items = list_master_items(clean_g)

    if doc:
        doc["ledger"] = _normalize_ledger(doc.get("ledger") or [])
        rows = []
        seen_keys: set[str] = set()
        for row in doc.get("rows", []):
            key = _norm_item_name(row.get("name")).lower()
            if not key:
                continue
            seen_keys.add(key)
            opening = prev_map.get(key, _safe_float(row.get("opening", 0), 0.0))
            inward = _safe_float(row.get("inward", 0), 0.0)
            outward = _safe_float(row.get("outward", 0), 0.0)
            misc_qty = _parse_misc_qty(row)
            closing = round(opening + inward - outward, 3)
            rows.append(
                {
                    **row,
                    "opening": opening,
                    "inward": inward,
                    "outward": outward,
                    "closing": closing,
                    "misc_qty": misc_qty,
                    "adjusted_closing": round(closing + misc_qty, 3),
                }
            )
        for item in master_items:
            name = item["name"]
            key = name.lower()
            if key in seen_keys:
                continue
            opening = prev_map.get(key, 0.0)
            rows.append(
                {
                    "name": name,
                    "unit": item.get("unit", "pcs"),
                    "opening": opening,
                    "inward": 0.0,
                    "outward": 0.0,
                    "closing": opening,
                    "misc_qty": 0.0,
                    "adjusted_closing": opening,
                    "sub_wt": item.get("sub_wt", 0.0),
                    "note": item.get("note", ""),
                    "misc": "",
                }
            )
        doc["rows"] = _reconcile_rows_with_ledger(rows, doc.get("ledger") or [])
        return doc

    rows = []
    for item in master_items:
        name = item["name"]
        opening = prev_map.get(name.lower(), 0.0)
        rows.append(
            {
                "name": name,
                "unit": item.get("unit", "pcs"),
                "opening": opening,
                "inward": 0.0,
                "outward": 0.0,
                "closing": opening,
                "misc_qty": 0.0,
                "adjusted_closing": opening,
                "sub_wt": item.get("sub_wt", 0.0),
                "note": item.get("note", ""),
                "misc": "",
            }
        )
    return {"godown": clean_g, "date": date_str, "locked": False, "rows": rows, "ledger": []}


def get_stock_on_date(godown: str, date_str: str) -> dict[str, Any]:
    clean_g = (godown or DEFAULT_GODOWN).strip()
    clean_d = (date_str or "").strip()
    daily = get_daily_stock(clean_g, clean_d)
    overall_map = get_item_stock_insights(clean_g)
    date_map = get_item_stock_insights(clean_g, up_to_date=clean_d)

    enriched_rows: list[dict[str, Any]] = []
    for row in daily.get("rows", []):
        name = _norm_item_name(row.get("name"))
        key = name.lower()
        selected_stock = _safe_float(row.get("adjusted_closing", row.get("closing", 0.0)), 0.0)
        ov = overall_map.get(key, {})
        dt = date_map.get(key, {})
        current_stock = _safe_float(ov.get("current_stock", selected_stock), selected_stock)
        last_entry = dt.get("last_entry") or ov.get("last_entry")
        enriched_rows.append(
            {
                **row,
                "selected_date_stock": selected_stock,
                "current_stock": current_stock,
                "last_entry": last_entry,
            }
        )
    return {**daily, "rows": enriched_rows}


def save_daily_stock(
    godown: str,
    date_str: str,
    rows: list[dict[str, Any]],
    locked: bool = False,
    force_unlock: bool = False,
    actor: str = "",
    misc: str = "",
    ledger: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    clean_g = (godown or DEFAULT_GODOWN).strip()
    clean_misc = (misc or "").strip()
    db = get_db()
    existing = db.daily_stock.find_one({"godown": clean_g, "date": date_str})
    if existing and existing.get("locked") and not force_unlock:
        raise PermissionError(f"Stock for {clean_g} on {date_str} is locked.")

    normalized_ledger = _normalize_ledger(ledger)
    normalized_rows = _reconcile_rows_with_ledger(rows, normalized_ledger)
    if clean_misc:
        for r in normalized_rows:
            if not r.get("misc"):
                r["misc"] = clean_misc

    payload = {
        "godown": clean_g,
        "date": date_str,
        "locked": bool(locked),
        "misc": clean_misc,
        "rows": normalized_rows,
        "ledger": normalized_ledger,
        "updated_at": _utc_now_iso(),
        "updated_by": actor,
    }
    db.daily_stock.update_one(
        {"godown": clean_g, "date": date_str},
        {"$set": payload, "$setOnInsert": {"created_at": _utc_now_iso()}},
        upsert=True,
    )
    action = "force_unlock_daily_stock" if force_unlock else "save_daily_stock"
    log_audit(
        actor=actor,
        action=action,
        meta={
            "godown": clean_g,
            "date": date_str,
            "locked": bool(locked),
            "force_unlock": bool(force_unlock),
            "misc": clean_misc,
            "rows": len(normalized_rows),
            "ledger_count": len(normalized_ledger),
        },
    )
    return payload


def get_reports(godown: str, from_date: str, to_date: str) -> list[dict[str, Any]]:
    clean_g = (godown or DEFAULT_GODOWN).strip()
    query: dict[str, Any] = {"godown": clean_g}
    if from_date or to_date:
        date_filter: dict[str, Any] = {}
        if from_date:
            date_filter["$gte"] = from_date
        if to_date:
            date_filter["$lte"] = to_date
        query["date"] = date_filter
    return list(get_db().daily_stock.find(query, {"_id": 0}).sort("date", ASCENDING))


def get_party_ledger(
    godown: str,
    party_query: str = "",
    from_date: str = "",
    to_date: str = "",
) -> dict[str, Any]:
    clean_q = re.sub(r"\s+", " ", (party_query or "").strip()).lower()
    docs = get_reports(godown=godown, from_date=from_date, to_date=to_date)

    entries: list[dict[str, Any]] = []
    item_totals: dict[str, dict[str, Any]] = {}
    in_sum = out_sum = purchase_sum = sale_sum = misc_sum = wt_sum = amount_sum = 0.0
    unpriced_count = 0
    dates_matched: set[str] = set()

    for doc in docs:
        d_str = str(doc.get("date") or "")
        for raw in doc.get("ledger") or []:
            party_name = _norm_item_name(raw.get("party_name") or "")
            bill_no = _norm_item_name(raw.get("bill_no") or "")
            note = str(raw.get("note") or "").strip()
            haystack = f"{party_name} {bill_no} {note}".lower()
            if clean_q and clean_q not in haystack:
                continue
            name = _norm_item_name(raw.get("name"))
            if not name:
                continue
            etype = _normalize_ledger_type(raw.get("type", "OUT"))
            qty = _safe_float(raw.get("qty", 0.0), 0.0)
            wt = _safe_float(raw.get("sub_wt", 0.0), 0.0)
            rate, amount, rate_label = _resolve_rate_amount(raw.get("rate"), raw.get("amount"), qty)

            if rate is None and amount is None:
                unpriced_count += 1
            else:
                amount_sum = round(amount_sum + _safe_float(amount, 0.0), 2)

            entries.append(
                {
                    "date": d_str,
                    "time": str(raw.get("time") or "-"),
                    "name": name,
                    "type": etype,
                    "qty": qty,
                    "sub_wt": wt,
                    "party_name": party_name,
                    "bill_no": bill_no,
                    "rate": rate,
                    "amount": amount,
                    "rate_amount_label": rate_label,
                    "note": note,
                }
            )
            dates_matched.add(d_str)
            wt_sum = round(wt_sum + wt, 3)

            key = name.lower()
            bucket = item_totals.setdefault(key, {"name": name, "in": 0.0, "out": 0.0, "misc": 0.0, "wt": 0.0, "count": 0})
            bucket["count"] += 1
            bucket["wt"] = round(bucket["wt"] + wt, 3)
            if etype == "PURCHASE":
                purchase_sum = round(purchase_sum + qty, 3)
                in_sum = round(in_sum + qty, 3)
                bucket["in"] = round(bucket["in"] + qty, 3)
            elif etype == "SALE":
                sale_sum = round(sale_sum + qty, 3)
                out_sum = round(out_sum + qty, 3)
                bucket["out"] = round(bucket["out"] + qty, 3)
            elif etype == "IN":
                in_sum = round(in_sum + qty, 3)
                bucket["in"] = round(bucket["in"] + qty, 3)
            elif etype == "OUT":
                out_sum = round(out_sum + qty, 3)
                bucket["out"] = round(bucket["out"] + qty, 3)
            else:
                misc_sum = round(misc_sum + qty, 3)
                bucket["misc"] = round(bucket["misc"] + qty, 3)

    items_summary = sorted(item_totals.values(), key=lambda x: x["name"].lower())
    return {
        "godown": (godown or DEFAULT_GODOWN).strip(),
        "query": party_query.strip(),
        "from": from_date,
        "to": to_date,
        "match_count": len(entries),
        "days_count": len(dates_matched),
        "items_count": len(items_summary),
        "in_total": in_sum,
        "out_total": out_sum,
        "purchase_total": purchase_sum,
        "sale_total": sale_sum,
        "misc_total": misc_sum,
        "wt_total": wt_sum,
        "amount_total": amount_sum,
        "unpriced_count": unpriced_count,
        "net_total": round(in_sum - out_sum + misc_sum, 3),
        "items_summary": items_summary,
        "entries": entries,
    }


# --- Physical Stock vs Web Report ---

def _normalize_recon_lines(godown: str, date_str: str, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    daily = get_daily_stock(godown=godown, date_str=date_str)
    web_map = {_norm_item_name(r.get("name")).lower(): r for r in daily.get("rows", []) if _norm_item_name(r.get("name"))}
    normalized: list[dict[str, Any]] = []
    for line in lines or []:
        name = _norm_item_name(line.get("name"))
        if not name:
            continue
        key = name.lower()
        row = web_map.get(key, {})
        web_closing = _safe_float(
            line.get("web_closing") if line.get("web_closing") is not None else row.get("adjusted_closing", row.get("closing", 0.0)),
            0.0,
        )
        physical_qty = _safe_float(line.get("physical_qty", 0.0), 0.0)
        raw_res = str(line.get("resolution") or "misc_adjust").strip().lower()
        resolution = "flag_only" if raw_res == "flag_only" else "misc_adjust"
        reason = re.sub(r"\s+", " ", str(line.get("reason") or "").strip()) or ("calc_mismatch" if resolution == "flag_only" else "count_fix")
        normalized.append(
            {
                "name": name,
                "unit": _norm_unit(line.get("unit") or row.get("unit") or "pcs"),
                "web_closing": web_closing,
                "physical_qty": physical_qty,
                "variance": round(physical_qty - web_closing, 3),
                "resolution": resolution,
                "reason": reason,
                "applied_as_misc": False,
            }
        )
    return normalized


def save_physical_recon(godown: str, date_str: str, lines: list[dict[str, Any]], actor: str = "", note: str = "", status: str = "pending") -> dict[str, Any]:
    clean_g = (godown or DEFAULT_GODOWN).strip()
    clean_status = "draft" if str(status or "").strip().lower() == "draft" else "pending"
    normalized_lines = _normalize_recon_lines(clean_g, date_str, lines)
    recon_id = f"REC-{uuid.uuid4().hex[:10].upper()}"
    doc = {
        "recon_id": recon_id,
        "godown": clean_g,
        "date": date_str,
        "status": clean_status,
        "applied_as_misc": False,
        "note": str(note or "").strip(),
        "lines": normalized_lines,
        "created_by": actor or "unknown",
        "created_at": _utc_now_iso(),
        "reviewed_by": None,
        "reviewed_at": None,
        "review_note": "",
    }
    get_db().physical_recons.insert_one(doc)
    doc.pop("_id", None)
    log_audit(actor=actor, action="save_physical_recon", meta={"recon_id": recon_id, "godown": clean_g, "date": date_str, "status": clean_status})
    return doc


def list_physical_recons(godown: str, date_str: str = "", status: str = "", limit: int = 50) -> list[dict[str, Any]]:
    clean_g = (godown or DEFAULT_GODOWN).strip()
    query: dict[str, Any] = {"godown": clean_g}
    if date_str:
        query["date"] = date_str
    if status and status.lower() != "all":
        query["status"] = status.lower()
    return list(get_db().physical_recons.find(query, {"_id": 0}).sort([("created_at", DESCENDING)]).limit(max(1, min(int(limit or 50), 200))))


def get_physical_recon(recon_id: str) -> dict[str, Any] | None:
    clean_id = (recon_id or "").strip()
    return get_db().physical_recons.find_one({"recon_id": clean_id}, {"_id": 0}) if clean_id else None


def approve_physical_recon(recon_id: str, actor: str = "", force_unlock: bool = False, review_note: str = "") -> dict[str, Any]:
    clean_id = (recon_id or "").strip()
    db = get_db()
    recon = db.physical_recons.find_one({"recon_id": clean_id})
    if not recon:
        raise KeyError(f"Reconciliation '{clean_id}' not found.")
    if recon.get("status") == "approved" or recon.get("applied_as_misc"):
        recon.pop("_id", None)
        recon["idempotent_replay"] = True
        return recon

    godown = str(recon.get("godown") or DEFAULT_GODOWN).strip()
    date_str = str(recon.get("date") or "").strip()
    daily = get_daily_stock(godown=godown, date_str=date_str)
    if daily.get("locked") and not force_unlock:
        raise PermissionError(f"Stock for {godown} on {date_str} is locked. Force unlock required to approve.")

    rows_list = _normalize_rows(list(daily.get("rows") or []))
    rows_by_key = {_norm_item_name(r.get("name")).lower(): r for r in rows_list}
    ledger_list = _normalize_ledger(list(daily.get("ledger") or []))
    now_iso = _utc_now_iso()
    now_time = datetime.now(timezone.utc).strftime("%H:%M")

    updated_lines: list[dict[str, Any]] = []
    misc_posted_count = flagged_count = 0

    for line in recon.get("lines") or []:
        name = _norm_item_name(line.get("name"))
        key = name.lower()
        row = rows_by_key.get(key)
        web_closing = _safe_float(row.get("adjusted_closing", 0.0) if row else line.get("web_closing", 0.0), 0.0)
        physical_qty = _safe_float(line.get("physical_qty", 0.0), 0.0)
        variance = round(physical_qty - web_closing, 3)
        raw_res = str(line.get("resolution") or "misc_adjust").strip().lower()
        resolution = "flag_only" if raw_res == "flag_only" else "misc_adjust"
        reason = re.sub(r"\s+", " ", str(line.get("reason") or "").strip()) or "count_fix"

        applied_line = False
        if resolution == "flag_only":
            flagged_count += 1
        elif variance != 0.0:
            if row is None:
                row = {"name": name, "unit": _norm_unit(line.get("unit") or "pcs"), "opening": 0.0, "inward": 0.0, "outward": 0.0, "closing": 0.0, "misc_qty": 0.0, "adjusted_closing": 0.0, "sub_wt": 0.0, "note": "", "misc": ""}
                rows_by_key[key] = row
                rows_list.append(row)
            ledger_list.append({"id": f"PHY-{clean_id}-{key[:8]}", "time": now_time, "name": name, "type": "MISC", "qty": variance, "sub_wt": 0.0, "party_name": "", "bill_no": "", "rate": None, "amount": None, "rate_amount_label": RATE_AMOUNT_MISSING_LABEL, "note": f"PHY-REC: {reason}"})
            applied_line = True
            misc_posted_count += 1

        updated_lines.append({"name": name, "unit": _norm_unit(line.get("unit") or (row.get("unit") if row else "pcs")), "web_closing": web_closing, "physical_qty": physical_qty, "variance": variance, "resolution": resolution, "reason": reason, "applied_as_misc": applied_line})

    save_daily_stock(godown=godown, date_str=date_str, rows=rows_list, locked=bool(daily.get("locked", False)), force_unlock=force_unlock, actor=actor, misc=str(daily.get("misc") or ""), ledger=ledger_list)

    update_fields = {
        "status": "approved",
        "applied_as_misc": True,
        "lines": updated_lines,
        "reviewed_by": actor or "admin",
        "reviewed_at": now_iso,
        "review_note": str(review_note or "").strip(),
        "misc_posted_count": misc_posted_count,
        "flagged_count": flagged_count,
    }
    db.physical_recons.update_one({"recon_id": clean_id}, {"$set": update_fields})
    updated = db.physical_recons.find_one({"recon_id": clean_id}, {"_id": 0}) or {}
    updated["idempotent_replay"] = False
    log_audit(actor=actor, action="approve_physical_recon", meta={"recon_id": clean_id, "godown": godown, "date": date_str, "misc_posted_count": misc_posted_count, "flagged_count": flagged_count})
    return updated


def reject_physical_recon(recon_id: str, actor: str = "", review_note: str = "") -> dict[str, Any]:
    clean_id = (recon_id or "").strip()
    db = get_db()
    recon = db.physical_recons.find_one({"recon_id": clean_id})
    if not recon:
        raise KeyError(f"Reconciliation '{clean_id}' not found.")
    if recon.get("applied_as_misc") or recon.get("status") == "approved":
        raise ValueError(f"Reconciliation '{clean_id}' is already approved and cannot be rejected.")
    now_iso = _utc_now_iso()
    db.physical_recons.update_one({"recon_id": clean_id}, {"$set": {"status": "rejected", "reviewed_by": actor or "admin", "reviewed_at": now_iso, "review_note": str(review_note or "").strip()}})
    updated = db.physical_recons.find_one({"recon_id": clean_id}, {"_id": 0}) or {}
    log_audit(actor=actor, action="reject_physical_recon", meta={"recon_id": clean_id})
    return updated


def log_audit(actor: str, action: str, meta: dict[str, Any] | None = None) -> None:
    try:
        get_db().audit_logs.insert_one({"actor": actor or "system", "action": action, "meta": meta or {}, "created_at": _utc_now_iso()})
    except PyMongoError:
        pass


# --- Real-Time Alert Helpers (Gmail SMTP + WhatsApp Webhook) ---

def send_email_alert(subject: str, body: str) -> None:
    _load_dotenv_if_present()
    host = (os.getenv("SMTP_HOST") or "").strip()
    port = int((os.getenv("SMTP_PORT") or "587").strip())
    user = (os.getenv("SMTP_USER") or "").strip()
    pwd = (os.getenv("SMTP_PASS") or "").strip()
    to_addr = (os.getenv("ALERT_EMAIL_TO") or "").strip()
    if not (host and user and pwd and to_addr):
        return
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to_addr
    msg.set_content(body)
    with smtplib.SMTP(host, port, timeout=10) as s:
        s.starttls()
        s.login(user, pwd)
        s.send_message(msg)


def send_whatsapp_alert(text: str) -> None:
    _load_dotenv_if_present()
    url = (os.getenv("WA_WEBHOOK_URL") or "").strip()
    to_num = (os.getenv("ALERT_WA_TO") or "").strip()
    token = (os.getenv("WA_TOKEN") or "").strip()
    if not (url and to_num):
        return
    payload = json.dumps({"to": to_num, "message": text}).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=10):
        pass


def notify_stock_event(event_type: str, godown: str, actor: str, summary: str) -> None:
    text = f"[SKJ StockDesk] {event_type}\nGodown: {godown}\nBy: {actor or 'system'}\n{summary}"
    try:
        send_email_alert(f"Stock Alert: {event_type} ({godown})", text)
    except Exception:
        pass
    try:
        send_whatsapp_alert(text)
    except Exception:
        pass
