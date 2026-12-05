
from pathlib import Path
import json
import time
import requests
import pandas as pd

# ============================================================
# CORIX — COMTRADE HS CLASSIFICATION AUDIT
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT / "data" / "processed" / "trade"
    / "comtrade_world_totals_clean_2010_2025.csv"
)

RAW_REFERENCE_DIR = (
    ROOT / "data" / "raw" / "comtrade" / "classifications"
)

REPORT_DIR = (
    ROOT / "reports" / "comtrade_hs_classification_audit"
)

RAW_REFERENCE_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

BASE_URL = (
    "https://comtradeapi.un.org/files/v1/app/reference"
)

COMMODITIES = {
    "1001": "Wheat and meslin",
    "1005": "Maize (corn)",
    "1006": "Rice",
    "1201": "Soybeans",
    "2709": "Crude petroleum oils",
    "2710": "Refined petroleum oils",
    "2711": "Petroleum gases",
}

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def download_reference(classification):
    """Download and cache an official UN Comtrade HS reference."""

    file_path = RAW_REFERENCE_DIR / f"{classification}.json"

    if file_path.exists():
        print(f"Using cached reference: {classification}")
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)

    url = f"{BASE_URL}/{classification}.json"

    for attempt in range(1, 4):
        try:
            print(
                f"Downloading {classification} "
                f"(attempt {attempt}/3)..."
            )

            response = requests.get(url, timeout=90)
            response.raise_for_status()

            data = response.json()

            if "results" not in data:
                raise ValueError(
                    f"Unexpected reference structure: {classification}"
                )

            with open(file_path, "w", encoding="utf-8") as file:
                json.dump(data, file, indent=2, ensure_ascii=False)

            return data

        except Exception as error:
            print(f"Download failed: {error}")

            if attempt < 3:
                time.sleep(3)

    raise RuntimeError(
        f"Could not download official reference {classification}"
    )


def normalize_code(value):
    """Keep commodity codes as four-character strings."""

    value = str(value).strip()

    if value.endswith(".0"):
        value = value[:-2]

    return value.zfill(4)


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 75)
    print("CORIX — COMTRADE HS CLASSIFICATION AUDIT")
    print("=" * 75)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input dataset not found:\n{INPUT_FILE}"
        )

    df = pd.read_csv(
        INPUT_FILE,
        dtype={
            "classificationCode": str,
            "cmdCode": str,
            "period": str,
        }
    )

    print(f"\nInput records: {len(df):,}")

    # --------------------------------------------------------
    # 1. Identify classifications in the cleaned dataset
    # --------------------------------------------------------

    classifications = sorted(
        df["classificationCode"]
        .dropna()
        .astype(str)
        .unique()
    )

    print("\nClassifications found:")
    for classification in classifications:
        count = (df["classificationCode"] == classification).sum()
        print(f"  {classification}: {count:,} records")

    # --------------------------------------------------------
    # 2. Download official reference tables
    # --------------------------------------------------------

    reference_rows = []

    for classification in classifications:

        print(f"\nProcessing {classification}...")

        reference = download_reference(classification)

        results = reference["results"]

        for item in results:

            code = str(item.get("id", "")).strip()

            if len(code) != 4:
                continue

            if code not in COMMODITIES:
                continue

            reference_rows.append({
                "Classification": classification,
                "Classification_Name": reference.get(
                    "className", ""
                ),
                "Commodity_Code": code,
                "Official_Description": item.get("text", ""),
                "Parent_Code": item.get("parent", ""),
                "Is_Leaf": item.get("isLeaf", ""),
                "Aggregation_Level": item.get("aggrlevel", ""),
                "Standard_Unit": item.get(
                    "standardUnitAbbr", ""
                ),
            })

    reference_df = pd.DataFrame(reference_rows)

    if reference_df.empty:
        raise RuntimeError(
            "No selected commodity codes were found "
            "in the official reference tables."
        )

    reference_df = reference_df.drop_duplicates(
        subset=["Classification", "Commodity_Code"]
    )

    reference_df.to_csv(
        REPORT_DIR / "official_hs4_reference_descriptions.csv",
        index=False
    )

    # --------------------------------------------------------
    # 3. Build dataset classification coverage
    # --------------------------------------------------------

    df["cmdCode"] = df["cmdCode"].apply(normalize_code)

    coverage = (
        df.groupby(
            ["classificationCode", "cmdCode"],
            dropna=False
        )
        .agg(
            Record_Count=("cmdCode", "size"),
            First_Year=("period", "min"),
            Last_Year=("period", "max"),
            Countries=("Corix_reporter", "nunique"),
            Import_Records=(
                "flowCode",
                lambda x: (x == "M").sum()
            ),
            Export_Records=(
                "flowCode",
                lambda x: (x == "X").sum()
            ),
        )
        .reset_index()
        .rename(columns={
            "classificationCode": "Classification",
            "cmdCode": "Commodity_Code",
        })
    )

    coverage.to_csv(
        REPORT_DIR / "dataset_classification_coverage.csv",
        index=False
    )

    # --------------------------------------------------------
    # 4. Compare official descriptions across revisions
    # --------------------------------------------------------

    comparison = []

    for code, commodity_name in COMMODITIES.items():

        matching = reference_df[
            reference_df["Commodity_Code"] == code
        ].copy()

        found_classifications = set(
            matching["Classification"].tolist()
        )

        for classification in classifications:

            result = matching[
                matching["Classification"] == classification
            ]

            if result.empty:
                description = None
                exists = False
                parent = None
                leaf = None
                unit = None
            else:
                row = result.iloc[0]
                description = row["Official_Description"]
                exists = True
                parent = row["Parent_Code"]
                leaf = row["Is_Leaf"]
                unit = row["Standard_Unit"]

            comparison.append({
                "Commodity_Code": code,
                "Selected_Commodity": commodity_name,
                "Classification": classification,
                "Code_Found_In_Reference": exists,
                "Official_Description": description,
                "Parent_Code": parent,
                "Is_Leaf": leaf,
                "Standard_Unit": unit,
            })

    comparison_df = pd.DataFrame(comparison)

    comparison_df.to_csv(
        REPORT_DIR / "hs4_cross_revision_comparison.csv",
        index=False
    )

    # --------------------------------------------------------
    # 5. Compare description consistency
    # --------------------------------------------------------

    consistency_rows = []

    for code, commodity_name in COMMODITIES.items():

        subset = comparison_df[
            (comparison_df["Commodity_Code"] == code)
            & (comparison_df["Code_Found_In_Reference"])
        ]

        descriptions = (
            subset["Official_Description"]
            .dropna()
            .astype(str)
            .str.strip()
            .unique()
        )

        consistency_rows.append({
            "Commodity_Code": code,
            "Selected_Commodity": commodity_name,
            "Revisions_Found": len(subset),
            "Unique_Official_Descriptions": len(descriptions),
            "Descriptions_Identical": len(descriptions) == 1,
            "Descriptions": " || ".join(descriptions),
        })

    consistency_df = pd.DataFrame(consistency_rows)

    consistency_df.to_csv(
        REPORT_DIR / "hs4_description_consistency.csv",
        index=False
    )

    # --------------------------------------------------------
    # 6. Check whether dataset codes have official definitions
    # --------------------------------------------------------

    dataset_codes = set(
        zip(
            df["classificationCode"].astype(str),
            df["cmdCode"].astype(str)
        )
    )

    official_codes = set(
        zip(
            reference_df["Classification"].astype(str),
            reference_df["Commodity_Code"].astype(str)
        )
    )

    validation_rows = []

    for classification, code in sorted(dataset_codes):

        if code not in COMMODITIES:
            continue

        validation_rows.append({
            "Classification": classification,
            "Commodity_Code": code,
            "Official_Reference_Found": (
                (classification, code) in official_codes
            ),
            "Dataset_Record_Count": int(
                (
                    (df["classificationCode"] == classification)
                    & (df["cmdCode"] == code)
                ).sum()
            ),
        })

    validation_df = pd.DataFrame(validation_rows)

    validation_df.to_csv(
        REPORT_DIR / "official_reference_validation.csv",
        index=False
    )

    # --------------------------------------------------------
    # 7. Summary
    # --------------------------------------------------------

    summary = pd.DataFrame([{
        "Input_Records": len(df),
        "Classification_Count": len(classifications),
        "Selected_Commodity_Count": len(COMMODITIES),
        "Official_Reference_Rows": len(reference_df),
        "Dataset_Classification_Code_Combinations": len(dataset_codes),
        "Validated_Combinations": int(
            validation_df["Official_Reference_Found"].sum()
        ),
        "Unmatched_Combinations": int(
            (~validation_df["Official_Reference_Found"]).sum()
        ),
    }])

    summary.to_csv(
        REPORT_DIR / "audit_summary.csv",
        index=False
    )

    # --------------------------------------------------------
    # 8. Console output
    # --------------------------------------------------------

    print("\n" + "=" * 75)
    print("AUDIT SUMMARY")
    print("=" * 75)

    print(summary.to_string(index=False))

    print("\nDESCRIPTION COMPARISON:")
    print(
        consistency_df[
            [
                "Commodity_Code",
                "Selected_Commodity",
                "Revisions_Found",
                "Unique_Official_Descriptions",
                "Descriptions_Identical",
            ]
        ].to_string(index=False)
    )

    print("\nREPORTS GENERATED:")
    for file in sorted(REPORT_DIR.glob("*.csv")):
        print(f"  {file.name}")

    print("\nOfficial reference files stored:")
    for file in sorted(RAW_REFERENCE_DIR.glob("*.json")):
        print(f"  {file.name}")

    print("\nOriginal clean dataset was NOT modified.")

    print("=" * 75)
    print("COMTRADE HS CLASSIFICATION AUDIT COMPLETED")
    print("=" * 75)


if __name__ == "__main__":
    main()
