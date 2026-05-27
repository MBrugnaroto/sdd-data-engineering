from dataclasses import dataclass
from typing import Any

from pyspark.sql import SparkSession

from .config import ETLConfig


@dataclass
class ETLContext:
    """EMR Serverless Spark job lifecycle manager.

    Creates a SparkSession configured with Iceberg + AWS Glue Catalog so
    the job can read/write ``DataLakeCatalog.{db}.{table}`` tables.

    Unlike the AWS Glue ETL runtime, there is **no** ``GlueContext`` or
    ``awsglue.job.Job`` here — EMR Serverless doesn't provide those APIs
    and commits are implicit.  ``spark.stop()`` is still called in the
    context manager ``__exit__`` for a clean shutdown.
    """

    config: ETLConfig

    def __post_init__(self):
        self.spark: SparkSession = (
            SparkSession.builder
            .appName(self.config.applied_by)
            .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
            .config("spark.sql.catalog.DataLakeCatalog", "org.apache.iceberg.spark.SparkCatalog")
            .config("spark.sql.catalog.DataLakeCatalog.warehouse", self.config.output_bucket)
            .config("spark.sql.catalog.DataLakeCatalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog")
            .config("spark.sql.catalog.DataLakeCatalog.io-impl", "org.apache.iceberg.aws.s3.S3FileIO")
            .config("spark.sql.catalog.DataLakeCatalog.http-client.apache.max-connections", "3000")
            .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer")
            .config("spark.sql.iceberg.vectorization.enabled", "true")
            .config("spark.sql.parquet.enableVectorizedReader", "true")
            .getOrCreate()
        )

    def __enter__(self) -> "ETLContext":
        return self

    def __exit__(self, exc_type: type | None, exc_val: BaseException | None, exc_tb: Any) -> bool:
        self.spark.stop()
        return False  # do not suppress exceptions
