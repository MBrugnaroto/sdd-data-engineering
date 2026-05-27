# Iceberg Schema Evolution

> **Purpose**: Numbered SQL migration pattern, incremental application, dev vs deploy paths, audit columns, schema_evolution_runner
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

Schema evolution for Iceberg tables uses numbered SQL migration files applied incrementally. Each migration is a standalone DDL statement (CREATE TABLE, ALTER TABLE, etc.) that is executed in order. The pattern supports both local development (read from filesystem) and deployed environments (extract from zip archive).

## The Pattern

### Migration File Naming

```text
migrations/
├── 0001-create-table.sql
├── 0002-add-tracking-columns.sql
├── 0003-add-geo-partition.sql
└── ...
```

Naming convention: `{NNNN}-{description}.sql` where `NNNN` is a zero-padded sequential number. Each file contains exactly one DDL operation.

### Migration SQL Example

```sql
-- 0001-create-table.sql
CREATE TABLE IF NOT EXISTS analytics_silver.fleet_positions (
    vehicle_id      INT,
    position_date   DATE,
    latitude        DOUBLE,
    longitude       DOUBLE,
    dl_applied_by   STRING,
    dl_created_at   TIMESTAMP,
    dl_updated_at   TIMESTAMP
)
PARTITIONED BY (day(position_date))
LOCATION 's3://m7-us-east-1-silver-layer-hml/fleet/fleet_positions'
TBLPROPERTIES (
    'table_type'       = 'ICEBERG',
    'format'           = 'parquet',
    'write_compression'= 'snappy'
);
```

```sql
-- 0002-add-tracking-columns.sql
ALTER TABLE analytics_silver.fleet_positions
ADD COLUMNS (speed DOUBLE, heading DOUBLE);
```

### Schema Evolution Runner

The runner reads migration files and applies them incrementally via an external evolution library:

```python
import sys
from pathlib import Path

from .config import ETLConfig
from .logging import get_logger

logger = get_logger(__name__)


def run_schema_evolution(config: ETLConfig) -> None:
    """Run DDL migrations against the target Iceberg table."""
    from atlas.schema_evolution import SchemaEvolution

    schemas_path = f"{Path(sys.argv[0]).resolve().parent.parent}/migrations"

    if (config.env or "").upper() != "DEV":
        import zipfile
        logger.warning("Non-DEV: extracting migrations from /tmp/migrations.zip")
        schemas_path = "/tmp/migrations"
        with zipfile.ZipFile("/tmp/migrations.zip", "r") as zip_ref:
            zip_ref.extractall("/tmp/")

    SchemaEvolution(
        environment=config.env,
        applied_by=config.applied_by,
        applied_from="AWS Glue Spark Job",
        schemas_path=schemas_path,
    ).evolve_table_schema(
        database_name=config.database_name,
        table_name=config.table_name,
    )
```

### Dev vs Deploy Paths

| Environment | Migration Source | Trigger |
|-------------|----------------|---------|
| DEV | `../migrations/` (relative to script) | `--evolve-schema` CLI flag |
| HML / PROD | `/tmp/migrations.zip` → `/tmp/migrations/` | `--evolve-schema` CLI flag |

The `build.sh` script packages migrations into a zip deployed alongside the Glue job:

```bash
# build.sh (relevant section)
zip -r migrations.zip migrations/
aws s3 cp migrations.zip s3://glue-scripts/$ENV/migrations.zip
```

### Pipeline Integration

Schema evolution runs as a separate invocation before the ETL pipeline:

```python
def main():
    args = Args.parse()
    config = ETLConfig.from_args(args=args, ...)

    if args.evolve_schema:
        run_schema_evolution(config)
        return  # exit after schema evolution

    with ETLContext(config=config) as context:
        # normal ETL pipeline
        ...
```

## Iceberg Native Schema Evolution

Beyond SQL migrations, Iceberg supports in-place schema changes:

```sql
-- Add columns (readers of old data see NULLs for new columns)
ALTER TABLE catalog.db.table ADD COLUMNS (new_col STRING);

-- Rename columns (metadata-only, no data rewrite)
ALTER TABLE catalog.db.table RENAME COLUMN old_name TO new_name;

-- Widen types (safe promotions: int→long, float→double)
ALTER TABLE catalog.db.table ALTER COLUMN amount TYPE DOUBLE;

-- Drop columns (metadata-only, data files untouched)
ALTER TABLE catalog.db.table DROP COLUMN deprecated_col;
```

## Common Mistakes

### Wrong

```text
Running migrations manually in production by copying SQL files.
Not using numbered prefix — migrations applied out of order.
```

### Correct

```text
Always use zero-padded numbered files (0001, 0002, ...).
Deploy migrations as a zip archive alongside the Glue job.
Use the --evolve-schema flag to trigger evolution before ETL runs.
```

## Related

- [ddl-operations pattern](ddl-operations.md)
- [format-spec concept](../concepts/format-spec.md)
- [testing-iceberg pattern](testing-iceberg.md)
