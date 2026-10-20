from __future__ import annotations
from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SHANGHAI_PATH = ROOT / "data" / "processed" / "cgm_readings.csv"
D1NAMO_PATH = ROOT / "data" / "processed" / "d1namo_15min.csv"
METRICS_PATH = ROOT / "reports" / "forecast_metrics.csv"
D1NAMO_EVAL_PATH = ROOT / "reports" / "d1namo_external_evaluation.csv"

_DATA_CACHE: Dict[str, pd.DataFrame] = {}

def get_shanghai_cgm() -> pd.DataFrame:
    """Loads and caches Shanghai T2DM processed CGM records."""
    global _DATA_CACHE
    if "shanghai" not in _DATA_CACHE:
        if not SHANGHAI_PATH.exists():
            raise FileNotFoundError(f"Shanghai dataset not found at {SHANGHAI_PATH}")
        df = pd.read_csv(SHANGHAI_PATH, parse_dates=["timestamp"])
        df["patient_id"] = df["patient_id"].astype(str)
        _DATA_CACHE["shanghai"] = df.sort_values(["patient_id", "session_id", "timestamp"])
    return _DATA_CACHE["shanghai"]

def get_d1namo_cgm() -> pd.DataFrame:
    """Loads and caches D1NAMO 15-minute resampled records."""
    global _DATA_CACHE
    if "d1namo" not in _DATA_CACHE:
        if not D1NAMO_PATH.exists():
            raise FileNotFoundError(f"D1NAMO resampled dataset not found at {D1NAMO_PATH}")
        df = pd.read_csv(D1NAMO_PATH, parse_dates=["timestamp"])
        df["participant_id"] = df["participant_id"].astype(str)
        _DATA_CACHE["d1namo"] = df.sort_values(["participant_id", "timestamp"])
    return _DATA_CACHE["d1namo"]

def get_patient_data_for_user(
    user: Dict[str, Any],
    patient_id: str,
    session_id: Optional[str] = None
) -> pd.DataFrame:
    """
    Enforces authorization check and returns patient records.
    Raises PermissionError if the user is not authorized.
    """
    df = get_shanghai_cgm()
    available_ids = df["patient_id"].unique().tolist()

    # Import locally to avoid circular dependency
    from src.security.auth_service import get_authorized_patients
    authorized = get_authorized_patients(user, available_ids)

    if str(patient_id) not in authorized:
        raise PermissionError(f"User {user.get('username')} is not authorized to access patient {patient_id}")

    sub = df[df["patient_id"] == str(patient_id)].copy()
    if session_id:
        sub = sub[sub["session_id"] == session_id].copy()
    return sub.sort_values("timestamp")

def get_evaluation_metrics() -> Dict[str, pd.DataFrame]:
    """Loads verified retrospective evaluation reports."""
    out: Dict[str, pd.DataFrame] = {}
    if METRICS_PATH.exists():
        out["shanghai_cv"] = pd.read_csv(METRICS_PATH)
    if D1NAMO_EVAL_PATH.exists():
        out["d1namo_eval"] = pd.read_csv(D1NAMO_EVAL_PATH)
    return out
