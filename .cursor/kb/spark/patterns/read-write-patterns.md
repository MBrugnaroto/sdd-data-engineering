# Read/Write Patterns

> **Purpose**: Production Parquet/Iceberg I/O — catalog reads, writeTo API, temp views as stage interface, schema evolution
> **MCP Validated**: 2026-04-16

## When to Use

- Reading from or writing to cloud storage (S3)
- Schema evolution is expected (new columns added over time)
- Data is partitioned by date or category for query performance
- Building ETL pipelines with Iceberg as the target format

## Implementation

### Parquet I/O

```python
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F

spark = SparkSession.builder.getOrCreate()

# Read with schema evolution (mergeSchema for new columns)
df = (spark.read
    .option("mergeSchema", "true")
    .parquet("s3://lake/raw/events/"))

# Write with Hive-style partitioning
(df.write
    .mode("overwrite")
    .partitionBy("event_date")
    .option("maxRecordsPerFile", 1_000_000)
    .parquet("s3://lake/curated/events/"))
```

### Iceberg I/O

```python
# Read Iceberg table via catalog
events = spark.table("catalog.db.events")

# Read with time travel (snapshot)
events_v2 = (spark.read.format("iceberg")
    .option("snapshot-id", 123456789)
    .load("catalog.db.events"))

# writeTo API — create with hidden partitioning
(df.writeTo("catalog.db.events")
    .using("iceberg")
    .partitionedBy(F.days("event_date"))
    .createOrReplace())

# INSERT OVERWRITE via writeTo
(df.writeTo("catalog.silver.orders")
    .overwritePartitions())

# Catalog-based SQL reads (preferred in ETL pipelines)
spark.sql("SELECT * FROM bronze.fleet_db.positions").createOrReplaceTempView("vw_raw")
```

### Temp Views as Stage Interface

In ETL pipelines, temp views decouple Extract/Transform/Load stages. Each stage reads from views and writes to views (except Load, which writes to Iceberg).

```python
# Extract → writes temp view
spark.sql("""
    SELECT * FROM bronze.fleet_db.positions
    WHERE year = '2026' AND month = '04' AND day = '15'
""").createOrReplaceTempView("vw_raw_data")

# Transform → reads temp view, writes temp view
spark.sql("""
    SELECT vehicle_id, position_date, latitude, longitude,
           'fleet_positions.py' AS dl_applied_by,
           current_timestamp() AS dl_created_at,
           current_timestamp() AS dl_updated_at
    FROM vw_raw_data WHERE latitude IS NOT NULL
""").createOrReplaceTempView("vw_transformed")

# Load → reads temp view, writes Iceberg table
spark.sql("INSERT OVERWRITE DataLakeCatalog.fleet_db.fleet_positions SELECT * FROM vw_transformed")
```

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `mergeSchema` | `false` | Auto-add new columns on read/write |
| `maxRecordsPerFile` | unlimited | Cap file size for downstream readers |
| `partitionOverwriteMode` | `static` | Set to `dynamic` for partition-level overwrite |
| `spark.sql.sources.partitionColumnTypeInference.enabled` | `true` | Infer partition column types |

## Spark 4.0: VARIANT Type for Semi-Structured Data

```python
from pyspark.sql.types import VariantType

df = spark.sql("""
    SELECT id, parse_json(raw_json) AS payload FROM raw_events
""")

df.select(
    F.col("id"),
    F.col("payload:user.name").cast("string").alias("user_name"),
    F.col("payload:items[0].price").cast("decimal(10,2)").alias("first_item_price"),
).show()

# VARIANT in Iceberg table definition
spark.sql("""
    CREATE TABLE events (
        event_id BIGINT,
        event_data VARIANT
    ) USING ICEBERG
""")
```

## See Also

- [partitioning](../concepts/partitioning.md)
- [Iceberg DDL operations](../../lakehouse/iceberg/patterns/ddl-operations.md)
- [Iceberg merge operations](../../lakehouse/iceberg/patterns/merge-operations.md)
- [Iceberg time travel](../../lakehouse/iceberg/patterns/time-travel.md)
- [ETL pipeline decomposition (Glue)](../../aws/glue/patterns/etl-pipeline.md)
