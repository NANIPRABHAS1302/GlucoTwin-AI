from __future__ import annotations
import time
from pathlib import Path
from typing import Optional, List, Dict, Any
from src.database.schema import get_connection

def insert_reading(
    participant_id: str,
    timestamp: str,
    glucose_value_mg_dl: float,
    source_type: str = "HISTORICAL",
    source_file: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> int:
    """Inserts a glucose reading with explicit provenance metadata."""
    with get_connection(db_path) as db:
        cur = db.execute("""
            INSERT INTO readings (participant_id, timestamp, glucose_value_mg_dl, source_type, source_file, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (str(participant_id), str(timestamp), float(glucose_value_mg_dl), source_type, source_file, int(time.time())))
        return cur.lastrowid

def get_recent_readings(
    participant_id: str,
    limit: int = 100,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Fetches recent readings for a specific participant ordered chronologically."""
    with get_connection(db_path) as db:
        rows = db.execute("""
            SELECT id, participant_id, timestamp, glucose_value_mg_dl, source_type, source_file, created_at
            FROM readings
            WHERE participant_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (str(participant_id), limit)).fetchall()
        return [dict(r) for r in reversed(rows)]

def insert_forecast(
    participant_id: str,
    forecast_time: str,
    horizon_minutes: int,
    predicted_glucose_mg_dl: float,
    latest_observed_mg_dl: float,
    model_version: str = "glucotwin_lgbm_v1",
    db_path: Optional[Path] = None,
) -> int:
    """Stores a generated forecast with model version and provenance."""
    with get_connection(db_path) as db:
        cur = db.execute("""
            INSERT INTO forecasts (
                participant_id, forecast_time, horizon_minutes,
                predicted_glucose_mg_dl, latest_observed_mg_dl, model_version, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            str(participant_id), str(forecast_time), int(horizon_minutes),
            float(predicted_glucose_mg_dl), float(latest_observed_mg_dl),
            model_version, int(time.time())
        ))
        return cur.lastrowid

def get_recent_forecasts(
    participant_id: str,
    limit: int = 20,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Retrieves recent stored forecasts for a participant."""
    with get_connection(db_path) as db:
        rows = db.execute("""
            SELECT id, participant_id, forecast_time, horizon_minutes,
                   predicted_glucose_mg_dl, latest_observed_mg_dl, model_version, created_at
            FROM forecasts
            WHERE participant_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (str(participant_id), limit)).fetchall()
        return [dict(r) for r in rows]

def get_system_stats(db_path: Optional[Path] = None) -> Dict[str, int]:
    """Retrieves summary counts for usage and monitoring without patient data leakage."""
    with get_connection(db_path) as db:
        readings_count = db.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
        forecasts_count = db.execute("SELECT COUNT(*) FROM forecasts").fetchone()[0]
        audit_count = db.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0]
        users_count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        active_users = db.execute("SELECT COUNT(*) FROM users WHERE status = 'active'").fetchone()[0]
        pending_users = db.execute("SELECT COUNT(*) FROM pending_users").fetchone()[0]

        return {
            "readings_stored": readings_count,
            "forecasts_generated": forecasts_count,
            "audit_events": audit_count,
            "total_users": users_count,
            "active_users": active_users,
            "pending_users": pending_users,
        }
