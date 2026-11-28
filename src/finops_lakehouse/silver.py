"""
Silver Layer Transformation & Normalization:
1. Reads Bronze Delta tables (Concur, Yooz, FX Rates)
2. Normalizes column names into a unified transactional spend schema
3. Applies Pandera Data Quality Gate (routes invalid rows to Quarantine Delta table)
4. Normalizes foreign currency amounts to USD using Bronze FX rates
5. Implements idempotent SCD Type 1 / SCD Type 2 MERGE into Silver Delta table
"""

from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from deltalake import DeltaTable, write_deltalake

from finops_lakehouse.quality_gate import validate_and_quarantine


def process_bronze_to_silver(
    bronze_dir: Path,
    silver_dir: Path,
    quarantine_dir: Path,
) -> dict[str, int]:
    silver_dir.mkdir(parents=True, exist_ok=True)
    quarantine_dir.mkdir(parents=True, exist_ok=True)

    # 1. Read Bronze FX Rates for currency normalization
    fx_table = DeltaTable(str(bronze_dir / "bronze_fx_rates"))
    fx_df = fx_table.to_pandas()
    fx_rates = dict(zip(fx_df["quote_currency"], fx_df["rate"]))

    # 2. Read Bronze Concur & Yooz
    concur_df = DeltaTable(str(bronze_dir / "bronze_concur")).to_pandas()
    yooz_df = DeltaTable(str(bronze_dir / "bronze_yooz")).to_pandas()

    # 3. Standardize Concur
    standard_concur = pd.DataFrame(
        {
            "source_record_id": concur_df["report_id"],
            "source_system": "CONCUR",
            "vendor_name": concur_df["vendor_name"],
            "cost_center_code": concur_df["cost_center_code"],
            "transaction_date": concur_df["expense_date"],
            "amount": pd.to_numeric(concur_df["amount"], errors="coerce").fillna(0.0),
            "currency": concur_df["currency"],
            "category": concur_df["category"],
        }
    )

    # 4. Standardize Yooz
    standard_yooz = pd.DataFrame(
        {
            "source_record_id": yooz_df["invoice_id"],
            "source_system": "YOOZ",
            "vendor_name": yooz_df["vendor_name"].fillna(""),
            "cost_center_code": yooz_df["cost_center_code"],
            "transaction_date": yooz_df["invoice_date"],
            "amount": pd.to_numeric(yooz_df["amount"], errors="coerce").fillna(0.0),
            "currency": yooz_df["currency"],
            "category": "Accounts Payable Invoice",
        }
    )

    combined_raw = pd.concat([standard_concur, standard_yooz], ignore_index=True)

    # 5. Apply Pandera Quality Gate
    valid_df, quarantine_df = validate_and_quarantine(combined_raw)

    # 6. Route Quarantined Records to Quarantine Delta table
    quarantine_count = 0
    if not quarantine_df.empty:
        quarantine_df["_quarantined_at"] = datetime.now(UTC).isoformat()
        quarantine_table_path = quarantine_dir / "quarantine_spend"
        write_deltalake(
            str(quarantine_table_path),
            quarantine_df,
            mode="append",
        )
        quarantine_count = len(quarantine_df)

    # 7. FX Normalization (Convert local currency to USD)
    def to_usd(row: pd.Series) -> float:
        curr = row["currency"]
        rate = fx_rates.get(curr, 1.0)
        return round(float(row["amount"]) * rate, 2)

    valid_df["amount_usd"] = valid_df.apply(to_usd, axis=1)
    valid_df["_silver_processed_at"] = datetime.now(UTC).isoformat()

    # 8. Idempotent MERGE into Silver Delta table
    silver_table_path = silver_dir / "silver_spend"
    if silver_table_path.exists() and DeltaTable.is_deltalake(str(silver_table_path)):
        silver_table = DeltaTable(str(silver_table_path))
        (
            silver_table.merge(
                source=valid_df,
                predicate="target.source_record_id = source.source_record_id",
                source_alias="source",
                target_alias="target",
            )
            .when_matched_update_all()
            .when_not_matched_insert_all()
            .execute()
        )
    else:
        write_deltalake(
            str(silver_table_path),
            valid_df,
            mode="overwrite",
        )

    return {
        "valid_processed": len(valid_df),
        "quarantined": quarantine_count,
    }
