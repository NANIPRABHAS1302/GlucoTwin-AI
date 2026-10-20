"""
Automated Integration and Unit Tests for the GlucoTwin AI FastAPI service.
Tests health status, bcrypt auth, patient RBAC authorization, and real LightGBM inference.
"""
import pytest
from starlette.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_api_root():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "health_check" in data

def test_api_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("healthy", "degraded")
    assert data["models_loaded"] is True
    assert 60 in data["models_available"]
    assert 120 in data["models_available"]
    assert data["database_connected"] is True

def test_auth_login_invalid_password():
    response = client.post("/api/auth/login", json={"username": "admin_demo", "password": "WrongPassword!999"})
    assert response.status_code == 401
    assert "Invalid username or password" in response.json()["detail"]

def test_auth_login_nonexistent_user():
    response = client.post("/api/auth/login", json={"username": "ghost_user", "password": "AnyPasswordHere123!"})
    assert response.status_code == 401

def test_evaluation_summary():
    response = client.get("/api/evaluation/summary")
    assert response.status_code == 200
    data = response.json()
    assert len(data["shanghai_cv"]) > 0
    assert len(data["d1namo_eval"]) > 0
    assert data["provenance"] == "HISTORICAL_EVALUATION_REPORT"

def test_forecast_unauthorized():
    # Attempting to call /api/forecast without auth token must fail with 401
    payload = {
        "timestamps": ["2026-01-01T00:00:00"],
        "glucose_values": [120.0]
    }
    response = client.post("/api/forecast", json=payload)
    assert response.status_code == 401

def test_patient_readings_unauthorized():
    # Attempting to access patient records without auth token must fail with 401
    response = client.get("/api/patients/2000/readings")
    assert response.status_code == 401

def test_real_model_forecast_with_token():
    # Generate token using test dependency or mock token creation
    from api.dependencies import create_access_token
    token = create_access_token(data={"sub": "admin_demo", "role": "admin"})
    headers = {"Authorization": f"Bearer {token}"}

    # 8 consecutive readings at exactly 15 min cadence
    timestamps = [
        "2026-01-01T00:00:00",
        "2026-01-01T00:15:00",
        "2026-01-01T00:30:00",
        "2026-01-01T00:45:00",
        "2026-01-01T01:00:00",
        "2026-01-01T01:15:00",
        "2026-01-01T01:30:00",
        "2026-01-01T01:45:00",
    ]
    glucose_values = [140.0, 142.0, 145.0, 143.0, 148.0, 150.0, 152.0, 155.0]

    response = client.post(
        "/api/forecast",
        json={"timestamps": timestamps, "glucose_values": glucose_values},
        headers=headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert data["provenance"] == "FORECAST"
    assert "60" in data["forecasts"]
    assert "120" in data["forecasts"]
    # Check that predictions are real floats
    pred_60 = data["forecasts"]["60"]["predicted_value"]
    assert isinstance(pred_60, (int, float))
    assert 40.0 <= pred_60 <= 400.0

def test_forecast_invalid_cadence():
    from api.dependencies import create_access_token
    token = create_access_token(data={"sub": "admin_demo", "role": "admin"})
    headers = {"Authorization": f"Bearer {token}"}

    # Irregular cadence (gap of 45 mins instead of 15)
    timestamps = [
        "2026-01-01T00:00:00",
        "2026-01-01T00:15:00",
        "2026-01-01T00:30:00",
        "2026-01-01T00:45:00",
        "2026-01-01T01:00:00",
        "2026-01-01T01:15:00",
        "2026-01-01T01:30:00",
        "2026-01-01T02:15:00",  # 45 min gap
    ]
    glucose_values = [140.0] * 8

    response = client.post(
        "/api/forecast",
        json={"timestamps": timestamps, "glucose_values": glucose_values},
        headers=headers,
    )
    assert response.status_code == 400
    assert "cadence" in response.json()["detail"].lower()

def test_patient_authorization_doctor_vs_patient():
    from api.dependencies import create_access_token
    # doctor_demo has assigned_patient_ids: ["2000", "2001"]
    doctor_token = create_access_token(data={"sub": "doctor_demo", "role": "doctor"})
    headers_doctor = {"Authorization": f"Bearer {doctor_token}"}

    # Access authorized patient 2000 -> 200 OK
    res_doc_auth = client.get("/api/patients/2000/readings?limit=10", headers=headers_doctor)
    assert res_doc_auth.status_code == 200
    assert res_doc_auth.json()["patient_id"] == "2000"

    # Access unauthorized patient 2004 -> 403 Forbidden
    res_doc_unauth = client.get("/api/patients/2004/readings?limit=10", headers=headers_doctor)
    assert res_doc_unauth.status_code == 403

    # patient_demo has patient_id: "2000"
    patient_token = create_access_token(data={"sub": "patient_demo", "role": "patient"})
    headers_patient = {"Authorization": f"Bearer {patient_token}"}

    # Patient accessing own record -> 200 OK
    res_pat_auth = client.get("/api/patients/2000/readings?limit=10", headers=headers_patient)
    assert res_pat_auth.status_code == 200

    # Patient accessing another patient's record 2001 -> 403 Forbidden
    res_pat_unauth = client.get("/api/patients/2001/readings?limit=10", headers=headers_patient)
    assert res_pat_unauth.status_code == 403

def test_missing_token_returns_401():
    response = client.get("/api/auth/me")
    assert response.status_code == 401
    assert "Authentication required" in response.json()["detail"]

def test_invalid_token_returns_401():
    headers = {"Authorization": "Bearer this-is-not-a-valid-token"}
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 401
    assert "Invalid authentication token" in response.json()["detail"]

def test_expired_token_returns_401():
    from api.dependencies import create_access_token
    # Negative delta = expired in the past
    expired_token = create_access_token(data={"sub": "admin_demo", "role": "admin"}, expires_delta_seconds=-100)
    headers = {"Authorization": f"Bearer {expired_token}"}
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 401
    assert "expired" in response.json()["detail"].lower()

def test_simulation_init_and_step_schema_with_real_forecast():
    from api.dependencies import create_access_token
    admin_token = create_access_token(data={"sub": "admin_demo", "role": "admin"})
    headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. Initialize simulation for patient 2000
    init_res = client.post("/api/simulation/init", json={"patient_id": "2000", "initial_points": 8}, headers=headers)
    assert init_res.status_code == 200
    session_data = init_res.json()
    assert "session_id" in session_data
    assert session_data["patient_id"] == "2000"
    assert session_data["streamed_count"] == 8
    assert session_data["status"] == "INITIALIZED"

    session_id = session_data["session_id"]

    # 2. Step simulation
    step_res = client.post(f"/api/simulation/{session_id}/step", headers=headers)
    assert step_res.status_code == 200
    step_data = step_res.json()
    assert step_data["session_id"] == session_id
    assert step_data["participant_id"] == "2000"
    assert step_data["source_type"] == "SIMULATED"
    assert step_data["streamed_count"] == 9
    assert isinstance(step_data["glucose_value_mg_dl"], (int, float))

    # Verify real LightGBM forecast in step response
    fc = step_data.get("forecast")
    assert fc is not None
    assert fc.get("status") == "SUCCESS"
    forecasts = fc.get("forecasts")
    assert "60" in forecasts or 60 in forecasts
    assert "120" in forecasts or 120 in forecasts

def test_simulation_unauthorized_patient():
    from api.dependencies import create_access_token
    # doctor_demo cannot access patient 2004
    doc_token = create_access_token(data={"sub": "doctor_demo", "role": "doctor"})
    headers = {"Authorization": f"Bearer {doc_token}"}

    init_res = client.post("/api/simulation/init", json={"patient_id": "2004", "initial_points": 8}, headers=headers)
    assert init_res.status_code == 403
    assert "not authorized" in init_res.json()["detail"].lower()
