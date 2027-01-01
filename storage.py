"""
SKJ StockDesk - MongoDB Atlas Repository Layer (storage.py)
Single source of truth for users, sessions, godowns, item_master, daily_stock, physical_recons, audit_logs.
No automatic local fallback (prevents split-brain/data drift).
"""

from __future__ import annotations

import hashlib
import os
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.errors import PyMongoError

DEFAULT_DB_NAME = "skj_stockdesk"
DEFAULT_GODOWN = "Dhanbad"
INITIAL_GODOWNS = ["Dhanbad", "Guwahati", "Bokaro"]
DEFAULT_DNS_SERVERS = ["8.8.8.8", "1.1.1.1"]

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
        # Agar MONGODB_URI load ho gaya toh baaki candidate files se overwrite na karo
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
    try:
        num = float(val)
        return default if num != num else round(num, 3)
    except (TypeError, ValueError):
        return default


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
    """Create required indexes and seed initial godowns/users idempotently."""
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

def get_user(username: str) -> dict[str, Any] | None:
    clean = (username or "").strip()
    if not clean:
        return None
    return get_db().users.find_one({"username": clean, "active": True})


def create_session(username: str, token: str, expires_at: float) -> None:
    get_db().sessions.insert_one(
        {
            "token": token,
            "username": username.strip(),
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
    docs = list(get_db().godowns.find({"active": True}, {"_id": 0}).sort("name", ASCENDING))
    return docs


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
        entry_type = str(entry.get("type", "OUT")).strip().upper()
        if entry_type not in ("IN", "OUT", "MISC"):
            entry_type = "OUT"
        out.append(
            {
                "id": str(entry.get("id", "") or "").strip(),
                "time": str(entry.get("time", "") or "").strip(),
                "name": name,
                "type": entry_type,
                "qty": _safe_float(entry.get("qty", 0), 0.0),
                "sub_wt": _safe_float(entry.get("sub_wt", 0), 0.0),
                "note": str(entry.get("note", "") or "").strip(),
            }
        )
    return out


def get_prev_closing_map(godown: str, date_str: str) -> dict[str, float]:
    """
    Cumulative closing balance per item for all dates strictly before date_str.
    Uses running net sum (opening + inward - outward + misc_qty) on first
    appearance and adds (inward - outward + misc_qty) for subsequent docs so
    stock never resets across day/month/year boundaries or missing days.
    """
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
    """
    Cumulative stock and last entry metadata per item for a godown.
    If up_to_date is provided, computes up to that date (inclusive);
    otherwise computes across all stored daily_stock documents.
    """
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

            if key not in insights:
                insights[key] = {
                    "name": name,
                    "current_stock": 0.0,
                    "last_entry": None,
                }
            if key not in seeded:
                insights[key]["current_stock"] = round(opening + inward - outward + misc_qty, 3)
                seeded.add(key)
            else:
                insights[key]["current_stock"] = round(
                    insights[key]["current_stock"] + inward - outward + misc_qty, 3
                )

            if inward != 0 or outward != 0 or misc_qty != 0:
                if misc_qty != 0 and inward == 0 and outward == 0:
                    etype = "MISC"
                    qty = misc_qty
                elif inward >= outward:
                    etype = "IN"
                    qty = inward
                else:
                    etype = "OUT"
                    qty = outward
                insights[key]["last_entry"] = {
                    "date": d_str,
                    "time": "",
                    "type": etype,
                    "qty": qty,
                }

        for entry in doc.get("ledger") or []:
            name = _norm_item_name(entry.get("name"))
            key = name.lower()
            if not key:
                continue
            insights.setdefault(key, {"name": name, "current_stock": 0.0, "last_entry": None})
            etype = str(entry.get("type") or "OUT").strip().upper()
            if etype not in ("IN", "OUT", "MISC"):
                etype = "OUT"
            insights[key]["last_entry"] = {
                "date": d_str,
                "time": str(entry.get("time") or "").strip(),
                "type": etype,
                "qty": _safe_float(entry.get("qty", 0), 0.0),
            }

    return insights


def get_stock_on_date(godown: str, date_str: str) -> dict[str, Any]:
    """Return date-specific stock rows enriched with overall current_stock and last_entry."""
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

    return {
        **daily,
        "rows": enriched_rows,
    }


def get_daily_stock(godown: str, date_str: str) -> dict[str, Any]:
    clean_g = (godown or DEFAULT_GODOWN).strip()
    prev_map = get_prev_closing_map(clean_g, date_str)
    doc = get_db().daily_stock.find_one({"godown": clean_g, "date": date_str}, {"_id": 0})
    if doc:
        doc.setdefault("ledger", [])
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
            adjusted_closing = round(closing + misc_qty, 3)
            rows.append(
                {
                    **row,
                    "opening": opening,
                    "inward": inward,
                    "outward": outward,
                    "closing": closing,
                    "misc_qty": misc_qty,
                    "adjusted_closing": adjusted_closing,
                }
            )
        for item in list_master_items(clean_g):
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
        doc["rows"] = rows
        return doc

    master_items = list_master_items(clean_g)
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

    normalized_rows = _normalize_rows(rows)
    normalized_ledger = _normalize_ledger(ledger)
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
    in_sum = 0.0
    out_sum = 0.0
    misc_sum = 0.0
    wt_sum = 0.0
    dates_matched: set[str] = set()

    for doc in docs:
        d_str = str(doc.get("date") or "")
        for raw in doc.get("ledger") or []:
            note = str(raw.get("note") or "").strip()
            if clean_q and clean_q not in note.lower():
                continue
            name = _norm_item_name(raw.get("name"))
            if not name:
                continue
            etype = str(raw.get("type") or "OUT").strip().upper()
            if etype not in ("IN", "OUT", "MISC"):
                etype = "OUT"
            qty = _safe_float(raw.get("qty", 0.0), 0.0)
            wt = _safe_float(raw.get("sub_wt", 0.0), 0.0)
            entry = {
                "date": d_str,
                "time": str(raw.get("time") or "-"),
                "name": name,
                "type": etype,
                "qty": qty,
                "sub_wt": wt,
                "note": note,
            }
            entries.append(entry)
            dates_matched.add(d_str)
            wt_sum = round(wt_sum + wt, 3)

            key = name.lower()
            if key not in item_totals:
                item_totals[key] = {"name": name, "in": 0.0, "out": 0.0, "misc": 0.0, "wt": 0.0, "count": 0}
            item_totals[key]["count"] += 1
            item_totals[key]["wt"] = round(item_totals[key]["wt"] + wt, 3)

            if etype == "IN":
                in_sum = round(in_sum + qty, 3)
                item_totals[key]["in"] = round(item_totals[key]["in"] + qty, 3)
            elif etype == "OUT":
                out_sum = round(out_sum + qty, 3)
                item_totals[key]["out"] = round(item_totals[key]["out"] + qty, 3)
            else:
                misc_sum = round(misc_sum + qty, 3)
                item_totals[key]["misc"] = round(item_totals[key]["misc"] + qty, 3)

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
        "misc_total": misc_sum,
        "wt_total": wt_sum,
        "net_total": round(in_sum - out_sum + misc_sum, 3),
        "items_summary": items_summary,
        "entries": entries,
    }


# --- Physical Stock vs Web Report (Pending / Draft -> Admin Approve) ---

def _normalize_recon_lines(
    godown: str,
    date_str: str,
    lines: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    daily = get_daily_stock(godown=godown, date_str=date_str)
    web_map: dict[str, dict[str, Any]] = {}
    for r in daily.get("rows", []):
        key = _norm_item_name(r.get("name")).lower()
        if key:
            web_map[key] = r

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
        variance = round(physical_qty - web_closing, 3)

        raw_res = str(line.get("resolution") or "misc_adjust").strip().lower()
        resolution = "flag_only" if raw_res == "flag_only" else "misc_adjust"

        reason = re.sub(r"\s+", " ", str(line.get("reason") or "").strip())
        if not reason:
            reason = "calc_mismatch" if resolution == "flag_only" else "count_fix"

        normalized.append(
            {
                "name": name,
                "unit": _norm_unit(line.get("unit") or row.get("unit") or "pcs"),
                "web_closing": web_closing,
                "physical_qty": physical_qty,
                "variance": variance,
                "resolution": resolution,
                "reason": reason,
                "applied_as_misc": False,
            }
        )
    return normalized


def save_physical_recon(
    godown: str,
    date_str: str,
    lines: list[dict[str, Any]],
    actor: str = "",
    note: str = "",
    status: str = "pending",
) -> dict[str, Any]:
    clean_g = (godown or DEFAULT_GODOWN).strip()
    clean_status = "draft" if str(status or "").strip().lower() == "draft" else "pending"
    normalized_lines = _normalize_recon_lines(clean_g, date_str, lines)

    recon_id = f"REC-{uuid.uuid4().hex[:10].upper()}"
    doc = {
        "recon_id": recon_id,
        "godown": clean_g,
        "date": date_str,
        "status": clean_status,  # draft | pending | approved | rejected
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
    log_audit(
        actor=actor,
        action="save_physical_recon",
        meta={"recon_id": recon_id, "godown": clean_g, "date": date_str, "status": clean_status, "lines": len(normalized_lines)},
    )
    return doc


def list_physical_recons(
    godown: str,
    date_str: str = "",
    status: str = "",
    limit: int = 50,
) -> list[dict[str, Any]]:
    clean_g = (godown or DEFAULT_GODOWN).strip()
    query: dict[str, Any] = {"godown": clean_g}
    if date_str:
        query["date"] = date_str
    if status and status.lower() != "all":
        query["status"] = status.lower()
    return list(
        get_db()
        .physical_recons.find(query, {"_id": 0})
        .sort([("created_at", DESCENDING)])
        .limit(max(1, min(int(limit or 50), 200)))
    )


def get_physical_recon(recon_id: str) -> dict[str, Any] | None:
    clean_id = (recon_id or "").strip()
    if not clean_id:
        return None
    return get_db().physical_recons.find_one({"recon_id": clean_id}, {"_id": 0})


def approve_physical_recon(
    recon_id: str,
    actor: str = "",
    force_unlock: bool = False,
    review_note: str = "",
) -> dict[str, Any]:
    clean_id = (recon_id or "").strip()
    db = get_db()
    recon = db.physical_recons.find_one({"recon_id": clean_id})
    if not recon:
        raise KeyError(f"Reconciliation '{clean_id}' not found.")

    # Idempotency guard: already approved/applied -> do not double-post MISC
    if recon.get("status") == "approved" or recon.get("applied_as_misc"):
        recon.pop("_id", None)
        recon["idempotent_replay"] = True
        return recon

    godown = str(recon.get("godown") or DEFAULT_GODOWN).strip()
    date_str = str(recon.get("date") or "").strip()

    daily = get_daily_stock(godown=godown, date_str=date_str)
    if daily.get("locked") and not force_unlock:
        raise PermissionError(f"Stock for {godown} on {date_str} is locked. Force unlock required to approve.")

    rows_by_key: dict[str, dict[str, Any]] = {}
    rows_list = _normalize_rows(list(daily.get("rows") or []))
    for r in rows_list:
        rows_by_key[_norm_item_name(r.get("name")).lower()] = r

    ledger_list = _normalize_ledger(list(daily.get("ledger") or []))
    now_iso = _utc_now_iso()
    now_time = datetime.now(timezone.utc).strftime("%H:%M")

    updated_lines: list[dict[str, Any]] = []
    misc_posted_count = 0
    flagged_count = 0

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
                row = {
                    "name": name,
                    "unit": _norm_unit(line.get("unit") or "pcs"),
                    "opening": 0.0,
                    "inward": 0.0,
                    "outward": 0.0,
                    "closing": 0.0,
                    "misc_qty": 0.0,
                    "adjusted_closing": 0.0,
                    "sub_wt": 0.0,
                    "note": "",
                    "misc": "",
                }
                rows_by_key[key] = row
                rows_list.append(row)

            row["misc_qty"] = round(_safe_float(row.get("misc_qty", 0.0), 0.0) + variance, 3)
            row["closing"] = round(_safe_float(row.get("opening", 0.0), 0.0) + _safe_float(row.get("inward", 0.0), 0.0) - _safe_float(row.get("outward", 0.0), 0.0), 3)
            row["adjusted_closing"] = round(row["closing"] + row["misc_qty"], 3)
            row["misc"] = f"PHY-REC: {reason}"

            ledger_list.append(
                {
                    "id": f"PHY-{clean_id}-{key[:8]}",
                    "time": now_time,
                    "name": name,
                    "type": "MISC",
                    "qty": variance,
                    "sub_wt": 0.0,
                    "note": f"PHY-REC: {reason}",
                }
            )
            applied_line = True
            misc_posted_count += 1

        updated_lines.append(
            {
                "name": name,
                "unit": _norm_unit(line.get("unit") or (row.get("unit") if row else "pcs")),
                "web_closing": web_closing,
                "physical_qty": physical_qty,
                "variance": variance,
                "resolution": resolution,
                "reason": reason,
                "applied_as_misc": applied_line,
            }
        )

    save_daily_stock(
        godown=godown,
        date_str=date_str,
        rows=rows_list,
        locked=bool(daily.get("locked", False)),
        force_unlock=force_unlock,
        actor=actor,
        misc=str(daily.get("misc") or ""),
        ledger=ledger_list,
    )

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

    log_audit(
        actor=actor,
        action="approve_physical_recon",
        meta={
            "recon_id": clean_id,
            "godown": godown,
            "date": date_str,
            "misc_posted_count": misc_posted_count,
            "flagged_count": flagged_count,
            "force_unlock": bool(force_unlock),
        },
    )
    return updated


def reject_physical_recon(
    recon_id: str,
    actor: str = "",
    review_note: str = "",
) -> dict[str, Any]:
    clean_id = (recon_id or "").strip()
    db = get_db()
    recon = db.physical_recons.find_one({"recon_id": clean_id})
    if not recon:
        raise KeyError(f"Reconciliation '{clean_id}' not found.")

    if recon.get("applied_as_misc") or recon.get("status") == "approved":
        raise ValueError(f"Reconciliation '{clean_id}' is already approved and cannot be rejected.")

    now_iso = _utc_now_iso()
    db.physical_recons.update_one(
        {"recon_id": clean_id},
        {
            "$set": {
                "status": "rejected",
                "reviewed_by": actor or "admin",
                "reviewed_at": now_iso,
                "review_note": str(review_note or "").strip(),
            }
        },
    )
    updated = db.physical_recons.find_one({"recon_id": clean_id}, {"_id": 0}) or {}
    log_audit(actor=actor, action="reject_physical_recon", meta={"recon_id": clean_id})
    return updated


# --- Audit Logs ---

def log_audit(actor: str, action: str, meta: dict[str, Any] | None = None) -> None:
    try:
        get_db().audit_logs.insert_one(
            {
                "actor": actor or "system",
                "action": action,
                "meta": meta or {},
                "created_at": _utc_now_iso(),
            }
        )
    except PyMongoError:
        pass
