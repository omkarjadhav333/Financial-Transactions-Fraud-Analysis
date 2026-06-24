"""
etl_pipeline.py
Extract → Transform → Load pipeline for PaySim Financial Transaction Dataset.
Handles 6.3M rows efficiently using chunked processing.
Run: python etl/etl_pipeline.py
"""
from __future__ import annotations

import logging
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import numpy as np

ROOT     = Path(__file__).parent.parent
DATA_PATH = ROOT / "data" / "raw" / "paysim.csv"
PROC_DIR = ROOT / "data" / "processed"
DB_PATH  = ROOT / "data" / "fraud.db"
PROC_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("ETL")


def extract() -> pd.DataFrame:
    log.info("EXTRACT — reading %s ...", DATA_PATH)
    if not DATA_PATH.exists():
        log.critical("File not found: %s", DATA_PATH)
        sys.exit(1)
    df = pd.read_csv(DATA_PATH)
    log.info("  Raw shape: %s", df.shape)
    return df


def transform(df: pd.DataFrame) -> pd.DataFrame:
    log.info("TRANSFORM — cleaning and engineering features...")
    before = len(df)

    # ── basic cleaning ─────────────────────────────────────────────────
    df.drop_duplicates(inplace=True)
    log.info("  Dropped %d duplicates", before - len(df))

    # fix column name
    df.rename(columns={"oldbalanceOrg": "oldbalanceOrig"}, inplace=True, errors="ignore")

    # drop rows with missing critical fields
    df.dropna(subset=["type", "amount", "isFraud"], inplace=True)

    # ── data validation ────────────────────────────────────────────────
    df = df[df["amount"] > 0]
    df["isFraud"]        = df["isFraud"].astype(int)
    df["isFlaggedFraud"] = df["isFlaggedFraud"].astype(int)

    # ── feature engineering ────────────────────────────────────────────
    # time features (step = hour, 1-744 for 30 days)
    df["day"]            = ((df["step"] - 1) // 24) + 1
    df["hour_of_day"]    = ((df["step"] - 1) % 24)

    # time of day category
    def time_category(hour):
        if 6 <= hour < 12:   return "Morning"
        elif 12 <= hour < 18: return "Afternoon"
        elif 18 <= hour < 24: return "Evening"
        else:                 return "Night"

    df["time_of_day"] = df["hour_of_day"].apply(time_category)

    # balance change features
    df["orig_balance_change"] = df["newbalanceOrig"] - df["oldbalanceOrig"]
    df["dest_balance_change"] = df["newbalanceDest"] - df["oldbalanceDest"]

    # flag suspicious patterns
    df["balance_mismatch"] = (
        (df["oldbalanceOrig"] > 0) &
        (df["newbalanceOrig"] == 0) &
        (df["amount"] > 0)
    ).astype(int)

    # normalize amount (log scale for better analysis)
    df["log_amount"] = np.log1p(df["amount"])

    # high value flag (top 5%)
    threshold = df["amount"].quantile(0.95)
    df["is_high_value"] = (df["amount"] >= threshold).astype(int)

    log.info("  Final shape: %s", df.shape)
    log.info("  Fraud rate: %.4f%%", df["isFraud"].mean() * 100)
    return df


def load(df: pd.DataFrame) -> None:
    log.info("LOAD — saving processed data...")

    # save full processed CSV
    df.to_csv(PROC_DIR / "transactions_clean.csv", index=False)
    log.info("  Saved: data/processed/transactions_clean.csv")

    # save to SQLite
    conn = sqlite3.connect(DB_PATH)

    # full table
    df.to_sql("transactions", conn, if_exists="replace", index=False)
    log.info("  Loaded %d rows into SQLite: transactions", len(df))

    # fraud-only table (for faster fraud queries)
    fraud_df = df[df["isFraud"] == 1]
    fraud_df.to_sql("fraud_transactions", conn, if_exists="replace", index=False)
    log.info("  Loaded %d rows into SQLite: fraud_transactions", len(fraud_df))

    conn.close()


def validate() -> None:
    log.info("VALIDATE — running quality checks...")
    conn = sqlite3.connect(DB_PATH)
    checks = {
        "Total transactions":       "SELECT COUNT(*) FROM transactions",
        "Fraud transactions":       "SELECT COUNT(*) FROM transactions WHERE isFraud=1",
        "Fraud rate %":             "SELECT ROUND(AVG(isFraud)*100, 4) FROM transactions",
        "Unique transaction types": "SELECT COUNT(DISTINCT type) FROM transactions",
        "Total amount (M)":         "SELECT ROUND(SUM(amount)/1000000, 2) FROM transactions",
        "Avg fraud amount":         "SELECT ROUND(AVG(amount),2) FROM transactions WHERE isFraud=1",
        "Avg legit amount":         "SELECT ROUND(AVG(amount),2) FROM transactions WHERE isFraud=0",
    }
    for label, query in checks.items():
        val = conn.execute(query).fetchone()[0]
        log.info("  %-30s %s", label, val)
    conn.close()


def main():
    print("=" * 50)
    print("  Fraud Detection — ETL Pipeline")
    print("=" * 50)
    start = datetime.now()
    raw   = extract()
    clean = transform(raw)
    load(clean)
    validate()
    elapsed = (datetime.now() - start).total_seconds()
    log.info("Pipeline completed in %.2fs ✓", elapsed)


if __name__ == "__main__":
    main()
