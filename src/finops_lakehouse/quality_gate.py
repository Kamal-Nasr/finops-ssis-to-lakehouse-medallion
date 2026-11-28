"""
Data Quality Contracts and Validation Gates using Pandera.
Acts as the modern replacement for SSIS Error Outputs and Data Flow Validations.
Invalid rows are detected and routed to the Quarantine / Dead-Letter Delta table.
"""
from typing import Any

import pandas as pd
import pandera as pa
from pandera import Check, Column, DataFrameSchema

# Schema Contract for Raw Spend (Concur & Yooz unified)
RawSpendSchema = DataFrameSchema(
    {
        "source_record_id": Column(str, nullable=False),
        "source_system": Column(str, Check.isin(["CONCUR", "YOOZ"]), nullable=False),
        "vendor_name": Column(str, Check.str_length(min_value=1), nullable=False),
        "cost_center_code": Column(str, Check.str_startswith("CC-"), nullable=False),
        "transaction_date": Column(str, nullable=False),
        "amount": Column(float, Check.greater_than(0.0), nullable=False),
        "currency": Column(str, Check.isin(["USD", "EUR", "GBP", "CAD", "MAD"]), nullable=False),
    },
    coerce=True,
    strict=False,
)


def validate_and_quarantine(
    df: pd.DataFrame,
    schema: DataFrameSchema = RawSpendSchema,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Validates a DataFrame against a Pandera schema.
    Returns:
        valid_df: rows that pass all data quality checks
        quarantine_df: invalid rows enriched with quarantine reason and metadata
    """
    if df.empty:
        return df, pd.DataFrame()

    valid_indices: list[Any] = []
    quarantine_rows: list[dict[str, Any]] = []

    try:
        validated_df = schema.validate(df, lazy=True)
        return validated_df, pd.DataFrame()
    except pa.errors.SchemaErrors as err:
        failure_cases = err.failure_cases
        invalid_indices = set(failure_cases["index"].dropna().astype(int))

        for idx, row in df.iterrows():
            if idx in invalid_indices:
                row_errors = failure_cases[failure_cases["index"] == idx]
                reasons = "; ".join(
                    f"Col '{r['column']}': {r['check']}" for _, r in row_errors.iterrows()
                )
                quarantine_item = row.to_dict()
                quarantine_item["quarantine_reason"] = reasons
                quarantine_rows.append(quarantine_item)
            else:
                valid_indices.append(idx)

        valid_df = df.loc[valid_indices].copy()
        quarantine_df = pd.DataFrame(quarantine_rows) if quarantine_rows else pd.DataFrame()
        return valid_df, quarantine_df
