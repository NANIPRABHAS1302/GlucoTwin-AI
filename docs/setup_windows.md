# GlucoTwin AI — Windows Setup & Local Execution Guide

## Prerequisites
- Windows 10/11 (AMD64)
- Python 3.10+ (Current tested runtime: Python 3.14.4)
- PowerShell 5.1+

## Quickstart

### 1. Activate Environment
Open PowerShell in the project root:
```powershell
cd C:\NaniTwin_CHRIST
.\.venv\Scripts\Activate.ps1
```

### 2. Verify Database & Dependencies
Run the automated test suite to confirm database, security, and model inference readiness:
```powershell
.\.venv\Scripts\python.exe -m pytest
```

### 3. Launch GlucoTwin AI Dashboard
Run the role-aware, database-backed digital twin dashboard:
```powershell
.\.venv\Scripts\streamlit.exe run app\secure_main.py
```

### 4. Available Demonstration Accounts
The local SQLite authentication database contains four pre-configured demonstration accounts:
- **Administrator**: `admin_demo` (Full administrative privileges, user approval, audit log viewing)
- **Doctor**: `doctor_demo` (Assigned to patients `2000` and `2001`, cohort analytics)
- **Patient**: `patient_demo` (Mapped to patient record `2000`, personal time-in-range view)
- **Standard User**: `user_demo` (Basic view, model transparency reports)

*Note: Passwords for demo accounts were initialized in `.streamlit/auth_config.yaml`. To rotate credentials, run `python scripts/rotate_demo_auth.py`.*
