"""
Forecasting router: Validates 8-reading 15-minute sliding windows and executes real LightGBM inference.
"""
from __future__ import annotations
from typing import List, Optional, Dict, Any
import pandas as pd
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, Depends, status

from api.config import MODEL_DIR
from api.dependencies import get_current_user
from src.models.forecaster_service import predict_glucose_trajectory, validate_window_cadence

router = APIRouter(prefix="/forecast", tags=["Forecasting"])

class ForecastRequest(BaseModel):
    participant_id: Optional[str] = Field(None, description="Optional patient or participant identifier")
    timestamps: List[str] = Field(..., min_length=8, description="ISO or timestamp strings for consecutive readings")
    glucose_values: List[float] = Field(..., min_length=8, description="Glucose values in mg/dL for each timestamp")

class HorizonForecast(BaseModel):
    horizon_minutes: int
    target_time: str
    predicted_value: float
    delta_vs_latest: float
    persistence_baseline: float

class ForecastResponse(BaseModel):
    status: str
    message: str
    provenance: str = "FORECAST"
    model_version: str = "glucotwin_lgbm_v1"
    latest_time: Optional[str] = None
    latest_glucose: Optional[float] = None
    features: Optional[Dict[str, float]] = None
    forecasts: Optional[Dict[int, HorizonForecast]] = None

@router.post("", response_model=ForecastResponse)
async def generate_forecast(
    payload: ForecastRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Computes real 60-minute and 120-minute LightGBM predictions from 8 consecutive readings.
    Requires ~15 min cadence (13-17 min tolerance).
    Returns real predictions or error status. Never fabricates values.
    """
    if len(payload.timestamps) < 8 or len(payload.glucose_values) < 8:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least 8 consecutive readings are required to compute lag features.",
        )
    if len(payload.timestamps) != len(payload.glucose_values):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Length of timestamps must match length of glucose_values.",
        )

    ts_series = pd.Series(payload.timestamps)
    val_series = pd.Series(payload.glucose_values)

    result = predict_glucose_trajectory(ts_series, val_series, model_dir=MODEL_DIR)

    if result.get("status") == "INVALID_CADENCE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("message", "Invalid cadence detected across readings."),
        )

    if result.get("status") == "INSUFFICIENT_DATA":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("message", "Insufficient data points for forecasting."),
        )

    fc_dict = {}
    if result.get("forecasts"):
        for hor, f_data in result["forecasts"].items():
            fc_dict[hor] = HorizonForecast(
                horizon_minutes=f_data["horizon_minutes"],
                target_time=str(f_data["target_time"]),
                predicted_value=float(f_data["predicted_value"]),
                delta_vs_latest=float(f_data["delta_vs_latest"]),
                persistence_baseline=float(f_data["persistence_baseline"]),
            )

    return ForecastResponse(
        status=result["status"],
        message=result["message"],
        provenance="FORECAST",
        model_version="glucotwin_lgbm_v1",
        latest_time=str(result["latest_time"]),
        latest_glucose=float(result["latest_glucose"]),
        features=result.get("features"),
        forecasts=fc_dict,
    )
