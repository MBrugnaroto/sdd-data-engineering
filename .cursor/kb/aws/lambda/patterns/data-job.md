# Lambda as a Data Job — Polars/Athena + Iceberg (optional)

> **Purpose**: Lambda function archetype for scheduled/event-driven data jobs that read sources via Polars or Athena SQL, optionally write to Iceberg, and use `LambdaConfig` + event payload for per-invocation parameters
> **Confidence**: 0.85
> **MCP Validated**: 2026-04-22

## When to Use

Use the **Lambda data-job archetype** (this pattern) when:

- The workload fits Lambda's constraints (**≤15 min**, **≤250 MB** unzipped, 1-10 GB ephemeral storage).
- The pipeline is a per-date / per-partition slice (daily consolidation, API→Iceberg backfill, Athena-driven refresh).
- Input volumes are small-to-medium (typical: tens of MB to a few GB via Polars; any size via Athena SQL that runs server-side).
- You want **no Spark cluster** and a cheap, event-driven execution.

Use a different archetype instead when:

- **S3-triggered file processing** with Powertools logging / batch processing → see [lambda/patterns/file-processing.md](./file-processing.md) + [lambda/patterns/powertools-logging.md](./powertools-logging.md). That archetype belongs to the `lambda-builder` agent; it uses SAM, S3 event shapes, Powertools idioms.
- **Spark ETL needs** → use `glue-etl` or `emr-spark` (see [runtime-matrix](../../runtime-matrix.md)).
- **Python Shell fits the same role but you already pay for Glue** → use `glue-python-shell` (cheaper for sustained throughput, no 15-min limit).

## Project Shape

The [`etl-scaffolding`](../../../../skills/etl-scaffolding/SKILL.md) skill generates this archetype. High-level layout:

```text
{project_name}/
├── build.sh                   # zip packaging (not wheel — Lambda requires a single zip)
├── buildspec.yml              # uploads zip to s3://m7-ds-lambda-artifacts{ENV}/...
├── pipeline/
│   └── {job_name}.py          # lambda_handler(event, context)
├── src/
│   └── {lib_name}/
│       ├── config.py          # LambdaConfig (env vars + event payload)
│       ├── etl/               # engine=polars: extract/transform/load.py; engine=athena: handler.py
│       └── utils/
│           ├── logging.py
│           └── schema_evolution_runner.py   # only if destination=iceberg
└── tests/
    └── conftest.py            # fixtures: boto3/moto + sample_event
```

Key differences vs the Spark runtimes:

1. **Entry point** is `lambda_handler(event, context)`, not `main()`.
2. **No `args.py`**: per-invocation parameters come from `event` (payload), stable config from `os.environ`.
3. **No `context.py`**: there is no SparkSession lifecycle to manage.
4. **Build** produces a `.zip` with dependencies vendored in, not a wheel (Lambda does not load loose wheels).
5. **Timeout** is a hard 15 min; size limit 250 MB unzipped (without layers).

## `LambdaConfig` — combining env vars and event

`LambdaConfig` is the Lambda analog of `ETLConfig`. Env vars carry **stable** configuration (set by infra on function creation); the event payload carries **per-invocation** parameters (dates, flags).

```python
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any


@dataclass
class LambdaConfig:
    """Configuration assembled from Lambda event payload and environment variables.

    Env vars (set by infra): ENV, DATABASE_NAME, TABLE_NAME, LAYER, SQUAD
    Event fields (per invocation): start_date, end_date, evolve_schema (optional)
    """

    env: str
    start_date: date
    end_date: date
    evolve_schema: bool

    layer: str | None
    squad: str
    database_name: str | None
    table_name: str | None

    def __post_init__(self) -> None:
        env_suffix = "-hml" if self.env.upper() != "PROD" else ""
        self.consolidation_date = self.start_date
        self.applied_by: str = os.environ.get("AWS_LAMBDA_FUNCTION_NAME", "lambda")
        if self.layer:
            self.source_layer = "context" if self.layer == "semantic" else "raw"
            # Lambda uses s3:// (no Hadoop FS). See bucket-and-path-conventions.
            self.output_bucket = (
                f"s3://m7-us-east-1-{self.layer}{env_suffix}/{self.squad}"
            )

    @property
    def year(self) -> str: return str(self.consolidation_date.year)

    @property
    def month(self) -> str: return str(self.consolidation_date.month).zfill(2)

    @property
    def day(self) -> str: return str(self.consolidation_date.day).zfill(2)

    @classmethod
    def from_event(cls, event: dict[str, Any]) -> "LambdaConfig":
        def parse_date(s: str | None, default: date) -> date:
            return datetime.strptime(s, "%Y-%m-%d").date() if s else default

        yesterday = (datetime.now() - timedelta(days=1)).date()
        today = datetime.now().date()

        return cls(
            env=os.environ.get("ENV", "dev"),
            start_date=parse_date(event.get("start_date"), yesterday),
            end_date=parse_date(event.get("end_date"), today),
            evolve_schema=bool(event.get("evolve_schema", False)),
            layer=os.environ.get("LAYER"),
            squad=os.environ.get("SQUAD", ""),
            database_name=os.environ.get("DATABASE_NAME"),
            table_name=os.environ.get("TABLE_NAME"),
        )

    def new_consolidation(self, consolidation_date: date) -> None:
        self.consolidation_date = consolidation_date
```

`output_bucket` follows the canonical `s3://m7-us-east-1-{layer}{env_suffix}/{squad}` form (Lambda uses `s3://`, not `s3a://` — see [bucket-and-path-conventions](../../../platform-patterns/patterns/bucket-and-path-conventions.md)).

## Entry Point

### Variant `engine=polars`

```python
from atlas.utils.basic_functions import date_range

from {lib_name}.config import LambdaConfig
from {lib_name}.etl.extract import Extract
from {lib_name}.etl.transform import Transform
from {lib_name}.etl.load import Load
from {lib_name}.utils.logging import setup_logging


def lambda_handler(event: dict, context) -> dict:
    setup_logging()
    config = LambdaConfig.from_event(event)

    if config.evolve_schema:
        from {lib_name}.utils.schema_evolution_runner import run_schema_evolution
        run_schema_evolution(config)
        return {"status": "schema_evolved"}

    for dt in date_range(config.start_date, config.end_date):
        config.new_consolidation(consolidation_date=dt)
        dfs = Extract(config=config).get_data()
        result = Transform(config=config).consolidate(dfs)
        Load(config=config).persist(result)

    return {"status": "ok"}
```

### Variant `engine=athena`

```python
from {lib_name}.config import LambdaConfig
from {lib_name}.etl.handler import run
from {lib_name}.utils.logging import setup_logging


def lambda_handler(event: dict, context) -> dict:
    setup_logging()
    config = LambdaConfig.from_event(event)

    if config.evolve_schema:
        from {lib_name}.utils.schema_evolution_runner import run_schema_evolution
        run_schema_evolution(config)
        return {"status": "schema_evolved"}

    run(config, event)
    return {"status": "ok"}
```

## Build — zip packaging

```bash
#!/usr/bin/env bash
set -euo pipefail
rm -rf build target
mkdir -p build target
pip install --target build/ --upgrade .
cp pipeline/{job_name}.py build/
(cd build && zip -r ../target/{project_name}.zip .)
```

Deploy: the `buildspec.yml` uploads `target/{project_name}.zip` to `s3://m7-ds-lambda-artifacts{ENV}/{squad}/{project_name}/{project_name}.zip`. The `aws lambda update-function-code` call (or equivalent infra wiring) lives outside the project repo.

## Limits and Red Flags

| Limit | Value | Red flag |
|-------|-------|----------|
| Execution timeout | 15 min | Reconsider if a date-range slice can exceed it under load |
| Zip size (no layers) | 250 MB uncompressed | Polars + pyarrow + boto3 + atlas already ~100 MB — monitor |
| Ephemeral storage | 512 MB default, up to 10 GB | If you need more, use a different runtime |
| Memory | 128 MB–10 GB (CPU scales with memory) | Undersizing memory silently throttles CPU |
| Cold start | 2-5 s typical for this package shape | For scheduled jobs this is fine; for sync HTTP, consider SnapStart |

## Related

- [lambda-event-shape concept](../concepts/lambda-event-shape.md) — canonical event payload fields
- [lambda-handler concept](../concepts/lambda-handler.md) — generic Lambda handler basics
- [powertools-logging pattern](./powertools-logging.md) — alternative logging style for S3-trigger archetype
- [runtime-matrix (cross-cutting)](../../runtime-matrix.md) — when to pick Lambda vs other runtimes
- [bucket-and-path-conventions](../../../platform-patterns/patterns/bucket-and-path-conventions.md) — `s3://` scheme + `m7-ds-lambda-artifacts{ENV}` naming
- [`etl-scaffolding` skill](../../../../skills/etl-scaffolding/SKILL.md) — generates this archetype end-to-end
