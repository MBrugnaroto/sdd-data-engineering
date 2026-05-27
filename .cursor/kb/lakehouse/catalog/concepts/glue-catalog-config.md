# AWS Glue Catalog Configuration

> **Purpose**: AWS Glue Catalog as Iceberg catalog — Spark properties, REST catalog mention, IAM integration, multi-engine access
> **Confidence**: 0.85
> **MCP Validated**: 2026-04-16

## Overview

AWS Glue Data Catalog is the recommended managed Iceberg catalog for AWS environments. It provides IAM-based access control, native multi-engine support, and zero operational overhead. Glue Catalog v4 supports Iceberg and Hive table formats and integrates with Spark, Trino, Athena, and EMR.

## Spark Catalog Properties

```python
# Required Spark configs for Iceberg + Glue Catalog
spark_configs = [
    ("spark.sql.extensions",
     "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions"),
    ("spark.sql.catalog.DataLakeCatalog",
     "org.apache.iceberg.spark.SparkCatalog"),
    ("spark.sql.catalog.DataLakeCatalog.catalog-impl",
     "org.apache.iceberg.aws.glue.GlueCatalog"),
    ("spark.sql.catalog.DataLakeCatalog.warehouse",
     "s3a://my-bucket/warehouse"),
    ("spark.sql.catalog.DataLakeCatalog.io-impl",
     "org.apache.iceberg.aws.s3.S3FileIO"),
]
```

### Property Reference

| Property | Value | Purpose |
|----------|-------|---------|
| `spark.sql.extensions` | `...IcebergSparkSessionExtensions` | Enables Iceberg SQL syntax |
| `catalog-impl` | `...GlueCatalog` | Use Glue as Iceberg catalog backend |
| `warehouse` | `s3a://bucket/path` | Default location for table data |
| `io-impl` | `...S3FileIO` | S3-native file I/O (better than HadoopFileIO) |
| `http-client.apache.max-connections` | `3000` | Connection pool for high-throughput jobs |

## IAM Integration

Glue Catalog operations require IAM permissions separate from S3 data access:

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

## Multi-Engine Access

| Engine | Catalog Config | Notes |
|--------|---------------|-------|
| Spark (Glue/EMR) | `GlueCatalog` via SparkCatalog | Full read/write, DDL, MERGE |
| Athena | Native (no extra config) | Reads Glue Catalog automatically |
| Trino | `iceberg.catalog.type=glue` | Full read/write |
| DuckDB | Via Iceberg extension | Read-only bridge |

```sql
-- Athena: no catalog config needed, Glue is the default
SELECT event_type, COUNT(*) AS cnt
FROM analytics_bronze.raw_events
WHERE event_timestamp >= TIMESTAMP '2026-03-01'
GROUP BY event_type;
```

## REST Catalog (Awareness)

The Apache Iceberg REST Catalog standard (Polaris TLP) provides a vendor-neutral API for catalog operations. While AWS Glue Catalog is the primary choice for AWS-native environments, REST Catalog is relevant for multi-cloud or hybrid architectures. Glue Catalog can be fronted by a REST Catalog proxy if cross-cloud access is needed.

## Quick Reference

| Feature | AWS Glue Catalog v4 |
|---------|-------------------|
| Setup complexity | Low (managed service) |
| Multi-format | Iceberg, Hive |
| Multi-engine | Spark, Trino, Athena, EMR |
| Access control | IAM-based |
| Open source | No |
| Production readiness | High |

## Common Mistakes

### Wrong

```python
# Using Hive metastore as long-term Iceberg catalog on AWS
("spark.sql.catalog.my_catalog.type", "hive")
```

### Correct

```python
# GlueCatalog — managed, IAM-integrated, multi-engine
("spark.sql.catalog.DataLakeCatalog.catalog-impl",
 "org.apache.iceberg.aws.glue.GlueCatalog")
```

## Related

- [Iceberg + Glue Catalog concept](../../iceberg/concepts/glue-catalog.md)
- [DDL operations pattern](../../iceberg/patterns/ddl-operations.md)
