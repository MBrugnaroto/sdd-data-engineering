from dataclasses import dataclass
from typing import Any

from atlas.aws.glue import init_glue_spark_contexts
from awsglue.job import Job

from .config import ETLConfig


@dataclass
class ETLContext:
    """AWS Glue job lifecycle manager.

    Wraps Spark and Glue context initialisation, Iceberg catalog
    configuration, and the ``job.init`` / ``job.commit`` / ``spark.stop``
    lifecycle behind a context-manager interface.

    Usage::

        with ETLContext(config=config) as ctx:
            # ctx.spark and ctx.glue_context are ready
            ...
        # job.commit() called on success, spark.stop() always called
    """

    config: ETLConfig

    def __post_init__(self):
        spark_configs: list[tuple[str, str]] = [
            # Iceberg + Glue + S3
            ("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions"),
            ("spark.sql.catalog.DataLakeCatalog", "org.apache.iceberg.spark.SparkCatalog"),
            ("spark.sql.catalog.DataLakeCatalog.warehouse", self.config.output_bucket),
            ("spark.sql.catalog.DataLakeCatalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog"),
            ("spark.sql.catalog.DataLakeCatalog.io-impl", "org.apache.iceberg.aws.s3.S3FileIO"),
            ("spark.sql.catalog.DataLakeCatalog.http-client.apache.max-connections", "3000"),
            # Serialization and base performance
            ("spark.serializer", "org.apache.spark.serializer.KryoSerializer"),
            # Vectorization and Parquet/Iceberg reading
            ("spark.sql.iceberg.vectorization.enabled", "true"),
            ("spark.sql.parquet.enableVectorizedReader", "true"),
        ]

        self.glue_context, self.spark = init_glue_spark_contexts(spark_configs=spark_configs)
        self.job = Job(self.glue_context)

    def __enter__(self) -> "ETLContext":
        self.job.init(self.config.applied_by, {})
        return self

    def __exit__(self, exc_type: type | None, exc_val: BaseException | None, exc_tb: Any) -> bool:
        try:
            if exc_type is None:
                self.job.commit()
        finally:
            self.spark.stop()
        return False  # do not suppress exceptions
