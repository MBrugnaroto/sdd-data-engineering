# Glue Python Shell Jobs

> **Purpose**: Glue Python Shell job structure — argparse-based CLI, boto3 usage, no Spark dependency
> **Confidence**: 0.85
> **MCP Validated**: 2026-04-22

## Overview

AWS Glue Python Shell jobs run Python scripts without Apache Spark, using a standard Python environment with boto3, pandas/polars, pyarrow, and other libraries. They are suited for lightweight tasks: API calls, file processing, metadata operations, Athena SQL orchestration, and any single-node workload that does not need distributed computing.

## When to Use Python Shell vs Spark ETL

| Factor | Python Shell | Spark ETL |
|--------|-------------|-----------|
| Data volume | < 1 GB | > 1 GB |
| Processing | Single-node, sequential | Distributed, parallel |
| Cost | 0.0044 USD/DPU-second (1 DPU max) | 0.44 USD/DPU-hour (2+ DPUs) |
| Startup time | ~20 seconds | ~90-120 seconds |
| Use cases | API ingestion, S3 ops, Athena orchestration | ETL aggregations, joins |
| Iceberg writes | Via Athena SQL (INSERT/MERGE) | Native (Spark + Iceberg) |

## CLI Argument Parsing — argparse (not getResolvedOptions)

Python Shell jobs parse arguments with **stdlib `argparse` + `parse_known_args`**, exactly like the other runtimes (`glue-etl`, `emr-spark`, `lambda` via env vars). This is the canonical pattern enforced by the [`etl-scaffolding`](../../../../skills/etl-scaffolding/SKILL.md) skill.

```python
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta


@dataclass
class Args:
    JOB_NAME: str = "local"
    start_date: date = field(default_factory=lambda: date.today() - timedelta(days=1))
    end_date: date = field(default_factory=date.today)
    env: str = "dev"
    evolve_schema: bool = False

    @staticmethod
    def parse() -> "Args":
        import argparse
        parser = argparse.ArgumentParser()
        parser.add_argument("--JOB_NAME", default="local")
        parser.add_argument("--start_date", default="")
        parser.add_argument("--end_date", default="")
        parser.add_argument("--env", default="dev")
        parser.add_argument("--evolve-schema", dest="evolve_schema", action="store_true")
        known, _ = parser.parse_known_args(sys.argv[1:])
        return Args(
            JOB_NAME=known.JOB_NAME,
            start_date=(
                datetime.strptime(known.start_date, "%Y-%m-%d").date()
                if known.start_date else date.today() - timedelta(days=1)
            ),
            end_date=(
                datetime.strptime(known.end_date, "%Y-%m-%d").date()
                if known.end_date else date.today()
            ),
            env=known.env,
            evolve_schema=known.evolve_schema,
        )
```

Glue injects `--JOB_NAME` plus any `DefaultArguments` you declare in the job config; `parse_known_args` ignores unknown flags so the job keeps running when AWS adds injected params.

> **Anti-pattern — `getResolvedOptions`**: `from awsglue.utils import getResolvedOptions` couples the job to the Glue runtime (the module is not installable locally), breaks unit tests, and prevents running the same entry point under `emr-spark` or locally via `python pipeline/{job_name}.py`. It is **not used** in Localiza's scaffolding. `argparse + parse_known_args` accepts the exact same `--key value` invocation Glue produces.

## Basic Structure

```python
import boto3
import pandas as pd

from {lib_name}.config import ETLConfig
from {lib_name}.utils.logging import get_logger, setup_logging


logger = get_logger(__name__)


def main() -> None:
    setup_logging()
    args = Args.parse()
    config = ETLConfig.from_args(args=args, layer="raw", squad="...",
                                  database_name="...", table_name="...")

    s3 = boto3.client("s3")
    response = s3.get_object(Bucket=config.source_bucket, Key="input/data.json")
    df = pd.read_json(response["Body"])

    result = df[df["valid"]].to_json(orient="records")
    s3.put_object(Bucket=config.output_bucket, Key="output/result.json", Body=result)


if __name__ == "__main__":
    main()
```

## Glue Job Configuration

```yaml
Type: pythonshell
GlueVersion: "3.0"
PythonVersion: "3.9"
MaxCapacity: 0.0625  # 1/16 DPU (minimum)
DefaultArguments:
  "--additional-python-modules": "polars==1.*,pyarrow==17.*"
  "--env": "hml"
```

## Related

- [glue-context concept](glue-context.md) — Spark ETL lifecycle (contrasts with this runtime)
- [etl-pipeline pattern](../patterns/etl-pipeline.md) — full Args → Config → Context → E/T/L decomposition
- [bucket-and-path-conventions (platform-patterns)](../../../platform-patterns/patterns/bucket-and-path-conventions.md) — `s3://` vs `s3a://` (Python Shell uses `s3://`)
- [etl-scaffolding skill](../../../../skills/etl-scaffolding/SKILL.md) — generates the canonical `argparse`-based `args.py` for all four runtimes
