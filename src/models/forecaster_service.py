from __future__ import annotations
from pathlib import Path
from typing import Dict, Any, Tuple, Optional, List
import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "models"

_MODEL_CACHE: Dict[int, Dict[str, Any]] = {}

def get_forecaster_models(model_dir: Optional[Path] = None) -> Dict[int, Dict[str, Any]]:
    """Loads and caches the 60m and 120m LightGBM models."""
    global _MODEL_CACHE
    base = model_dir or MODEL_DIR
    if 60 not in _MODEL_CACHE:
        p60 = base / "glucotwin_lgbm_60m.joblib"
        if not p60.exists():
            raise FileNotFoundError(f"Model file not found: {p60}")
        _MODEL_CACHE[60] = joblib.load(p60)

    if 120 not in _MODEL_CACHE:
        p120 = base / "glucotwin_lgbm_120m.joblib"
        if not p120.exists():
            raise FileNotFoundError(f"Model file not found: {p120}")
        _MODEL_CACHE[120] = joblib.load(p120)

    return _MODEL_CACHE

def validate_window_cadence(timestamps: pd.Series, min_cadence: float = 13.0, max_cadence: float = 17.0) -> Tuple[bool, str]:
    """
    Validates that consecutive readings are spaced ~15 minutes apart (13-17 mins).
    Requires at least 8 readings.
    """
    if len(timestamps) < 8:
        return False, f"Window requires 8 readings, received {len(timestamps)}."

    times = pd.to_datetime(timestamps).sort_values()
    intervals = times.diff().dropna().dt.total_seconds().div(60.0)

    if not intervals.between(min_cadence, max_cadence).all():
        bad = intervals[~intervals.between(min_cadence, max_cadence)]
        return False, f"Irregular cadence detected: interval {bad.iloc[0]:.1f} min outside [{min_cadence}, {max_cadence}] min."

    return True, "Cadence valid"

def compute_features(glucose_values: np.ndarray) -> Dict[str, float]:
    """
    Computes model features for 8 consecutive 15-minute readings:
    - lag_0 (latest) to lag_7 (oldest)
    - recent_mean, recent_std, recent_change
    """
    if len(glucose_values) != 8:
        raise ValueError(f"Feature computation requires exactly 8 readings, got {len(glucose_values)}.")

    vals = glucose_values.astype(float)
    # lag_0 is latest observed reading
    rev = vals[::-1]
    features: Dict[str, float] = {f"lag_{i}": float(rev[i]) for i in range(8)}
    features["recent_mean"] = float(np.mean(vals))
    features["recent_std"] = float(np.std(vals))
    features["recent_change"] = float(vals[-1] - vals[0])
    return features

def predict_glucose_trajectory(
    timestamps: pd.Series,
    glucose_values: pd.Series,
    model_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Generates 60m and 120m forecasts using the cached LightGBM models.
    Returns dictionary with predictions, persistence baseline, and quality status.
    """
    if len(timestamps) < 8 or len(glucose_values) < 8:
        return {
            "status": "INSUFFICIENT_DATA",
            "message": "At least 8 readings are required for forecasting.",
            "forecasts": None
        }

    # Use the latest 8 readings
    sub_ts = pd.Series(pd.to_datetime(timestamps)).iloc[-8:]
    sub_vals = pd.Series(pd.to_numeric(glucose_values)).iloc[-8:].to_numpy(dtype=float)

    is_valid, msg = validate_window_cadence(sub_ts)
    if not is_valid:
        return {
            "status": "INVALID_CADENCE",
            "message": msg,
            "forecasts": None
        }

    features = compute_features(sub_vals)
    models = get_forecaster_models(model_dir)

    predictions: Dict[int, float] = {}
    for horizon in (60, 120):
        bundle = models[horizon]
        expected_cols = bundle["feature_cols"]
        row_df = pd.DataFrame([[features[col] for col in expected_cols]], columns=expected_cols)
        pred = float(bundle["model"].predict(row_df)[0])
        predictions[horizon] = pred

    latest_val = float(sub_vals[-1])
    latest_time = sub_ts.iloc[-1]

    return {
        "status": "SUCCESS",
        "message": "Forecast generated successfully.",
        "latest_time": latest_time,
        "latest_glucose": latest_val,
        "features": features,
        "forecasts": {
            60: {
                "horizon_minutes": 60,
                "target_time": latest_time + pd.Timedelta(minutes=60),
                "predicted_value": predictions[60],
                "delta_vs_latest": predictions[60] - latest_val,
                "persistence_baseline": latest_val
            },
            120: {
                "horizon_minutes": 120,
                "target_time": latest_time + pd.Timedelta(minutes=120),
                "predicted_value": predictions[120],
                "delta_vs_latest": predictions[120] - latest_val,
                "persistence_baseline": latest_val
            }
        }
    }
