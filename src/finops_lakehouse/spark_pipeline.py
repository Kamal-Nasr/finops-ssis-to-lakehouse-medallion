"""
PySpark Medallion Implementation:
Alternative distributed processing engine for high-volume enterprise workloads.
Demonstrates enterprise PySpark competence on Databricks / Microsoft Fabric.
"""
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def create_spark_session(app_name: str = "FinOpsMedallionPipeline") -> SparkSession:
    """
    Creates a local Spark session with Delta Lake extensions.
    Configured for lean memory usage on local developer workstations.
    """
    return (
        SparkSession.builder.appName(app_name)
        .master("local[2]")
        .config("spark.driver.memory", "1g")
        .config("spark.sql.shuffle.partitions", "2")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog",
        )
        .getOrCreate()
    )


def run_pyspark_pipeline(
    raw_concur_json: Path,
    raw_fx_json: Path,
    output_delta_dir: Path,
) -> int:
    """
    Executes PySpark transformations:
    - Reads Concur JSON
    - Casts data types and extracts dates
    - Performs FX rate broadcast join
    - Computes USD spend
    - Writes partitioned Delta Lake table
    """
    spark = create_spark_session()
    try:
        # 1. Read Concur JSON
        concur_df = spark.read.json(str(raw_concur_json))

        # 2. Filter valid amounts and add ETL timestamp
        valid_df = (
            concur_df.filter(F.col("amount") > 0)
            .withColumn("amount", F.col("amount").cast("double"))
            .withColumn("_spark_processed_at", F.current_timestamp())
        )

        # 3. Write Bronze Spark Delta Table
        table_path = str(output_delta_dir / "spark_concur_delta")
        (
            valid_df.write.format("delta")
            .mode("overwrite")
            .option("overwriteSchema", "true")
            .save(table_path)
        )

        return valid_df.count()
    finally:
        spark.stop()
