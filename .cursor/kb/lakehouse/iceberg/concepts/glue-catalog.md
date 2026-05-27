# Iceberg + AWS Glue Catalog

> **Purpose**: GlueCatalog configuration in Spark, DataLakeCatalog naming, S3FileIO, namespace hierarchy, IAM for catalog access
> **Confidence**: 0.85
> **MCP Validated**: 2026-04-16

## Overview

AWS Glue Data Catalog serves as the managed Iceberg catalog for production lakehouse environments. It provides IAM-integrated access control, native multi-engine support (Spark, Trino, Athena), and zero-ops catalog management. The `GlueCatalog` implementation maps Iceberg namespaces to Glue databases and Iceberg tables to Glue table entries, with data stored on S3 via `S3FileIO`.

## Spark Configuration for Glue Catalog

```python
# Production Spark config (used inside ETLContext)
spark_configs = [
    # Iceberg extensions (required for Iceberg SQL syntax)
    ("spark.sql.extensions",
     "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions"),

    # DataLakeCatalog — the unified catalog name used by ETL code
    ("spark.sql.catalog.DataLakeCatalog",
     "org.apache.iceberg.spark.SparkCatalog"),
    ("spark.sql.catalog.DataLakeCatalog.catalog-impl",
     "org.apache.iceberg.aws.glue.GlueCatalog"),
    ("spark.sql.catalog.DataLakeCatalog.warehouse",
     "s3a://my-bucket/warehouse"),
    ("spark.sql.catalog.DataLakeCatalog.io-impl",
     "org.apache.iceberg.aws.s3.S3FileIO"),
    ("spark.sql.catalog.DataLakeCatalog.http-client.apache.max-connections",
     "3000"),

    # Performance
    ("spark.serializer",
     "org.apache.spark.serializer.KryoSerializer"),
    ("spark.sql.iceberg.vectorization.enabled", "true"),
    ("spark.sql.parquet.enableVectorizedReader", "true"),
]
```

## Namespace Hierarchy

Glue databases map 1:1 to Iceberg namespaces. The recommended convention follows the medallion layer pattern:

```text
DataLakeCatalog.{database_name}.{table_name}

Examples:
  DataLakeCatalog.m7_dl_raw_kafka_positions.positions     (bronze)
  DataLakeCatalog.m7_dl_silver_fleet.fleet_positions       (silver)
  DataLakeCatalog.m7_dl_gold_analytics.daily_aggregates    (gold)
```

```python
# Creating Glue databases via boto3
import boto3

glue = boto3.client('glue')
glue.create_database(
    DatabaseInput={
        'Name': 'analytics_bronze',
        'Description': 'Bronze layer raw ingestion',
        'LocationUri': 's3://data-lake/bronze/'
    }
)
```

## IAM for Catalog Access

```json
{
    "Effect": "Allow",
    "Action": [
        "glue:GetDatabase", "glue:GetDatabases",
        "glue:CreateDatabase", "glue:UpdateDatabase",
        "glue:GetTable", "glue:GetTables",
        "glue:CreateTable", "glue:UpdateTable", "glue:DeleteTable",
        "glue:GetPartitions", "glue:BatchCreatePartition"
    ],
    "Resource": [
        "arn:aws:glue:*:*:catalog",
        "arn:aws:glue:*:*:database/*",
        "arn:aws:glue:*:*:table/*/*"
    ]
}
```

S3 permissions for data file I/O are separate from catalog permissions — the Glue job role needs both.

## Athena Integration

```sql
-- Athena uses Glue Catalog natively (no extra config)
CREATE TABLE glue.analytics_bronze.raw_events (
    event_id        STRING,
    user_id         STRING,
    event_type      STRING,
    event_timestamp TIMESTAMP
)
LOCATION 's3://data-lake/bronze/raw_events/'
TBLPROPERTIES ('table_type' = 'ICEBERG');

SELECT event_type, COUNT(*) AS cnt
FROM glue.analytics_bronze.raw_events
WHERE event_timestamp >= TIMESTAMP '2026-03-01'
GROUP BY event_type;
```

## Common Mistakes

### Wrong

```python
# Using Hive metastore as long-term Iceberg catalog on AWS
("spark.sql.catalog.my_catalog.type", "hive")
```

### Correct

```python
# Use GlueCatalog for managed, IAM-integrated catalog on AWS
("spark.sql.catalog.DataLakeCatalog.catalog-impl",
 "org.apache.iceberg.aws.glue.GlueCatalog")
```

## Related

- [format-spec concept](format-spec.md)
- [ddl-operations pattern](../patterns/ddl-operations.md)
- [Glue Catalog config (catalog sub-domain)](../../catalog/concepts/glue-catalog-config.md)
