from pathlib import Path
import warnings

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "processed"
SUMMARY_PATH = ROOT / "diabetes_datasets" / "Shanghai_T2DM_Summary.xlsx"
SOURCE_DIR = ROOT / "diabetes_datasets" / "Shanghai_T2DM"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"

MODEL_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

# 1. Load the already-processed CGM readings.
df = pd.read_csv(DATA_DIR / "cgm_readings.csv",
                 parse_dates=["timestamp"])
df["patient_id"] = df["patient_id"].astype(str)
df["session_id"] = df["session_id"].astype(str)

# 2. Load clinical profiles and verify exact session-ID mapping.
profiles = pd.read_excel(SUMMARY_PATH, sheet_name="T2DM")
profiles["Patient Number"] = (
    profiles["Patient Number"].astype(str).str.strip()
)

if profiles["Patient Number"].duplicated().any():
    raise ValueError("Duplicate clinical profile IDs detected.")

session_ids = set(df["session_id"])
profile_ids = set(profiles["Patient Number"])

if session_ids != profile_ids:
    raise ValueError(
        f"Profile mapping mismatch: "
        f"{len(session_ids & profile_ids)} matched, "
        f"{len(session_ids - profile_ids)} sessions unmatched, "
        f"{len(profile_ids - session_ids)} profiles unmatched."
    )

# Exclude identifiers and the outcome-adjacent historical hypoglycemia label.
# Its timing is unclear, so do not use it as a predictor.
excluded = {"Patient Number", "Hypoglycemia (yes/no)"}
static_cols = [c for c in profiles.columns if c not in excluded]

# Classify profile features using observed values; do not invent columns.
numeric_static, categorical_static = [], []
for col in static_cols:
    s = profiles[col]
    text = s.astype("string").str.strip()
    valid = s.notna() & ~text.str.lower().isin(
        ["", "none", "nan", "null", "n/a", "na"]
    )
    converted = pd.to_numeric(s, errors="coerce")

    if valid.any() and converted[valid].notna().mean() >= 0.80:
        profiles[col] = converted
        numeric_static.append(col)
    else:
        profiles[col] = text.replace(
            {"": np.nan, "none": np.nan, "nan": np.nan,
             "null": np.nan, "n/a": np.nan, "na": np.nan}
        ).astype(object)
        profiles.loc[profiles[col].isna(), col] = np.nan
        categorical_static.append(col)

profile_lookup = profiles.set_index("Patient Number")

# 3. Extract only whether a non-empty dietary entry was recorded.
# This is a logging indicator, not a validated meal or carbohydrate measure.
diet_frames = []
for path in sorted(SOURCE_DIR.rglob("*")):
    if (not path.is_file()
        or path.suffix.lower() not in {".xlsx", ".xls"}
        or "__MACOSX" in path.parts
        or path.name.startswith("~$")):
        continue

    raw = pd.read_excel(path)
    if "Date" not in raw.columns:
        continue

    diet_cols = [
        c for c in ["Dietary intake", "饮食"] if c in raw.columns
    ]
    if not diet_cols:
        continue

    times = pd.to_datetime(raw["Date"], errors="coerce")
    logged = pd.Series(False, index=raw.index)

    for col in diet_cols:
        text = raw[col].astype("string").str.strip()
        present = raw[col].notna() & ~text.str.lower().isin(
            ["", "none", "nan", "null", "n/a", "na", "无", "无记录"]
        )
        logged |= present

    part = pd.DataFrame({
        "session_id": path.stem,
        "timestamp": times,
        "diet_entry_logged": logged.astype(int),
    }).dropna(subset=["timestamp"])
    diet_frames.append(part)

if diet_frames:
    diet = pd.concat(diet_frames, ignore_index=True)
    diet = diet.groupby(
        ["session_id", "timestamp"], as_index=False
    )["diet_entry_logged"].max()
    df = df.merge(
        diet, on=["session_id", "timestamp"], how="left",
        validate="one_to_one"
    )
else:
    df["diet_entry_logged"] = 0

df["diet_entry_logged"] = (
    df["diet_entry_logged"].fillna(0).astype(int)
)

print("=== DATA AUDIT ===")
print("CGM readings:", len(df))
print("Matched clinical sessions:", len(profile_ids))
print("Clinical numeric features:", len(numeric_static))
print("Clinical categorical features:", len(categorical_static))
print("Readings with a dietary entry:", int(df["diet_entry_logged"].sum()))
print("Sessions with any dietary entry:",
      int(df.groupby("session_id")["diet_entry_logged"].max().sum()))

# 4. Build valid forecast windows within each session.
dynamic_cols = (
    [f"lag_{i}" for i in range(8)]
    + ["recent_mean", "recent_std", "recent_change"]
)
diet_cols = [
    "diet_entry_at_current_time",
    "diet_entry_recent_60m",
    "diet_entry_recent_120m",
]

windows = []
for (patient, session), g in df.groupby(
    ["patient_id", "session_id"], sort=False
):
    g = g.sort_values("timestamp").reset_index(drop=True)
    times = g["timestamp"].to_numpy()
    glucose = g["glucose_mg_dl"].to_numpy(dtype=float)
    logged = g["diet_entry_logged"].to_numpy(dtype=int)

    profile = profile_lookup.loc[session].to_dict()

    for horizon_steps in (4, 8):
        for i in range(7, len(g) - horizon_steps):
            start, end = i - 7, i + horizon_steps
            minutes = np.diff(times[start:end + 1]) / np.timedelta64(1, "m")

            if not np.all((minutes >= 13) & (minutes <= 17)):
                continue

            history = glucose[i - 7:i + 1][::-1]
            row = {
                "patient_id": patient,
                "session_id": session,
                "horizon_minutes": horizon_steps * 15,
                "target_glucose": glucose[i + horizon_steps],
                "recent_mean": float(history.mean()),
                "recent_std": float(history.std()),
                "recent_change": float(history[0] - history[-1]),
                "diet_entry_at_current_time": int(logged[i]),
                "diet_entry_recent_60m": int(logged[i - 3:i + 1].max()),
                "diet_entry_recent_120m": int(logged[i - 7:i + 1].max()),
            }

            for lag, value in enumerate(history):
                row[f"lag_{lag}"] = float(value)

            row.update(profile)
            windows.append(row)

w = pd.DataFrame(windows)
if w.empty:
    raise RuntimeError("No valid forecast windows were generated.")

# Same patient-wise split for all feature sets and both horizons.
patients = sorted(w["patient_id"].unique())
train_ids, test_ids = train_test_split(
    patients, test_size=0.20, random_state=42
)
train_ids, test_ids = set(train_ids), set(test_ids)

print("\nTraining patients:", len(train_ids))
print("Testing patients:", len(test_ids))
assert train_ids.isdisjoint(test_ids)

feature_sets = {
    "CGM_only": dynamic_cols,
    "CGM_plus_static": dynamic_cols + static_cols,
    "CGM_static_plus_diet_logs": dynamic_cols + static_cols + diet_cols,
}

numeric_base = dynamic_cols + diet_cols + numeric_static

results = []

for horizon in (60, 120):
    part = w[w["horizon_minutes"] == horizon]
    train = part[part["patient_id"].isin(train_ids)]
    test = part[part["patient_id"].isin(test_ids)]

    baseline = test["lag_0"].to_numpy()
    baseline_mae = mean_absolute_error(test["target_glucose"], baseline)
    baseline_rmse = np.sqrt(
        mean_squared_error(test["target_glucose"], baseline)
    )

    for name, features in feature_sets.items():
        numeric_cols = [c for c in features if c in numeric_base]
        categorical_cols = [
            c for c in features if c in categorical_static
        ]

        transformers = []
        if numeric_cols:
            transformers.append((
                "numeric",
                SimpleImputer(strategy="median"),
                numeric_cols
            ))
        if categorical_cols:
            cat_pipeline = Pipeline([
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("onehot", OneHotEncoder(handle_unknown="ignore")),
            ])
            transformers.append((
                "categorical", cat_pipeline, categorical_cols
            ))

        preprocess = ColumnTransformer(transformers)
        model = Pipeline([
            ("preprocess", preprocess),
            ("model", LGBMRegressor(
                objective="regression",
                n_estimators=300,
                learning_rate=0.03,
                num_leaves=15,
                min_child_samples=30,
                reg_lambda=1.0,
                random_state=42,
                verbosity=-1,
                n_jobs=-1,
            )),
        ])

        model.fit(train[features], train["target_glucose"])
        pred = model.predict(test[features])

        mae = mean_absolute_error(test["target_glucose"], pred)
        rmse = np.sqrt(mean_squared_error(test["target_glucose"], pred))

        results.append({
            "feature_set": name,
            "horizon_minutes": horizon,
            "train_patients": train["patient_id"].nunique(),
            "test_patients": test["patient_id"].nunique(),
            "train_windows": len(train),
            "test_windows": len(test),
            "baseline_MAE": baseline_mae,
            "model_MAE": mae,
            "MAE_improvement_pct": 100 * (baseline_mae - mae) / baseline_mae,
            "baseline_RMSE": baseline_rmse,
            "model_RMSE": rmse,
            "RMSE_improvement_pct": 100 * (baseline_rmse - rmse) / baseline_rmse,
        })

        artifact_name = f"ablation_{name}_{horizon}m.joblib"
        joblib.dump({
            "model": model,
            "feature_cols": features,
            "horizon_minutes": horizon,
            "feature_set": name,
        }, MODEL_DIR / artifact_name)

result_df = pd.DataFrame(results)
result_df.to_csv(REPORT_DIR / "ablation_metrics.csv", index=False)

print("\n=== ABLATION RESULTS (mg/dL) ===")
print(result_df.round(3).to_string(index=False))
print("\nSaved: reports/ablation_metrics.csv")
print("New ablation models saved under models/")
print("Diet features indicate logged entries only, not meal quantities.")
print("Clinical measurement timing is unknown; interpret static-feature gains cautiously.")
print("All results are retrospective, not clinical validation.")
