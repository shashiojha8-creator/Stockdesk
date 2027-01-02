"""
SKJ StockDesk - FastAPI Entrypoint (main.py)
Single source of truth via MongoDB Atlas (no local fallback).
"""

from __future__ import annotations

import inspect
import os
import re
from contextlib import asynccontextmanager
from typing import Any, Literal

from fastapi import BackgroundTasks, FastAPI, Header, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

from auth import (
    create_token,
    get_user_godowns,
    get_user_role,
    logout_token,
    verify_password,
    verify_token,
)
from storage import (
    DEFAULT_GODOWN,
    _load_dotenv_if_present,
    approve_physical_recon,
    create_user,
    ensure_indexes_and_seed,
    get_daily_stock,
    get_item_stock_insights,
    get_party_ledger,
    get_physical_recon,
    get_reports,
    get_stock_on_date,
    list_godowns,
    list_master_items,
    list_physical_recons,
    list_users,
    notify_stock_event,
    ping_db,
    reject_physical_recon,
    save_daily_stock,
    save_master_items,
    save_physical_recon,
    update_user,
    upsert_godown,
)
from ui_theme import LOGIN_CSS, DASHBOARD_CSS
from ui_login import login_html_str
from ui_dashboard_ops import DASHBOARD_SCRIPT
from ui_dashboard import stock_html_str

COOKIE_NAME = "stock_token"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
NO_STORE_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
    "Pragma": "no-cache",
}


class LoginPayload(BaseModel):
    username: str
    password: str
    godown: str = DEFAULT_GODOWN


class UserCreatePayload(BaseModel):
    username: str
    password: str
    role: Literal["admin", "manager", "operator"] = "operator"
    godown: str = DEFAULT_GODOWN


class UserUpdatePayload(BaseModel):
    role: Literal["admin", "manager", "operator"] | None = None
    active: bool | None = None
    godown: str | None = None
    new_password: str | None = None


class GodownPayload(BaseModel):
    name: str
    active: bool = True


class MasterItemPayload(BaseModel):
    name: str
    unit: str = "pcs"
    min_stock: float = 10.0
    sub_wt: float = 0.0
    note: str = ""


class MasterSavePayload(BaseModel):
    godown: str = DEFAULT_GODOWN
    items: list[MasterItemPayload] = Field(default_factory=list)


class StockRowPayload(BaseModel):
    name: str
    unit: str = "KG"
    opening: float = 0.0
    inward: float = 0.0
    outward: float = 0.0
    misc_qty: float = 0.0
    sub_wt: float = 0.0
    note: str = ""
    misc: str = ""


class LedgerEntryPayload(BaseModel):
    id: str = ""
    time: str = ""
    name: str
    type: Literal["IN", "OUT", "MISC", "PURCHASE", "SALE"] = "OUT"
    qty: float = 0.0
    sub_wt: float = 0.0
    party_name: str = ""
    bill_no: str = ""
    rate: float | None = None
    amount: float | None = None
    note: str = ""


class DailySavePayload(BaseModel):
    godown: str = DEFAULT_GODOWN
    date: str
    rows: list[StockRowPayload] = Field(default_factory=list)
    ledger: list[LedgerEntryPayload] = Field(default_factory=list)
    locked: bool = False
    force_unlock: bool = False
    misc: str = ""


class ReconLinePayload(BaseModel):
    name: str
    unit: str = "pcs"
    web_closing: float | None = None
    physical_qty: float = 0.0
    resolution: Literal["misc_adjust", "flag_only"] = "misc_adjust"
    reason: str = ""


class ReconCreatePayload(BaseModel):
    godown: str = DEFAULT_GODOWN
    date: str
    status: Literal["draft", "pending"] = "pending"
    note: str = ""
    lines: list[ReconLinePayload] = Field(default_factory=list)


class ReconDecisionPayload(BaseModel):
    force_unlock: bool = False
    review_note: str = ""


@asynccontextmanager
async def lifespan(app: FastAPI):
    _load_dotenv_if_present()
    if not ping_db():
        raise RuntimeError(
            "MongoDB Atlas ping failed at startup. Check MONGODB_URI, password, and IP Access List."
        )
    ensure_indexes_and_seed()
    yield


app = FastAPI(title="SKJ StockDesk", lifespan=lifespan)


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok"}


def _extract_token(request: Request, authorization: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    return request.cookies.get(COOKIE_NAME)


def _require_user(request: Request, authorization: str | None) -> str | None:
    token = _extract_token(request, authorization)
    return verify_token(token)


def _role_norm(username: str) -> str:
    return (get_user_role(username) or "operator").strip().lower()


def _check_godown_access(username: str, role: str, target_godown: str) -> bool:
    if role == "admin":
        return True
    allowed = get_user_godowns(username)
    if not allowed:
        return True
    return target_godown.strip().lower() in [g.strip().lower() for g in allowed]


def _normalize_iso_date(val: str, field_name: str) -> str:
    clean = (val or "").strip()
    if not clean:
        return ""
    if not DATE_RE.match(clean):
        raise ValueError(f"{field_name} must be in YYYY-MM-DD format.")
    return clean


def _norm_item_name(val: str) -> str:
    return re.sub(r"\s+", " ", (val or "").strip())


def _norm_unit(val: str) -> str:
    clean = re.sub(r"\s+", " ", (val or "").strip()).lower()
    return clean or "pcs"


def _dedupe_master_items(raw_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    deduped: list[dict[str, Any]] = []
    index_by_key: dict[str, int] = {}
    for item in raw_items:
        name = _norm_item_name(str(item.get("name") or ""))
        key = name.lower()
        if not key:
            continue
        unit = _norm_unit(str(item.get("unit") or ""))
        min_raw = item.get("min_stock", 10.0)
        try:
            min_stock = max(0.0, float(min_raw))
        except (TypeError, ValueError):
            min_stock = 10.0
        try:
            sub_wt = float(item.get("sub_wt") or 0.0)
        except (TypeError, ValueError):
            sub_wt = 0.0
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
            if item.get("unit"):
                existing["unit"] = unit
            existing["min_stock"] = min_stock
            existing["sub_wt"] = sub_wt
            if note:
                existing["note"] = note
        else:
            index_by_key[key] = len(deduped)
            deduped.append(entry)
    return deduped


def _save_daily_compat(
    *,
    godown: str,
    date_str: str,
    rows: list[dict[str, Any]],
    ledger: list[dict[str, Any]],
    locked: bool,
    force_unlock: bool,
    actor: str,
    misc: str,
) -> dict[str, Any]:
    sig = inspect.signature(save_daily_stock)
    kwargs: dict[str, Any] = {
        "godown": godown,
        "date_str": date_str,
        "rows": rows,
        "locked": locked,
        "force_unlock": force_unlock,
        "actor": actor,
    }
    if "misc" in sig.parameters:
        kwargs["misc"] = misc
    if "ledger" in sig.parameters:
        kwargs["ledger"] = ledger
    return save_daily_stock(**kwargs)


def _enrich_daily_payload(godown: str, date_str: str, payload: dict[str, Any]) -> dict[str, Any]:
    clean_g = (godown or DEFAULT_GODOWN).strip()
    overall = get_item_stock_insights(clean_g)
    as_of = get_item_stock_insights(clean_g, up_to_date=date_str)
    rows = []
    for row in payload.get("rows", []):
        name = _norm_item_name(str(row.get("name") or ""))
        key = name.lower()
        selected_stock = row.get("selected_date_stock")
        if selected_stock is None:
            selected_stock = row.get("adjusted_closing", row.get("closing", 0.0))
        ov = overall.get(key, {})
        dt = as_of.get(key, {})
        current_stock = row.get("current_stock")
        if current_stock is None:
            current_stock = ov.get("current_stock", selected_stock)
        last_entry = row.get("last_entry") or dt.get("last_entry") or ov.get("last_entry")
        rows.append(
            {
                **row,
                "selected_date_stock": selected_stock,
                "current_stock": current_stock,
                "last_entry": last_entry,
            }
        )
    return {
        **payload,
        "rows": rows,
        "stock_insights": overall,
    }


@app.get("/", response_class=HTMLResponse)
def root(request: Request, authorization: str | None = Header(default=None)):
    if _require_user(request, authorization):
        return RedirectResponse(url="/dashboard", status_code=302)
    return RedirectResponse(url="/login", status_code=302)


@app.get("/login", response_class=HTMLResponse)
def login_page():
    return HTMLResponse(content=login_html_str, headers=NO_STORE_HEADERS)


@app.post("/api/login")
def api_login(payload: LoginPayload):
    username = payload.username.strip()
    if not verify_password(username, payload.password):
        return JSONResponse(status_code=401, content={"detail": "Invalid username or password"})
    token = create_token(username)
    role = _role_norm(username)
    req_godown = payload.godown.strip() or DEFAULT_GODOWN
    allowed_godowns = get_user_godowns(username)
    active_godown = req_godown
    if role != "admin" and allowed_godowns:
        matched = next(
            (g for g in allowed_godowns if g.strip().lower() == req_godown.lower()),
            None,
        )
        active_godown = matched or allowed_godowns[0]

    response = JSONResponse(
        content={
            "token": token,
            "username": username,
            "role": role,
            "godown": active_godown,
            "redirect": "/dashboard",
        }
    )
    response.set_cookie(COOKIE_NAME, token, httponly=True, samesite="lax", max_age=86400, path="/")
    response.set_cookie("stock_user", username, httponly=False, samesite="lax", max_age=86400, path="/")
    response.set_cookie("stock_role", role, httponly=False, samesite="lax", max_age=86400, path="/")
    response.set_cookie("stock_godown", active_godown, httponly=False, samesite="lax", max_age=86400, path="/")
    return response


@app.post("/api/logout")
def api_logout(request: Request, authorization: str | None = Header(default=None)):
    token = _extract_token(request, authorization)
    logout_token(token)
    response = JSONResponse(content={"ok": True})
    for k in (COOKIE_NAME, "stock_user", "stock_role", "stock_godown"):
        response.delete_cookie(key=k, path="/")
    return response


@app.get("/dash", include_in_schema=False)
def dash_alias():
    return RedirectResponse(url="/dashboard", status_code=302)


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, authorization: str | None = Header(default=None)):
    if not _require_user(request, authorization):
        return RedirectResponse(url="/login", status_code=302)
    return HTMLResponse(content=stock_html_str, headers=NO_STORE_HEADERS)


# --- User Management (Admin-Only) ---

@app.get("/api/users")
def api_get_users(request: Request, authorization: str | None = Header(default=None)):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    if _role_norm(user) != "admin":
        return JSONResponse(status_code=403, content={"detail": "Only admin can view users."})
    return {"users": list_users()}


@app.post("/api/users")
def api_create_user(
    payload: UserCreatePayload,
    request: Request,
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    if _role_norm(user) != "admin":
        return JSONResponse(status_code=403, content={"detail": "Only admin can create users."})
    try:
        created = create_user(
            username=payload.username,
            password=payload.password,
            role=payload.role,
            godown=payload.godown,
            actor=user,
        )
        return {"user": created}
    except ValueError as exc:
        return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.patch("/api/users/{username}")
def api_update_user(
    username: str,
    payload: UserUpdatePayload,
    request: Request,
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    if _role_norm(user) != "admin":
        return JSONResponse(status_code=403, content={"detail": "Only admin can update users."})
    try:
        updated = update_user(
            username=username,
            role=payload.role,
            active=payload.active,
            godown=payload.godown,
            new_password=payload.new_password,
            actor=user,
        )
        return {"user": updated}
    except PermissionError as exc:
        return JSONResponse(status_code=403, content={"detail": str(exc)})
    except ValueError as exc:
        return JSONResponse(status_code=400, content={"detail": str(exc)})
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.get("/api/godowns")
def api_get_godowns(request: Request, authorization: str | None = Header(default=None)):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    return {"godowns": list_godowns()}


@app.post("/api/godowns")
def api_post_godowns(
    payload: GodownPayload,
    request: Request,
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    if _role_norm(user) != "admin":
        return JSONResponse(status_code=403, content={"detail": "Only admin can manage godowns."})
    try:
        doc = upsert_godown(payload.name, active=payload.active, actor=user)
        return {"godown": doc}
    except ValueError as exc:
        return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.get("/api/master")
def api_get_master(
    request: Request,
    godown: str = DEFAULT_GODOWN,
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    role = _role_norm(user)
    if not _check_godown_access(user, role, godown):
        return JSONResponse(status_code=403, content={"detail": "Godown access forbidden."})
    return {"godown": godown.strip(), "items": list_master_items(godown)}


@app.post("/api/master")
def api_post_master(
    payload: MasterSavePayload,
    request: Request,
    background_tasks: BackgroundTasks,
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    role = _role_norm(user)
    if role not in ("admin", "manager"):
        return JSONResponse(status_code=403, content={"detail": "Only admin or manager can edit Item Master."})
    if not _check_godown_access(user, role, payload.godown):
        return JSONResponse(status_code=403, content={"detail": "Godown access forbidden."})
    cleaned_items = _dedupe_master_items([item.model_dump() for item in payload.items])
    items = save_master_items(
        godown=payload.godown,
        items=cleaned_items,
        actor=user,
    )
    sample_names = ", ".join(it["name"] for it in items[:5]) or "none"
    background_tasks.add_task(
        notify_stock_event,
        "MASTER_UPDATED",
        payload.godown.strip(),
        user,
        f"Items count: {len(items)} | Sample: {sample_names}",
    )
    return {"godown": payload.godown.strip(), "items": items}


@app.get("/api/daily")
def api_get_daily(
    request: Request,
    godown: str = DEFAULT_GODOWN,
    date: str = "",
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    role = _role_norm(user)
    if not _check_godown_access(user, role, godown):
        return JSONResponse(status_code=403, content={"detail": "Godown access forbidden."})
    if not date.strip():
        return JSONResponse(status_code=400, content={"detail": "date (YYYY-MM-DD) is required"})
    if not DATE_RE.match(date.strip()):
        return JSONResponse(status_code=400, content={"detail": "date must be in YYYY-MM-DD format."})
    clean_d = date.strip()
    doc = get_stock_on_date(godown=godown, date_str=clean_d)
    return _enrich_daily_payload(godown=godown, date_str=clean_d, payload=doc)


@app.get("/api/stock-on-date")
def api_get_stock_on_date(
    request: Request,
    godown: str = DEFAULT_GODOWN,
    date: str = "",
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    role = _role_norm(user)
    if not _check_godown_access(user, role, godown):
        return JSONResponse(status_code=403, content={"detail": "Godown access forbidden."})
    try:
        clean_d = _normalize_iso_date(date, "date")
    except ValueError as exc:
        return JSONResponse(status_code=400, content={"detail": str(exc)})
    if not clean_d:
        return JSONResponse(status_code=400, content={"detail": "date (YYYY-MM-DD) is required"})
    doc = get_stock_on_date(godown=godown, date_str=clean_d)
    return _enrich_daily_payload(godown=godown, date_str=clean_d, payload=doc)


@app.post("/api/daily")
@app.post("/api/daily/save")
def api_post_daily(
    payload: DailySavePayload,
    request: Request,
    background_tasks: BackgroundTasks,
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    role = _role_norm(user)
    if not _check_godown_access(user, role, payload.godown):
        return JSONResponse(status_code=403, content={"detail": "Godown access forbidden."})
    if not payload.date.strip():
        return JSONResponse(status_code=400, content={"detail": "date (YYYY-MM-DD) is required"})
    if not DATE_RE.match(payload.date.strip()):
        return JSONResponse(status_code=400, content={"detail": "date must be in YYYY-MM-DD format."})
    if payload.force_unlock and role != "admin":
        return JSONResponse(status_code=403, content={"detail": "Only admin can force-unlock stock."})
    if payload.locked and role not in ("admin", "manager"):
        return JSONResponse(status_code=403, content={"detail": "Only admin or manager can lock day."})

    has_misc_activity = (
        any(abs(float(r.misc_qty or 0)) > 0 for r in payload.rows)
        or any((e.type or "").upper() == "MISC" and abs(float(e.qty or 0)) > 0 for e in payload.ledger)
    )
    if role == "operator" and has_misc_activity and not payload.misc.strip():
        return JSONResponse(
            status_code=400,
            content={"detail": "misc reason is mandatory for operator MISC adjustments."},
        )
    try:
        clean_d = payload.date.strip()
        clean_misc = payload.misc.strip()
        saved = _save_daily_compat(
            godown=payload.godown,
            date_str=clean_d,
            rows=[r.model_dump() for r in payload.rows],
            ledger=[e.model_dump() for e in payload.ledger],
            locked=payload.locked,
            force_unlock=payload.force_unlock,
            actor=user,
            misc=clean_misc,
        )
        ledger_count = len(saved.get("ledger") or [])
        rows_count = len(saved.get("rows") or [])
        summary = (
            f"Date: {clean_d} | Locked: {bool(saved.get('locked'))} | "
            f"Rows: {rows_count} | Ledger: {ledger_count}"
        )
        if clean_misc:
            summary += f" | Misc: {clean_misc}"
        background_tasks.add_task(
            notify_stock_event,
            "DAILY_SAVED",
            payload.godown.strip(),
            user,
            summary,
        )
        return _enrich_daily_payload(godown=payload.godown, date_str=clean_d, payload=saved)
    except PermissionError as exc:
        return JSONResponse(status_code=423, content={"detail": str(exc)})


@app.get("/api/reports")
def api_get_reports(
    request: Request,
    godown: str = DEFAULT_GODOWN,
    mode: str = "period",
    from_q: str = Query(default="", alias="from"),
    to_q: str = Query(default="", alias="to"),
    from_date: str = "",
    to_date: str = "",
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    role = _role_norm(user)
    if role not in ("admin", "manager"):
        return JSONResponse(status_code=403, content={"detail": "Reports are for admin/manager only."})
    if not _check_godown_access(user, role, godown):
        return JSONResponse(status_code=403, content={"detail": "Godown access forbidden."})

    raw_from = from_q or from_date
    raw_to = to_q or to_date
    try:
        norm_from = _normalize_iso_date(raw_from, "from")
        norm_to = _normalize_iso_date(raw_to, "to")
    except ValueError as exc:
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    norm_mode = (mode or "period").strip().lower()
    if norm_mode == "period" and (not norm_from or not norm_to):
        return JSONResponse(
            status_code=400,
            content={"detail": "Period report requires both 'from' and 'to' dates (YYYY-MM-DD)."},
        )
    if norm_from and norm_to and norm_from > norm_to:
        return JSONResponse(
            status_code=400,
            content={"detail": "'from' date cannot be after 'to' date."},
        )

    docs: list[dict[str, Any]] = get_reports(
        godown=godown,
        from_date=norm_from,
        to_date=norm_to,
    )
    return {
        "godown": godown.strip(),
        "mode": norm_mode,
        "from": norm_from,
        "to": norm_to,
        "count": len(docs),
        "records": docs,
    }


@app.get("/api/party-ledger")
def api_get_party_ledger(
    request: Request,
    godown: str = DEFAULT_GODOWN,
    q: str = "",
    scope: str = "overall",
    date: str = "",
    from_q: str = Query(default="", alias="from"),
    to_q: str = Query(default="", alias="to"),
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    role = _role_norm(user)
    if not _check_godown_access(user, role, godown):
        return JSONResponse(status_code=403, content={"detail": "Godown access forbidden."})

    norm_scope = (scope or "overall").strip().lower()
    try:
        if norm_scope == "day":
            d_clean = _normalize_iso_date(date, "date")
            if not d_clean:
                return JSONResponse(status_code=400, content={"detail": "Day scope requires date (YYYY-MM-DD)."})
            norm_from, norm_to = d_clean, d_clean
        elif norm_scope == "custom":
            norm_from = _normalize_iso_date(from_q, "from")
            norm_to = _normalize_iso_date(to_q, "to")
            if not norm_from or not norm_to:
                return JSONResponse(status_code=400, content={"detail": "Custom scope requires from and to dates."})
            if norm_from > norm_to:
                return JSONResponse(status_code=400, content={"detail": "'from' date cannot be after 'to' date."})
        else:
            norm_from, norm_to = "", ""
    except ValueError as exc:
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    return get_party_ledger(
        godown=godown,
        party_query=q,
        from_date=norm_from,
        to_date=norm_to,
    )


# --- Physical Stock vs Web Report (Pending / Draft -> Admin Approve) ---

@app.get("/api/recons")
def api_get_recons(
    request: Request,
    godown: str = DEFAULT_GODOWN,
    date: str = "",
    status: str = "",
    limit: int = 50,
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    role = _role_norm(user)
    if not _check_godown_access(user, role, godown):
        return JSONResponse(status_code=403, content={"detail": "Godown access forbidden."})
    try:
        norm_date = _normalize_iso_date(date, "date")
    except ValueError as exc:
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    records = list_physical_recons(
        godown=godown,
        date_str=norm_date,
        status=status,
        limit=limit,
    )
    return {"godown": godown.strip(), "count": len(records), "records": records}


@app.post("/api/recons")
def api_create_recon(
    payload: ReconCreatePayload,
    request: Request,
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    role = _role_norm(user)
    if not _check_godown_access(user, role, payload.godown):
        return JSONResponse(status_code=403, content={"detail": "Godown access forbidden."})
    try:
        norm_date = _normalize_iso_date(payload.date, "date")
    except ValueError as exc:
        return JSONResponse(status_code=400, content={"detail": str(exc)})
    if not norm_date:
        return JSONResponse(status_code=400, content={"detail": "date (YYYY-MM-DD) is required"})
    if not payload.lines:
        return JSONResponse(status_code=400, content={"detail": "At least one reconciliation line is required."})

    doc = save_physical_recon(
        godown=payload.godown,
        date_str=norm_date,
        lines=[line.model_dump() for line in payload.lines],
        actor=user,
        note=payload.note.strip(),
        status=payload.status,
    )
    return {"recon": doc}


@app.post("/api/recons/{recon_id}/approve")
def api_approve_recon(
    recon_id: str,
    payload: ReconDecisionPayload | None = None,
    request: Request = None,
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    role = _role_norm(user)
    if role != "admin":
        return JSONResponse(status_code=403, content={"detail": "Only admin can approve reconciliations."})

    existing = get_physical_recon(recon_id)
    if not existing:
        return JSONResponse(status_code=404, content={"detail": "Reconciliation not found."})
    if not _check_godown_access(user, role, str(existing.get("godown") or DEFAULT_GODOWN)):
        return JSONResponse(status_code=403, content={"detail": "Godown access forbidden."})

    force_unlock = bool(payload.force_unlock) if payload else False
    review_note = payload.review_note.strip() if payload else ""

    try:
        updated = approve_physical_recon(
            recon_id=recon_id,
            actor=user,
            force_unlock=force_unlock,
            review_note=review_note,
        )
        return {"recon": updated}
    except PermissionError as exc:
        return JSONResponse(status_code=423, content={"detail": str(exc)})
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.post("/api/recons/{recon_id}/reject")
def api_reject_recon(
    recon_id: str,
    payload: ReconDecisionPayload | None = None,
    request: Request = None,
    authorization: str | None = Header(default=None),
):
    user = _require_user(request, authorization)
    if not user:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    role = _role_norm(user)
    if role != "admin":
        return JSONResponse(status_code=403, content={"detail": "Only admin can reject reconciliations."})

    existing = get_physical_recon(recon_id)
    if not existing:
        return JSONResponse(status_code=404, content={"detail": "Reconciliation not found."})
    if not _check_godown_access(user, role, str(existing.get("godown") or DEFAULT_GODOWN)):
        return JSONResponse(status_code=403, content={"detail": "Godown access forbidden."})

    review_note = payload.review_note.strip() if payload else ""
    try:
        updated = reject_physical_recon(
            recon_id=recon_id,
            actor=user,
            review_note=review_note,
        )
        return {"recon": updated}
    except ValueError as exc:
        return JSONResponse(status_code=409, content={"detail": str(exc)})
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"detail": str(exc)})


if __name__ == "__main__":
    import uvicorn

    _load_dotenv_if_present()
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
