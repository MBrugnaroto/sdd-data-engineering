# GlueContext Lifecycle

> **Purpose**: GlueContext initialization, Job.init/commit, context manager pattern, `__enter__`/`__exit__` lifecycle
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

AWS Glue Spark ETL jobs require a specific lifecycle: initialize GlueContext and Job, execute processing, commit the job, and stop the SparkSession. The ETLContext dataclass encapsulates this lifecycle as a context manager, ensuring proper resource cleanup even on failure. The atlas library provides a reference implementation, but the pattern is framework-independent.

## The Pattern

### Minimal GlueContext Init

```python
import argparse
import sys

from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.context import SparkContext

parser = argparse.ArgumentParser()
parser.add_argument("--JOB_NAME", default="local")
args, _ = parser.parse_known_args(sys.argv[1:])

sc = SparkContext()
glue_context = GlueContext(sc)
spark = glue_context.spark_session
job = Job(glue_context)
job.init(args.JOB_NAME, vars(args))

# ... ETL logic ...

job.commit()
spark.stop()
```

> Localiza's scaffolding parses CLI args via `argparse + parse_known_args` (same pattern across all four runtimes — see [python-shell](./python-shell.md#cli-argument-parsing--argparse-not-getresolvedoptions)). The legacy `awsglue.utils.getResolvedOptions` helper couples the job to the Glue runtime and breaks local testability; it is not used in generated projects.

### ETLContext as Context Manager

The recommended pattern wraps the lifecycle in a dataclass with `__enter__` and `__exit__`:

```python
from dataclasses import dataclass, field

from pyspark.sql import SparkSession


@dataclass
class ETLContext:
    config: "ETLConfig"
    spark: SparkSession = field(init=False)
    glue_context: "GlueContext" = field(init=False)
    job: "Job" = field(init=False)

    def __enter__(self):
        self.spark, self.glue_context = self._init_glue_spark_contexts()
        self.job = self._init_job()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            self.job.commit()
        self.spark.stop()
        return False  # do not suppress exceptions

    def _init_glue_spark_contexts(self):
        from awsglue.context import GlueContext
        from pyspark.context import SparkContext

        sc = SparkContext()
        for key, value in self.config.spark_configs:
            sc._conf.set(key, value)
        glue_context = GlueContext(sc)
        return glue_context.spark_session, glue_context

    def _init_job(self):
        from awsglue.job import Job

        job = Job(self.glue_context)
        job.init(self.config.job_name, vars(self.config.args))
        return job
```

### Usage in Pipeline Entry Point

```python
def main():
    args = Args.parse()
    config = ETLConfig.from_args(args=args, layer="silver", ...)

    if args.evolve_schema:
        run_schema_evolution(config)
        return

    with ETLContext(config=config) as ctx:
        Extract(ctx=ctx, config=config).run()
        Transform(ctx=ctx, config=config).run()
        Load(ctx=ctx, config=config).run()
```

## Lifecycle Sequence

```text
1. Args.parse()         → parse CLI arguments into dataclass
2. ETLConfig.from_args  → derive config (dates, paths, catalog)
3. ETLContext.__enter__  → SparkContext + GlueContext + Job.init
4. Extract.run()        → read sources → register temp views
5. Transform.run()      → business logic + audit columns → new temp views
6. Load.run()           → write to Iceberg table (insert/upsert)
7. ETLContext.__exit__   → Job.commit + spark.stop
```

## Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| Dataclass, not plain class | Immutable config, auto `__repr__` for logging |
| Context manager (`with`) | Guarantees `spark.stop()` even on exception |
| `Job.commit()` only on success | `__exit__` checks `exc_type is None` before commit |
| Spark configs set on `SparkContext._conf` | Must be set before GlueContext creates the SparkSession |
| Config passed at init, not global | Testable — inject mock config in tests |

## Common Mistakes

### Wrong

```python
# Missing spark.stop() — Glue job hangs or reports as failed
job.commit()
# forgot spark.stop()
```

### Correct

```python
# Context manager guarantees cleanup
with ETLContext(config=config) as ctx:
    ...  # spark.stop() called automatically
```

## Related

- [spark-configs concept](spark-configs.md)
- [etl-pipeline pattern](../patterns/etl-pipeline.md)
- [testing-glue-jobs pattern](../patterns/testing-glue-jobs.md)
