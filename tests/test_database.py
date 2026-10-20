import pytest
from src.database import schema, repository

@pytest.fixture
def temp_db(tmp_path):
    db_file = tmp_path / "test_repo.db"
    schema.init_core_schema(db_file)
    # Also add mock user table for stats check
    with schema.get_connection(db_file) as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, status TEXT);
            CREATE TABLE IF NOT EXISTS pending_users (username TEXT PRIMARY KEY);
            INSERT INTO users VALUES ('usr1', 'active');
        """)
    return db_file

def test_reading_crud_and_provenance(temp_db):
    row_id = repository.insert_reading(
        participant_id="2000",
        timestamp="2026-10-17 12:00:00",
        glucose_value_mg_dl=124.5,
        source_type="SIMULATED",
        source_file="test_sim",
        db_path=temp_db,
    )
    assert row_id > 0

    readings = repository.get_recent_readings("2000", limit=10, db_path=temp_db)
    assert len(readings) == 1
    assert readings[0]["glucose_value_mg_dl"] == 124.5
    assert readings[0]["source_type"] == "SIMULATED"

def test_forecast_crud(temp_db):
    row_id = repository.insert_forecast(
        participant_id="2000",
        forecast_time="2026-10-17 12:00:00",
        horizon_minutes=60,
        predicted_glucose_mg_dl=135.2,
        latest_observed_mg_dl=124.5,
        model_version="glucotwin_lgbm_v1",
        db_path=temp_db,
    )
    assert row_id > 0

    forecasts = repository.get_recent_forecasts("2000", limit=5, db_path=temp_db)
    assert len(forecasts) == 1
    assert forecasts[0]["horizon_minutes"] == 60
    assert forecasts[0]["predicted_glucose_mg_dl"] == 135.2

def test_system_stats(temp_db):
    repository.insert_reading("2000", "2026-10-17 12:00:00", 110.0, db_path=temp_db)
    repository.insert_forecast("2000", "2026-10-17 12:00:00", 60, 115.0, 110.0, db_path=temp_db)
    stats = repository.get_system_stats(temp_db)
    assert stats["readings_stored"] == 1
    assert stats["forecasts_generated"] == 1
    assert stats["total_users"] == 1
