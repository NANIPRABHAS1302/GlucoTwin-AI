from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "diabetes_datasets" / "Shanghai_T2DM"
OUTPUT = ROOT / "data" / "processed" / "cgm_readings.csv"
REPORT = ROOT / "reports" / "cgm_quality_report.csv"

records = []
quality = []

files = sorted(
    p for p in SOURCE.rglob("*")
    if p.is_file() and p.suffix.lower() in {".xlsx", ".xls"}
)

if not files:
    raise SystemExit(f"No Excel files found in {SOURCE}")

for file in files:
    try:
        df = pd.read_excel(file)

        date_col = next(
            (c for c in df.columns if str(c).strip().lower() == "date"),
            None,
        )
        cgm_col = next(
            (c for c in df.columns if "cgm" in str(c).lower()),
            None,
        )

        if date_col is None or cgm_col is None:
            quality.append({
                "file": file.name,
                "status": "Missing Date/CGM column",
            })
            continue

        timestamps = pd.to_datetime(df[date_col], errors="coerce")
        glucose = pd.to_numeric(df[cgm_col], errors="coerce")

        valid = timestamps.notna() & glucose.notna()
        clean = pd.DataFrame({
            "timestamp": timestamps[valid],
            "glucose_mg_dl": glucose[valid],
        }).sort_values("timestamp")

        # Filename convention: 2001_0_... and 2001_1_...
        # are treated as sessions for patient 2001.
        patient_id = file.stem.split("_")[0]

        duplicate_count = int(clean["timestamp"].duplicated().sum())
        clean = clean.drop_duplicates("timestamp", keep="first")

        intervals = (
            clean["timestamp"].diff().dt.total_seconds().div(60).dropna()
        )

        quality.append({
            "file": file.name,
            "patient_id": patient_id,
            "status": "OK",
            "source_rows": len(df),
            "valid_cgm_rows": int(valid.sum()),
            "dropped_rows": int((~valid).sum()),
            "duplicate_timestamps": duplicate_count,
            "retained_rows": len(clean),
            "first_timestamp": (
                str(clean["timestamp"].min()) if len(clean) else None
            ),
            "last_timestamp": (
                str(clean["timestamp"].max()) if len(clean) else None
            ),
            "median_interval_minutes": (
                float(intervals.median()) if len(intervals) > 0 else None
            ),
            "gaps_over_22_5_minutes": int((intervals > 22.5).sum()),
            "gaps_over_60_minutes": int((intervals > 60).sum()),
            "invalid_or_missing_glucose_or_time": int((~valid).sum()),
        })

        clean["patient_id"] = patient_id
        clean["session_id"] = file.stem
        clean["source_file"] = file.name
        records.append(clean)

    except Exception as exc:
        quality.append({
            "file": file.name,
            "status": f"ERROR: {type(exc).__name__}: {exc}",
        })

if not records:
    raise SystemExit("No usable CGM readings were produced.")

combined = pd.concat(records, ignore_index=True)
combined = combined.sort_values(
    ["patient_id", "timestamp", "session_id"]
).reset_index(drop=True)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
REPORT.parent.mkdir(parents=True, exist_ok=True)

combined.to_csv(OUTPUT, index=False)
pd.DataFrame(quality).to_csv(REPORT, index=False)

print("=== PREPROCESSING COMPLETE ===")
print("Input files:", len(files))
print("Files with OK status:",
      sum(r.get("status") == "OK" for r in quality))
print("Files with errors:",
      sum(str(r.get("status", "")).startswith("ERROR") for r in quality))
print("Usable readings:", len(combined))
print("Unique filename-derived patient IDs:",
      combined["patient_id"].nunique())
print("Timestamp range:",
      combined["timestamp"].min(), "to", combined["timestamp"].max())
print("Overall missing values:")
print(combined.isna().sum().to_string())
print("Quality report:", REPORT)
print("Processed data:", OUTPUT)
print("\nNote: filename-derived patient IDs must be verified against "
      "the dataset documentation before final evaluation.")
