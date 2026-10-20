from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

DATA = Path("data/processed/d1namo_15min.csv")
MODEL_DIR = Path("models")
OUT = Path("reports/d1namo_external_evaluation.csv")

df = pd.read_csv(DATA, parse_dates=["timestamp"])
df = df.sort_values(["participant_id", "timestamp"])

feature_cols = (
    [f"lag_{i}" for i in range(8)]
    + ["recent_mean", "recent_std", "recent_change"]
)

rows = []

for participant_id, group in df.groupby("participant_id", sort=True):
    group = group.sort_values("timestamp").reset_index(drop=True)
    times = group["timestamp"]
    glucose = group["glucose_value_mg_dl"].to_numpy(dtype=float)

    for horizon_minutes, steps in [(60, 4), (120, 8)]:
        for i in range(7, len(group) - steps):
            # Validate every 15-minute interval from oldest input
            # through the forecast target, inclusive.
            window_times = times.iloc[i - 7:i + steps + 1]
            interval_minutes = (
                window_times.diff().dropna().dt.total_seconds().to_numpy() / 60
            )

            if not np.allclose(interval_minutes, 15.0, atol=1e-6):
                continue

            history = glucose[i - 7:i + 1][::-1]
            row = {
                "participant_id": str(participant_id),
                "timestamp": times.iloc[i],
                "target_glucose": glucose[i + steps],
                "persistence_prediction": glucose[i],
                "horizon_minutes": horizon_minutes,
                "recent_mean": float(np.mean(history)),
                "recent_std": float(np.std(history)),
                "recent_change": float(history[0] - history[-1]),
            }
            for lag, value in enumerate(history):
                row[f"lag_{lag}"] = float(value)
            rows.append(row)

if not rows:
    raise SystemExit("No valid continuous forecast windows were found.")

windows = pd.DataFrame(rows)
results = []

for horizon in (60, 120):
    subset = windows[windows["horizon_minutes"] == horizon].copy()
    if subset.empty:
        print(f"No valid windows for {horizon} minutes.")
        continue

    artifact = joblib.load(
        MODEL_DIR / f"glucotwin_lgbm_{horizon}m.joblib"
    )
    model = artifact["model"]
    expected_features = artifact["feature_cols"]

    if expected_features != feature_cols:
        raise ValueError(
            f"Feature mismatch at {horizon} minutes: {expected_features}"
        )

    prediction = model.predict(subset[expected_features])
    actual = subset["target_glucose"].to_numpy()
    persistence = subset["persistence_prediction"].to_numpy()

    results.append({
        "horizon_minutes": horizon,
        "participants": subset["participant_id"].nunique(),
        "windows": len(subset),
        "model_mae": mean_absolute_error(actual, prediction),
        "model_rmse": np.sqrt(mean_squared_error(actual, prediction)),
        "persistence_mae": mean_absolute_error(actual, persistence),
        "persistence_rmse": np.sqrt(mean_squared_error(actual, persistence)),
        "mae_difference_model_minus_persistence":
            mean_absolute_error(actual, prediction)
            - mean_absolute_error(actual, persistence),
    })

OUT.parent.mkdir(parents=True, exist_ok=True)
pd.DataFrame(results).to_csv(OUT, index=False)

print("D1NAMO EXTERNAL EVALUATION")
print(pd.DataFrame(results).to_string(index=False))
print("\nResults saved to:", OUT)
print("Models were loaded for inference only; no retraining performed.")
