from pathlib import Path
import warnings

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import train_test_split

warnings.filterwarnings("ignore", category=UserWarning)

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "processed" / "cgm_readings.csv"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_PATH, parse_dates=["timestamp"])
df = df.dropna(subset=[
    "timestamp", "glucose_mg_dl", "patient_id", "session_id"
])
df = df.sort_values(
    ["patient_id", "session_id", "timestamp"]
).reset_index(drop=True)

# Split by patient, never by individual reading.
patient_ids = sorted(df["patient_id"].astype(str).unique())
train_patients, test_patients = train_test_split(
    patient_ids, test_size=0.20, random_state=42
)
train_patients = set(train_patients)
test_patients = set(test_patients)

print(f"Loaded readings: {len(df):,}")
print(f"Patients: {len(patient_ids)}")
print(f"Training patients: {len(train_patients)}")
print(f"Testing patients: {len(test_patients)}")

# Build windows within each session only. Every interval from the
# oldest input through the forecast target must be 13-17 minutes.
# This prevents windows from crossing large data gaps.
all_rows = []
for (patient_id, session_id), group in df.groupby(
    ["patient_id", "session_id"], sort=False
):
    group = group.sort_values("timestamp")
    times = group["timestamp"].to_numpy()
    glucose = group["glucose_mg_dl"].to_numpy(dtype=float)

    for horizon_steps in (4, 8):  # 60 and 120 minutes at 15-min cadence
        for i in range(7, len(group) - horizon_steps):
            start = i - 7
            end = i + horizon_steps

            intervals = np.diff(times[start:end + 1])
            minutes = intervals / np.timedelta64(1, "m")
            if not np.all((minutes >= 13) & (minutes <= 17)):
                continue

            # lag_0 is the latest observed glucose; lag_7 is oldest.
            history = glucose[i - 7:i + 1][::-1]
            row = {
                "patient_id": str(patient_id),
                "session_id": str(session_id),
                "timestamp": times[i],
                "horizon_minutes": horizon_steps * 15,
                "target_glucose": glucose[i + horizon_steps],
                "recent_mean": float(np.mean(history)),
                "recent_std": float(np.std(history)),
                "recent_change": float(history[0] - history[-1]),
            }
            for lag, value in enumerate(history):
                row[f"lag_{lag}"] = float(value)
            all_rows.append(row)

windows = pd.DataFrame(all_rows)
if windows.empty:
    raise RuntimeError(
        "No valid forecast windows found. Check timestamp intervals."
    )

windows.to_csv(
    ROOT / "data" / "processed" / "forecast_windows.csv",
    index=False
)

feature_cols = (
    [f"lag_{i}" for i in range(8)]
    + ["recent_mean", "recent_std", "recent_change"]
)

metrics = []
for horizon in (60, 120):
    subset = windows[windows["horizon_minutes"] == horizon].copy()
    train = subset[subset["patient_id"].isin(train_patients)]
    test = subset[subset["patient_id"].isin(test_patients)]

    if train.empty or test.empty:
        raise RuntimeError(f"Empty train/test set for {horizon}-minute horizon.")

    X_train = train[feature_cols]
    y_train = train["target_glucose"]
    X_test = test[feature_cols]
    y_test = test["target_glucose"]

    # Simple reference: future glucose equals current glucose.
    persistence = test["lag_0"].to_numpy()

    model = LGBMRegressor(
        objective="regression",
        n_estimators=300,
        learning_rate=0.03,
        num_leaves=15,
        max_depth=-1,
        min_child_samples=30,
        reg_lambda=1.0,
        random_state=42,
        verbosity=-1,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)
    prediction = model.predict(X_test)

    baseline_mae = mean_absolute_error(y_test, persistence)
    baseline_rmse = np.sqrt(mean_squared_error(y_test, persistence))
    model_mae = mean_absolute_error(y_test, prediction)
    model_rmse = np.sqrt(mean_squared_error(y_test, prediction))

    metrics.append({
        "horizon_minutes": horizon,
        "train_windows": len(train),
        "test_windows": len(test),
        "train_patients": train["patient_id"].nunique(),
        "test_patients": test["patient_id"].nunique(),
        "persistence_MAE": baseline_mae,
        "persistence_RMSE": baseline_rmse,
        "lightgbm_MAE": model_mae,
        "lightgbm_RMSE": model_rmse,
    })

    joblib.dump(
        {"model": model, "feature_cols": feature_cols,
         "horizon_minutes": horizon},
        MODEL_DIR / f"glucotwin_lgbm_{horizon}m.joblib"
    )

results = pd.DataFrame(metrics)
results.to_csv(REPORT_DIR / "forecast_metrics.csv", index=False)

print("\n=== FORECAST WINDOW SUMMARY ===")
print(windows.groupby("horizon_minutes").agg(
    windows=("target_glucose", "size"),
    patients=("patient_id", "nunique"),
).to_string())

print("\n=== HELD-OUT PATIENT RESULTS (mg/dL) ===")
print(results.round(3).to_string(index=False))

print("\nSaved forecast windows: data/processed/forecast_windows.csv")
print("Saved metrics: reports/forecast_metrics.csv")
print("Saved models: models/glucotwin_lgbm_60m.joblib and 120m.joblib")
print("\nReminder: these are retrospective research results, not clinical validation.")
