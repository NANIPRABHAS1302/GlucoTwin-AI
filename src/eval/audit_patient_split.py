from pathlib import Path
import pandas as pd
from sklearn.model_selection import train_test_split

root = Path(__file__).resolve().parents[2]
path = root / "data" / "processed" / "forecast_windows.csv"

if not path.exists():
    raise FileNotFoundError(f"Missing forecast windows: {path}")

df = pd.read_csv(path, dtype={"patient_id": str, "session_id": str})

required = {
    "patient_id", "session_id", "timestamp",
    "horizon_minutes", "target_glucose"
}
missing = required - set(df.columns)
if missing:
    raise ValueError(f"Missing required columns: {sorted(missing)}")

if df[["patient_id", "session_id"]].isna().any().any():
    raise ValueError("Missing patient or session identifiers detected.")

# Verify each session belongs to exactly one patient.
session_patient_counts = df.groupby("session_id")["patient_id"].nunique()
bad_sessions = session_patient_counts[session_patient_counts != 1]

patients = sorted(df["patient_id"].unique())
train_patients, test_patients = train_test_split(
    patients, test_size=0.20, random_state=42
)

train_patients = set(train_patients)
test_patients = set(test_patients)
overlap = train_patients & test_patients

print("=== PATIENT ISOLATION AUDIT ===")
print(f"Forecast windows: {len(df):,}")
print(f"Unique patients: {len(patients)}")
print(f"Training patients: {len(train_patients)}")
print(f"Testing patients: {len(test_patients)}")
print(f"Patients appearing in both splits: {len(overlap)}")
print(f"Sessions linked to multiple patients: {len(bad_sessions)}")

for horizon in sorted(df["horizon_minutes"].unique()):
    subset = df[df["horizon_minutes"] == horizon]
    train_rows = subset[subset["patient_id"].isin(train_patients)]
    test_rows = subset[subset["patient_id"].isin(test_patients)]
    print(
        f"{int(horizon)} min: "
        f"train={len(train_rows):,} windows, "
        f"test={len(test_rows):,} windows"
    )

assert not overlap, f"Patient leakage: {sorted(overlap)}"
assert bad_sessions.empty, "A session maps to multiple patients."
assert train_patients | test_patients == set(patients)
assert train_patients.isdisjoint(test_patients)

print("\nPASS: patient-level split is disjoint.")
