import pytest
import pandas as pd
import numpy as np
from src.models import forecaster_service
from src.twin import simulator

def test_feature_computation():
    vals = np.array([100.0, 105.0, 110.0, 115.0, 120.0, 125.0, 130.0, 135.0])
    features = forecaster_service.compute_features(vals)
    assert features["lag_0"] == 135.0
    assert features["lag_7"] == 100.0
    assert features["recent_change"] == 35.0
    assert features["recent_mean"] == np.mean(vals)

def test_validate_window_cadence():
    # Regular 15 min cadence
    times = pd.date_range("2026-10-17 08:00", periods=8, freq="15min")
    valid, msg = forecaster_service.validate_window_cadence(pd.Series(times))
    assert valid is True

    # Large gap
    broken_times = list(pd.date_range("2026-10-17 08:00", periods=7, freq="15min"))
    broken_times.append(pd.Timestamp("2026-10-17 12:00"))  # 2.5 hour gap
    valid, msg = forecaster_service.validate_window_cadence(pd.Series(broken_times))
    assert valid is False
    assert "Irregular cadence" in msg

def test_forecaster_trajectory():
    times = pd.date_range("2026-10-17 08:00", periods=8, freq="15min")
    vals = pd.Series([100, 105, 102, 108, 112, 110, 115, 118])
    res = forecaster_service.predict_glucose_trajectory(times, vals)
    assert res["status"] == "SUCCESS"
    assert 60 in res["forecasts"]
    assert 120 in res["forecasts"]
    assert res["forecasts"][60]["predicted_value"] > 0
    assert res["forecasts"][120]["predicted_value"] > 0

def test_streaming_simulator():
    times = pd.date_range("2026-10-17 08:00", periods=12, freq="15min")
    vals = [100, 102, 105, 107, 110, 112, 114, 116, 118, 120, 122, 124]
    df = pd.DataFrame({"timestamp": times, "glucose_mg_dl": vals})

    sim = simulator.StreamingSimulator(participant_id="2000", readings_df=df, persist_to_db=False)
    assert sim.current_idx == 8
    history = sim.get_streamed_history()
    assert len(history) == 8

    # Advance 1 step
    step_res = sim.step()
    assert step_res is not None
    assert step_res["streamed_count"] == 9
    assert step_res["glucose_value_mg_dl"] == 118
    assert step_res["source_type"] == "SIMULATED"
    assert sim.last_forecast["status"] == "SUCCESS"

    # Reset
    sim.reset(initial_points=8)
    assert sim.current_idx == 8
