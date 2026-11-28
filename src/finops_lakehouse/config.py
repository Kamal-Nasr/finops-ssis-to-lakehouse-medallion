"""
Configuration and constants for finops-lakehouse pipeline.
"""

from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"


@dataclass(frozen=True)
class LakehouseConfig:
    raw_dir: Path = DATA_DIR / "raw"
    bronze_dir: Path = DATA_DIR / "bronze"
    silver_dir: Path = DATA_DIR / "silver"
    gold_dir: Path = DATA_DIR / "gold"
    quarantine_dir: Path = DATA_DIR / "quarantine"
    gold_duckdb_path: Path = DATA_DIR / "gold" / "finops_gold.duckdb"

    # Supported Currencies for FX Conversion
    base_currency: str = "USD"
