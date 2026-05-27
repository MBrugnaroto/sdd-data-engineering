# ETL Exception Hierarchy

> **Purpose**: Structured exception hierarchy for data pipelines — data validation, schema checks, external system errors
> **MCP Validated**: 2026-04-16

## When to Use

- Building ETL pipelines that need granular error categorization
- Differentiating between recoverable (retry) and non-recoverable (fail) errors
- Integrating with structured logging to tag errors by category
- Glue, EMR, or Lambda-based data processing jobs

## Implementation

### Exception Hierarchy

```python
class ETLException(Exception):
    """Base exception for all ETL pipeline errors."""
    def __init__(self, message: str, *, stage: str = "unknown") -> None:
        self.stage = stage
        super().__init__(message)

    def __str__(self) -> str:
        return f"[{self.stage}] {super().__str__()}"


# ── Data Validation Errors (non-recoverable) ──────────────────

class DataValidationError(ETLException):
    """Data does not meet quality or schema expectations."""
    pass


class SchemaValidationError(DataValidationError):
    """Schema mismatch between expected and actual DataFrame."""
    def __init__(
        self, message: str, *,
        expected_columns: list[str] | None = None,
        actual_columns: list[str] | None = None,
        stage: str = "extract",
    ) -> None:
        self.expected_columns = expected_columns or []
        self.actual_columns = actual_columns or []
        super().__init__(message, stage=stage)


class DataQualityError(DataValidationError):
    """Data quality checks failed (nulls, duplicates, range violations)."""
    def __init__(
        self, message: str, *,
        check_name: str = "",
        failed_records: int = 0,
        stage: str = "transform",
    ) -> None:
        self.check_name = check_name
        self.failed_records = failed_records
        super().__init__(message, stage=stage)


# ── External System Errors (potentially recoverable) ──────────

class ExternalSystemError(ETLException):
    """Failure communicating with an external service."""
    pass


class APIConnectionError(ExternalSystemError):
    """HTTP/API endpoint unreachable or returned an error."""
    def __init__(
        self, message: str, *,
        endpoint: str = "",
        status_code: int | None = None,
        stage: str = "extract",
    ) -> None:
        self.endpoint = endpoint
        self.status_code = status_code
        super().__init__(message, stage=stage)


class S3AccessError(ExternalSystemError):
    """S3 bucket/key access denied or not found."""
    def __init__(
        self, message: str, *,
        bucket: str = "",
        key: str = "",
        stage: str = "extract",
    ) -> None:
        self.bucket = bucket
        self.key = key
        super().__init__(message, stage=stage)
```

### Hierarchy at a Glance

```text
ETLException
├── DataValidationError
│   ├── SchemaValidationError
│   └── DataQualityError
└── ExternalSystemError
    ├── APIConnectionError
    └── S3AccessError
```

## Usage in ETL Stages

```python
import logging
logger = logging.getLogger(__name__)

def run_extract(spark, config):
    try:
        df = spark.sql(f"SELECT * FROM {config.source_layer}.{config.database_name}.source_table")
        if df.rdd.isEmpty():
            raise DataValidationError(
                f"No data found for {config.consolidation_date}",
                stage="extract",
            )
        expected = {"vehicle_id", "position_date", "latitude", "longitude"}
        actual = set(df.columns)
        if not expected.issubset(actual):
            raise SchemaValidationError(
                f"Missing columns: {expected - actual}",
                expected_columns=list(expected),
                actual_columns=list(actual),
                stage="extract",
            )
        df.createOrReplaceTempView("vw_raw_data")
    except ETLException:
        raise
    except Exception as e:
        raise ExternalSystemError(f"Extract failed: {e}", stage="extract") from e
```

## Handling Strategy

| Error Type | Retry? | Action |
|------------|--------|--------|
| `SchemaValidationError` | No | Alert data team, quarantine input |
| `DataQualityError` | No | Log failed records, write to dead-letter |
| `APIConnectionError` | Yes | Exponential backoff, max 3 retries |
| `S3AccessError` | Yes (transient) | Retry once, then fail with IAM diagnostic |

## See Also

- [Error Handling](error-handling.md)
- [Context Managers](../concepts/context-managers.md)
- [ETL Pipeline Decomposition (Glue)](../../aws/glue/patterns/etl-pipeline.md)
- [Structured Logging (Glue)](../../aws/glue/patterns/structured-logging.md)
