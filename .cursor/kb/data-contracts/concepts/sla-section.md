# SLA Section — `slaProperties[]`

> **Purpose**: The `slaProperties[]` vocabulary (`frequency`, `latency`, `retention`, …), ISO 8601 unit conventions, `element` notation, and Localiza minimums.
> **Confidence**: 0.95
> **MCP Validated**: 2026-04-21

## Overview

`slaProperties[]` is ODCS's structured way to declare dataset-level Service-Level Agreement properties. Each entry is a typed key-value pair from a known vocabulary (the "Data QoS periodic table"), with units following ISO 8601 abbreviations. The list is flexible — a contract can declare as many or as few properties as it wants — but Localiza requires **at least one**.

Spec: https://bitol-io.github.io/open-data-contract-standard/v3.1.0/service-level-agreement/

## The Concept

```yaml
slaProperties:
  - id: main_frequency
    property: frequency
    value: 1
    unit: d
    element: inventario_veiculos.dl_updated_at
    driver: analytics
    description: "Updated daily."

  - id: main_latency
    property: latency
    value: 24
    unit: h
    element: inventario_veiculos.dl_updated_at

  - id: retention_3y
    property: retention
    value: 3
    unit: y
    element: inventario_veiculos.position_date
    driver: regulatory
```

## Fields of `slaProperties[]`

| Field | Required | Description |
|-------|----------|-------------|
| `property` | Yes | Metric name from the vocabulary below |
| `value` | Yes | The promised value (number or ISO 8601 timestamp) |
| `unit` | Conditional | Required when the property is time/frequency-based (`d`, `h`, `min`, `y`) |
| `id` | No (Localiza: recommended) | Stable identifier for the entry |
| `element` | No (recommended) | Which object.property the SLA applies to |
| `driver` | No | `regulatory` / `analytics` / `operational` — why this SLA exists |
| `description` | No | Free-text context |
| `scheduler`, `schedule` | No | For automated SLA probes (e.g., cron) |
| `valueExt` | Conditional | Extended value (e.g., range endpoint) |

## Vocabulary — Valid `property` Values

| Property | Short | Typical value | Unit |
|----------|-------|---------------|------|
| `availability` | av | `99.9` | percent |
| `throughput` | th | `1000` | rows/s |
| `errorRate` | er | `0.1` | percent |
| `frequency` | fy | `1` | `d` (daily) |
| `latency` | ly | `24` | `h` |
| `retention` | re | `3` | `y` (years) |
| `timeToDetect` | td | `15` | `min` |
| `timeToNotify` | tn | `5` | `min` |
| `timeToRepair` | tr | `60` | `min` |
| `timeOfAvailability` | — | `"08:00-03:00"` | local time |
| `generalAvailability` | ga | ISO 8601 ts | — |
| `endOfSupport` | es | ISO 8601 ts | — |
| `endOfLife` | el | ISO 8601 ts | — |

`frequency` is preferred over "freshness" (frequency of update).
`latency` is preferred over "freshness" (max time between data produced and available).

Units follow ISO 8601-ish abbreviations: `d` day, `h` hour, `min` minute, `s` second, `y` year. Non-time units: `percent`, `rows`, `rows/s`.

## `element` Notation

- **Single-object contract** → `element` optional (can be omitted).
- **Multi-object contract** → use `<object>.<property>`, e.g., `inventario_veiculos.dl_updated_at`.
- **Multiple elements** → comma-separated: `t1.col1, t1.col2`.

For Iceberg tables at Localiza, the audit columns `dl_updated_at` (for `frequency`/`latency`) and a `date`/`timestamp` business column (for `retention`) are the canonical anchors.

## Localiza Minimums

At least one `slaProperty`. When the table has `dl_updated_at`, the `data-contracts-builder` skill auto-suggests:

```yaml
slaProperties:
  - id: main_frequency
    property: frequency
    value: 1
    unit: d
    element: <table>.dl_updated_at
  - id: main_latency
    property: latency
    value: 24
    unit: h
    element: <table>.dl_updated_at
```

See [../patterns/authoring-checklist.md](../patterns/authoring-checklist.md) for the full Localiza lint.

## Common Mistakes

### Wrong — free-form text

```yaml
slaProperties:
  - property: freshness
    value: "updates once per day, latency under 24h"
```

`freshness` is not in the vocabulary. The intent is two separate properties.

### Correct

```yaml
slaProperties:
  - property: frequency
    value: 1
    unit: d
  - property: latency
    value: 24
    unit: h
```

## Related

- [contract-lifecycle.md](contract-lifecycle.md) — lifecycle dates live in SLA
- [quality-section.md](quality-section.md) — the `latency` SLA is often paired with `rowCount` quality checks
- [../patterns/contract-to-enforcement.md](../patterns/contract-to-enforcement.md) — how SLA turns into probe tests
