
from pathlib import Path
import time

import pandas as pd
import requests


# Recover Mexico inflation series from World Bank API without modifying original raw files
ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = ROOT / "data" / "raw" / "world_bank"
RECOVERY_DIR = RAW_DIR / "mexico_recovery"
REPORT_DIR = ROOT / "reports" / "world_bank_validation"

OUTPUT_FILE = RECOVERY_DIR / "mexico_inflation.csv"
SUMMARY_FILE = REPORT_DIR / "mexico_recovery_summary.csv"

COUNTRY_CODE = "MEX"
INDICATOR_CODE = "FP.CPI.TOTL.ZG"
INDICATOR_NAME = "inflation"

START_YEAR = 2010
END_YEAR = 2025

SOURCE_FILE = RAW_DIR / "inflation.csv"

print("=" * 65)
print("NEXUS360 — MEXICO INFLATION RECOVERY RETRY")
print("=" * 65)

# Preserve the existing source column names.
existing_columns = pd.read_csv(
    SOURCE_FILE,
    nrows=0
).columns.tolist()

if existing_columns[:3] != ["country_name", "iso3", "year"]:
    raise ValueError(
        f"Unexpected source columns: {existing_columns}"
    )

indicator_column = existing_columns[3]

url = (
    f"https://api.worldbank.org/v2/country/{COUNTRY_CODE}"
    f"/indicator/{INDICATOR_CODE}"
)

params = {
    "date": f"{START_YEAR}:{END_YEAR}",
    "format": "json",
    "per_page": 1000,
}

session = requests.Session()
session.headers.update({
    "User-Agent": "Nexus360-Data-Acquisition/1.0"
})

payload = None

# Retry only this indicator with exponential backoff
for attempt in range(1, 5):
    try:
        print(f"\nAttempt {attempt}/4")

        response = session.get(
            url,
            params=params,
            timeout=(20, 120)
        )

        response.raise_for_status()
        payload = response.json()

        if (
            not isinstance(payload, list)
            or len(payload) < 2
        ):
            raise ValueError(
                "Unexpected World Bank API response."
            )

        print("API request successful.")
        break

    except Exception as error:
        print(f"Request failed: {error}")

        if attempt < 4:
            wait_seconds = attempt * 10
            print(f"Retrying in {wait_seconds} seconds...")
            time.sleep(wait_seconds)

if payload is None:
    raise RuntimeError(
        "Inflation recovery failed after four attempts. "
        "Existing recovery files were not modified."
    )

records = payload[1] or []

# Parse API records into the same schema as the raw inflation CSV
rows = []

for record in records:
    country = record.get("country") or {}

    rows.append({
        "country_name": str({
            "id": country.get("id", ""),
            "value": country.get("value", "Mexico")
        }),
        "iso3": record.get("countryiso3code") or COUNTRY_CODE,
        "year": int(record["date"]),
        indicator_column: record.get("value"),
    })

df = pd.DataFrame(rows, columns=existing_columns)

if not df.empty:
    df = df.sort_values("year").reset_index(drop=True)

expected_years = set(range(START_YEAR, END_YEAR + 1))

returned_years = set(
    pd.to_numeric(df["year"], errors="coerce")
    .dropna()
    .astype(int)
)

missing_years = sorted(expected_years - returned_years)

available_values = int(df[indicator_column].notna().sum())
missing_values = int(df[indicator_column].isna().sum())

# Save the recovered inflation data.
df.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

# Update the existing recovery summary without changing the other four indicator results
if SUMMARY_FILE.exists():
    summary = pd.read_csv(SUMMARY_FILE)
else:
    summary = pd.DataFrame()

new_result = {
    "Indicator": INDICATOR_NAME,
    "Indicator_Code": INDICATOR_CODE,
    "API_Records": len(df),
    "Available_Values": available_values,
    "Missing_Values": missing_values,
    "Returned_Years": ", ".join(
        map(str, sorted(returned_years))
    ),
    "Years_Without_Records": ", ".join(
        map(str, missing_years)
    ),
    "API_Total_Pages": payload[0].get("pages"),
    "Output_File": str(OUTPUT_FILE.relative_to(ROOT)),
    "Status": "SUCCESS",
}

if not summary.empty and "Indicator" in summary.columns:
    summary = summary[
        summary["Indicator"] != INDICATOR_NAME
    ]

summary = pd.concat(
    [summary, pd.DataFrame([new_result])],
    ignore_index=True
)

summary.to_csv(
    SUMMARY_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\n" + "=" * 65)
print("MEXICO INFLATION RECOVERY RESULT")
print("=" * 65)

print(f"API records: {len(df)}")
print(f"Available values: {available_values}")
print(f"Missing values: {missing_values}")
print(f"Returned years: {sorted(returned_years)}")
print(f"Years without records: {missing_years}")

print(f"\nSaved data: {OUTPUT_FILE}")
print(f"Updated summary: {SUMMARY_FILE}")

print("\nRecovery summary:")
print(
    summary[
        [
            "Indicator",
            "API_Records",
            "Available_Values",
            "Missing_Values",
            "Status",
        ]
    ].to_string(index=False)
)

print("\nExisting original raw files were not modified.")
print("=" * 65)
