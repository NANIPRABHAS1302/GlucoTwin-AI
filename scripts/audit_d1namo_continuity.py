import pandas as pd
from pathlib import Path

path = Path("data/processed/d1namo_15min.csv")
df = pd.read_csv(path, parse_dates=["timestamp"])
df = df.sort_values(["participant_id", "timestamp"])

reports = []

for pid, group in df.groupby("participant_id"):
    times = group["timestamp"].sort_values()
    gaps = times.diff().dropna().dt.total_seconds().div(60)

    reports.append({
        "participant_id": pid,
        "rows": len(group),
        "exact_15min_intervals": int((gaps == 15).sum()),
        "gaps_over_15min": int((gaps > 15).sum()),
        "unexpected_intervals": int((gaps < 15).sum()),
        "largest_gap_minutes": float(gaps.max()) if len(gaps) else 0,
        "start": times.min(),
        "end": times.max(),
    })

report = pd.DataFrame(reports)
print("D1NAMO TIMESTAMP CONTINUITY AUDIT")
print(report.to_string(index=False))
print("\nTOTALS")
print("Rows:", len(df))
print("Exact 15-minute intervals:", report["exact_15min_intervals"].sum())
print("Gaps over 15 minutes:", report["gaps_over_15min"].sum())
print("Unexpected intervals under 15 minutes:", report["unexpected_intervals"].sum())

out = Path("reports/d1namo_continuity_report.csv")
report.to_csv(out, index=False)
print("\nReport saved:", out)
