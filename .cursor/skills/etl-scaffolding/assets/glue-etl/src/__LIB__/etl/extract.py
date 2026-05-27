from dataclasses import dataclass

from pyspark.sql import SparkSession

from ..config import ETLConfig
from ..utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class Extract:
    """Extraction stage — reads source Iceberg tables and registers Spark temporary views."""

    spark: SparkSession
    config: ETLConfig

    def __post_init__(self):
        self.daily_partition_clause: str = (
            f"year = '{self.config.year}' AND "
            f"month = '{self.config.month}' AND "
            f"day = '{self.config.day}'"
        )

    def _run_query(
        self,
        database_name: str,
        table_name: str,
        columns: str,
        condition: str | None = None,
        cache_df: bool = False,
    ) -> None:
        """Execute a SQL query against a source Iceberg table and create a temp view.

        Reads the specified columns from ``{database_name}.{table_name}``
        filtered by the current consolidation date partition (year/month/day)
        and registers the result as a Spark temporary view named
        ``vw_{table_name}`` — consumed downstream by Transform.

        Args:
            database_name: Source database in the Glue Catalog.
            table_name: Source table.
            columns: Comma-separated column expressions for the SELECT.
            condition: Optional extra WHERE predicate (ANDed to partition clause).
            cache_df: If True, the resulting DataFrame is cached before the view.
        """
        SQL = f"""
            SELECT
                {columns}
            FROM {database_name}.{table_name}
            WHERE
                {self.daily_partition_clause} {f"AND {condition}" if condition else ""}
        """

        logger.debug("Executing SQL: %s", SQL)
        df = self.spark.sql(SQL)
        if cache_df:
            df = df.cache()

        df.createOrReplaceTempView(f"vw_{table_name}")

    def get_data(self) -> None:
        """Extract data from sources for the current consolidation date.

        TODO: implement — call ``self._run_query(...)`` once per source
        table.  Each call creates a ``vw_{table_name}`` temp view that
        Transform will consume.

        Example::

            self._run_query(
                database_name="your_source_db",
                table_name="your_source_table",
                columns="col1, col2, col3",
                condition="status = 'active'",
                cache_df=True,
            )
        """
        raise NotImplementedError("Implement get_data() with your source queries")
