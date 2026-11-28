"""
Gold Layer Data Mart:
Builds dimensional star schema from Silver Delta table:
- dim_vendor (vendor dimension with category and tier)
- dim_cost_center (department, business unit, budget)
- fact_finops_spend (reconciled spend fact linked by surrogate keys)

Exports directly to DuckDB at data/gold/finops_gold.duckdb so Project B
(finops-rag-sql-mcp-agent) queries the exact live production mart.
"""

from pathlib import Path

import duckdb
import pandas as pd
from deltalake import DeltaTable


def process_silver_to_gold(
    silver_dir: Path,
    gold_dir: Path,
    gold_duckdb_path: Path,
) -> dict[str, int]:
    gold_dir.mkdir(parents=True, exist_ok=True)

    silver_table_path = silver_dir / "silver_spend"
    silver_df = DeltaTable(str(silver_table_path)).to_pandas()

    # 1. Build dim_vendor
    unique_vendors = sorted(silver_df["vendor_name"].unique())
    vendor_rows = []
    for idx, v_name in enumerate(unique_vendors, start=1):
        tier_match = any(k in v_name.lower() for k in ["aws", "azure", "google", "snowflake", "databricks"])
        tier = "TIER_1" if tier_match else "TIER_2"
        is_cloud = any(k in v_name.lower() for k in ["cloud", "azure", "aws"])
        category = "Cloud Provider" if is_cloud else "SaaS / AI Tools"
        vendor_rows.append(
            {
                "vendor_id": idx,
                "vendor_name": v_name,
                "category": category,
                "tier": tier,
            }
        )
    dim_vendor_df = pd.DataFrame(vendor_rows)
    vendor_map = dict(zip(dim_vendor_df["vendor_name"], dim_vendor_df["vendor_id"]))

    # 2. Build dim_cost_center
    unique_ccs = sorted(silver_df["cost_center_code"].unique())
    cc_meta = {
        "CC-ENG-01": ("Platform Engineering", "Infrastructure", 500000.0),
        "CC-AI-02": ("AI & Machine Learning", "Data & AI", 450000.0),
        "CC-DATA-03": ("Data Platform & BI", "Data & AI", 300000.0),
        "CC-OPS-04": ("Cloud Operations", "Infrastructure", 250000.0),
    }
    cc_rows = []
    for idx, code in enumerate(unique_ccs, start=1):
        name, bu, budget = cc_meta.get(code, ("General Ops", "Operations", 100000.0))
        cc_rows.append(
            {
                "cost_center_id": idx,
                "cost_center_code": code,
                "cost_center_name": name,
                "business_unit": bu,
                "annual_budget_usd": budget,
            }
        )
    dim_cost_center_df = pd.DataFrame(cc_rows)
    cc_map = dict(zip(dim_cost_center_df["cost_center_code"], dim_cost_center_df["cost_center_id"]))

    # 3. Build fact_finops_spend
    fact_rows = []
    for idx, row in silver_df.iterrows():
        v_id = vendor_map.get(row["vendor_name"], 1)
        c_id = cc_map.get(row["cost_center_code"], 1)
        amount_usd = float(row["amount_usd"])
        fact_rows.append(
            {
                "spend_id": idx + 1,
                "vendor_id": v_id,
                "cost_center_id": c_id,
                "transaction_date": row["transaction_date"],
                "amount_usd": amount_usd,
                "currency": row["currency"],
                "original_amount": float(row["amount"]),
                "source_system": row["source_system"],
                "is_anomaly": 1 if amount_usd > 30000.0 else 0,
            }
        )
    fact_spend_df = pd.DataFrame(fact_rows)

    # 4. Write to DuckDB Star Schema
    if gold_duckdb_path.exists():
        gold_duckdb_path.unlink()

    conn = duckdb.connect(str(gold_duckdb_path))
    conn.execute("CREATE TABLE dim_vendor AS SELECT * FROM dim_vendor_df")
    conn.execute("CREATE TABLE dim_cost_center AS SELECT * FROM dim_cost_center_df")
    conn.execute("CREATE TABLE fact_finops_spend AS SELECT * FROM fact_spend_df")
    conn.close()

    return {
        "vendors": len(dim_vendor_df),
        "cost_centers": len(dim_cost_center_df),
        "fact_records": len(fact_spend_df),
    }
