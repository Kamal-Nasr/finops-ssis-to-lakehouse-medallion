# FinOps SSIS-to-Lakehouse Medallion Architecture

[![DataOps CI/CD](https://github.com/kamalnasr/finops-ssis-to-lakehouse-medallion/actions/workflows/ci.yml/badge.svg)](https://github.com/kamalnasr/finops-ssis-to-lakehouse-medallion/actions)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Delta Lake 1.7](https://img.shields.io/badge/Delta_Lake-1.7-teal.svg)](https://delta.io/)
[![DuckDB 2.0](https://img.shields.io/badge/DuckDB-2.0-yellow.svg)](https://duckdb.org/)
[![Databricks DABs](https://img.shields.io/badge/Databricks-Asset_Bundles-red.svg)](https://docs.databricks.com/dev-tools/bundles/index.html)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An enterprise-grade production demonstration of migrating legacy **SQL Server Integration Services (SSIS)** and T-SQL ETL pipelines into a modern, idempotent **Medallion Lakehouse (Bronze → Silver → Gold)**.

Built on **Python, Delta Lake, PySpark, Pandera Data Contracts, and DuckDB**, with **10% practical DataOps (Docker, Databricks Asset Bundles, GitHub Actions CI/CD)**.

Directly pairs with [`finops-rag-sql-mcp-agent`](https://github.com/kamalnasr/finops-rag-sql-mcp-agent), serving its Gold Star Schema data mart.

---

## 🏗️ Architecture & Data Flow

```mermaid
flowchart LR
    subgraph Sources["Enterprise ERP Feeds"]
        S1["SAP Concur Expenses<br/>(JSON)"]
        S2["Yooz AP Invoices<br/>(CSV)"]
        S3["XE.com Daily FX Rates<br/>(REST API)"]
    end

    subgraph Lakehouse["Medallion Lakehouse Engine (Delta Lake + PySpark)"]
        B["Bronze Layer<br/>(Raw Immutable Delta + Ingestion Lineage)"]
        Q1{"Pandera Data Quality Gate<br/>(Contract Enforcement)"}
        DLQ["Quarantine Dead-Letter Delta<br/>(Audit & Triage)"]
        S["Silver Layer<br/>(FX Normalized, Cleaned, SCD MERGE)"]
        G["Gold Layer<br/>(Star Schema Mart: fact_finops_spend, dim_vendor, dim_cost_center)"]
    end

    subgraph Serving["AI & Analytics Serving"]
        DK["DuckDB Mart File<br/>(finops_gold.duckdb)"]
        AG["FinOps AI MCP Agent<br/>(Text-to-SQL + Hybrid RAG)"]
    end

    subgraph DataOps["10% Practical DataOps & DevOps"]
        DAB["Databricks Asset Bundles<br/>(databricks.yml)"]
        DOCK["Docker Containerized Execution<br/>(Java 21 + Python)"]
        CI["GitHub Actions CI/CD<br/>(pytest + ruff + data contracts)"]
    end

    S1 --> B
    S2 --> B
    S3 --> B
    B --> Q1
    Q1 -- "Invalid Rows" --> DLQ
    Q1 -- "Valid Rows" --> S
    S --> G
    G --> DK
    DK --> AG
    G -.-> DAB
    G -.-> DOCK
    G --> CI
```

---

## 🎯 Key Architectural Highlights

1. **SSIS-to-Lakehouse Migration Playbook:** See [`docs/SSIS_TO_LAKEHOUSE_MAPPING.md`](docs/SSIS_TO_LAKEHOUSE_MAPPING.md) for direct pattern mapping from SSIS Control Flow, Data Flow, Lookups, and SCD Wizards to Delta `MERGE` and PySpark.
2. **Pandera Schema Contracts & Quarantine Gate:** Validates business rules (positive spend, Cost Center code patterns, valid currencies) and routes corrupt records to an isolated Dead-Letter Delta table without pipeline breakage.
3. **FX Normalization:** Automated currency conversion using live daily treasury exchange rates.
4. **Idempotent ACID MERGE:** Zero duplicate records upon pipeline re-runs using Delta Lake ACID merge capabilities.
5. **Star Schema Data Mart:** Builds Kimball-style dimensional models (`fact_finops_spend`, `dim_vendor`, `dim_cost_center`) exported directly into high-speed embedded DuckDB.
6. **Databricks Asset Bundles (DABs):** Production bundle configuration (`databricks.yml`) for automated multi-environment deployment.

---

## 🚀 Quickstart

### Prerequisites
* Python 3.11+
* Java 21 (for PySpark operations: `sudo apt install openjdk-21-jre-headless`)

### Installation & Run

```bash
# Clone the repository
git clone https://github.com/kamalnasr/finops-ssis-to-lakehouse-medallion.git
cd finops-ssis-to-lakehouse-medallion

# Create virtual environment & install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,spark]"

# Run full Medallion Pipeline
python -m finops_lakehouse.cli run

# Run automated tests
pytest -v

# Run linter
ruff check .
```

---

## 🐳 Docker Execution

```bash
# Build Docker image
docker build -t finops-lakehouse:latest .

# Run containerized pipeline
docker run --rm -v $(pwd)/data:/app/data finops-lakehouse:latest run
```

---

## 📜 License
MIT License. Authored by [Kamal Nasr](https://github.com/kamalnasr).
