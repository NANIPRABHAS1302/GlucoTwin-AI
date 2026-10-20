# GlucoTwin AI — Local Windows Development Startup Guide

This document outlines how to launch the complete full-stack GlucoTwin AI research platform on Windows.

---

## Architecture Overview

1. **FastAPI Backend Service (`api/main.py`)**: Runs on port 8000, serving:
   - Server-side bcrypt authentication & JWT tokens (`/api/auth`)
   - Real LightGBM 60m & 120m trajectory forecasting (`/api/forecast`)
   - Role-gated patient CGM historical records (`/api/patients/{id}/readings`)
   - Interactive step-by-step streaming simulation (`/api/simulation`)
   - Retrospective cross-validation benchmarks (`/api/evaluation/summary`)
   - System health & model availability status (`/api/health`)

2. **React Dashboard Frontend (`frontend-template/`)**: Runs on port 5173, providing:
   - Command Center (system audit, MAE comparisons, dataset provenance)
   - Digital Twin Explorer (authorized patient CGM profiles)
   - Simulation Laboratory (step-by-step replay with live LightGBM inference)
   - Model Intelligence Lab (model architecture, feature weights, external validation)
   - Secure Research Workspace (role matrix, password policy, security audit log)

3. **Streamlit Application (`app/secure_main.py`)**: Preserved as fallback / administrative tool.

---

## Prerequisites

- Windows 10/11 with PowerShell
- Python 3.14 (installed in repository `.venv`)
- Node.js and npm

---

## 1. Start the FastAPI Backend Service

From the project root (`C:\NaniTwin_CHRIST`):

```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Start FastAPI with live reload on port 8000
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

- Health status: http://127.0.0.1:8000/api/health
- Interactive OpenAPI Docs: http://127.0.0.1:8000/docs

---

## 2. Start the React Frontend

Open a new PowerShell terminal:

```powershell
cd C:\NaniTwin_CHRIST\frontend-template

# Install dependencies (if not already installed)
npm install

# Start Vite dev server
npm run dev
```

The frontend dashboard will be accessible at: **http://localhost:5173**

---

## 3. Run Automated Tests

To run the complete automated test suite (27 unit, security, forecaster, and API integration tests):

```powershell
cd C:\NaniTwin_CHRIST
.\.venv\Scripts\python -m pytest tests -v
```

All 27 tests should pass.

---

## 4. Run Streamlit Fallback Application

If you need the Streamlit administrative interface:

```powershell
cd C:\NaniTwin_CHRIST
.\.venv\Scripts\streamlit run app/secure_main.py
```

Streamlit will launch at: **http://localhost:8501**
