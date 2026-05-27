# Contracts vs Enforcement

> **Purpose**: Define the hard boundary between an ODCS contract (declarative promise) and an enforcement suite (executable check). The anchor concept for `data-quality-analyst` and every agent that touches data quality.
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-21

## Overview

A data contract is a **promise**; an enforcement suite is a **proof**. Collapsing the two is the most common failure mode in data-quality toolchains — it couples the contract to a specific engine, hides the promises inside engine blobs, and makes versioning meaningless. This domain keeps them decoupled: the contract is one-way upstream; enforcement is derived from it, never the other way around.

## The Concept

```text
         ┌─────────────────────────┐          ┌───────────────────────────┐
         │   ODCS YAML (contract)  │          │  GE / Soda / PySpark      │
         │   — declarative         │  derive  │  — executable, scheduled  │
         │   — engine-neutral      │ ───────▶ │  — engine-specific        │
         │   — versioned (semver)  │          │  — regenerated per bump   │
         └──────────┬──────────────┘          └───────────────────────────┘
                    │
            read-only for enforcement;
          reverse (suite → contract) forbidden
```

## Responsibilities Split

| Layer | Artifact | Lives in | Owner |
|-------|----------|----------|-------|
| **Contract** (promise) | `data-contracts/{db}.{table}.odcs.yaml` | `kb/data-contracts/` | `data-contracts-builder` skill |
| **Enforcement** (proof) | GE suite / Soda YAML / PySpark test | `tests/`, DQ job | `data-quality-analyst` agent |

The `data-quality-analyst` **reads** the contract and **emits** the suite — see [../patterns/contract-to-enforcement.md](../patterns/contract-to-enforcement.md). Authoring or mutating the contract itself is **out of scope** for the analyst; it routes to the skill.

## Why the One-Way Rule

1. **Versioning stays meaningful.** If a suite can mutate the contract, a test-harness refactor silently bumps the promise. Keeping the contract upstream means semver reflects actual promise changes.
2. **Engine portability.** The contract never embeds GE/Soda DSL. Swapping engines (or running both) is a re-derive, not a rewrite.
3. **Review is clean.** Reviewing 12 library rules in YAML is trivial; reviewing a GE suite blob with side effects is not.
4. **Drift is detectable.** A suite rule with no matching `quality[]` entry is either (a) extra coverage the team wants, or (b) drift — explicitly flagged for the contract author instead of silently merged.

## What Goes Where

| Intent | Contract (`quality[]`, `slaProperties`) | Enforcement (GE/Soda) |
|--------|----------------------------------------|-----------------------|
| "`vehicle_id` must never be null" | `metric: nullValues, mustBe: 0` | `expect_column_values_to_not_be_null` |
| "daily freshness ≤ 24 h" | `slaProperty: latency, value: 24, unit: h` | Scheduled probe comparing `max(event_ts)` to `now()` |
| "row count between 1 k and 1 M" | `metric: rowCount, mustBeBetween: [1000, 1000000]` | `expect_table_row_count_to_be_between` |
| "statistical distribution matches reference" | (out of scope — aspirational, `type: text`) | `expect_column_kl_divergence_to_be_less_than` |
| "partition must exist for yesterday" | `slaProperty: frequency` + enforcement schedule | PySpark assertion in Glue DQ job |

Rules that cannot be expressed as `library` metrics drop to `sql` (portable, engine-free query) or `custom` (engine-locked, last resort). Even `custom` only records the engine intent — the actual suite is generated downstream.

## Common Mistakes

### Wrong — contract carries the GE suite

```yaml
quality:
  - id: everything
    type: custom
    engine: greatExpectations
    implementation: |
      - expect_column_values_to_not_be_null: { column: vehicle_id }
      - expect_column_values_to_be_unique: { column: vehicle_id }
      - expect_table_row_count_to_be_between: { minValue: 1000 }
```

The contract lost its declarative nature: three promises collapsed into one opaque blob, engine-locked, unreviewable field-by-field, and un-versionable (any change bumps the whole suite).

### Correct — library rules; suite derived downstream

```yaml
quality:
  - metric: nullValues
    mustBe: 0
    dimension: completeness
  - metric: duplicateValues
    mustBe: 0
    dimension: uniqueness
  - metric: rowCount
    mustBeGreaterOrEqualTo: 1000
    dimension: completeness
```

Three independent promises. `data-quality-analyst` later generates three GE expectations (or three Soda checks) from them.

## Related

- [quality-section.md](quality-section.md) — deep dive into `quality[]` types, metrics, dimensions
- [sla-section.md](sla-section.md) — `slaProperties` as declarative probes
- [../patterns/contract-to-enforcement.md](../patterns/contract-to-enforcement.md) — the derivation mapping tables
- [../../data-quality/concepts/data-contracts.md](../../data-quality/concepts/data-contracts.md) — pointer from the enforcement KB back here
