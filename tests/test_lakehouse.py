"""
Unit and integration tests for FinOps Lakehouse Pipeline:
1. Mock data generation check
2. Pandera schema quality gate & quarantine verification
3. Bronze Delta ingestion
4. Silver FX normalization & Delta MERGE
5. Gold star schema build & DuckDB export
"""

from pathlib import Path

import duckdb
import pandas as pd
import pytest

from finops_lakehouse.bronze import (
    ingest_concur_to_bronze,
    ingest_fx_to_bronze,
    ingest_yooz_to_bronze,
)
from finops_lakehouse.generator import generate_mock_data
from finops_lakehouse.gold import process_silver_to_gold
from finops_lakehouse.quality_gate import validate_and_quarantine
from finops_lakehouse.silver import process_bronze_to_silver


@pytest.fixture
def test_dirs(tmp_path: Path):
    raw_dir = tmp_path / "raw"
    bronze_dir = tmp_path / "bronze"
    silver_dir = tmp_path / "silver"
    gold_dir = tmp_path / "gold"
    quarantine_dir = tmp_path / "quarantine"
    gold_duckdb_path = gold_dir / "finops_gold.duckdb"

    return {
        "raw": raw_dir,
        "bronze": bronze_dir,
        "silver": silver_dir,
        "gold": gold_dir,
        "quarantine": quarantine_dir,
        "duckdb": gold_duckdb_path,
    }


def test_mock_generation(test_dirs):
    files = generate_mock_data(test_dirs["raw"])
    assert files["concur"].exists()
    assert files["yooz"].exists()
    assert files["fx"].exists()


def test_quality_gate_quarantine():
    test_data = pd.DataFrame(
        [
            {
                "source_record_id": "REC-GOOD-1",
                "source_system": "CONCUR",
                "vendor_name": "Microsoft",
                "cost_center_code": "CC-ENG-01",
                "transaction_date": "2026-02-15",
                "amount": 100.0,
                "currency": "USD",
            },
            {
                "source_record_id": "REC-BAD-2",
                "source_system": "CONCUR",
                "vendor_name": "Bad Vendor",
                "cost_center_code": "INVALID-CODE",  # fails startswith('CC-')
                "transaction_date": "2026-02-15",
                "amount": -50.0,  # fails > 0
                "currency": "USD",
            },
        ]
    )

    valid_df, quarantine_df = validate_and_quarantine(test_data)
    assert len(valid_df) == 1
    assert len(quarantine_df) == 1
    assert "quarantine_reason" in quarantine_df.columns


def test_end_to_end_medallion_pipeline(test_dirs):
    # 1. Generate feeds
    files = generate_mock_data(test_dirs["raw"])

    # 2. Ingest to Bronze
    c_count = ingest_concur_to_bronze(files["concur"], test_dirs["bronze"])
    y_count = ingest_yooz_to_bronze(files["yooz"], test_dirs["bronze"])
    f_count = ingest_fx_to_bronze(files["fx"], test_dirs["bronze"])
    assert c_count == 5
    assert y_count == 5
    assert f_count == 5

    # 3. Transform to Silver with Quality Gate
    silver_res = process_bronze_to_silver(test_dirs["bronze"], test_dirs["silver"], test_dirs["quarantine"])
    assert silver_res["valid_processed"] == 8
    assert silver_res["quarantined"] == 2

    # 4. Build Gold Star Schema Mart
    gold_res = process_silver_to_gold(test_dirs["silver"], test_dirs["gold"], test_dirs["duckdb"])
    assert gold_res["vendors"] > 0
    assert gold_res["cost_centers"] > 0
    assert gold_res["fact_records"] == 8
    assert test_dirs["duckdb"].exists()

    # 5. Verify DuckDB queries
    conn = duckdb.connect(str(test_dirs["duckdb"]))
    res = conn.execute("SELECT COUNT(*) FROM fact_finops_spend").fetchone()
    assert res[0] == 8
    vendor_sum = conn.execute("SELECT SUM(amount_usd) FROM fact_finops_spend").fetchone()
    assert vendor_sum[0] > 0
    conn.close()
