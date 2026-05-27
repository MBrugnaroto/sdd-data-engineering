# Layer Transitions

> **Purpose**: End-to-end Bronze → Silver → Gold transformation flow with Iceberg, source_layer routing, audit columns
> **MCP Validated**: 2026-04-16

## When to Use

- Building a complete medallion pipeline from raw ingestion to business aggregation
- Orchestrating multi-layer ETL with dependency tracking
- Implementing idempotent, rerunnable transformations between layers

## Source Layer Routing

Each layer reads from a deterministic source. The `source_layer` convention prevents accidental cross-layer reads:

| Current Layer | source_layer | Reads From |
|---------------|-------------|------------|
| bronze | _(external)_ | Landing zone / raw files / APIs |
| silver | bronze | `bronze.{database}.{table}` |
| gold | silver | `silver.{database}.{table}` |

```python
source_layer = "bronze" if layer in ("silver", "bronze") else "silver"
```

## Output Bucket Convention

S3 paths follow a naming convention that encodes the layer and environment:

```python
layer_map = {"bronze": "raw-layer", "silver": "silver-layer", "gold": "gold-layer"}
output_bucket = f"m7-us-east-1-{layer_map[layer]}-{env}"
# e.g. "m7-us-east-1-silver-layer-prod"
```

## Audit Columns

Every row written to Silver/Gold includes three audit columns for traceability:

| Column | Type | Source |
|--------|------|--------|
| `dl_applied_by` | STRING | `{table_name}.py` — identifies the pipeline that wrote the row |
| `dl_created_at` | TIMESTAMP | `current_timestamp()` — first insertion time |
| `dl_updated_at` | TIMESTAMP | `current_timestamp()` — last update time |

## Implementation

```python
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, current_timestamp, input_file_name, lit,
    row_number, trim, upper, to_timestamp, sum as _sum, count, avg
)
from pyspark.sql.window import Window

spark = SparkSession.builder.getOrCreate()


# ── BRONZE: Raw Ingestion ─────────────────────────────────────
def ingest_bronze(source_path: str, bronze_table: str, source: str):
    """Append raw data to Bronze with ingestion metadata."""
    raw_df = (
        spark.read
        .option("mergeSchema", "true")
        .json(source_path)
        .withColumn("_ingested_at", current_timestamp())
        .withColumn("_source_file", input_file_name())
        .withColumn("_source_system", lit(source))
    )
    raw_df.writeTo(bronze_table).append()
    return raw_df.count()


# ── SILVER: Cleanse + Deduplicate + Merge ─────────────────────
def process_silver(bronze_table: str, silver_table: str, keys: list, applied_by: str):
    """Cleanse Bronze data and MERGE INTO Silver (SCD Type 1) with audit columns."""
    bronze_df = spark.table(bronze_table)

    cleansed = (
        bronze_df
        .withColumn("order_id", trim(col("order_id")))
        .withColumn("customer_id", upper(trim(col("customer_id"))))
        .withColumn("amount", col("amount").cast("decimal(10,2)"))
        .withColumn("order_date", to_timestamp(col("order_date")))
        .filter(col("order_id").isNotNull())
        .withColumn("dl_applied_by", lit(applied_by))
        .withColumn("dl_created_at", current_timestamp())
        .withColumn("dl_updated_at", current_timestamp())
    )

    w = Window.partitionBy(*keys).orderBy(col("_ingested_at").desc())
    deduped = (
        cleansed
        .withColumn("_rn", row_number().over(w))
        .filter(col("_rn") == 1)
        .drop("_rn")
    )

    deduped.createOrReplaceTempView("vw_silver_staged")
    merge_cond = " AND ".join([f"curr.{k} = new.{k}" for k in keys])

    spark.sql(f"""
        MERGE INTO {silver_table} curr USING vw_silver_staged new ON {merge_cond}
        WHEN MATCHED THEN UPDATE SET *
        WHEN NOT MATCHED THEN INSERT *
    """)

    return deduped.count()


# ── GOLD: Aggregate ───────────────────────────────────────────
def build_gold(silver_table: str, gold_table: str, applied_by: str):
    """Build business aggregation from Silver into Gold with audit columns."""
    silver_df = spark.table(silver_table)

    gold_df = (
        silver_df
        .groupBy("customer_id", "region")
        .agg(
            _sum("amount").alias("total_revenue"),
            count("order_id").alias("total_orders"),
            avg("amount").alias("avg_order_value"),
        )
        .withColumn("dl_applied_by", lit(applied_by))
        .withColumn("dl_created_at", current_timestamp())
        .withColumn("dl_updated_at", current_timestamp())
    )

    gold_df.createOrReplaceTempView("vw_gold_staged")
    spark.sql(f"INSERT OVERWRITE {gold_table} SELECT * FROM vw_gold_staged")
    return gold_df.count()
```

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `bronze.write_mode` | `append` | Always append in Bronze |
| `silver.merge_keys` | `[]` | Business keys for deduplication |
| `silver.scd_type` | `1` | SCD Type 1 (overwrite) or 2 (history) |
| `gold.write_mode` | `overwrite` | Full refresh or incremental merge |
| `gold.partition_by` | `[]` | Partition columns for Gold tables |

## Orchestration Pattern

```python
def run_medallion_pipeline(config: dict):
    """Orchestrate full Bronze -> Silver -> Gold pipeline."""
    results = {}

    results["bronze"] = ingest_bronze(
        source_path=config["source_path"],
        bronze_table=config["bronze_table"],
        source=config["source_system"],
    )

    results["silver"] = process_silver(
        bronze_table=config["bronze_table"],
        silver_table=config["silver_table"],
        keys=config["business_keys"],
        applied_by=config["applied_by"],
    )

    results["gold"] = build_gold(
        silver_table=config["silver_table"],
        gold_table=config["gold_table"],
        applied_by=config["applied_by"],
    )

    # Iceberg table maintenance (run periodically, not every pipeline run)
    # spark.sql(f"CALL catalog.system.rewrite_data_files('{config['silver_table']}')")

    return results


pipeline_config = {
    "source_path": "/mnt/landing/orders/2026-02-17/",
    "source_system": "ecommerce_api",
    "bronze_table": "bronze.sales.raw_orders",
    "silver_table": "silver.sales.cleansed_orders",
    "gold_table": "gold.sales.agg_customer_revenue",
    "business_keys": ["order_id"],
    "applied_by": "orders_pipeline.py",
}

results = run_medallion_pipeline(pipeline_config)
```

## See Also

- [Bronze Layer](../concepts/bronze-layer.md)
- [Silver Layer](../concepts/silver-layer.md)
- [Gold Layer](../concepts/gold-layer.md)
- [Incremental Loading](../patterns/incremental-loading.md)
- [Iceberg merge operations](../../lakehouse/iceberg/patterns/merge-operations.md)
- [Iceberg table maintenance](../../lakehouse/iceberg/patterns/table-maintenance.md)
- [ETL Pipeline Decomposition (Glue)](../../aws/glue/patterns/etl-pipeline.md)
