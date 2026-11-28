# SSIS to Lakehouse Migration Playbook: Architectural Translation

This document maps traditional enterprise **SQL Server Integration Services (SSIS)** and **T-SQL Stored Procedure** patterns directly to modern **PySpark, Delta Lake, and DataOps** implementations.

---

## 1. Paradigm Comparison: ETL vs. ELT Medallion

| Legacy SSIS / SQL Server Pattern | Modern Medallion Lakehouse Pattern | Architectural Advantage |
| :--- | :--- | :--- |
| **Control Flow (Execute SQL, ForEach Loop, Sequence Container)** | **Python Orchestrator / Databricks Jobs / Fabric Pipelines** | Code-driven, version-controlled in Git, parameterizable, dynamic DAG generation. |
| **Data Flow Task (OLE DB Source → Transformations → OLE DB Dest)** | **PySpark DataFrames / Delta Lake Streaming/Batch** | In-memory distributed compute, partition pruning, column-level vectorization. |
| **Staging Tables (`dbo.stg_Expenses`)** | **Bronze Layer (Delta Lake)** | Immutable raw ingestion, schema evolution, time-travel auditing (`VERSION AS OF`). |
| **Conditional Split & Lookup Transformations** | **Pandera Quality Gate + Broadcast Joins / Python Map** | Explicit contract enforcement, non-blocking quarantine routing, vectorized hash joins. |
| **Slowly Changing Dimension (SCD) Wizard** | **Delta Lake `MERGE INTO` (SCD Type 1 / 2)** | ACID transactions, zero table-level lockups, atomic upserts. |
| **SSIS Error Output (Redirect Row)** | **Dead-Letter Quarantine Delta Table** | Auditability of failed records without failing the pipeline execution. |
| **SQL Agent Job Scheduling** | **Databricks Asset Bundles (DABs) / GitHub Actions CI/CD** | Infrastructure-as-Code (IaC), Git-integrated deployment across Dev/UAT/Prod. |

---

## 2. Deep Dive: Code-Level Pattern Translation

### Pattern A: Lookup Transformation (Currency Conversion)
* **Legacy SSIS:** A `Lookup Transformation` component caching FX rates in memory, redirecting unmatched rows to an error output.
* **Modern Lakehouse:**
  ```python
  # Bronze FX Rates broadcast dictionary lookup or Spark Broadcast Join
  fx_rates = dict(zip(fx_df["quote_currency"], fx_df["rate"]))
  df["amount_usd"] = df.apply(lambda r: round(r["amount"] * fx_rates.get(r["currency"], 1.0), 2), axis=1)
  ```

### Pattern B: Conditional Split (Data Cleansing & Quarantine)
* **Legacy SSIS:** `Conditional Split` checking `Amount > 0 AND Vendor != NULL`, outputting valid rows to downstream transforms and bad rows to `dbo.tbl_Errors`.
* **Modern Lakehouse:**
  ```python
  # Pandera Schema Contract with automated lazy error evaluation
  valid_df, quarantine_df = validate_and_quarantine(raw_df)
  # Bad rows routed asynchronously to Dead-Letter Delta table
  write_deltalake("data/quarantine/quarantine_spend", quarantine_df, mode="append")
  ```

### Pattern C: Slowly Changing Dimension / Upsert
* **Legacy SSIS:** OLE DB Command / staging table MERGE query in a T-SQL stored procedure with transaction management.
* **Modern Lakehouse:**
  ```python
  # ACID-compliant Delta Lake MERGE
  silver_table.merge(
      source=valid_df,
      predicate="target.source_record_id = source.source_record_id",
      source_alias="source",
      target_alias="target",
  ).when_matched_update_all().when_not_matched_insert_all().execute()
  ```

---

## 3. Production Deployment with Databricks Asset Bundles (DABs)
In legacy systems, SSIS packages were deployed via `.ispac` files into the SSISDB catalog.
With DABs, deployment is declared in code (`databricks.yml`):
```bash
# Validate bundle syntax
databricks bundle validate

# Deploy to development workspace
databricks bundle deploy -t dev

# Run job remotely
databricks bundle run -t dev finops_medallion_pipeline_job
```
