from __future__ import annotations
import json
import sqlite3
import time
from pathlib import Path
from typing import Optional, List, Dict, Any

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "glucotwin_auth.db"

def connect(db_path: Optional[Path] = None) -> sqlite3.Connection:
    target = db_path or DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(target, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db

def log_event(event_type: str, username: str, details: Optional[str] = None, db_path: Optional[Path] = None) -> None:
    """Logs non-sensitive security, system, and audit events to the database."""
    try:
        with connect(db_path) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    username TEXT NOT NULL,
                    details TEXT,
                    created_at INTEGER NOT NULL
                )
            """)
            db.execute("""
                INSERT INTO audit_logs (event_type, username, details, created_at)
                VALUES (?, ?, ?, ?)
            """, (event_type, username, details or "", int(time.time())))
    except Exception:
        # Failsafe: logging failure must not crash business logic
        pass

def get_audit_logs(limit: int = 50, db_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Retrieves recent audit events for admin review."""
    with connect(db_path) as db:
        rows = db.execute("""
            SELECT id, event_type, username, details, created_at
            FROM audit_logs
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,)).fetchall()
        return [dict(r) for r in rows]
