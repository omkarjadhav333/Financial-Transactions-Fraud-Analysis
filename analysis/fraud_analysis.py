"""
fraud_analysis.py
Exploratory Data Analysis and fraud pattern visualization.
Run: python analysis/fraud_analysis.py
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import pandas as pd
import numpy as np

ROOT    = Path(__file__).parent.parent
DB_PATH = ROOT / "data" / "fraud.db"
OUT_DIR = ROOT / "reports"
OUT_DIR.mkdir(exist_ok=True)


def load_data():
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql("SELECT * FROM transactions", conn)
    conn.close()
    return df


def plot_fraud_overview(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(18, 10))
    fig.suptitle("Financial Transaction Fraud Analysis — PaySim Dataset", fontsize=16)

    # 1 — Fraud vs Legit distribution
    counts = df["isFraud"].value_counts()
    axes[0,0].pie(counts, labels=["Legitimate", "Fraud"],
                  colors=["#2ecc71", "#e74c3c"],
                  autopct="%1.2f%%", startangle=90)
    axes[0,0].set_title("Transaction Distribution")

    # 2 — Fraud by transaction type
    type_fraud = df.groupby("type")["isFraud"].mean() * 100
    type_fraud.sort_values(ascending=True).plot(
        kind="barh", ax=axes[0,1], color="#e74c3c", edgecolor="none")
    axes[0,1].set_title("Fraud Rate by Transaction Type (%)")
    axes[0,1].set_xlabel("Fraud Rate (%)")

    # 3 — Transaction count by type
    type_counts = df["type"].value_counts()
    type_counts.plot(kind="bar", ax=axes[0,2],
                     color="#3498db", edgecolor="none")
    axes[0,2].set_title("Transaction Volume by Type")
    axes[0,2].set_xlabel("")
    axes[0,2].tick_params(axis="x", rotation=45)

    # 4 — Amount distribution (fraud vs legit)
    fraud_amounts = df[df["isFraud"]==1]["log_amount"]
    legit_amounts = df[df["isFraud"]==0]["log_amount"].sample(10000, random_state=42)
    axes[1,0].hist(legit_amounts, bins=50, alpha=0.6, color="#2ecc71", label="Legitimate")
    axes[1,0].hist(fraud_amounts, bins=50, alpha=0.8, color="#e74c3c", label="Fraud")
    axes[1,0].set_title("Log Amount Distribution")
    axes[1,0].set_xlabel("Log(Amount)")
    axes[1,0].legend()

    # 5 — Fraud by time of day
    tod_fraud = df.groupby("time_of_day")["isFraud"].mean() * 100
    order = ["Morning","Afternoon","Evening","Night"]
    tod_fraud = tod_fraud.reindex(order)
    tod_fraud.plot(kind="bar", ax=axes[1,1],
                   color="#9b59b6", edgecolor="none")
    axes[1,1].set_title("Fraud Rate by Time of Day (%)")
    axes[1,1].set_xlabel("")
    axes[1,1].tick_params(axis="x", rotation=45)

    # 6 — Balance mismatch fraud rate
    bm = df.groupby("balance_mismatch")["isFraud"].mean() * 100
    bm.index = ["No Mismatch", "Balance Mismatch"]
    bm.plot(kind="bar", ax=axes[1,2],
            color=["#2ecc71","#e74c3c"], edgecolor="none")
    axes[1,2].set_title("Fraud Rate: Balance Mismatch vs Normal")
    axes[1,2].set_xlabel("")
    axes[1,2].tick_params(axis="x", rotation=0)

    plt.tight_layout()
    plt.savefig(OUT_DIR / "fraud_overview.png", dpi=150, bbox_inches="tight")
    plt.close()
    print("  Chart saved: reports/fraud_overview.png")


def plot_hourly_pattern(df: pd.DataFrame) -> None:
    hourly = df.groupby("hour_of_day").agg(
        total=("isFraud","count"),
        fraud=("isFraud","sum")).reset_index()
    hourly["fraud_rate"] = hourly["fraud"] / hourly["total"] * 100

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8))
    fig.suptitle("Fraud Patterns by Hour of Day", fontsize=14)

    ax1.bar(hourly["hour_of_day"], hourly["total"],
            color="#3498db", edgecolor="none", alpha=0.7)
    ax1.set_title("Transaction Volume by Hour")
    ax1.set_ylabel("Transactions")
    ax1.set_xlabel("Hour of Day")

    ax2.plot(hourly["hour_of_day"], hourly["fraud_rate"],
             color="#e74c3c", linewidth=2, marker="o", markersize=4)
    ax2.fill_between(hourly["hour_of_day"], hourly["fraud_rate"],
                     alpha=0.3, color="#e74c3c")
    ax2.set_title("Fraud Rate by Hour (%)")
    ax2.set_ylabel("Fraud Rate (%)")
    ax2.set_xlabel("Hour of Day")

    plt.tight_layout()
    plt.savefig(OUT_DIR / "hourly_fraud_pattern.png", dpi=150, bbox_inches="tight")
    plt.close()
    print("  Chart saved: reports/hourly_fraud_pattern.png")


def print_key_insights(df: pd.DataFrame) -> None:
    print("\n" + "="*55)
    print("  KEY FRAUD INSIGHTS")
    print("="*55)

    total      = len(df)
    fraud_count = df["isFraud"].sum()
    fraud_rate  = fraud_count / total * 100

    print(f"\n  Total transactions  : {total:,}")
    print(f"  Fraud transactions  : {fraud_count:,}")
    print(f"  Overall fraud rate  : {fraud_rate:.4f}%")

    print("\n  Fraud by type:")
    type_stats = df.groupby("type").agg(
        total=("isFraud","count"),
        fraud=("isFraud","sum")).reset_index()
    type_stats["rate"] = type_stats["fraud"] / type_stats["total"] * 100
    for _, row in type_stats.sort_values("rate", ascending=False).iterrows():
        print(f"    {row['type']:<12} {row['fraud']:>5} frauds  ({row['rate']:.4f}%)")

    fraud_only = df[df["isFraud"]==1]
    legit_only = df[df["isFraud"]==0]

    print(f"\n  Avg fraud amount    : £{fraud_only['amount'].mean():,.2f}")
    print(f"  Avg legit amount    : £{legit_only['amount'].mean():,.2f}")
    print(f"  Fraud is {fraud_only['amount'].mean()/legit_only['amount'].mean():.1f}x higher value than legit")

    bm_fraud = df[df["balance_mismatch"]==1]["isFraud"].mean() * 100
    print(f"\n  Balance mismatch fraud rate : {bm_fraud:.2f}%")
    print(f"  Normal transaction fraud rate: {df[df['balance_mismatch']==0]['isFraud'].mean()*100:.4f}%")

    transfer_fraud = df[df["type"]=="TRANSFER"]["isFraud"].mean() * 100
    cashout_fraud  = df[df["type"]=="CASH_OUT"]["isFraud"].mean() * 100
    payment_fraud  = df[df["type"]=="PAYMENT"]["isFraud"].mean() * 100
    print(f"\n  TRANSFER fraud rate : {transfer_fraud:.4f}%")
    print(f"  CASH_OUT fraud rate : {cashout_fraud:.4f}%")
    print(f"  PAYMENT fraud rate  : {payment_fraud:.4f}%")
    print(f"\n  TRANSFER+CASH_OUT are {(transfer_fraud+cashout_fraud)/2/max(payment_fraud,0.0001):.1f}x more likely to be fraud than PAYMENT")


def main():
    print("=" * 55)
    print("  Fraud Detection — EDA & Analysis")
    print("=" * 55 + "\n")

    print("  Loading data from SQLite...")
    df = load_data()
    print(f"  Loaded {len(df):,} transactions\n")

    plot_fraud_overview(df)
    plot_hourly_pattern(df)
    print_key_insights(df)

    print("\n  All charts saved to reports/")


if __name__ == "__main__":
    main()
