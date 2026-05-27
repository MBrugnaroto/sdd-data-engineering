# Quality Section — Contract vs Enforcement

> **Purpose**: How `quality[]` declares promises in the contract, the 4 rule types (`library`/`sql`/`custom`/`text`), the `dimension` taxonomy, and the hard boundary between **contract** and **enforcement**.
> **Confidence**: 0.95
> **MCP Validated**: 2026-04-21

## Overview

The `quality[]` array can appear at two levels in an ODCS contract: **schema-level** (object-wide rules like `rowCount`) and **property-level** (column-wide rules like `nullValues`, pattern match). Each rule has a `type` that decides how executable it is. The contract declares the **promise**; a separate engine (Great Expectations, Soda, or raw PySpark) reads the promises and **enforces** them in CI or scheduled checks. Keep the two decoupled — the contract must stay engine-neutral.

Spec: https://bitol-io.github.io/open-data-contract-standard/v3.1.0/data-quality/

## The Concept

```yaml
schema:
  - id: inventario_veiculos_obj
    name: inventario_veiculos
    logicalType: object
    physicalType: table
    quality:
      - id: row_count_not_empty
        metric: rowCount
        mustBeGreaterThan: 0
        unit: rows
        dimension: completeness
    properties:
      - id: vehicle_id_prop
        name: vehicle_id
        logicalType: integer
        primaryKey: true
        quality:
          - id: vehicle_id_no_nulls
            metric: nullValues
            mustBe: 0
            unit: rows
            dimension: completeness
          - id: vehicle_id_unique
            metric: duplicateValues
            mustBe: 0
            unit: rows
            dimension: uniqueness
```

## The 4 Rule Types

| `type` | Use when | Portable? |
|--------|----------|-----------|
| `library` (default) | Built-in metrics | Yes — portable across engines |
| `sql` | Custom check expressible as one query | Depends on server dialect |
| `custom` | Engine-specific (GE expectation, Soda check) | Engine-locked |
| `text` | Human description; not yet executable | No — aspirational |

Localiza convention: prefer `library`. Only fall back to `sql` or `custom` when the rule cannot be expressed via the built-in metrics.

## `library` Metrics Vocabulary

| Metric | Level | Arguments |
|--------|-------|-----------|
| `nullValues` | Property | — |
| `missingValues` | Property | `missingValues: [null, "", "N/A"]` |
| `invalidValues` | Property | `validValues: [...]` or `pattern: <regex>` |
| `duplicateValues` | Property | — (counts dupes) |
| `duplicateValues` | Schema | `properties: [col1, col2]` (composite key) |
| `rowCount` | Schema | — |

## Comparison Operators

`mustBe` / `mustNotBe` (`=`, `≠`), `mustBeGreaterThan` / `mustBeLessThan` (`>`, `<`), `mustBeGreaterOrEqualTo` / `mustBeLessOrEqualTo` (`≥`, `≤`), `mustBeBetween: [a, b]` / `mustNotBeBetween: [a, b]` (inclusive range).

## `dimension` Taxonomy

| Dimension | Short | Typical rules |
|-----------|-------|---------------|
| `accuracy` | ac | Business-rule match |
| `completeness` | cp | `nullValues`, `rowCount` |
| `conformity` | cf | `invalidValues` with pattern |
| `consistency` | cs | Cross-table totals |
| `coverage` | cv | Key-space coverage |
| `timeliness` | tm | Freshness / lag |
| `uniqueness` | uq | `duplicateValues` |

## Contract vs Enforcement — the Hard Boundary

| | Contract (this KB) | Enforcement (kb/data-quality) |
|---|---|---|
| **What** | Declarative promises in YAML | Test suite that verifies the promises |
| **Lives in** | `data-contracts/*.odcs.yaml` | GE suite JSON / Soda YAML / PySpark tests |
| **Author** | `data-contracts-builder` skill | `data-quality-analyst` agent |
| **Engine** | None (neutral) | Great Expectations / Soda / raw Spark |
| **When run** | Never — declarative only | CI, scheduled Airflow/Glue job |

The `data-quality-analyst` agent **reads** the contract and **derives** an enforcement suite (see [../patterns/contract-to-enforcement.md](../patterns/contract-to-enforcement.md)). The reverse is **not** allowed: a GE suite does not become the contract.

## `sql` and `custom` Types (fallbacks)

`sql` uses placeholders `{object}` / `{property}` substituted at runtime; the query must be valid for the target `server.type`. `custom` binds the contract to an engine — reserve for rules that cannot be expressed via `library` or `sql` (e.g., statistical distribution checks). Always declare `engine: greatExpectations` (or `soda`) explicitly. See [../patterns/contract-to-enforcement.md](../patterns/contract-to-enforcement.md) for examples.

## Quick Reference

| Intent | Type | Example |
|--------|------|---------|
| Column never null | `library` | `metric: nullValues, mustBe: 0` |
| Column is unique | `library` | `metric: duplicateValues, mustBe: 0` |
| Row count non-zero | `library` (schema-level) | `metric: rowCount, mustBeGreaterThan: 0` |
| Email pattern | `library` | `metric: invalidValues, pattern: <regex>, mustBe: 0` |
| Cross-column ratio | `sql` | Custom query with `{object}` placeholder |
| GE-specific expectation | `custom` | `engine: greatExpectations, implementation: ...` |

## Common Mistakes

### Wrong — enforcement-as-contract

```yaml
quality:
  - id: ge_suite
    type: custom
    engine: greatExpectations
    implementation: |
      - expect_column_values_to_not_be_null: { column: vehicle_id }
      - expect_column_values_to_be_unique: { column: vehicle_id }
      - expect_table_row_count_to_be_between: { minValue: 1000, maxValue: 999999 }
```

Three rules collapsed into one GE blob, engine-locked, not reviewable field-by-field. The contract lost its declarative nature.

### Correct — library rules, engine-neutral

```yaml
quality:
  - metric: nullValues
    mustBe: 0
    dimension: completeness
  - metric: duplicateValues
    mustBe: 0
    dimension: uniqueness
# schema-level:
  - metric: rowCount
    mustBeBetween: [1000, 999999]
    dimension: completeness
```

## Related

- [sla-section.md](sla-section.md) — SLA probes complement quality rules (e.g., `rowCount` + `latency`)
- [../patterns/authoring-checklist.md](../patterns/authoring-checklist.md) — when to add quality rules
- [../patterns/contract-to-enforcement.md](../patterns/contract-to-enforcement.md) — derive GE/Soda from `quality[]`
- [../../data-quality/concepts/quality-dimensions.md](../../data-quality/concepts/quality-dimensions.md) — dimension taxonomy in the enforcement KB
