from pathlib import Path
import pandas as pd

root = Path("external_datasets/D1NAMO/raw")
data_dir = root / "D1NAMO-extracted-glucose-files"
metadata_path = root / "D1NAMO-metadata.csv"

metadata = pd.read_csv(metadata_path)
total_rows = 0
all_ids = set()

print("=" * 65)
print("GLUCOTWIN AI — D1NAMO DATA QUALITY AUDIT")
print("=" * 65)

for path in sorted(data_dir.glob("*.csv")):
    df = pd.read_csv(path)
    required = {"timestamp", "glucose_value_mg_dl"}

    if not required.issubset(df.columns):
        print(f"\n{path.name}: INVALID COLUMNS {list(df.columns)}")
        continue

    total_rows += len(df)
    original_rows = len(df)
    ts = pd.to_datetime(df["timestamp"], errors="coerce")
    glucose = pd.to_numeric(df["glucose_value_mg_dl"], errors="coerce")

    valid = ts.notna() & glucose.notna()
    duplicate_timestamps = int(ts[ts.notna()].duplicated().sum())
    valid_ts = ts[ts.notna()].sort_values()
    intervals = valid_ts.diff().dt.total_seconds().div(60).dropna()

    participant_id = path.stem
    all_ids.add(participant_id)

    print(f"\nParticipant: {participant_id}")
    print(f"  Rows: {original_rows}")
    print(f"  Missing/invalid timestamps: {int(ts.isna().sum())}")
    print(f"  Missing/invalid glucose: {int(glucose.isna().sum())}")
    print(f"  Duplicate timestamps: {duplicate_timestamps}")
    print(f"  Glucose range: {glucose.min():.2f} to {glucose.max():.2f} mg/dL"
          if glucose.notna().any() else "  Glucose range: unavailable")
    print(f"  Time range: {valid_ts.min()} to {valid_ts.max()}"
          if not valid_ts.empty else "  Time range: unavailable")
    print(f"  Median sampling interval: {intervals.median():.2f} minutes"
          if not intervals.empty else "  Median sampling interval: unavailable")
    print(f"  Outside 40–400 mg/dL: {int(((glucose < 40) | (glucose > 400)).sum())}")

metadata_ids = set(metadata["person_id"].dropna().astype(int).astype(str).str.zfill(3))
print("\n" + "=" * 65)
print(f"Total rows across files: {total_rows}")
print(f"Participant files: {len(all_ids)}")
print(f"Metadata records: {len(metadata)}")
print(f"File IDs missing from metadata: {sorted(all_ids - metadata_ids)}")
print(f"Metadata IDs missing files: {sorted(metadata_ids - all_ids)}")
print("=" * 65)
