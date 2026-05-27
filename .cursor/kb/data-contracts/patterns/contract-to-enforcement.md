# Contract → Enforcement — Deriving GE / Soda Suites from ODCS

> **Purpose**: How the `data-quality-analyst` agent reads an ODCS contract and emits an enforcement suite (Great Expectations or Soda). Documents the field-by-field mapping and the parts that require human judgment.
> **MCP Validated**: 2026-04-21

## When to Use

- After a contract is promoted to `status: active` and enforcement tests need to be generated
- When a `slaProperty` (e.g., `frequency`, `latency`) requires a scheduled probe
- When a contract is updated (version bump) and the existing enforcement suite must be regenerated
- When reviewing a GE/Soda suite to verify every rule in `quality[]` is covered

## Implementation

The derivation is **one-way**: contract → enforcement. Never reverse it. A GE suite that lacks a matching contract rule is either (a) extra enforcement the data team wants, or (b) drift — flag for the contract author.

### Mapping: `quality[]` (library) → Great Expectations

| ODCS `metric` | GE Expectation |
|---------------|----------------|
| `nullValues mustBe 0` (property-level) | `expect_column_values_to_not_be_null` |
| `duplicateValues mustBe 0` (property-level) | `expect_column_values_to_be_unique` |
| `duplicateValues mustBe 0` (schema-level, composite PK) | `expect_compound_columns_to_be_unique` |
| `rowCount mustBeGreaterThan 0` | `expect_table_row_count_to_be_between { min_value: 1 }` |
| `rowCount mustBeBetween [a,b]` | `expect_table_row_count_to_be_between { min_value: a, max_value: b }` |
| `invalidValues` with `pattern: <regex>` | `expect_column_values_to_match_regex` |
| `invalidValues` with `validValues: [...]` | `expect_column_values_to_be_in_set` |
| `missingValues` with custom missing list | `expect_column_values_to_not_be_in_set` (negated) |

### Mapping: `quality[]` (library) → Soda Core

| ODCS `metric` | Soda Check |
|---------------|------------|
| `nullValues mustBe 0` | `missing_count(<col>) = 0` |
| `duplicateValues mustBe 0` | `duplicate_count(<col>) = 0` |
| `rowCount mustBeGreaterThan 0` | `row_count > 0` |
| `rowCount mustBeBetween [a,b]` | `row_count between a and b` |
| `invalidValues` with `pattern: <regex>` | `invalid_count(<col>) = 0` + `valid format: <regex>` |
| `invalidValues` with `validValues: [...]` | `invalid_count(<col>) = 0` + `valid values: [...]` |

### Mapping: `slaProperties[]` → Enforcement Probes

| ODCS `property` | Enforcement Probe |
|-----------------|-------------------|
| `frequency: 1 unit: d` on `<t>.dl_updated_at` | Scheduled check: `max(dl_updated_at) > NOW() - INTERVAL '1 day'` |
| `latency: 24 unit: h` on `<t>.dl_updated_at` | Scheduled check: `NOW() - max(dl_updated_at) <= INTERVAL '24 hours'` |
| `retention: 3 unit: y` on `<t>.position_date` | Data retention job (not a test); flag `date < now - 3y` for deletion |
| `availability: 99.9` | External SLI — uptime monitor, not a data test |
| `rowCount` (SLA throughput) | Same as `quality.rowCount` check |
| `timeToDetect` / `timeToNotify` / `timeToRepair` | Alert routing config; not a data test |

### Pass-Through: `type: sql` and `type: custom`

- `type: sql`: execute the query at enforcement time, substituting `{object}` / `{property}`.
- `type: custom` with `engine: greatExpectations`: copy the `implementation` block into the GE suite verbatim.
- `type: custom` with `engine: soda`: copy into the Soda checks YAML verbatim.

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| Default engine | `greatExpectations` | Soda allowed when `engine: soda` is explicit |
| Suite filename | `<db>.<table>.suite.json` (GE) / `checks.yml` (Soda) | One file per contract object |
| `dimension` carried to metadata | Yes | Preserves the `completeness`/`uniqueness`/`conformity` labeling |
| Rules without an engine equivalent (`type: text`) | Skipped with a TODO log | Aspirational — not enforceable |

## Example Usage

### Contract fragment

```yaml
schema:
  - id: inventario_veiculos_obj
    name: inventario_veiculos
    logicalType: object
    quality:
      - id: row_count_nonzero
        metric: rowCount
        mustBeGreaterThan: 0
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
            dimension: completeness
          - id: vehicle_id_unique
            metric: duplicateValues
            mustBe: 0
            dimension: uniqueness
slaProperties:
  - property: latency
    value: 24
    unit: h
    element: inventario_veiculos.dl_updated_at
```

### Derived GE suite (excerpt)

```json
{
  "expectation_suite_name": "m7_dl_context_hal.inventario_veiculos",
  "expectations": [
    { "expectation_type": "expect_table_row_count_to_be_between",
      "kwargs": { "min_value": 1 },
      "meta": { "odcs_rule_id": "row_count_nonzero", "dimension": "completeness" } },
    { "expectation_type": "expect_column_values_to_not_be_null",
      "kwargs": { "column": "vehicle_id" },
      "meta": { "odcs_rule_id": "vehicle_id_no_nulls", "dimension": "completeness" } },
    { "expectation_type": "expect_column_values_to_be_unique",
      "kwargs": { "column": "vehicle_id" },
      "meta": { "odcs_rule_id": "vehicle_id_unique", "dimension": "uniqueness" } }
  ]
}
```

### Derived Soda checks (excerpt)

```yaml
checks for inventario_veiculos:
  - row_count > 0:
      name: row_count_nonzero
  - missing_count(vehicle_id) = 0:
      name: vehicle_id_no_nulls
  - duplicate_count(vehicle_id) = 0:
      name: vehicle_id_unique
```

### Derived freshness probe (from `latency`)

```yaml
checks for inventario_veiculos:
  - freshness(dl_updated_at) < 24h:
      name: main_latency
```

## Human Judgment — What the Agent Cannot Auto-Derive

The `data-quality-analyst` agent must **ask** when:

- The contract has `type: text` rules (describe the intent; no metric vocabulary match).
- The contract has `type: sql` with placeholders but no server config — which server dialect?
- Two `quality[]` rules conflict (e.g., `rowCount mustBe 100` and `rowCount mustBeGreaterThan 1000`).
- An SLA property exists without a reachable `element` column (e.g., `frequency` but no `dl_updated_at`).

## See Also

- [authoring-checklist.md](authoring-checklist.md) — required contract fields that make enforcement possible
- [versioning-semver.md](versioning-semver.md) — when to regenerate the enforcement suite
- [../concepts/quality-section.md](../concepts/quality-section.md) — the 4 rule types and the contract/enforcement boundary
- [../concepts/sla-section.md](../concepts/sla-section.md) — SLA vocabulary that maps to probes
- [../../data-quality/patterns/great-expectations.md](../../data-quality/patterns/great-expectations.md) — GE setup in the enforcement KB
- [../../data-quality/patterns/schema-validation.md](../../data-quality/patterns/schema-validation.md) — schema-level enforcement patterns
