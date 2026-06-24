"""
analytics_queries.py
Business SQL queries for fraud pattern analysis.
Run: python sql/analytics_queries.py
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
import pandas as pd

ROOT    = Path(__file__).parent.parent
DB_PATH = ROOT / "data" / "fraud.db"
OUT_DIR = ROOT / "reports"
OUT_DIR.mkdir(exist_ok=True)


def run(conn, label, query):
    df = pd.read_sql_query(query, conn)
    df.to_csv(OUT_DIR / f"{label}.csv", index=False)
    print(f"  ✓  {label:<40} {len(df)} rows")
    return df


def main():
    print("=" * 55)
    print("  Fraud Detection — SQL Analytics")
    print("=" * 55 + "\n")

    conn = sqlite3.connect(DB_PATH)

    # 1 — Fraud rate by transaction type
    run(conn, "fraud_by_type", """
        SELECT
            type,
            COUNT(*)                                    AS total_transactions,
            SUM(isFraud)                                AS fraud_count,
            ROUND(AVG(isFraud) * 100, 4)               AS fraud_rate_pct,
            ROUND(AVG(CASE WHEN isFraud=1 THEN amount END), 2) AS avg_fraud_amount,
            ROUND(AVG(CASE WHEN isFraud=0 THEN amount END), 2) AS avg_legit_amount
        FROM transactions
        GROUP BY type
        ORDER BY fraud_rate_pct DESC
    """)

    # 2 — Fraud by time of day
    run(conn, "fraud_by_time_of_day", """
        SELECT
            time_of_day,
            COUNT(*)                            AS total_transactions,
            SUM(isFraud)                        AS fraud_count,
            ROUND(AVG(isFraud) * 100, 4)        AS fraud_rate_pct,
            ROUND(AVG(amount), 2)               AS avg_amount
        FROM transactions
        GROUP BY time_of_day
        ORDER BY fraud_rate_pct DESC
    """)

    # 3 — Fraud by hour of day
    run(conn, "fraud_by_hour", """
        SELECT
            hour_of_day,
            COUNT(*)                            AS total_transactions,
            SUM(isFraud)                        AS fraud_count,
            ROUND(AVG(isFraud) * 100, 4)        AS fraud_rate_pct
        FROM transactions
        GROUP BY hour_of_day
        ORDER BY hour_of_day
    """)

    # 4 — Fraud by day
    run(conn, "fraud_by_day", """
        SELECT
            day,
            COUNT(*)                            AS total_transactions,
            SUM(isFraud)                        AS fraud_count,
            ROUND(AVG(isFraud) * 100, 4)        AS fraud_rate_pct,
            ROUND(SUM(amount), 2)               AS total_amount
        FROM transactions
        GROUP BY day
        ORDER BY day
    """)

    # 5 — Amount distribution analysis
    run(conn, "amount_distribution", """
        SELECT
            CASE
                WHEN amount < 1000    THEN 'Under 1K'
                WHEN amount < 10000   THEN '1K - 10K'
                WHEN amount < 100000  THEN '10K - 100K'
                WHEN amount < 1000000 THEN '100K - 1M'
                ELSE 'Over 1M'
            END AS amount_range,
            COUNT(*)                            AS total_transactions,
            SUM(isFraud)                        AS fraud_count,
            ROUND(AVG(isFraud) * 100, 4)        AS fraud_rate_pct
        FROM transactions
        GROUP BY amount_range
        ORDER BY fraud_rate_pct DESC
    """)

    # 6 — Balance mismatch analysis (key fraud indicator)
    run(conn, "balance_mismatch_analysis", """
        SELECT
            balance_mismatch,
            COUNT(*)                            AS total_transactions,
            SUM(isFraud)                        AS fraud_count,
            ROUND(AVG(isFraud) * 100, 4)        AS fraud_rate_pct,
            ROUND(AVG(amount), 2)               AS avg_amount
        FROM transactions
        GROUP BY balance_mismatch
        ORDER BY balance_mismatch DESC
    """)

    # 7 — Top high risk accounts (most fraud)
    run(conn, "high_risk_accounts", """
        SELECT
            nameOrig                            AS account_id,
            COUNT(*)                            AS total_transactions,
            SUM(isFraud)                        AS fraud_count,
            ROUND(SUM(amount), 2)               AS total_amount,
            type
        FROM transactions
        WHERE isFraud = 1
        GROUP BY nameOrig
        ORDER BY fraud_count DESC
        LIMIT 20
    """)

    # 8 — Overall fraud summary
    run(conn, "fraud_summary", """
        SELECT
            COUNT(*)                            AS total_transactions,
            SUM(isFraud)                        AS total_fraud,
            ROUND(AVG(isFraud) * 100, 4)        AS overall_fraud_rate_pct,
            ROUND(SUM(CASE WHEN isFraud=1 THEN amount END), 2) AS total_fraud_amount,
            ROUND(AVG(CASE WHEN isFraud=1 THEN amount END), 2) AS avg_fraud_amount,
            ROUND(MAX(CASE WHEN isFraud=1 THEN amount END), 2) AS max_fraud_amount,
            SUM(balance_mismatch)               AS balance_mismatch_count
        FROM transactions
    """)

    # 9 — Fraud comparison TRANSFER vs CASH_OUT
    run(conn, "transfer_cashout_fraud", """
        SELECT
            type,
            COUNT(*)                            AS total,
            SUM(isFraud)                        AS fraud_count,
            ROUND(AVG(isFraud) * 100, 4)        AS fraud_rate_pct,
            ROUND(AVG(amount), 2)               AS avg_amount,
            ROUND(SUM(amount), 2)               AS total_amount
        FROM transactions
        WHERE type IN ('TRANSFER', 'CASH_OUT')
        GROUP BY type
    """)

    # 10 — High value fraud transactions
    run(conn, "high_value_fraud", """
        SELECT
            type,
            COUNT(*)                            AS fraud_transactions,
            ROUND(AVG(amount), 2)               AS avg_amount,
            ROUND(SUM(amount), 2)               AS total_amount
        FROM transactions
        WHERE isFraud = 1 AND is_high_value = 1
        GROUP BY type
        ORDER BY total_amount DESC
    """)

    conn.close()
    print(f"\n  All reports saved to reports/")


if __name__ == "__main__":
    main()
