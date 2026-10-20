from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import GroupKFold

warnings.filterwarnings("ignore", category=UserWarning)

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "processed" / "forecast_windows.csv"
REPORT_DIR = ROOT / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

N_SPLITS = 5
N_BOOTSTRAP = 1000
SEED = 42

FEATURES = (
    [f"lag_{i}" for i in range(8)]
    + ["recent_mean", "recent_std", "recent_change"]
)

if not DATA_PATH.exists():
    raise FileNotFoundError(f"Missing file: {DATA_PATH}")

df = pd.read_csv(DATA_PATH)
df["patient_id"] = df["patient_id"].astype(str)

required = set(FEATURES + [
    "patient_id", "session_id", "timestamp",
    "horizon_minutes", "target_glucose"
])
missing = required - set(df.columns)
if missing:
    raise ValueError(f"Missing columns: {sorted(missing)}")

if df[list(required)].isna().any().any():
    raise ValueError("Missing values found in required evaluation columns.")

patients = df["patient_id"].nunique()
if patients < N_SPLITS:
    raise ValueError(f"Need at least {N_SPLITS} unique patients.")

print("=== GROUPED CROSS-VALIDATION ===")
print(f"Forecast windows: {len(df):,}")
print(f"Unique patients: {patients}")
print(f"Folds: {N_SPLITS}")
print("Features: CGM history only")
print("Existing model files will not be changed.")

oof_frames = []
fold_rows = []

for horizon in (60, 120):
    part = df[df["horizon_minutes"] == horizon].copy()
    part = part.reset_index(drop=True)

    X = part[FEATURES]
    y = part["target_glucose"].to_numpy(dtype=float)
    groups = part["patient_id"].to_numpy()
    baseline = part["lag_0"].to_numpy(dtype=float)

    splitter = GroupKFold(n_splits=N_SPLITS)
    predictions = np.full(len(part), np.nan)
    fold_ids = np.full(len(part), -1, dtype=int)

    for fold, (train_idx, test_idx) in enumerate(
        splitter.split(X, y, groups), start=1
    ):
        train_patients = set(groups[train_idx])
        test_patients = set(groups[test_idx])
        assert train_patients.isdisjoint(test_patients)

        model = LGBMRegressor(
            objective="regression",
            n_estimators=300,
            learning_rate=0.03,
            num_leaves=15,
            max_depth=-1,
            min_child_samples=30,
            reg_lambda=1.0,
            random_state=SEED,
            verbosity=-1,
            n_jobs=-1,
        )
        model.fit(X.iloc[train_idx], y[train_idx])
        predictions[test_idx] = model.predict(X.iloc[test_idx])
        fold_ids[test_idx] = fold

        fold_rows.append({
            "horizon_minutes": horizon,
            "fold": fold,
            "train_patients": len(train_patients),
            "test_patients": len(test_patients),
            "train_windows": len(train_idx),
            "test_windows": len(test_idx),
            "model_MAE": mean_absolute_error(
                y[test_idx], predictions[test_idx]
            ),
            "model_RMSE": np.sqrt(mean_squared_error(
                y[test_idx], predictions[test_idx]
            )),
            "persistence_MAE": mean_absolute_error(
                y[test_idx], baseline[test_idx]
            ),
            "persistence_RMSE": np.sqrt(mean_squared_error(
                y[test_idx], baseline[test_idx]
            )),
        })

        print(
            f"{horizon} min | fold {fold}/{N_SPLITS} | "
            f"train patients={len(train_patients)} | "
            f"test patients={len(test_patients)}"
        )

    assert np.isfinite(predictions).all(), "Some windows lack OOF predictions."
    assert (fold_ids > 0).all(), "Some windows lack a fold assignment."

    part["fold"] = fold_ids
    part["prediction"] = predictions
    part["persistence_prediction"] = baseline
    oof_frames.append(part[[
        "patient_id", "session_id", "timestamp",
        "horizon_minutes", "target_glucose",
        "prediction", "persistence_prediction", "fold"
    ]])

oof = pd.concat(oof_frames, ignore_index=True)
oof_path = REPORT_DIR / "grouped_cv_oof_predictions.csv"
oof.to_csv(oof_path, index=False)

fold_df = pd.DataFrame(fold_rows)
fold_path = REPORT_DIR / "grouped_cv_fold_metrics.csv"
fold_df.to_csv(fold_path, index=False)

# Paired cluster bootstrap: resample patients, retaining all their windows.
# Negative model-minus-baseline differences favor LightGBM.
rng = np.random.default_rng(SEED)
summary_rows = []

for horizon in (60, 120):
    part = oof[oof["horizon_minutes"] == horizon].copy()
    y = part["target_glucose"].to_numpy(dtype=float)
    pred = part["prediction"].to_numpy(dtype=float)
    base = part["persistence_prediction"].to_numpy(dtype=float)

    model_mae = mean_absolute_error(y, pred)
    model_rmse = np.sqrt(mean_squared_error(y, pred))
    base_mae = mean_absolute_error(y, base)
    base_rmse = np.sqrt(mean_squared_error(y, base))

    # Aggregate errors by patient before resampling patients.
    err = pd.DataFrame({
        "patient_id": part["patient_id"].to_numpy(),
        "n": np.ones(len(part), dtype=np.int64),
        "model_abs": np.abs(y - pred),
        "base_abs": np.abs(y - base),
        "model_sq": (y - pred) ** 2,
        "base_sq": (y - base) ** 2,
    }).groupby("patient_id").sum()

    n_patients = len(err)
    counts = err["n"].to_numpy(dtype=float)
    model_abs = err["model_abs"].to_numpy(dtype=float)
    base_abs = err["base_abs"].to_numpy(dtype=float)
    model_sq = err["model_sq"].to_numpy(dtype=float)
    base_sq = err["base_sq"].to_numpy(dtype=float)

    boot_mae_diff = np.empty(N_BOOTSTRAP)
    boot_rmse_diff = np.empty(N_BOOTSTRAP)

    for b in range(N_BOOTSTRAP):
        sampled = rng.integers(0, n_patients, size=n_patients)
        total_n = counts[sampled].sum()

        boot_mae_diff[b] = (
            model_abs[sampled].sum() - base_abs[sampled].sum()
        ) / total_n

        boot_rmse_diff[b] = (
            np.sqrt(model_sq[sampled].sum() / total_n)
            - np.sqrt(base_sq[sampled].sum() / total_n)
        )

    mae_ci = np.percentile(boot_mae_diff, [2.5, 97.5])
    rmse_ci = np.percentile(boot_rmse_diff, [2.5, 97.5])

    summary_rows.append({
        "horizon_minutes": horizon,
        "patients": n_patients,
        "windows": len(part),
        "CV_LightGBM_MAE": model_mae,
        "CV_LightGBM_RMSE": model_rmse,
        "CV_persistence_MAE": base_mae,
        "CV_persistence_RMSE": base_rmse,
        "MAE_difference_model_minus_baseline": model_mae - base_mae,
        "MAE_diff_CI95_low": mae_ci[0],
        "MAE_diff_CI95_high": mae_ci[1],
        "RMSE_difference_model_minus_baseline": model_rmse - base_rmse,
        "RMSE_diff_CI95_low": rmse_ci[0],
        "RMSE_diff_CI95_high": rmse_ci[1],
        "bootstrap_replicates": N_BOOTSTRAP,
    })

summary = pd.DataFrame(summary_rows)
summary_path = REPORT_DIR / "grouped_cv_summary.csv"
summary.to_csv(summary_path, index=False)

print("\n=== FIVE-FOLD OOF RESULTS (mg/dL) ===")
print(summary.round(3).to_string(index=False))

print("\n=== FOLD RESULTS (mg/dL) ===")
print(fold_df.round(3).to_string(index=False))

print("\nSaved reports:")
print("reports/grouped_cv_summary.csv")
print("reports/grouped_cv_fold_metrics.csv")
print("reports/grouped_cv_oof_predictions.csv")
print("\nInterpretation:")
print("- Negative model-minus-baseline differences favor LightGBM.")
print("- If a 95% bootstrap interval crosses zero, the difference is uncertain.")
print("- Intervals describe patient-level resampling uncertainty, not clinical safety.")
print("- These results evaluate CGM-only; fusion still needs its own grouped CV.")
