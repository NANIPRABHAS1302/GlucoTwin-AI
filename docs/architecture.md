# GlucoTwin AI — Architecture & System Design

## 1. System Overview
GlucoTwin AI is an AI-powered healthcare research platform and clinical digital twin that forecasts short-term blood glucose levels using continuous glucose monitoring (CGM) time-series data.

```mermaid
graph TD
    A[User Browser] -->|Vite Dev / Static Assets| B[React 19 / TypeScript SPA]
    A -->|HTTP / JSON + Bearer JWT| C[FastAPI Backend :8000]

    C --> D[Security & RBAC Layer]
    C --> E[Data Service]
    C --> F[Forecaster Service]
    C --> G[Digital Twin Simulator]
    C --> H[Database Layer]

    E -->|Read-only| I[(Shanghai T2DM Dataset)]
    E -->|Read-only| J[(D1NAMO T1D Dataset)]
    F -->|Inference Only| K[LightGBM 60m Model]
    F -->|Inference Only| L[LightGBM 120m Model]
    G -->|Step / Playback| F
    G -->|Logged Ingestion| H
    H --> M[(SQLite Database: glucotwin_auth.db)]

    N[Streamlit Fallback :8501] -.-> D
    N -.-> E
    N -.-> F
```

## 2. Technology Stack & Component Roles
- **Frontend SPA (`frontend-template/`)**: React 19, TypeScript 6, Vite, Tailwind CSS, Recharts, Lucide Icons. Provides 5 specialized research pages: Command Center, Digital Twin Explorer, Simulation Laboratory, Model Intelligence Lab, and Secure Research Workspace.
- **Node.js**: Used strictly as a **developer tooling and asset bundler runtime** (Vite, Rollup/Rolldown, npm). **Node.js is not used as a backend server.**
- **Backend API (`api/`)**: Python FastAPI service running via Uvicorn on port 8000. Provides modular REST endpoints under `/api`:
  - `/api/auth`: Login with bcrypt password verification and HS256 JWT access token issuance.
  - `/api/forecast`: 60-minute and 120-minute LightGBM trajectory prediction with sliding-window cadence validation.
  - `/api/patients`: Server-side role-gated access to de-identified patient CGM records (`403 Forbidden` on unauthorized patient access).
  - `/api/simulation`: Streaming session manager providing step-by-step playback with real LightGBM inference at every step.
  - `/api/evaluation`: Retrospective cross-validation and external benchmark data.
  - `/api/health`: Diagnostic health check verifying model loading and database status.
- **Python ML Forecasting (`src/models/forecaster_service.py`)**: Loads pre-trained LightGBM joblib models (`glucotwin_lgbm_60m.joblib` and `120m.joblib`). Extracts 8 lag features, recent mean, recent std, and recent change. Never interpolates predictions.
- **Persistence & Security (`src/database/`, `src/security/`)**: SQLite database (`data/glucotwin_auth.db`) with WAL mode. Bcrypt password hashing (12 rounds) and SHA-256 password reset tokens. Structured audit logging without secret leakage.
- **Fallback Streamlit App (`app/secure_main.py`)**: Preserved as an independent administrative fallback tool running on port 8501.
