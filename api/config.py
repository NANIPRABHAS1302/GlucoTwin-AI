"""
Configuration and settings for GlucoTwin AI FastAPI service.
"""
from __future__ import annotations
import os
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parents[1]

GLUCOTWIN_JWT_SECRET: str = os.getenv("GLUCOTWIN_JWT_SECRET", "").strip()
if len(GLUCOTWIN_JWT_SECRET) < 32:
    raise RuntimeError(
        "GLUCOTWIN_JWT_SECRET must be set to a random secret "
        "of at least 32 characters."
    )
GLUCOTWIN_JWT_ALGORITHM: str = "HS256"
GLUCOTWIN_JWT_EXPIRE_MINUTES: int = int(os.getenv("GLUCOTWIN_JWT_EXPIRE_MINUTES", "120"))

DB_PATH: Path = ROOT / os.getenv("GLUCOTWIN_DB_PATH", "data/glucotwin_auth.db")
MODEL_DIR: Path = ROOT / os.getenv("GLUCOTWIN_MODEL_DIR", "models")

raw_cors = os.getenv("GLUCOTWIN_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
CORS_ORIGINS: List[str] = [origin.strip() for origin in raw_cors.split(",") if origin.strip()]
