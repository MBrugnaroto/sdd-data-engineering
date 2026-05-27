# Spark Configurations for Glue + Iceberg

> **Purpose**: Iceberg extensions, SparkCatalog with GlueCatalog, S3FileIO, KryoSerializer, vectorized reader, HTTP connection tuning
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

AWS Glue Spark ETL jobs require specific Spark configurations to work with Apache Iceberg tables through the AWS Glue Data Catalog. These configs enable Iceberg SQL syntax, map the `DataLakeCatalog` logical name to the Glue metastore, and optimize I/O. The configs are typically set on the `SparkContext._conf` before `GlueContext` creates the session.

## The Configurations

### Full Config Block

```python
SPARK_CONFIGS = [
    # Iceberg SQL extensions (MERGE INTO, partition evolution, time travel)
    ("spark.sql.extensions",
     "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions"),

    # DataLakeCatalog — logical catalog name used in all SQL/DataFrame code
    ("spark.sql.catalog.DataLakeCatalog",
     "org.apache.iceberg.spark.SparkCatalog"),
    ("spark.sql.catalog.DataLakeCatalog.catalog-impl",
     "org.apache.iceberg.aws.glue.GlueCatalog"),
    ("spark.sql.catalog.DataLakeCatalog.warehouse",
     f"s3a://m7-us-east-1-{layer}{env_suffix}/{squad}/{table_name}"),
    ("spark.sql.catalog.DataLakeCatalog.io-impl",
     "org.apache.iceberg.aws.s3.S3FileIO"),

    # HTTP connection pool — increase for high-concurrency writes
    ("spark.sql.catalog.DataLakeCatalog.http-client.apache.max-connections",
     "3000"),

    # Serialization — Kryo is ~10x faster than Java serialization
    ("spark.serializer",
     "org.apache.spark.serializer.KryoSerializer"),

    # Vectorized reads — columnar batch processing for Parquet/Iceberg
    ("spark.sql.iceberg.vectorization.enabled", "true"),
    ("spark.sql.parquet.enableVectorizedReader", "true"),
]
```

### Applying Configs

```python
from pyspark.context import SparkContext

sc = SparkContext()
for key, value in SPARK_CONFIGS:
    sc._conf.set(key, value)

# GlueContext inherits configs from SparkContext
glue_context = GlueContext(sc)
spark = glue_context.spark_session
```

## Config Reference

| Config | Purpose | Default |
|--------|---------|---------|
| `spark.sql.extensions` | Enables Iceberg SQL syntax | Required |
| `spark.sql.catalog.{name}` | Registers catalog with SparkCatalog | Required |
| `spark.sql.catalog.{name}.catalog-impl` | GlueCatalog for AWS, HadoopCatalog for tests | Required |
| `spark.sql.catalog.{name}.warehouse` | S3 path for data files | Required |
| `spark.sql.catalog.{name}.io-impl` | S3FileIO for S3, default for local | Required for S3 |
| `spark.sql.catalog.{name}.http-client.apache.max-connections` | HTTP pool for Glue API calls | 200 |
| `spark.serializer` | KryoSerializer for performance | JavaSerializer |
| `spark.sql.iceberg.vectorization.enabled` | Columnar batch reads from Iceberg | false |
| `spark.sql.parquet.enableVectorizedReader` | Columnar reads from Parquet | true |

## Warehouse Path Convention

The warehouse path determines where Iceberg stores data files and metadata on S3:

```text
s3a://m7-us-east-1-{layer}{env_suffix}/{squad}/{table_name}/

Examples:
  s3a://m7-us-east-1-context-hml/ll/ds/sp/hal/fleet_positions/
  s3a://m7-us-east-1-semantic/ll/ds/bi/analytics/daily_metrics/
```

Canonical rules (see [bucket-and-path-conventions](../../../platform-patterns/patterns/bucket-and-path-conventions.md) for the full spec):

- `{layer}` is always `raw` / `context` / `semantic`. Medallion aliases (`bronze`/`silver`/`gold`) are normalized **before** composing the bucket name.
- `env_suffix` is `-hml` in homolog and **empty** in prod. There is no `-prod`, `-dev`, or `-uat` suffix. There is no `-layer-` or `-zone-` infix on layer buckets.

## Environment-Based Config

The `output_bucket` is always derived from `layer` + `env_suffix`. The canonical template lives in the [`etl-scaffolding`](../../../../skills/etl-scaffolding/SKILL.md) skill; do **not** hard-code bucket names or invent alternative patterns.

```python
env_suffix = "-hml" if self.env.upper() != "PROD" else ""
self.output_bucket = f"m7-us-east-1-{self.layer}{env_suffix}/{self.squad}"
```

## Test vs Production Configs

| Setting | Production (Glue) | Test (Local) |
|---------|-------------------|--------------|
| Catalog impl | `GlueCatalog` | `hadoop` (type) |
| IO impl | `S3FileIO` | Default (local filesystem) |
| Warehouse | `s3a://bucket/path` | Temp directory |
| HTTP connections | 3000 | Not needed |
| Serializer | Kryo | Default |
| Shuffle partitions | 200 (Spark default) | 2 |

## Common Mistakes

### Wrong

```python
# Setting configs after GlueContext is created — too late
glue_context = GlueContext(SparkContext())
spark = glue_context.spark_session
spark.conf.set("spark.sql.catalog.DataLakeCatalog", "...")  # ignored
```

### Correct

```python
# Set configs on SparkContext before GlueContext
sc = SparkContext()
sc._conf.set("spark.sql.catalog.DataLakeCatalog", "...")
glue_context = GlueContext(sc)
```

## Related

- [glue-context concept](glue-context.md)
- [etl-pipeline pattern](../patterns/etl-pipeline.md)
- [Glue Catalog (Iceberg)](../../../lakehouse/iceberg/concepts/glue-catalog.md)
- [Glue Catalog config (catalog sub-domain)](../../../lakehouse/catalog/concepts/glue-catalog-config.md)
