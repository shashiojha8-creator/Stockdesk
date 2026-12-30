"""
SKJ StockDesk - Auth Module (auth.py)
Keeps canonical function names (verify_password, create_token, verify_token)
while persisting sessions and verifying users against MongoDB Atlas via storage.py.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time

from storage import (
    _load_dotenv_if_present,
    create_session,
    get_session,
    get_user,
    revoke_session,
)

DEFAULT_SECRET = "skj-stockdesk-dev-secret-change-me"
ALLOWED_ROLES = ("admin", "manager", "operator")


def get_secret_key() -> str:
    _load_dotenv_if_present()
    secret = (os.getenv("STOCKDESK_SECRET") or "").strip()
    return secret or DEFAULT_SECRET


SECRET_KEY = get_secret_key()


def verify_password(username: str, password: str) -> bool:
    clean_user = (username or "").strip()
    if not clean_user or not password:
        return False
    user_doc = get_user(clean_user)
    if not user_doc:
        return False
    expected_hash = str(user_doc.get("password_hash", "")).strip()
    if not expected_hash:
        return False

    # Backward-compatible PBKDF2 format: pbkdf2_sha256$<iters>$<salt>$<hex>
    if expected_hash.startswith("pbkdf2_sha256$"):
        parts = expected_hash.split("$", 3)
        if len(parts) != 4:
            return False
        _, iters_s, salt, digest_hex = parts
        try:
            iters = int(iters_s)
        except ValueError:
            return False
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            max(1, iters),
        ).hex()
        return hmac.compare_digest(digest_hex, derived)

    actual_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return hmac.compare_digest(expected_hash, actual_hash)


def get_user_role(username: str) -> str | None:
    clean_user = (username or "").strip()
    if not clean_user:
        return None
    user_doc = get_user(clean_user)
    if not user_doc:
        return None
    role = str(user_doc.get("role") or "").strip().lower()
    if role in ALLOWED_ROLES:
        return role
    return "operator"


def get_user_godowns(username: str) -> list[str]:
    clean_user = (username or "").strip()
    if not clean_user:
        return []
    user_doc = get_user(clean_user)
    if not user_doc:
        return []
    raw = user_doc.get("godowns")
    if isinstance(raw, list):
        cleaned = [str(g).strip() for g in raw if str(g).strip()]
        if cleaned:
            return cleaned
    single = str(user_doc.get("godown") or "").strip()
    return [single] if single else []


def create_token(username: str, ttl_seconds: int = 86400) -> str:
    clean_user = (username or "").strip()
    if not clean_user:
        raise ValueError("Username cannot be empty.")
    token = secrets.token_urlsafe(24)
    expires_at = time.time() + float(max(1, int(ttl_seconds)))
    create_session(username=clean_user, token=token, expires_at=expires_at)
    return token


def verify_token(token: str | None) -> str | None:
    if not token:
        return None
    clean_token = token.strip()
    if not clean_token:
        return None
    session_doc = get_session(clean_token)
    if not session_doc:
        return None
    expires_at = session_doc.get("expires_at")
    if expires_at is not None:
        try:
            if float(expires_at) <= time.time():
                revoke_session(clean_token)
                return None
        except (TypeError, ValueError):
            return None
    username = str(session_doc.get("username") or "").strip()
    return username or None


def logout_token(token: str | None) -> None:
    if token:
        clean_token = token.strip()
        if clean_token:
            revoke_session(clean_token)
