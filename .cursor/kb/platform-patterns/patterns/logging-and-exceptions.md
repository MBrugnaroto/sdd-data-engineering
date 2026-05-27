# Logging and Exceptions (`python-json-logger` + `ETLException` hierarchy)

> **Purpose**: Standardize how Localiza ETL jobs emit logs and raise errors so CloudWatch captures structured JSON and every failure routes through a predictable exception tree. Shared by `etl-scaffolding` across all runtimes (Glue ETL, Glue Python Shell, EMR Spark, Lambda).
> **MCP Validated**: 2026-04-20

## When to Use

- Scaffolding a Glue / EMR / Lambda project — `utils/logging.py` and `utils/exceptions.py` must match this pattern.
- Deciding how to log an event or raise a failure inside an ETL job.
- Writing tests that assert exception types (`with pytest.raises(DataQualityError)`) or log field names.

## Logging — `python-json-logger`

Every job configures a **single root handler** that emits newline-delimited JSON to stdout. CloudWatch indexes the fields, so `level = "ERROR"` / `name = "my_lib.pipeline"` queries work out of the box.

### Canonical Setup

```python
from logging import INFO, Logger, StreamHandler, getLogger

from pythonjsonlogger import jsonlogger


def setup_logging(level: int = INFO) -> None:
    """Configure structured JSON logging optimized for CloudWatch."""
    handler = StreamHandler()
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
        rename_fields={"asctime": "timestamp", "levelname": "level"},
    )
    handler.setFormatter(formatter)

    root = getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(handler)


def get_logger(name: str) -> Logger:
    return getLogger(name)
```

### Renamed Fields

The stdlib defaults (`asctime`, `levelname`) are renamed so the JSON keys match what the platform expects:

| Stdlib key | Emitted key | Why |
|------------|-------------|-----|
| `asctime` | `timestamp` | Matches Iceberg audit columns and contract SLAs. |
| `levelname` | `level` | Shorter; used in dashboards. |
| `name`, `message` | *(unchanged)* | Logger name and free-form message. |

A log line looks like:

```json
{"timestamp": "2026-04-20 12:34:56,789", "name": "m7_ll_fleet_lib.pipeline", "level": "INFO", "message": "Wrote 1234 rows to context.fleet_events"}
```

### Rules

- Call `setup_logging()` **exactly once**, at the entry point — `main()` for Glue/EMR/Python Shell, `lambda_handler` for Lambda. Never inside library code.
- `root.handlers.clear()` makes `setup_logging()` idempotent (two calls still yield one handler).
- In every other module: `log = get_logger(__name__)`. Do not `print()`; do not instantiate your own handlers.
- Default level is `INFO`; tests may pass `level=logging.DEBUG`.

## Exception Hierarchy — Two Branches Under `ETLException`

Every custom exception inherits from `ETLException`. This lets operators catch "anything the pipeline raised on purpose" with one clause and lets alarms distinguish **data problems** from **infrastructure problems**.

```text
ETLException
├── DataValidationError
│   ├── SchemaValidationError(expected_schema, actual_schema)
│   └── DataQualityError(metric, expected, actual)
└── ExternalSystemError
    ├── APIConnectionError
    └── S3AccessError
```

### Canonical Implementation

```python
class ETLException(Exception):
    """Base exception for all ETL errors."""


class DataValidationError(ETLException):
    """Data validation failure."""


class SchemaValidationError(DataValidationError):
    def __init__(self, expected_schema: str, actual_schema: str) -> None:
        self.expected = expected_schema
        self.actual = actual_schema
        super().__init__(f"Schema mismatch. Expected: {expected_schema}, Got: {actual_schema}")


class DataQualityError(DataValidationError):
    def __init__(self, metric: str, expected: float, actual: float) -> None:
        self.metric = metric
        self.expected = expected
        self.actual = actual
        super().__init__(f"Quality check failed for {metric}. Expected >= {expected}, Got: {actual}")


class ExternalSystemError(ETLException):
    """Communication failure with external system."""


class APIConnectionError(ExternalSystemError):
    """API connection failure."""


class S3AccessError(ExternalSystemError):
    """S3 access failure."""
```

### Which Branch to Pick

| Symptom | Raise | Retry? |
|---------|-------|--------|
| Incoming DataFrame schema doesn't match Iceberg table | `SchemaValidationError` | No — fix the producer |
| Completeness / uniqueness / null check below threshold | `DataQualityError` | No — fix the data |
| Any other semantic invariant violated | `DataValidationError` | No |
| HTTP / REST call to upstream failed | `APIConnectionError` | Yes — transient |
| `boto3` / S3 I/O failed (NoSuchKey, AccessDenied, timeout) | `S3AccessError` | Usually yes |
| Any other third-party system (DB, queue, SaaS) | `ExternalSystemError` | Case by case |

**Rule of thumb**: `DataValidationError` means *the data is wrong*; `ExternalSystemError` means *the world is temporarily wrong*. That split drives the retry policy and the on-call playbook.

### Usage Example

```python
from m7_ll_fleet_lib.utils.exceptions import DataQualityError, ETLException, ExternalSystemError
from m7_ll_fleet_lib.utils.logging import get_logger, setup_logging

log = get_logger(__name__)


def assert_completeness(df, column: str, threshold: float = 0.95) -> None:
    actual = df.filter(df[column].isNotNull()).count() / df.count()
    if actual < threshold:
        raise DataQualityError(metric=f"completeness({column})", expected=threshold, actual=actual)


def main() -> None:
    setup_logging()
    try:
        run_pipeline()
    except DataValidationError:
        log.exception("pipeline failed with data error")
        raise
    except ExternalSystemError:
        log.exception("pipeline failed with infra error")
        raise
    except ETLException:
        log.exception("pipeline failed with other ETL error")
        raise
```

## Common Mistakes

**Wrong — bare `Exception` or stdlib errors:**

```python
raise Exception("schema does not match")       # ❌ no branch, no fields
raise ValueError("completeness too low")        # ❌ doesn't inherit ETLException
```

**Correct:**

```python
raise SchemaValidationError(expected_schema=expected, actual_schema=actual)
raise DataQualityError(metric="completeness", expected=0.95, actual=0.80)
```

**Wrong — `setup_logging()` inside library code** (reconfigures root on every call). Configure once at the entry point, then `log = get_logger(__name__)` everywhere else.

**Wrong — dropping `rename_fields`**. Dashboards query `timestamp` and `level`; keeping `asctime` / `levelname` breaks them.

```python
formatter = jsonlogger.JsonFormatter(fmt="%(asctime)s %(name)s %(levelname)s %(message)s")  # ❌
```

## See Also

- [concepts/audit-columns.md](../concepts/audit-columns.md) — `dl_created_at` / `dl_updated_at` share the same `timestamp` semantics as the log field.
- [concepts/env-and-naming.md](../concepts/env-and-naming.md) — `lib_name` convention (where `utils/logging.py` and `utils/exceptions.py` live).
- [.cursor/skills/etl-scaffolding/SKILL.md](../../../skills/etl-scaffolding/SKILL.md) — generates `utils/logging.py` and `utils/exceptions.py` matching this pattern.
- [.cursor/skills/etl-scaffolding/assets/common/src/__LIB__/utils/logging.py](../../../skills/etl-scaffolding/assets/common/src/__LIB__/utils/logging.py) — canonical source.
- [.cursor/skills/etl-scaffolding/assets/common/src/__LIB__/utils/exceptions.py](../../../skills/etl-scaffolding/assets/common/src/__LIB__/utils/exceptions.py) — canonical source.
