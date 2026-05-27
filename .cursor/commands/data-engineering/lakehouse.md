---
name: lakehouse
description: Iceberg table format and catalog guidance — delegates to lakehouse-architect agent
---

# Lakehouse Command

> Get guidance on Iceberg tables, Glue Data Catalog, and lakehouse operations on AWS

## Usage

```bash
/lakehouse <description-or-question>
```

## Examples

```bash
/lakehouse "Set up Iceberg tables with partition evolution on AWS"
/lakehouse "Migrate from Hive to Iceberg on AWS"
/lakehouse "Optimize Iceberg compaction strategy"
/lakehouse "Configure Glue Data Catalog for Iceberg"
/lakehouse "Iceberg table maintenance schedule for production"
/lakehouse "Schema evolution strategy for fleet positions table"
```

---

## What This Command Does

1. Invokes the **lakehouse-architect** agent
2. Analyzes your Iceberg table or catalog requirements
3. Loads KB patterns from `lakehouse` (iceberg/, catalog/ sub-domains) and `aws` domains
4. Generates:
   - Iceberg table DDL with hidden partition strategies
   - Glue Data Catalog configuration (SparkCatalog, S3FileIO)
   - Migration scripts from legacy formats (Hive, Parquet to Iceberg)
   - Table maintenance procedures (compaction, snapshot expiration, orphan cleanup)
   - Schema evolution migration files (numbered SQL)

## Agent Delegation

| Agent | Role |
|-------|------|
| `lakehouse-architect` | Primary — Iceberg format, catalog governance, maintenance |
| `glue-engineer` | Escalation — when GlueContext lifecycle or Glue job integration is needed |
| `spark-engineer` | Escalation — when Spark read/write optimization is needed |

## KB Domains Used

- `lakehouse/iceberg` — Iceberg format spec, DDL, merge operations, table maintenance, schema evolution, time travel
- `lakehouse/catalog` — AWS Glue Data Catalog configuration
- `aws` — S3, Glue Data Catalog, Athena integration
- `spark` — Spark Iceberg I/O integration

## Output

The agent generates Iceberg table definitions, Glue Catalog configs, maintenance runbooks, and schema evolution migrations for your lakehouse on AWS.
