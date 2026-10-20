from __future__ import annotations
import math
import time
from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd

from src.models.forecaster_service import predict_glucose_trajectory
from src.database.repository import insert_reading, insert_forecast

class StreamingSimulator:
    """
    Manages interactive simulation playback for a patient session.
    Features:
    - Step-by-step playback with configurable speed
    - Explicit SIMULATED provenance tagging
    - Automatic 60m/120m forecast generation upon accumulating 8 readings
    - Cadence and gap awareness
    """
    def __init__(
        self,
        participant_id: str,
        readings_df: pd.DataFrame,
        persist_to_db: bool = False,
    ):
        self.participant_id = str(participant_id)
        # Ensure chronological ordering
        self.source_df = readings_df.sort_values("timestamp").reset_index(drop=True)
        self.total_available = len(self.source_df)
        self.current_idx = min(8, self.total_available)  # Start with minimum window if available
        self.is_running = False
        self.persist_to_db = persist_to_db
        self.last_forecast: Optional[Dict[str, Any]] = None

    def get_streamed_history(self) -> pd.DataFrame:
        """Returns the slice of data streamed so far."""
        return self.source_df.iloc[:self.current_idx].copy()

    def step(self) -> Optional[Dict[str, Any]]:
        """Advances the simulation by 1 reading and computes forecasts if valid."""
        if self.current_idx >= self.total_available:
            self.is_running = False
            return None

        new_row = self.source_df.iloc[self.current_idx]
        self.current_idx += 1

        history = self.get_streamed_history()

        # Determine column names (support both Shanghai 'glucose_mg_dl' and D1NAMO 'glucose_value_mg_dl')
        val_col = "glucose_mg_dl" if "glucose_mg_dl" in history.columns else "glucose_value_mg_dl"

        forecast_res = predict_glucose_trajectory(
            history["timestamp"],
            history[val_col],
        )
        self.last_forecast = forecast_res

        val = float(new_row[val_col])
        ts = str(new_row["timestamp"])

        if self.persist_to_db:
            try:
                insert_reading(
                    participant_id=self.participant_id,
                    timestamp=ts,
                    glucose_value_mg_dl=val,
                    source_type="SIMULATED",
                    source_file="StreamingSimulator"
                )
                if forecast_res.get("status") == "SUCCESS":
                    fc = forecast_res["forecasts"]
                    for hor in (60, 120):
                        insert_forecast(
                            participant_id=self.participant_id,
                            forecast_time=ts,
                            horizon_minutes=hor,
                            predicted_glucose_mg_dl=fc[hor]["predicted_value"],
                            latest_observed_mg_dl=val,
                            model_version="glucotwin_lgbm_v1"
                        )
            except Exception:
                pass

        return {
            "participant_id": self.participant_id,
            "timestamp": ts,
            "glucose_value_mg_dl": val,
            "source_type": "SIMULATED",
            "streamed_count": self.current_idx,
            "total_count": self.total_available,
            "forecast": forecast_res
        }

    def reset(self, initial_points: int = 8) -> None:
        """Resets the simulation to the beginning."""
        self.current_idx = min(initial_points, self.total_available)
        self.is_running = False
        self.last_forecast = None
