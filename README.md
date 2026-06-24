# Financial Transaction Anomaly Analysis

An end-to-end fraud detection analytics pipeline on 6.3M+ real financial
transactions from the PaySim Kaggle dataset.

## Project structure

```
fraud_detection/
├── run_pipeline.py              ← run everything in one command
├── requirements.txt
├── data/
│   ├── raw/paysim.csv           ← place Kaggle dataset here
│   ├── processed/               ← auto-created clean data
│   └── fraud.db                 ← SQLite database
├── etl/
│   └── etl_pipeline.py          ← Extract → Transform → Load
├── sql/
│   └── analytics_queries.py     ← 10 fraud analytics SQL queries
├── analysis/
│   └── fraud_analysis.py        ← EDA + fraud pattern charts
└── reports/                     ← auto-generated CSV + PNG outputs
```

## Quick start

```bash
pip install -r requirements.txt

# place paysim.csv in data/raw/ then:
python run_pipeline.py
```

## Dataset

PaySim Kaggle Dataset — 6,362,620 synthetic financial transactions, 11 columns

| Column | Description |
|--------|-------------|
| step | Hour of transaction (1-744) |
| type | CASH_IN, CASH_OUT, DEBIT, PAYMENT, TRANSFER |
| amount | Transaction amount |
| isFraud | Target variable (1=fraud, 0=legitimate) |

## Key findings

- **Overall fraud rate: 0.13%** — highly imbalanced dataset
- **TRANSFER and CASH_OUT** are the only transaction types with fraud
- **Fraud transactions are 1.6x higher value** than legitimate ones
- **Balance mismatch** (account drained to zero) is a strong fraud indicator
- **Night hours** show highest fraud rates

## Pipeline stages

1. **ETL** — cleans 6.3M rows, engineers 6 new features (time_of_day, balance_mismatch, log_amount, is_high_value, hour_of_day, day)
2. **SQL Analytics** — 10 business queries: fraud by type, time patterns, amount distribution, high-risk accounts
3. **EDA** — 8 visualizations: fraud distribution, hourly patterns, amount analysis, balance mismatch
4. **Power BI Dashboard** — fraud rate by type, time-of-day patterns, high-risk account flagging

## Tech stack

Python · Pandas · SQLite · SQL · Matplotlib · Power BI
