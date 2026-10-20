from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SUMMARY = ROOT / "diabetes_datasets" / "Shanghai_T2DM_Summary.xlsx"
CGM = ROOT / "data" / "processed" / "cgm_readings.csv"

summary = pd.read_excel(SUMMARY, sheet_name="T2DM")
cgm = pd.read_csv(CGM, usecols=["patient_id", "session_id"])

summary["Patient Number"] = summary["Patient Number"].astype(str).str.strip()
cgm["session_id"] = cgm["session_id"].astype(str).str.strip()

profile_ids = set(summary["Patient Number"])
session_ids = set(cgm["session_id"])
matched = profile_ids & session_ids

print("=== CLINICAL PROFILE MAPPING AUDIT ===")
print("Clinical summary rows:", len(summary))
print("Unique clinical profile IDs:", summary["Patient Number"].nunique())
print("Unique CGM sessions:", cgm["session_id"].nunique())
print("Exact matching IDs:", len(matched))
print("Clinical IDs without CGM session:", len(profile_ids - session_ids))
print("CGM sessions without clinical profile:", len(session_ids - profile_ids))

if profile_ids - session_ids:
    print("\nClinical IDs without CGM match (first 10):")
    print(sorted(profile_ids - session_ids)[:10])

if session_ids - profile_ids:
    print("\nCGM sessions without clinical match (first 10):")
    print(sorted(session_ids - profile_ids)[:10])

print("\n=== PROFILE FEATURE MISSINGNESS ===")
missing = summary.isna().sum()
print(missing[missing > 0].sort_values(ascending=False).to_string()
      if missing.any() else "No pandas-recognized missing values.")

print("\n=== REPEATED PATIENT PREFIXES ===")
summary["patient_prefix"] = summary["Patient Number"].str.split("_").str[0]
print("Unique summary patient prefixes:", summary["patient_prefix"].nunique())
print("Prefixes with multiple summary rows:",
      int((summary.groupby("patient_prefix").size() > 1).sum()))

print("\n=== DIET-RELATED CGM COLUMNS ===")
files = [
    p for p in (ROOT / "diabetes_datasets" / "Shanghai_T2DM").rglob("*")
    if p.is_file()
    and p.suffix.lower() in {".xlsx", ".xls"}
    and "__MACOSX" not in p.parts
]
print("Real CGM Excel files:", len(files))

if files:
    sample = pd.read_excel(files[0])
    diet_cols = [
        c for c in sample.columns
        if any(term in str(c).lower()
               for term in ["diet", "food", "carb", "meal", "饮食"])
    ]
    print("Sample file:", files[0].name)
    print("Diet-related columns:", diet_cols)
    for col in diet_cols:
        print(f"Non-empty values in {col!r}:",
              int(sample[col].notna().sum()))

print("\nDo not merge until the ID mapping has been reviewed.")
