"""
GlucoTwin AI FastAPI Application.
Wires routers, CORS middleware, error handlers, and lifecycle hooks.
"""
from __future__ import annotations
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import CORS_ORIGINS
from api.health import router as health_router
from api.auth import router as auth_router
from api.forecast import router as forecast_router
from api.readings import router as readings_router
from api.simulation import router as simulation_router
from api.evaluation import router as evaluation_router

app = FastAPI(
    title="GlucoTwin AI Research API",
    description="Full-stack diabetes digital twin research platform API providing real LightGBM forecasting, secure role-based patient access, and interactive clinical simulation.",
    version="1.0.0",
)

# CORS middleware for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS if CORS_ORIGINS else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers under /api namespace and health at root
app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(forecast_router, prefix="/api")
app.include_router(readings_router, prefix="/api")
app.include_router(simulation_router, prefix="/api")
app.include_router(evaluation_router, prefix="/api")

@app.get("/")
async def root():
    return {
        "service": "GlucoTwin AI Research API",
        "status": "online",
        "docs_url": "/docs",
        "health_check": "/api/health",
    }
