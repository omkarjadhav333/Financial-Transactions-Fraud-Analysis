"""
run_pipeline.py — runs the complete fraud detection pipeline
Run: python run_pipeline.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent


def run(script, label):
    print(f"\n{'='*50}\n  {label}\n{'='*50}")
    result = subprocess.run([sys.executable, script], cwd=ROOT)
    if result.returncode != 0:
        print(f"ERROR in {script}")
        sys.exit(1)


if __name__ == "__main__":
    print("\n🚀 Financial Fraud Detection — Full Pipeline\n")
    run("etl/etl_pipeline.py",        "Stage 1: ETL Pipeline")
    run("sql/analytics_queries.py",   "Stage 2: SQL Analytics")
    run("analysis/fraud_analysis.py", "Stage 3: EDA & Fraud Analysis")
    print("\n✅ Pipeline complete!")
    print("   Reports saved to: reports/")
    print("   Charts saved to:  reports/")
    print("\n   Next: Open Power BI and load CSVs from reports/ folder")
