"""
Simulation router: In-memory simulation session manager using StreamingSimulator.
Advances step-by-step with real LightGBM inference at every step with 8+ readings.
"""
from __future__ import annotations
import uuid
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, Depends, status

from api.dependencies import get_current_user
from src.twin.simulator import StreamingSimulator
from src.data.data_service import get_patient_data_for_user

router = APIRouter(prefix="/simulation", tags=["Simulation Lab"])

_ACTIVE_SIMULATORS: Dict[str, StreamingSimulator] = {}

class SimulationInitRequest(BaseModel):
    patient_id: str = Field(..., description="Target patient ID")
    initial_points: int = Field(8, ge=8, description="Initial historical points to preload (min 8)")

class SimulationStepResponse(BaseModel):
    session_id: str
    participant_id: str
    timestamp: str
    glucose_value_mg_dl: float
    source_type: str = "SIMULATED"
    streamed_count: int
    total_count: int
    forecast: Optional[Dict[str, Any]] = None

class SimulationSessionInfo(BaseModel):
    session_id: str
    patient_id: str
    streamed_count: int
    total_count: int
    status: str

@router.post("/init", response_model=SimulationSessionInfo)
async def init_simulation(
    payload: SimulationInitRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Initializes a new streaming simulation session for an authorized patient."""
    try:
        sub_df = get_patient_data_for_user(current_user, str(payload.patient_id))
    except PermissionError as pe:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(pe))

    if sub_df.empty:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No CGM data found for patient {payload.patient_id}",
        )

    sim = StreamingSimulator(
        participant_id=str(payload.patient_id),
        readings_df=sub_df,
        persist_to_db=False,
    )
    sim.reset(initial_points=payload.initial_points)

    session_id = str(uuid.uuid4())
    _ACTIVE_SIMULATORS[session_id] = sim

    return SimulationSessionInfo(
        session_id=session_id,
        patient_id=str(payload.patient_id),
        streamed_count=sim.current_idx,
        total_count=sim.total_available,
        status="INITIALIZED",
    )

@router.post("/{session_id}/step", response_model=SimulationStepResponse)
async def step_simulation(
    session_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Advances the simulation by 1 reading and runs real LightGBM forecasting."""
    sim = _ACTIVE_SIMULATORS.get(session_id)
    if not sim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation session {session_id} not found or expired.",
        )

    step_data = sim.step()
    if step_data is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Simulation has reached the end of available records.",
        )

    return SimulationStepResponse(
        session_id=session_id,
        participant_id=step_data["participant_id"],
        timestamp=step_data["timestamp"],
        glucose_value_mg_dl=step_data["glucose_value_mg_dl"],
        source_type="SIMULATED",
        streamed_count=step_data["streamed_count"],
        total_count=step_data["total_count"],
        forecast=step_data.get("forecast"),
    )

@router.post("/{session_id}/reset")
async def reset_simulation(
    session_id: str,
    initial_points: int = 8,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Resets the simulation session back to the initial window."""
    sim = _ACTIVE_SIMULATORS.get(session_id)
    if not sim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation session {session_id} not found.",
        )
    sim.reset(initial_points=initial_points)
    return {"session_id": session_id, "streamed_count": sim.current_idx, "status": "RESET"}
