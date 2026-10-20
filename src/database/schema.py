from __future__ import annotations
import json
import sqlite3
import time
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = ROOT / "data" / "glucotwin_auth.db"

def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    target = db_path or DEFAULT_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_core_schema(db_path: Optional[Path] = None) -> None:
    """Non-destructively initializes or migrates core tables for GlucoTwin AI."""
    with get_connection(db_path) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                participant_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                glucose_value_mg_dl REAL NOT NULL,
                source_type TEXT NOT NULL DEFAULT 'HISTORICAL', -- 'HISTORICAL', 'SIMULATED', 'SYNTHETIC'
                source_file TEXT,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS forecasts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                participant_id TEXT NOT NULL,
                forecast_time TEXT NOT NULL,
                horizon_minutes INTEGER NOT NULL,
                predicted_glucose_mg_dl REAL NOT NULL,
                latest_observed_mg_dl REAL NOT NULL,
                model_version TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                username TEXT NOT NULL,
                details TEXT,
                created_at INTEGER NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_readings_patient_time
                ON readings(participant_id, timestamp);

            CREATE INDEX IF NOT EXISTS idx_forecasts_patient_time
                ON forecasts(participant_id, forecast_time);
        """)
