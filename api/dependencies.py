"""
Security and authentication dependencies for GlucoTwin AI API.
Extracts and validates JWT tokens and enforces server-side patient-level authorization.
"""
from __future__ import annotations
from typing import Dict, Any, Optional
import time
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from api.config import GLUCOTWIN_JWT_SECRET, GLUCOTWIN_JWT_ALGORITHM, DB_PATH
from src.security.auth_service import get_user, get_authorized_patients

security_bearer = HTTPBearer(auto_error=False)

def create_access_token(data: Dict[str, Any], expires_delta_seconds: Optional[int] = None) -> str:
    """Creates a signed HS256 JWT access token."""
    to_encode = data.copy()
    now = int(time.time())
    if expires_delta_seconds is not None:
        expire = now + expires_delta_seconds
    else:
        expire = now + (120 * 60)  # 2 hours default
    to_encode.update({"iat": now, "exp": expire})
    encoded_jwt = jwt.encode(to_encode, GLUCOTWIN_JWT_SECRET, algorithm=GLUCOTWIN_JWT_ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Dict[str, Any]:
    """Decodes and validates a JWT token."""
    try:
        payload = jwt.decode(token, GLUCOTWIN_JWT_SECRET, algorithms=[GLUCOTWIN_JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer)
) -> Dict[str, Any]:
    """
    Validates bearer token and loads active user profile from database.
    Never trusts client role claims; loads ground truth from SQLite.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please provide a Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    payload = decode_access_token(token)
    username = payload.get("sub")
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload is missing subject (username).",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = get_user(username, custom_db_path=DB_PATH)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account no longer exists.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if user.get("status") != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled. Contact system administrator.",
        )

    return user

def require_role(*allowed_roles: str):
    """Dependency factory ensuring user has one of the required roles."""
    async def role_checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        user_role = current_user.get("role")
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role in {list(allowed_roles)}, current role: {user_role}.",
            )
        return current_user
    return role_checker

def verify_patient_access(patient_id: str, current_user: Dict[str, Any], available_ids: list[str]) -> bool:
    """Server-side check using canonical get_authorized_patients gatekeeper."""
    authorized_list = get_authorized_patients(current_user, available_ids)
    return str(patient_id) in authorized_list
