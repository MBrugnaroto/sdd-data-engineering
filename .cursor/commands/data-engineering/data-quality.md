---
name: data-quality
description: Data quality rules generation — delegates to data-quality-analyst agent
---

# Data Quality Command

> Generate quality rules, expectations, and test suites for your data

## Usage

```bash
/data-quality <model-or-description>
```

## Examples

```bash
/data-quality src/transforms/stg_orders.py
/data-quality "Quality checks for customer dimension table"
/data-quality sql/marts/
```

---

## What This Command Does

1. Invokes the **data-quality-analyst** agent
2. Reads model SQL/PySpark code or description to understand schema and business rules
3. Loads KB patterns from `data-quality`, `testing`, and `data-modeling` domains
4. Generates:
   - Great Expectations suite with expectations
   - PySpark quality assertions (null checks, range validations, referential integrity)
   - Custom data quality SQL assertions (Spark SQL / Athena)
   - Freshness and completeness checks

## Agent Delegation

| Agent / Skill | Role |
|---------------|------|
| `data-quality-analyst` | Primary — GE suites, quality rules, observability; derives enforcement from existing ODCS contract (capability 3) |
| `skill:data-contracts-builder` | Escalation — when SLAs need to be formalized as an ODCS contract before enforcement can be derived |

> **Contract vs enforcement:** ODCS contracts are authored by the `data-contracts-builder` skill during `/design` (or via `/data-contract`). `/data-quality` consumes an existing contract and produces the GE/Soda suite that enforces it at runtime.

## KB Domains Used

- `data-quality` — Great Expectations, Soda, observability patterns
- `testing` — pytest fixtures for Spark quality tests
- `data-modeling` — constraint patterns, referential integrity
- `python` — ETL exception hierarchy (`python/patterns/etl-exceptions.md`) for structured error handling in quality checks

## Output

The agent generates test definitions in your preferred format (GE, PySpark assertions, SQL) with severity classification.
