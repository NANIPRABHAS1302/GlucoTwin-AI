"""
Evaluation router: Serves verified retrospective evaluation summaries and clinical split reports.
"""
from __future__ import annotations
from typing import Dict, Any, List
from pydantic import BaseModel
from fastapi import APIRouter

from src.data.data_service import get_evaluation_metrics

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])

class EvaluationSummaryResponse(BaseModel):
    shanghai_cv: List[Dict[str, Any]]
    d1namo_eval: List[Dict[str, Any]]
    provenance: str = "HISTORICAL_EVALUATION_REPORT"

@router.get("/summary", response_model=EvaluationSummaryResponse)
async def get_summary():
    """Returns retrospective CV metrics and external D1NAMO validation results."""
    metrics = get_evaluation_metrics()

    shanghai_records = []
    if "shanghai_cv" in metrics:
        shanghai_records = metrics["shanghai_cv"].to_dict(orient="records")

    d1namo_records = []
    if "d1namo_eval" in metrics:
        d1namo_records = metrics["d1namo_eval"].to_dict(orient="records")

    return EvaluationSummaryResponse(
        shanghai_cv=shanghai_records,
        d1namo_eval=d1namo_records,
        provenance="HISTORICAL_EVALUATION_REPORT",
    )
