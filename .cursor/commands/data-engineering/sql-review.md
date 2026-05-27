---
name: sql-review
description: SQL-specific code review — delegates to sql-optimizer + code-reviewer agents
---

# SQL Review Command

> Review SQL code for anti-patterns, performance, and cross-dialect correctness

## Usage

```bash
/sql-review <file-or-directory>
```

## Examples

```bash
/sql-review queries/mart_revenue.sql
/sql-review sql/staging/
/sql-review "Review all SQL in this PR for Spark SQL / Athena compatibility"
```

---

## What This Command Does

1. Invokes the **code-reviewer** agent with DE capability enabled
2. Escalates SQL optimization questions to **sql-optimizer** agent
3. Loads KB patterns from `sql-patterns`, `data-quality`, and `spark` domains
4. Reviews for:
   - SQL anti-patterns (`SELECT *`, implicit coercion, missing partition filters)
   - Performance issues (full table scans, N+1 patterns, missing indexes)
   - Cross-dialect correctness (Spark SQL, Athena, DuckDB)
   - PII detection and masking compliance

## Agent Delegation

| Agent | Role |
|-------|------|
| `code-reviewer` | Primary — DE review capability (anti-patterns, PII, tests) |
| `sql-optimizer` | Escalation — query plan analysis, window functions |

## KB Domains Used

- `sql-patterns` — SQL anti-patterns, window functions, CTEs
- `data-quality` — quality checks, PII detection
- `spark` — Spark SQL dialect specifics

## Output

A structured review report with severity-classified issues and fix suggestions.
