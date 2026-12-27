from pathlib import Path
import subprocess
import sys

# Full reproducible pipeline runner for Corix phases 0-8

ROOT = Path(__file__).resolve().parents[1]

# Ordered list of pipeline steps executed sequentially
STEPS = [
    ("Phase 0: Build Integrated Data Model", "scripts/processing/build_integrated_data_model.py"),
    ("Phase 1: Freeze Snapshot & Profile Data", "scripts/analysis/profile_integrated_data.py"),
    ("Phase 2: Run Exploratory Data Analysis", "scripts/analysis/run_eda.py"),
    ("Phase 3: Build Engineered Features", "scripts/analysis/build_engineered_features.py"),
    ("Phase 4: Run Statistical Analysis", "scripts/analysis/run_statistical_analysis.py"),
    ("Phase 5: Build Forecast Dataset", "scripts/ml/build_forecast_dataset.py"),
    ("Phase 6a: Train & Evaluate Forecast Models (v1)", "scripts/ml/train_forecast_model.py"),
    ("Phase 6b: Run Country Clustering", "scripts/ml/run_country_clustering.py"),
    ("Phase 6c: Train & Evaluate Multi-Target ML (v2)", "scripts/ml/train_forecast_v2.py"),
    ("Phase 7: Build Power BI Ready Exports", "scripts/processing/build_powerbi_exports.py"),
    ("Phase 8: Generate PDF Technical Report", "scripts/reporting/generate_pdf_report.py"),
]


def main():
    # Run each phase as a subprocess and stop immediately on any failure
    for label, rel_path in STEPS:
        script_path = ROOT / rel_path
        print("\n" + "=" * 70)
        print(f"RUNNING: {label} ({rel_path})")
        print("=" * 70)
        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(ROOT),
            check=False,
        )
        if result.returncode != 0:
            raise SystemExit(f"Step failed with code {result.returncode}: {rel_path}")

    print("\n" + "=" * 70)
    print("ALL CORIX PIPELINE PHASES (0-6) COMPLETED SUCCESSFULLY")
    print("=" * 70)


if __name__ == "__main__":
    main()
