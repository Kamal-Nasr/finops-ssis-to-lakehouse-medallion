"""
Generates realistic financial ERP feeds:
1. SAP Concur expense reports (JSON)
2. Yooz accounts payable invoices (CSV)
3. XE.com daily FX currency rates (JSON)
Includes valid rows and deliberate edge-case anomalies for quality gate testing.
"""

import csv
import json
from pathlib import Path
from typing import Any


def generate_mock_data(output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. SAP Concur Expenses (JSON)
    concur_records: list[dict[str, Any]] = [
        {
            "report_id": "EXP-2026-001",
            "employee_id": "EMP-8841",
            "cost_center_code": "CC-ENG-01",
            "vendor_name": "Snowflake Inc",
            "expense_date": "2026-02-15",
            "amount": 14500.00,
            "currency": "USD",
            "category": "Cloud Infrastructure",
            "status": "APPROVED",
        },
        {
            "report_id": "EXP-2026-002",
            "employee_id": "EMP-9022",
            "cost_center_code": "CC-AI-02",
            "vendor_name": "OpenAI LLC",
            "expense_date": "2026-02-18",
            "amount": 28400.00,
            "currency": "USD",
            "category": "AI Model APIs",
            "status": "APPROVED",
        },
        {
            "report_id": "EXP-2026-003",
            "employee_id": "EMP-7714",
            "cost_center_code": "CC-DATA-03",
            "vendor_name": "Databricks Inc",
            "expense_date": "2026-02-20",
            "amount": 19200.00,
            "currency": "EUR",
            "category": "Data Lakehouse Compute",
            "status": "APPROVED",
        },
        {
            "report_id": "EXP-2026-004",
            "employee_id": "EMP-6631",
            "cost_center_code": "CC-OPS-04",
            "vendor_name": "Amazon Web Services",
            "expense_date": "2026-02-22",
            "amount": 35000.00,
            "currency": "GBP",
            "category": "Core Cloud Compute",
            "status": "APPROVED",
        },
        # Deliberate anomaly: negative amount (should be quarantined by Pandera gate)
        {
            "report_id": "EXP-2026-BAD-01",
            "employee_id": "EMP-0000",
            "cost_center_code": "CC-INVALID",
            "vendor_name": "Corrupt Vendor Corp",
            "expense_date": "2026-02-25",
            "amount": -500.00,
            "currency": "USD",
            "category": "Unknown",
            "status": "REJECTED",
        },
    ]

    concur_file = output_dir / "concur_expenses.json"
    with open(concur_file, "w", encoding="utf-8") as f:
        json.dump(concur_records, f, indent=2)

    # 2. Yooz AP Invoices (CSV)
    yooz_file = output_dir / "yooz_invoices.csv"
    yooz_records = [
        [
            "invoice_id",
            "vendor_name",
            "cost_center_code",
            "invoice_date",
            "amount",
            "currency",
            "po_number",
            "tax_amount",
        ],
        ["INV-YZ-901", "Microsoft Azure", "CC-ENG-01", "2026-02-10", "42000.00", "USD", "PO-2026-880", "8400.00"],
        ["INV-YZ-902", "Google Cloud Platform", "CC-AI-02", "2026-02-12", "18500.00", "EUR", "PO-2026-881", "3700.00"],
        ["INV-YZ-903", "MongoDB Atlas", "CC-DATA-03", "2026-02-14", "9800.00", "GBP", "PO-2026-882", "1960.00"],
        ["INV-YZ-904", "Confluent Cloud", "CC-ENG-01", "2026-02-16", "12400.00", "USD", "PO-2026-883", "2480.00"],
        # Deliberate anomaly: missing vendor name (should be quarantined)
        ["INV-YZ-BAD-02", "", "CC-ENG-01", "2026-02-17", "5000.00", "USD", "PO-2026-BAD", "1000.00"],
    ]
    with open(yooz_file, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(yooz_records)

    # 3. XE.com FX Daily Rates (JSON)
    fx_records = {
        "base": "USD",
        "date": "2026-02-28",
        "rates": {
            "USD": 1.0,
            "EUR": 1.08,  # 1 EUR = 1.08 USD
            "GBP": 1.28,  # 1 GBP = 1.28 USD
            "CAD": 0.74,  # 1 CAD = 0.74 USD
            "MAD": 0.10,  # 1 MAD = 0.10 USD
        },
    }
    fx_file = output_dir / "xe_fx_rates.json"
    with open(fx_file, "w", encoding="utf-8") as f:
        json.dump(fx_records, f, indent=2)

    return {
        "concur": concur_file,
        "yooz": yooz_file,
        "fx": fx_file,
    }
