import pytest
import sqlite3
import tempfile
from pathlib import Path
from src.security import auth_service, audit

@pytest.fixture
def temp_db(tmp_path):
    db_file = tmp_path / "test_auth.db"
    auth_service.init_db(db_file)
    return db_file

def test_password_hashing():
    pwd = "AValidSecurePassword123!"
    assert auth_service.valid_password(pwd) is True
    assert auth_service.valid_password("short") is False
    hashed = auth_service.hash_password(pwd)
    assert hashed.startswith("$2b$")

def test_user_registration_and_approval(temp_db):
    ok, msg = auth_service.register_request("new_doctor", "doctor@example.com", "SecurePasswordForDoctor123!", temp_db)
    assert ok is True
    assert "submitted" in msg.lower()

    pending = auth_service.list_pending(temp_db)
    assert len(pending) == 1
    assert pending[0]["username"] == "new_doctor"

    ok_app, msg_app = auth_service.approve_user("new_doctor", admin_user="test_admin", custom_db_path=temp_db)
    assert ok_app is True
    assert len(auth_service.list_pending(temp_db)) == 0

    user = auth_service.get_user("new_doctor", temp_db)
    assert user is not None
    assert user["role"] == "user"  # approved into base user role by default

def test_authentication_flow(temp_db):
    pwd = "TestPassword12345678!"
    auth_service.register_request("sample_user", "sample@example.com", pwd, temp_db)
    auth_service.approve_user("sample_user", custom_db_path=temp_db)

    # Valid login
    auth_res = auth_service.authenticate("sample_user", pwd, temp_db)
    assert auth_res is not None
    assert auth_res["username"] == "sample_user"

    # Invalid login
    assert auth_service.authenticate("sample_user", "WrongPassword12345!", temp_db) is None
    assert auth_service.authenticate("nonexistent", pwd, temp_db) is None

def test_patient_authorization_boundaries():
    all_patients = ["2000", "2001", "2002", "2003"]

    admin_user = {"username": "admin", "role": "admin", "status": "active"}
    assert auth_service.get_authorized_patients(admin_user, all_patients) == all_patients

    doctor_user = {
        "username": "doc",
        "role": "doctor",
        "status": "active",
        "assigned_patient_ids": '["2000", "2001"]'
    }
    assert auth_service.get_authorized_patients(doctor_user, all_patients) == ["2000", "2001"]

    patient_user = {
        "username": "pat",
        "role": "patient",
        "status": "active",
        "patient_id": "2002"
    }
    assert auth_service.get_authorized_patients(patient_user, all_patients) == ["2002"]

    standard_user = {"username": "usr", "role": "user", "status": "active"}
    assert auth_service.get_authorized_patients(standard_user, all_patients) == []

    disabled_admin = {"username": "admin", "role": "admin", "status": "disabled"}
    assert auth_service.get_authorized_patients(disabled_admin, all_patients) == []

def test_audit_logging(temp_db):
    audit.log_event("TEST_EVENT", "tester", "Audit test details", temp_db)
    logs = audit.get_audit_logs(limit=10, db_path=temp_db)
    assert len(logs) >= 1
    assert logs[0]["event_type"] == "TEST_EVENT"
    assert logs[0]["username"] == "tester"
