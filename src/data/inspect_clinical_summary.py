from pathlib import Path
import pandas as pd

root = Path("diabetes_datasets")
files = list(root.rglob("*Shanghai*T2DM*Summary*.xlsx"))

if not files:
    files = [
        p for p in root.rglob("*.xlsx")
        if "summary" in p.name.lower()
    ]

if not files:
    print("No clinical summary workbook found.")
    print("Excel files found under diabetes_datasets:")
    for p in root.rglob("*.xlsx"):
        print(p)
    raise SystemExit(1)

for path in files:
    print("\n" + "=" * 80)
    print("WORKBOOK:", path)
    workbook = pd.ExcelFile(path)
    print("SHEETS:", workbook.sheet_names)

    for sheet in workbook.sheet_names:
        frame = pd.read_excel(path, sheet_name=sheet)
        print(f"\n--- SHEET: {sheet} ---")
        print("Rows:", len(frame))
        print("Columns:")
        for column in frame.columns:
            print(" -", repr(column))
        print("\nFirst 3 rows:")
        print(frame.head(3).to_string(index=False))
