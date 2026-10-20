"""
Health and readiness check endpoints for GlucoTwin AI API.
"""
from __future__ import annotations
from typing import Dict, Any
from pydantic import BaseModel
from fastapi import APIRouter

from api.config import MODEL_DIR, DB_PATH
from src.database.repository import get_system_stats
from src.models.forecaster_service import get_forecaster_models

router = APIRouter(tags=["Health"])

class HealthResponse(BaseModel):
    status: str
    version: str
    models_loaded: bool
    database_connected: bool
    models_available: list[int]
    system_stats: Dict[str, Any]

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check verifying model loading, database reachability, and system stats."""
    db_ok = False
    stats = {}
    try:
        stats = get_system_stats(DB_PATH)
        db_ok = True
    except Exception as e:
        stats = {"error": str(e)}

    models_ok = False
    available_horizons = []
    try:
        models = get_forecaster_models(MODEL_DIR)
        available_horizons = list(models.keys())
        models_ok = (60 in models and 120 in models)
    except Exception:
        models_ok = False

    return HealthResponse(
        status="healthy" if (db_ok and models_ok) else "degraded",
        version="1.0.0",
        models_loaded=models_ok,
        database_connected=db_ok,
        models_available=available_horizons,
        system_stats=stats,
    )
