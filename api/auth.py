"""
Authentication router: Login with bcrypt password verification and /auth/me profile endpoint.
"""
from __future__ import annotations
import json
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, Depends, status

from api.config import DB_PATH, GLUCOTWIN_JWT_EXPIRE_MINUTES
from api.dependencies import create_access_token, get_current_user
from src.security.auth_service import authenticate, get_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, description="Username")
    password: str = Field(..., min_length=1, description="Account password")

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: Dict[str, Any]

class UserProfileResponse(BaseModel):
    username: str
    email: str
    role: str
    status: str
    patient_id: Optional[str] = None
    assigned_patient_ids: List[str] = []

@router.post("/login", response_model=LoginResponse)
async def login(payload: LoginRequest):
    """
    Authenticates username and password using real bcrypt password verification.
    Issues a signed JWT access token.
    """
    auth_result = authenticate(payload.username, payload.password, custom_db_path=DB_PATH)
    if not auth_result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_info = get_user(payload.username, custom_db_path=DB_PATH)
    if not user_info:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User record not found.",
        )

    assigned = []
    if user_info.get("assigned_patient_ids"):
        try:
            raw = user_info["assigned_patient_ids"]
            assigned = json.loads(raw) if isinstance(raw, str) else raw
        except Exception:
            assigned = []

    clean_profile = {
        "username": user_info["username"],
        "email": user_info.get("email", ""),
        "role": user_info["role"],
        "status": user_info["status"],
        "patient_id": user_info.get("patient_id"),
        "assigned_patient_ids": assigned,
    }

    expires_seconds = GLUCOTWIN_JWT_EXPIRE_MINUTES * 60
    token = create_access_token(
        data={"sub": user_info["username"], "role": user_info["role"]},
        expires_delta_seconds=expires_seconds,
    )

    return LoginResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_seconds,
        user=clean_profile,
    )

@router.get("/me", response_model=UserProfileResponse)
async def get_my_profile(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Returns the verified profile of the authenticated user from SQLite."""
    assigned = []
    if current_user.get("assigned_patient_ids"):
        try:
            raw = current_user["assigned_patient_ids"]
            assigned = json.loads(raw) if isinstance(raw, str) else raw
        except Exception:
            assigned = []

    return UserProfileResponse(
        username=current_user["username"],
        email=current_user.get("email", ""),
        role=current_user["role"],
        status=current_user["status"],
        patient_id=current_user.get("patient_id"),
        assigned_patient_ids=assigned,
    )
