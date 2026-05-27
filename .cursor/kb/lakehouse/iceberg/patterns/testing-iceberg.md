# Testing with Iceberg

> **Purpose**: Session-scoped SparkSession with Iceberg extensions, multi-catalog conftest, cleanup fixtures, integration test patterns
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

Testing Iceberg tables locally uses a session-scoped SparkSession configured with Hadoop-based Iceberg catalogs (no AWS credentials required). Each medallion layer gets its own catalog and warehouse directory to prevent cross-catalog metadata interference. Autouse cleanup fixtures ensure test isolation.

## The Pattern

### conftest.py — Session-Scoped SparkSession

```python
import os
import shutil

import pytest
from _pytest.tmpdir import TempPathFactory
from pyspark.sql import SparkSession


@pytest.fixture(scope="session")
def spark(tmp_path_factory: TempPathFactory) -> SparkSession:
    """SparkSession with Iceberg extensions and per-layer Hadoop catalogs."""
    warehouse_dir = str(tmp_path_factory.mktemp("warehouse"))

    bronze_wh = os.path.join(warehouse_dir, "bronze")
    silver_wh = os.path.join(warehouse_dir, "silver")
    gold_wh = os.path.join(warehouse_dir, "gold")
    test_wh = os.path.join(warehouse_dir, "test")

    builder = (
        SparkSession.builder.appName("etl-tests")
        .config(
            "spark.sql.extensions",
            "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions",
        )
        .config("spark.sql.catalogImplementation", "in-memory")
        # Test catalog
        .config("spark.sql.catalog.test_catalog",
                "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.test_catalog.type", "hadoop")
        .config("spark.sql.catalog.test_catalog.warehouse", test_wh)
        # Layer catalogs (bronze, silver, gold)
        .config("spark.sql.catalog.bronze",
                "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.bronze.type", "hadoop")
        .config("spark.sql.catalog.bronze.warehouse", bronze_wh)
        .config("spark.sql.catalog.silver",
                "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.silver.type", "hadoop")
        .config("spark.sql.catalog.silver.warehouse", silver_wh)
        .config("spark.sql.catalog.gold",
                "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.gold.type", "hadoop")
        .config("spark.sql.catalog.gold.warehouse", gold_wh)
        # DataLakeCatalog — matches production catalog name
        .config("spark.sql.catalog.DataLakeCatalog",
                "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.DataLakeCatalog.type", "hadoop")
        .config("spark.sql.catalog.DataLakeCatalog.warehouse",
                os.path.join(warehouse_dir, "datalake"))
        # Performance settings for tests
        .config("spark.sql.shuffle.partitions", 2)
        .config("spark.default.parallelism", 2)
        .config("spark.rdd.compress", False)
        .config("spark.shuffle.compress", False)
        .config("spark.ui.enabled", False)
        .config("spark.ui.showConsoleProgress", False)
    )

    yield builder.getOrCreate()
    shutil.rmtree(warehouse_dir)
```

### Cleanup Fixture (Autouse)

```python
@pytest.fixture(autouse=True)
def cleanup_tables(spark: SparkSession):
    """Drop all tables and namespaces after each test for isolation."""
    yield
    for catalog in ("bronze", "silver", "gold", "DataLakeCatalog"):
        for ns in ("test_db",):
            try:
                for row in spark.sql(f"SHOW TABLES IN {catalog}.{ns}").collect():
                    spark.sql(f"DROP TABLE IF EXISTS {catalog}.{ns}.{row.tableName}")
                spark.sql(f"DROP NAMESPACE IF EXISTS {catalog}.{ns}")
            except Exception:
                pass
    try:
        for table in spark.catalog.listTables():
            if table.isTemporary:
                spark.catalog.dropTempView(table.name)
    except Exception:
        pass
    try:
        spark.catalog.clearCache()
    except Exception:
        pass
```

### Sample Args and Config Fixtures

```python
import sys

@pytest.fixture
def sample_args(monkeypatch):
    """Fixture to create sample Args with default values."""
    monkeypatch.setattr(sys, "argv", ["script.py"])
    return Args.parse()

@pytest.fixture
def sample_config(sample_args):
    """Fixture to create a sample ETLConfig for silver layer."""
    return ETLConfig.from_args(
        args=sample_args,
        layer="silver",
        squad="test_squad",
        database_name="test_db",
        table_name="test_table",
    )
```

### Integration Test Example

```python
def test_extract_creates_temp_view(spark, sample_config):
    """Verify Extract reads source data and registers a temp view."""
    spark.sql("CREATE NAMESPACE IF NOT EXISTS bronze.test_db")
    spark.sql("""
        CREATE TABLE bronze.test_db.positions (
            vehicleid INT, positiondate DATE,
            latitude DOUBLE, longitude DOUBLE,
            positionvalid BOOLEAN,
            year STRING, month STRING, day STRING
        ) USING iceberg
    """)
    # Insert test data and run Extract
    # Assert temp view exists and contains expected rows

def test_load_insert_current(spark, sample_config):
    """Verify Load.insert_current overwrites the target table."""
    spark.sql("CREATE NAMESPACE IF NOT EXISTS DataLakeCatalog.test_db")
    spark.sql("""
        CREATE TABLE DataLakeCatalog.test_db.test_table (
            vehicle_id INT, position_date DATE,
            dl_applied_by STRING, dl_created_at TIMESTAMP,
            dl_updated_at TIMESTAMP
        ) USING iceberg
    """)
    # Create temp view, run Load, assert target table has expected rows
```

## Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| `type=hadoop` (not Glue) | No AWS credentials needed in CI/CD or local dev |
| Separate warehouse dirs per catalog | Prevents cross-catalog metadata corruption during cleanup |
| `session` scope for SparkSession | Expensive to create — reuse across all tests |
| `autouse` cleanup | Ensures isolation without explicit teardown in each test |
| Low shuffle partitions (2) | Small test data doesn't need parallelism |

## Related

- [schema-evolution pattern](schema-evolution.md)
- [merge-operations pattern](merge-operations.md)
- [glue-catalog concept](../concepts/glue-catalog.md)
