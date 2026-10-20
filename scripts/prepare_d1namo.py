from pathlib import Path
import pandas as pd

source = Path("external_datasets/D1NAMO/raw/D1NAMO-extracted-glucose-files")
output = Path("data/processed/d1namo_15min.csv")
report_path = Path("reports/d1namo_resampling_report.csv")

output.parent.mkdir(parents=True, exist_ok=True)
report_path.parent.mkdir(parents=True, exist_ok=True)

all_frames = []
reports = []

for path in sorted(source.glob("*.csv")):
    df = pd.read_csv(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["glucose_value_mg_dl"] = pd.to_numeric(
        df["glucose_value_mg_dl"], errors="coerce"
    )
    df = df.dropna(subset=["timestamp", "glucose_value_mg_dl"])
    df = df.sort_values("timestamp")

    if df.empty:
        reports.append({
            "participant_id": path.stem,
            "raw_readings": 0,
            "resampled_readings": 0,
            "intervals_with_multiple_readings": 0,
            "status": "NO_VALID_READINGS",
        })
        continue

    # Keep each participant separate and anchor bins to their own first reading.
    series = df.set_index("timestamp")["glucose_value_mg_dl"]
    grouped = series.resample("15min", origin="start", label="left", closed="left")

    resampled = grouped.mean().dropna().rename("glucose_value_mg_dl").reset_index()
    counts = grouped.count().rename("source_reading_count").reset_index()

    resampled = resampled.merge(counts, on="timestamp", how="left")
    resampled["participant_id"] = path.stem
    resampled = resampled[
        ["participant_id", "timestamp", "glucose_value_mg_dl", "source_reading_count"]
    ]

    all_frames.append(resampled)
    reports.append({
        "participant_id": path.stem,
        "raw_readings": len(df),
        "resampled_readings": len(resampled),
        "intervals_with_multiple_readings": int(
            (resampled["source_reading_count"] > 1).sum()
        ),
        "status": "OK",
    })

if not all_frames:
    raise SystemExit("No valid participant data found.")

result = pd.concat(all_frames, ignore_index=True)
result = result.sort_values(["participant_id", "timestamp"])
result.to_csv(output, index=False)
pd.DataFrame(reports).to_csv(report_path, index=False)

print("D1NAMO resampling completed.")
print("Output:", output)
print("Report:", report_path)
print("Raw readings:", sum(r["raw_readings"] for r in reports))
print("15-minute summaries:", len(result))
print("Participants:", result["participant_id"].nunique())
print("Output columns:", list(result.columns))
print("\nPer-participant report:")
print(pd.DataFrame(reports).to_string(index=False))
