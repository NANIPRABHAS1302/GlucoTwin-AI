"""
Readings and patients router: Authorized access to Shanghai T2DM patient CGM records.
Enforces server-side patient-level authorization.
"""
from __future__ import annotations
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Depends, status

from api.dependencies import get_current_user
from src.data.data_service import get_shanghai_cgm, get_patient_data_for_user
from src.security.auth_service import get_authorized_patients

router = APIRouter(prefix="/patients", tags=["Patients & Readings"])

class ReadingItem(BaseModel):
    timestamp: str
    glucose_mg_dl: float
    patient_id: str
    session_id: str
    source_type: str = "HISTORICAL"

class PatientReadingsResponse(BaseModel):
    patient_id: str
    total_records: int
    readings: List[ReadingItem]

class PatientInfo(BaseModel):
    patient_id: str
    record_count: int

@router.get("", response_model=List[str])
async def list_authorized_patients(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Returns the list of patient IDs the authenticated user is authorized to inspect.
    Admins see all patients, doctors see assigned patients, patients see only self.
    """
    df = get_shanghai_cgm()
    available_ids = df["patient_id"].unique().tolist()
    authorized = get_authorized_patients(current_user, available_ids)
    return authorized

@router.get("/{patient_id}/readings", response_model=PatientReadingsResponse)
async def get_patient_readings(
    patient_id: str,
    limit: Optional[int] = 500,
    session_id: Optional[str] = None,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Fetches historical CGM readings for a specific patient.
    Strictly enforces server-side authorization: throws 403 Forbidden if user lacks access.
    """
    try:
        sub_df = get_patient_data_for_user(current_user, str(patient_id), session_id=session_id)
    except PermissionError as pe:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(pe),
        )

    if sub_df.empty:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No CGM readings found for patient {patient_id}.",
        )

    if limit and limit > 0:
        sub_df = sub_df.iloc[:limit]

    records = []
    for _, row in sub_df.iterrows():
        records.append(ReadingItem(
            timestamp=str(row["timestamp"]),
            glucose_mg_dl=float(row["glucose_mg_dl"]),
            patient_id=str(row["patient_id"]),
            session_id=str(row.get("session_id", "session_1")),
            source_type="HISTORICAL",
        ))

    return PatientReadingsResponse(
        patient_id=str(patient_id),
        total_records=len(records),
        readings=records,
    )
