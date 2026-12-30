from __future__ import annotations

import hashlib
import os
import secrets
from datetime import datetime, timezone

from storage import DEFAULT_GODOWN, _load_dotenv_if_present, ensure_indexes_and_seed, get_db

ALLOWED_ROLES = {"admin", "manager", "operator"}


def hash_password_pbkdf2(password: str, iterations: int = 120_000) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()
    return f"pbkdf2_sha256${iterations}${salt}${digest}"


def upsert_user(
    username: str,
    password: str,
    role: str = "operator",
    godowns: list[str] | None = None,
) -> None:
    clean_user = (username or "").strip()
    clean_role = (role or "operator").strip().lower()
    if not clean_user or not password:
        raise ValueError("username aur password zaroori hain.")
    if clean_role not in ALLOWED_ROLES:
        raise ValueError(f"role inmein se hona chahiye: {sorted(ALLOWED_ROLES)}")

    godown_list = [g.strip() for g in (godowns or [DEFAULT_GODOWN]) if g.strip()]
    if not godown_list:
        godown_list = [DEFAULT_GODOWN]

    _load_dotenv_if_present()
    ensure_indexes_and_seed()

    now_iso = datetime.now(timezone.utc).isoformat()
    doc = {
        "username": clean_user,
        "password_hash": hash_password_pbkdf2(password),
        "role": clean_role,
        "godown": godown_list[0],
        "godowns": godown_list,
        "active": True,
        "updated_at": now_iso,
    }

    get_db().users.update_one(
        {"username": clean_user},
        {"$set": doc, "$setOnInsert": {"created_at": now_iso}},
        upsert=True,
    )
    print(f"OK: user='{clean_user}' | role='{clean_role}' | godowns={godown_list}")


if __name__ == "__main__":
    # Pehle apne hisaab se values badal lo (ya env se pass karo)
    new_user = os.getenv("NEW_USER", "mgr_dhanbad")
    new_pass = os.getenv("NEW_PASS", "ChangeMe@123")
    new_role = os.getenv("NEW_ROLE", "manager")
    new_godowns = [
        g.strip()
        for g in os.getenv("NEW_GODOWNS", "Dhanbad").split(",")
        if g.strip()
    ]
    upsert_user(new_user, new_pass, role=new_role, godowns=new_godowns)
