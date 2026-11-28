"""
Command-line interface for finops-lakehouse pipeline.
Enables end-to-end execution, individual layer runs, and health checks.
"""

import argparse
import sys

from finops_lakehouse.bronze import (
    ingest_concur_to_bronze,
    ingest_fx_to_bronze,
    ingest_yooz_to_bronze,
)
from finops_lakehouse.config import LakehouseConfig
from finops_lakehouse.generator import generate_mock_data
from finops_lakehouse.gold import process_silver_to_gold
from finops_lakehouse.silver import process_bronze_to_silver


def run_pipeline() -> None:
    cfg = LakehouseConfig()
    print("=" * 60)
    print("FINOPS MEDALLION LAKEHOUSE PIPELINE")
    print("=" * 60)

    # 1. Generate Feeds
    print("\n[1/4] Generating Mock ERP & Treasury Feeds...")
    raw_files = generate_mock_data(cfg.raw_dir)
    print(f"  - Concur: {raw_files['concur']}")
    print(f"  - Yooz:   {raw_files['yooz']}")
    print(f"  - FX:     {raw_files['fx']}")

    # 2. Ingest Bronze
    print("\n[2/4] Ingesting into Bronze Delta Lake...")
    c_count = ingest_concur_to_bronze(raw_files["concur"], cfg.bronze_dir)
    y_count = ingest_yooz_to_bronze(raw_files["yooz"], cfg.bronze_dir)
    f_count = ingest_fx_to_bronze(raw_files["fx"], cfg.bronze_dir)
    print(f"  - Ingested Concur: {c_count} rows")
    print(f"  - Ingested Yooz:   {y_count} rows")
    print(f"  - Ingested FX:     {f_count} rows")

    # 3. Process Silver
    print("\n[3/4] Processing Silver Delta (Pandera Quality Gate + FX Normalization)...")
    silver_res = process_bronze_to_silver(cfg.bronze_dir, cfg.silver_dir, cfg.quarantine_dir)
    print(f"  - Silver Valid Records: {silver_res['valid_processed']}")
    print(f"  - Quarantined Records:  {silver_res['quarantined']}")

    # 4. Process Gold
    print("\n[4/4] Building Gold Star Schema Mart & Exporting to DuckDB...")
    gold_res = process_silver_to_gold(cfg.silver_dir, cfg.gold_dir, cfg.gold_duckdb_path)
    print(f"  - dim_vendor:       {gold_res['vendors']} rows")
    print(f"  - dim_cost_center:  {gold_res['cost_centers']} rows")
    print(f"  - fact_finops_spend: {gold_res['fact_records']} rows")
    print(f"  - DuckDB Mart Exported: {cfg.gold_duckdb_path}")

    print("\n" + "=" * 60)
    print("PIPELINE COMPLETED SUCCESSFULLY!")
    print("=" * 60)


def main() -> None:
    parser = argparse.ArgumentParser(description="FinOps Medallion Lakehouse CLI")
    parser.add_argument("command", choices=["run", "generate", "verify"], help="Command to run")
    args = parser.parse_args()

    if args.command == "run":
        run_pipeline()
    elif args.command == "generate":
        cfg = LakehouseConfig()
        generate_mock_data(cfg.raw_dir)
        print(f"Mock data generated in {cfg.raw_dir}")
    elif args.command == "verify":
        cfg = LakehouseConfig()
        if cfg.gold_duckdb_path.exists():
            print(f"SUCCESS: Gold DuckDB exists at {cfg.gold_duckdb_path}")
            sys.exit(0)
        else:
            print("ERROR: Gold DuckDB not found. Run 'python -m finops_lakehouse.cli run' first.")
            sys.exit(1)


if __name__ == "__main__":
    main()
