# SparkSession for EMR Serverless + Iceberg + Glue Catalog

> **Purpose**: The `SparkSession.builder` config block used by EMR Serverless ETL — pure PySpark (no `awsglue`), wired to Iceberg + AWS Glue Catalog + S3FileIO
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-22

## Overview

EMR Serverless does not ship the `awsglue` SDK, so Localiza's EMR Spark jobs build their `SparkSession` directly via `SparkSession.builder` with Iceberg + AWS Glue Catalog configs. The resulting session behaves identically to the Glue ETL session for read/write/MERGE operations on `DataLakeCatalog.{db}.{table}` — only the lifecycle around the session is different (no `Job.init/commit`).

## The `ETLContext` for EMR

```python
from dataclasses import dataclass

from pyspark.sql import SparkSession

from .config import ETLConfig


@dataclass
class ETLContext:
    """EMR Serverless Spark job lifecycle manager.

    Creates a SparkSession configured with Iceberg + AWS Glue Catalog so the
    job can read/write ``DataLakeCatalog.{db}.{table}`` tables. Unlike the
    Glue ETL runtime, there is no GlueContext or awsglue.job.Job: EMR
    Serverless does not expose those APIs and commits are implicit.
    """

    config: ETLConfig

    def __post_init__(self):
        self.spark: SparkSession = (
            SparkSession.builder
                .appName(self.config.applied_by)
                .config("spark.sql.extensions",
                        "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
                .config("spark.sql.catalog.DataLakeCatalog",
                        "org.apache.iceberg.spark.SparkCatalog")
                .config("spark.sql.catalog.DataLakeCatalog.warehouse",
                        self.config.output_bucket)
                .config("spark.sql.catalog.DataLakeCatalog.catalog-impl",
                        "org.apache.iceberg.aws.glue.GlueCatalog")
                .config("spark.sql.catalog.DataLakeCatalog.io-impl",
                        "org.apache.iceberg.aws.s3.S3FileIO")
                .config("spark.sql.catalog.DataLakeCatalog.http-client.apache.max-connections",
                        "3000")
                .config("spark.serializer",
                        "org.apache.spark.serializer.KryoSerializer")
                .config("spark.sql.iceberg.vectorization.enabled", "true")
                .config("spark.sql.parquet.enableVectorizedReader", "true")
                .getOrCreate()
        )

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.spark.stop()
        return False
```

`config.output_bucket` follows the canonical `s3a://m7-us-east-1-{layer}{env_suffix}/{squad}` form. See [bucket-and-path-conventions](../../../platform-patterns/patterns/bucket-and-path-conventions.md).

## Config Reference (same values as Glue ETL)

The Iceberg/Glue/S3FileIO config block is **identical** to the one used under Glue ETL — only the delivery is different (builder vs `SparkContext._conf`). Refer to [aws/glue/concepts/spark-configs.md](../../glue/concepts/spark-configs.md) for the per-config rationale; the same rules apply here.

## Diffs vs Glue ETL `ETLContext`

| Item | Glue ETL | EMR Spark |
|------|----------|-----------|
| `from awsglue.job import Job` | ✅ | ❌ (not installed) |
| `from atlas.aws.glue import init_glue_spark_contexts` | ✅ | ❌ |
| `GlueContext(sc)` | ✅ | ❌ |
| `Job.init(applied_by, {})` / `Job.commit()` | ✅ | ❌ (commits are implicit) |
| Session creation | `init_glue_spark_contexts` | `SparkSession.builder…getOrCreate()` |
| `spark.stop()` on exit | ✅ | ✅ |
| Extract/Transform/Load code | Identical | Identical |

The downstream `Extract`/`Transform`/`Load` dataclasses are **byte-for-byte identical** between Glue ETL and EMR Spark — only the `ETLContext` and the entry-point wrapper differ.

## Anti-Patterns (on EMR)

- **Importing `awsglue`**: the module is not on the EMR Serverless image; the job will fail at startup. Use pure PySpark.
- **Calling `ctx.job.commit()`**: there is no `Job` object. Iceberg commits happen per `INSERT`/`MERGE` statement.
- **Setting `output_bucket` by hand**: derive it from `layer` + `env_suffix` in `ETLConfig` — never hard-code bucket names.
- **Relying on Spark defaults for Iceberg**: the EMR image has Iceberg jars available, but the `spark.sql.extensions` + `spark.sql.catalog.*` settings must still be passed explicitly.

## Related

- [emr-serverless concept](./emr-serverless.md) — runtime overview
- [emr-etl-decomposition pattern](../patterns/emr-etl-decomposition.md) — full Args/Config/E/T/L diff vs Glue
- [glue spark-configs](../../glue/concepts/spark-configs.md) — same config values, different delivery
- [bucket-and-path-conventions](../../../platform-patterns/patterns/bucket-and-path-conventions.md) — `s3a://` vs `s3://` scheme rule
