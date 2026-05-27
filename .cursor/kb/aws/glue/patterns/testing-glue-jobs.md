# Testing Glue Jobs

> **Purpose**: Mock GlueContext, stage-by-stage testing (Args, ETLConfig, Extract, Transform, Load), local Iceberg integration tests
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

Glue ETL tests follow a stage-by-stage strategy: unit tests for Args parsing and ETLConfig derivations, integration tests for Extract/Transform/Load using a local Spark+Iceberg session. GlueContext and Job are mocked since `awsglue` is not available outside the Glue runtime. The test SparkSession uses Hadoop-based Iceberg catalogs that mirror production catalog names.

## Test Strategy

| Stage | Test Type | Needs Spark | Mock Required |
|-------|-----------|-------------|---------------|
| Args | Unit | No | `sys.argv` monkeypatch |
| ETLConfig | Unit | No | None |
| Extract | Integration | Yes | Source tables |
| Transform | Integration | Yes | Temp views |
| Load | Integration | Yes | Target Iceberg tables |
| ETLContext | Unit | No | `GlueContext`, `Job` |

## 1. Testing Args

```python
import sys
from datetime import date

def test_args_defaults(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["script.py"])
    args = Args.parse()
    assert args.JOB_NAME == "local"
    assert args.env == "dev"
    assert args.evolve_schema is False

def test_args_custom(monkeypatch):
    monkeypatch.setattr(sys, "argv", [
        "script.py",
        "--JOB_NAME", "fleet_positions",
        "--start_date", "2026-04-15",
        "--end_date", "2026-04-16",
        "--env", "prod",
        "--evolve-schema",
    ])
    args = Args.parse()
    assert args.JOB_NAME == "fleet_positions"
    assert args.start_date == date(2026, 4, 15)
    assert args.end_date == date(2026, 4, 16)
    assert args.evolve_schema is True
```

## 2. Testing ETLConfig

```python
from datetime import date

def test_config_output_bucket(sample_args):
    # sample_args.env = "hml" → env_suffix = "-hml"
    config = ETLConfig.from_args(
        args=sample_args, layer="context", squad="ll/ds/sp/hal",
        database_name="m7_dl_context_hal", table_name="fleet_positions",
    )
    assert config.output_bucket == "s3a://m7-us-east-1-context-hml/ll/ds/sp/hal"
    assert config.source_layer == "raw"

def test_config_consolidation_date(monkeypatch):
    monkeypatch.setattr(sys, "argv", [
        "script.py", "--start_date", "2026-04-15",
    ])
    args = Args.parse()
    config = ETLConfig.from_args(
        args=args, layer="silver", squad="fleet",
        database_name="db", table_name="tbl",
    )
    assert config.consolidation_date == date(2026, 4, 15)
```

## 3. Testing Extract (Integration)

```python
def test_extract_creates_temp_view(spark, sample_config):
    spark.sql("CREATE NAMESPACE IF NOT EXISTS bronze.test_db")
    spark.sql("""
        CREATE TABLE bronze.test_db.source_table (
            vehicle_id INT, position_date DATE,
            latitude DOUBLE, longitude DOUBLE,
            year STRING, month STRING, day STRING
        ) USING iceberg
    """)

    spark.sql("""
        INSERT INTO bronze.test_db.source_table VALUES
        (1, DATE '2026-04-15', -23.5, -46.6, '2026', '04', '15'),
        (2, DATE '2026-04-15', -23.6, -46.7, '2026', '04', '15')
    """)

    ctx = MockETLContext(spark=spark)
    Extract(ctx=ctx, config=sample_config).run()

    result = spark.sql("SELECT * FROM vw_raw_data")
    assert result.count() == 2
```

## 4. Testing Transform (Integration)

```python
def test_transform_adds_audit_columns(spark, sample_config):
    spark.createDataFrame([
        (1, "2026-04-15", -23.5, -46.6),
        (2, "2026-04-15", None, -46.7),
    ], ["vehicle_id", "position_date", "latitude", "longitude"]
    ).createOrReplaceTempView("vw_raw_data")

    ctx = MockETLContext(spark=spark)
    Transform(ctx=ctx, config=sample_config).run()

    result = spark.sql("SELECT * FROM vw_transformed")
    assert result.count() == 1  # null latitude filtered
    assert "dl_applied_by" in result.columns
    assert "dl_created_at" in result.columns
```

## 5. Testing Load (Integration)

```python
def test_load_insert_current(spark, sample_config):
    spark.sql("CREATE NAMESPACE IF NOT EXISTS DataLakeCatalog.test_db")
    spark.sql("""
        CREATE TABLE DataLakeCatalog.test_db.test_table (
            vehicle_id INT, position_date STRING,
            latitude DOUBLE, longitude DOUBLE,
            dl_applied_by STRING, dl_created_at TIMESTAMP,
            dl_updated_at TIMESTAMP
        ) USING iceberg
    """)

    spark.createDataFrame([
        (1, "2026-04-15", -23.5, -46.6, "test.py",
         "2026-04-16 10:00:00", "2026-04-16 10:00:00"),
    ], ["vehicle_id", "position_date", "latitude", "longitude",
        "dl_applied_by", "dl_created_at", "dl_updated_at"]
    ).createOrReplaceTempView("vw_transformed")

    ctx = MockETLContext(spark=spark)
    Load(ctx=ctx, config=sample_config).insert_current()

    result = spark.sql("SELECT * FROM DataLakeCatalog.test_db.test_table")
    assert result.count() == 1
```

## 6. Mocking ETLContext

```python
from dataclasses import dataclass
from unittest.mock import MagicMock

from pyspark.sql import SparkSession


@dataclass
class MockETLContext:
    """Minimal context for tests — uses existing SparkSession, no Glue."""
    spark: SparkSession
    glue_context: MagicMock = None
    job: MagicMock = None

    def __post_init__(self):
        self.glue_context = MagicMock()
        self.job = MagicMock()
```

## conftest.py Fixtures

The SparkSession and cleanup fixtures are defined in the Iceberg testing pattern. Additionally, Glue tests need:

```python
@pytest.fixture
def sample_args(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["script.py"])
    return Args.parse()

@pytest.fixture
def sample_config(sample_args):
    return ETLConfig.from_args(
        args=sample_args, layer="silver", squad="test",
        database_name="test_db", table_name="test_table",
    )
```

## Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| Mock GlueContext, not Spark | `awsglue` isn't available locally, but Spark+Iceberg runs natively |
| Stage-by-stage tests | Each E/T/L is independently testable via temp views |
| Real Iceberg tables in tests | Catches SQL errors, schema mismatches, partition issues |
| `DataLakeCatalog` name in tests | Matches production catalog name — SQL queries run unchanged |

## Related

- [testing-iceberg (Iceberg)](../../../lakehouse/iceberg/patterns/testing-iceberg.md)
- [etl-pipeline pattern](etl-pipeline.md)
- [spark-testing (testing KB)](../../../testing/patterns/spark-testing.md)
