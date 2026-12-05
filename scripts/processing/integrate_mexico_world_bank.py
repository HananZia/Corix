
from pathlib import Path
from datetime import datetime
import shutil

import pandas as pd


# ============================================================
# NEXUS360 — INTEGRATE MEXICO INTO WORLD BANK RAW DATA
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = ROOT / "data" / "raw" / "world_bank"
RECOVERY_DIR = RAW_DIR / "mexico_recovery"
BACKUP_DIR = RAW_DIR / "backups"
REPORT_DIR = ROOT / "reports" / "world_bank_validation"

BACKUP_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

INDICATORS = [
    "water_stress",
    "average_precipitation",
    "gdp_current_usd",
    "inflation",
    "population",
]

EXPECTED_COUNTRY = "MEX"
EXPECTED_YEARS = set(range(2010, 2026))

print("=" * 70)
print("NEXUS360 — WORLD BANK MEXICO INTEGRATION")
print("=" * 70)

# Prepare every merged dataset before modifying original files.
prepared = {}
report_rows = []

for indicator in INDICATORS:

    print(f"\nProcessing: {indicator}")

    original_file = RAW_DIR / f"{indicator}.csv"
    recovery_file = RECOVERY_DIR / f"mexico_{indicator}.csv"

    if not original_file.exists():
        raise FileNotFoundError(original_file)

    if not recovery_file.exists():
        raise FileNotFoundError(recovery_file)

    original = pd.read_csv(original_file)
    recovery = pd.read_csv(recovery_file)

    if list(original.columns) != list(recovery.columns):
        raise ValueError(
            f"Column mismatch for {indicator}.\n"
            f"Original: {list(original.columns)}\n"
            f"Recovery: {list(recovery.columns)}"
        )

    required_columns = ["country_name", "iso3", "year"]

    if original.columns[:3].tolist() != required_columns:
        raise ValueError(
            f"Unexpected column structure in {original_file}"
        )

    value_column = original.columns[3]

    # Verify recovered records belong to Mexico.
    recovery["iso3"] = recovery["iso3"].astype(str).str.strip()
    recovery["year"] = pd.to_numeric(
        recovery["year"], errors="raise"
    ).astype(int)

    if not (recovery["iso3"] == EXPECTED_COUNTRY).all():
        raise ValueError(
            f"Non-MEX country found in {recovery_file}"
        )

    if recovery["year"].duplicated().any():
        raise ValueError(
            f"Duplicate years found in {recovery_file}"
        )

    recovered_years = set(recovery["year"])

    if recovered_years != EXPECTED_YEARS:
        raise ValueError(
            f"{indicator}: expected 2010–2025, "
            f"got {sorted(recovered_years)}"
        )

    # Check whether Mexico is already present in original data.
    original["iso3"] = original["iso3"].astype(str).str.strip()
    original["year"] = pd.to_numeric(
        original["year"], errors="raise"
    ).astype(int)

    existing_mexico = original[
        original["iso3"] == EXPECTED_COUNTRY
    ]

    if not existing_mexico.empty:
        print(
            f"Mexico already exists in {indicator}. "
            "It will be replaced with the verified recovery records."
        )

    # Remove existing Mexico rows, then append the verified version.
    original_without_mexico = original[
        original["iso3"] != EXPECTED_COUNTRY
    ].copy()

    combined = pd.concat(
        [original_without_mexico, recovery],
        ignore_index=True
    )

    combined = combined.sort_values(
        ["iso3", "year"]
    ).reset_index(drop=True)

    # Validate the final country-year keys.
    if combined.duplicated(["iso3", "year"]).any():
        duplicates = combined[
            combined.duplicated(
                ["iso3", "year"],
                keep=False
            )
        ]

        raise ValueError(
            f"Duplicate country-year keys in {indicator}:\n"
            f"{duplicates}"
        )

    country_count = combined["iso3"].nunique()
    row_count = len(combined)

    if country_count != 30:
        raise ValueError(
            f"{indicator}: expected 30 countries, "
            f"found {country_count}"
        )

    if row_count != 480:
        raise ValueError(
            f"{indicator}: expected 480 rows, "
            f"found {row_count}"
        )

    mexico_values = int(
        combined.loc[
            combined["iso3"] == EXPECTED_COUNTRY,
            value_column
        ].notna().sum()
    )

    mexico_missing = int(
        combined.loc[
            combined["iso3"] == EXPECTED_COUNTRY,
            value_column
        ].isna().sum()
    )

    prepared[indicator] = combined

    report_rows.append({
        "Indicator": indicator,
        "Rows": row_count,
        "Countries": country_count,
        "Mexico_Records": len(recovery),
        "Mexico_Available_Values": mexico_values,
        "Mexico_Missing_Values": mexico_missing,
        "Duplicate_Country_Year_Keys": int(
            combined.duplicated(["iso3", "year"]).sum()
        ),
        "Status": "VALIDATED",
    })

    print(f"Final rows: {row_count}")
    print(f"Countries: {country_count}")
    print(f"Mexico available values: {mexico_values}")
    print(f"Mexico missing values: {mexico_missing}")
    print("Validation: PASSED")


# No original file is changed unless all five datasets pass.
print("\nAll five datasets passed pre-integration validation.")

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_folder = BACKUP_DIR / f"before_mexico_integration_{timestamp}"
backup_folder.mkdir(parents=True, exist_ok=True)

# Back up all five originals.
for indicator in INDICATORS:
    source = RAW_DIR / f"{indicator}.csv"
    shutil.copy2(source, backup_folder / source.name)

print(f"\nOriginal files backed up to:\n{backup_folder}")

# Write temporary files first.
temporary_files = {}

for indicator, dataframe in prepared.items():
    destination = RAW_DIR / f"{indicator}.csv"
    temporary = RAW_DIR / f"{indicator}.integration.tmp"

    dataframe.to_csv(
        temporary,
        index=False,
        encoding="utf-8-sig"
    )

    temporary_files[indicator] = temporary

# Replace originals only after all temporary files are written.
for indicator, temporary in temporary_files.items():
    destination = RAW_DIR / f"{indicator}.csv"
    temporary.replace(destination)

# Save integration report.
report = pd.DataFrame(report_rows)

report_file = (
    REPORT_DIR / "mexico_integration_validation.csv"
)

report.to_csv(
    report_file,
    index=False,
    encoding="utf-8-sig"
)

print("\n" + "=" * 70)
print("MEXICO INTEGRATION COMPLETE")
print("=" * 70)

print(report.to_string(index=False))

print(f"\nValidation report:\n{report_file}")
print(f"\nBackup location:\n{backup_folder}")

print("\nAll five original raw datasets now include Mexico.")
print("Expected result: 30 countries × 16 years = 480 rows.")
print("=" * 70)
