from __future__ import annotations

import hashlib
import json
import os
import secrets
import smtplib
import sqlite3
import ssl
import time
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlencode
from typing import Optional, List, Dict, Any, Tuple

import bcrypt
import yaml

from src.security.audit import log_event

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "glucotwin_auth.db"
LEGACY_CONFIG = ROOT / ".streamlit" / "auth_config.yaml"


def connect(custom_db_path: Optional[Path] = None):
    target = custom_db_path or DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(target, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def hash_password(password: str) -> str:
    return bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=12)
    ).decode("utf-8")


def valid_password(password: str) -> bool:
    raw = password.encode("utf-8")
    return len(raw) >= 16 and len(raw) <= 72


def init_db(custom_db_path: Optional[Path] = None):
    with connect(custom_db_path) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN
                    ('admin','doctor','patient','user')),
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK(status IN ('active','disabled')),
                patient_id TEXT,
                assigned_patient_ids TEXT NOT NULL DEFAULT '[]',
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS pending_users (
                username TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS reset_tokens (
                token_hash TEXT PRIMARY KEY,
                username TEXT NOT NULL REFERENCES users(username)
                    ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                username TEXT NOT NULL,
                details TEXT,
                created_at INTEGER NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_reset_username
                ON reset_tokens(username);
        """)

        # One-time migration from existing local demo configuration if empty
        count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count == 0 and LEGACY_CONFIG.exists():
            try:
                config = yaml.safe_load(
                    LEGACY_CONFIG.read_text(encoding="utf-8")
                ) or {}
                usernames = (
                    config.get("credentials", {})
                    .get("usernames", {})
                )
                now = int(time.time())

                for username, item in usernames.items():
                    roles = item.get("roles") or ["user"]
                    role = next(
                        (r for r in ("admin", "doctor", "patient", "user")
                         if r in roles),
                        "user",
                    )
                    email = str(item.get("email", "")).strip().lower()
                    password_hash = item.get("password", "")

                    if not email or not str(password_hash).startswith("$2"):
                        continue

                    db.execute("""
                        INSERT OR IGNORE INTO users
                        (username, email, password_hash, role, status,
                         patient_id, assigned_patient_ids, created_at)
                        VALUES (?, ?, ?, ?, 'active', ?, ?, ?)
                    """, (
                        username,
                        email,
                        password_hash,
                        role,
                        item.get("patient_id"),
                        json.dumps(item.get("assigned_patient_ids", [])),
                        now,
                    ))
            except Exception:
                pass


def get_user(username: str, custom_db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    with connect(custom_db_path) as db:
        row = db.execute("""
            SELECT username, email, role, status, patient_id,
                   assigned_patient_ids
            FROM users WHERE username = ?
        """, (username.strip(),)).fetchone()
    return dict(row) if row else None


def authenticate(username: str, password: str, custom_db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    clean_user = username.strip()
    with connect(custom_db_path) as db:
        row = db.execute("""
            SELECT username, password_hash, role, status
            FROM users WHERE username = ?
        """, (clean_user,)).fetchone()

    if not row or row["status"] != "active":
        log_event("AUTH_FAILED", clean_user, "Inactive or non-existent account", custom_db_path)
        return None

    try:
        valid = bcrypt.checkpw(
            password.encode("utf-8"),
            row["password_hash"].encode("utf-8"),
        )
    except (ValueError, TypeError):
        valid = False

    if not valid:
        log_event("AUTH_FAILED", clean_user, "Invalid password attempt", custom_db_path)
        return None

    log_event("AUTH_SUCCESS", clean_user, f"Role: {row['role']}", custom_db_path)
    return {"username": row["username"], "role": row["role"]}


def register_request(username: str, email: str, password: str, custom_db_path: Optional[Path] = None) -> Tuple[bool, str]:
    username = username.strip()
    email = email.strip().lower()

    if not (3 <= len(username) <= 40):
        return False, "Username must be 3–40 characters."
    if any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-" for c in username):
        return False, "Use letters, numbers, dots, underscores or hyphens."
    if "@" not in email or len(email) > 254:
        return False, "Enter a valid email address."
    if not valid_password(password):
        return False, "Password must be 16–72 UTF-8 bytes."

    password_hash = hash_password(password)
    now = int(time.time())

    try:
        with connect(custom_db_path) as db:
            db.execute("""
                INSERT INTO pending_users
                (username, email, password_hash, created_at)
                VALUES (?, ?, ?, ?)
            """, (username, email, password_hash, now))
        log_event("REGISTRATION_REQUEST", username, "Submitted for admin approval", custom_db_path)
        return True, "Request submitted for Admin approval."
    except sqlite3.IntegrityError:
        return False, "Username or email is already registered or pending."


def list_pending(custom_db_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    with connect(custom_db_path) as db:
        rows = db.execute("""
            SELECT username, email, created_at
            FROM pending_users ORDER BY created_at
        """).fetchall()
    return [dict(r) for r in rows]


def approve_user(username: str, admin_user: str = "system", custom_db_path: Optional[Path] = None) -> Tuple[bool, str]:
    with connect(custom_db_path) as db:
        pending = db.execute("""
            SELECT username, email, password_hash, created_at
            FROM pending_users WHERE username = ?
        """, (username,)).fetchone()

        if not pending:
            return False, "Request not found."

        try:
            db.execute("""
                INSERT INTO users
                (username, email, password_hash, role, status,
                 patient_id, assigned_patient_ids, created_at)
                VALUES (?, ?, ?, 'user', 'active', NULL, '[]', ?)
            """, (
                pending["username"], pending["email"],
                pending["password_hash"], pending["created_at"],
            ))
        except sqlite3.IntegrityError:
            return False, "Account conflicts with an existing username or email."

        db.execute(
            "DELETE FROM pending_users WHERE username = ?", (username,)
        )
    log_event("USER_APPROVED", admin_user, f"Approved user {username} with basic role", custom_db_path)
    return True, "Account approved with basic User role."


def reject_user(username: str, admin_user: str = "system", custom_db_path: Optional[Path] = None) -> bool:
    with connect(custom_db_path) as db:
        cur = db.execute(
            "DELETE FROM pending_users WHERE username = ?", (username,)
        )
    if cur.rowcount == 1:
        log_event("USER_REJECTED", admin_user, f"Rejected pending user {username}", custom_db_path)
        return True
    return False


def request_password_reset(email: str, custom_db_path: Optional[Path] = None) -> None:
    email = email.strip().lower()
    base_url = os.getenv("GLUCOTWIN_BASE_URL", "").strip()

    with connect(custom_db_path) as db:
        row = db.execute("""
            SELECT username, email FROM users
            WHERE email = ? COLLATE NOCASE AND status = 'active'
        """, (email,)).fetchone()

    if not row or not base_url:
        return

    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    now = int(time.time())

    with connect(custom_db_path) as db:
        db.execute("DELETE FROM reset_tokens WHERE expires_at <= ?", (now,))
        db.execute("""
            INSERT INTO reset_tokens (token_hash, username, expires_at)
            VALUES (?, ?, ?)
        """, (token_hash, row["username"], now + 1800))

    log_event("PASSWORD_RESET_REQUESTED", row["username"], "Reset token generated", custom_db_path)


def reset_password(token: str, password: str, custom_db_path: Optional[Path] = None) -> bool:
    if not token or not valid_password(password):
        return False

    token_hash = hashlib.sha256(token.encode()).hexdigest()
    now = int(time.time())
    new_hash = hash_password(password)

    with connect(custom_db_path) as db:
        row = db.execute("""
            SELECT username FROM reset_tokens
            WHERE token_hash = ? AND expires_at > ?
        """, (token_hash, now)).fetchone()

        if not row:
            return False

        db.execute("""
            UPDATE users SET password_hash = ?
            WHERE username = ? AND status = 'active'
        """, (new_hash, row["username"]))
        db.execute(
            "DELETE FROM reset_tokens WHERE username = ?", (row["username"],)
        )
    log_event("PASSWORD_RESET_SUCCESS", row["username"], "Password successfully updated", custom_db_path)
    return True


def configure_patient_access(username: str, patient_id: Optional[str] = None, assigned_ids: Optional[List[str]] = None, admin_user: str = "system", custom_db_path: Optional[Path] = None) -> bool:
    with connect(custom_db_path) as db:
        cur = db.execute("""
            UPDATE users
            SET patient_id = ?, assigned_patient_ids = ?
            WHERE username = ? AND role IN ('patient', 'doctor')
        """, (
            str(patient_id) if patient_id is not None else None,
            json.dumps([str(x) for x in (assigned_ids or [])]),
            username,
        ))
    if cur.rowcount == 1:
        log_event("PATIENT_ACCESS_CONFIGURED", admin_user, f"Updated mappings for {username}", custom_db_path)
        return True
    return False


def get_authorized_patients(user: Dict[str, Any], all_available_ids: List[str]) -> List[str]:
    """
    Enforces server-side authorization boundaries for patient record access.
    - Admin: Can access all available patients.
    - Doctor: Can access ONLY patients explicitly listed in assigned_patient_ids.
    - Patient: Can access ONLY their designated patient_id.
    - User/Guest: ZERO patient access.
    """
    if not user or user.get("status") != "active":
        return []

    role = user.get("role")
    available_set = set(str(pid) for pid in all_available_ids)

    if role == "admin":
        return sorted(list(available_set))

    if role == "patient":
        pid = user.get("patient_id")
        if pid and str(pid) in available_set:
            return [str(pid)]
        return []

    if role == "doctor":
        raw_assigned = user.get("assigned_patient_ids") or "[]"
        try:
            assigned = json.loads(raw_assigned) if isinstance(raw_assigned, str) else raw_assigned
        except (TypeError, json.JSONDecodeError):
            assigned = []
        permitted = [str(x) for x in assigned if str(x) in available_set]
        return sorted(set(permitted))

    return []
