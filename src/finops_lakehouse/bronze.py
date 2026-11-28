"""
Bronze Layer Ingestion:
Ingests raw JSON/CSV feeds into immutable Delta Lake tables.
Enriches raw records with ingestion timestamp and source lineage metadata.
"""

import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from deltalake import write_deltalake


def ingest_concur_to_bronze(raw_json_path: Path, bronze_output_dir: Path) -> int:
    with open(raw_json_path, encoding="utf-8") as f:
        data = json.load(f)

    df = pd.DataFrame(data)
    df["_ingested_at"] = datetime.now(UTC).isoformat()
    df["_source_file"] = raw_json_path.name
    df["_source_system"] = "CONCUR"

    table_path = bronze_output_dir / "bronze_concur"
    write_deltalake(
        str(table_path),
        df,
        mode="append",
    )
    return len(df)


def ingest_yooz_to_bronze(raw_csv_path: Path, bronze_output_dir: Path) -> int:
    df = pd.read_csv(raw_csv_path)
    df["_ingested_at"] = datetime.now(UTC).isoformat()
    df["_source_file"] = raw_csv_path.name
    df["_source_system"] = "YOOZ"

    table_path = bronze_output_dir / "bronze_yooz"
    write_deltalake(
        str(table_path),
        df,
        mode="append",
    )
    return len(df)


def ingest_fx_to_bronze(raw_fx_path: Path, bronze_output_dir: Path) -> int:
    with open(raw_fx_path, encoding="utf-8") as f:
        data = json.load(f)

    records = [
        {
            "base_currency": data["base"],
            "quote_currency": curr,
            "rate": float(rate),
            "effective_date": data["date"],
            "_ingested_at": datetime.now(UTC).isoformat(),
        }
        for curr, rate in data["rates"].items()
    ]
    df = pd.DataFrame(records)
    table_path = bronze_output_dir / "bronze_fx_rates"
    write_deltalake(
        str(table_path),
        df,
        mode="overwrite",
    )
    return len(df)
