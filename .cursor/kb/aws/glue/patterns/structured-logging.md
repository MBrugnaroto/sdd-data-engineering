# Structured Logging for Glue Jobs

> **Purpose**: JSON structured logging for CloudWatch, `setup_logging()`, python-json-logger, field renaming, `get_logger()` wrapper
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

AWS Glue Spark ETL jobs write logs to CloudWatch Logs. Structured JSON logging makes logs queryable via CloudWatch Insights. The pattern uses `python-json-logger` to format log records as JSON, with field renaming to match CloudWatch conventions.

## The Pattern

### setup_logging()

```python
import logging
import sys

from pythonjsonlogger import jsonlogger


def setup_logging(level: str = "INFO") -> None:
    """Configure root logger for JSON output to stdout."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        jsonlogger.JsonFormatter(
            fmt="%(timestamp)s %(level)s %(name)s %(message)s",
            rename_fields={
                "asctime": "timestamp",
                "levelname": "level",
            },
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
    )

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Silence noisy Spark/Glue loggers
    for noisy in ("py4j", "botocore", "urllib3", "awsglue"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
```

### get_logger()

```python
def get_logger(name: str) -> logging.Logger:
    """Get a named logger. Call setup_logging() first."""
    return logging.getLogger(name)
```

### Usage in Pipeline

```python
from .logging import setup_logging, get_logger

logger = get_logger(__name__)

def main():
    setup_logging(level="INFO")

    logger.info("Pipeline started", extra={
        "job_name": config.job_name,
        "env": config.env,
        "consolidation_date": str(config.consolidation_date),
    })

    with ETLContext(config=config) as ctx:
        Extract(ctx=ctx, config=config).run()
        logger.info("Extract complete")

        Transform(ctx=ctx, config=config).run()
        logger.info("Transform complete")

        Load(ctx=ctx, config=config).insert_current()
        logger.info("Load complete")
```

### CloudWatch Output

```json
{
    "timestamp": "2026-04-16T10:30:00",
    "level": "INFO",
    "name": "fleet_positions.pipeline",
    "message": "Pipeline started",
    "job_name": "fleet_positions",
    "env": "prod",
    "consolidation_date": "2026-04-15"
}
```

## CloudWatch Insights Queries

```sql
-- Errors in the last 24 hours
fields @timestamp, level, name, message
| filter level = "ERROR"
| sort @timestamp desc
| limit 50

-- Pipeline duration by stage
fields @timestamp, message
| filter message like /complete/
| sort @timestamp asc

-- Filter by job_name
fields @timestamp, level, message, job_name
| filter job_name = "fleet_positions"
| sort @timestamp desc
```

## Dependency

Add `python-json-logger` to `setup.cfg` or `requirements.txt`:

```ini
# setup.cfg
[options]
install_requires =
    python-json-logger>=2.0.7
```

In Glue, install via `--additional-python-modules`:

```text
--additional-python-modules = python-json-logger==2.0.7
```

## Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| stdout, not stderr | CloudWatch captures stdout by default for Glue |
| JSON format | CloudWatch Insights can parse and query JSON fields |
| Field rename (`asctime` → `timestamp`) | Aligns with CloudWatch `@timestamp` convention |
| Silence `py4j` | Spark's JVM bridge emits thousands of DEBUG lines |
| `setup_logging()` called once at entry point | Avoids duplicate handlers from repeated imports |

## Common Mistakes

### Wrong

```python
# Using print() instead of structured logging
print(f"Processing date: {consolidation_date}")
```

### Correct

```python
logger.info("Processing date", extra={
    "consolidation_date": str(consolidation_date),
})
```

## Related

- [etl-pipeline pattern](etl-pipeline.md)
- [glue-context concept](../concepts/glue-context.md)
- [Powertools logging (Lambda)](../../lambda/patterns/powertools-logging.md)
