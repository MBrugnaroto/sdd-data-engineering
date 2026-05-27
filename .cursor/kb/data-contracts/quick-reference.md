# Data Contracts (ODCS) Quick Reference

> Fast lookup tables. For context, see linked concepts/patterns.

## 12 Sections (ODCS v3.1.0)

| # | Section | Required (ODCS) | Required (Localiza) | See |
|---|---------|-----------------|---------------------|-----|
| 1 | Fundamentals | Yes | Yes | [patterns/fundamentals.md](patterns/fundamentals.md) |
| 2 | Schema | Yes | Yes (≥1 object, ≥1 property) | [patterns/schema.md](patterns/schema.md) |
| 3 | References (FK) | No | No (opt-in) | [patterns/references-and-pricing.md](patterns/references-and-pricing.md) |
| 4 | Data Quality | No | Recommended | [concepts/quality-section.md](concepts/quality-section.md) |
| 5 | Support | No | Yes (≥1 channel) | [patterns/support.md](patterns/support.md) |
| 6 | Pricing | No | No (off by default) | [patterns/references-and-pricing.md](patterns/references-and-pricing.md) |
| 7 | Team | No | Yes (`name` + owners) | [patterns/team-and-ownership.md](patterns/team-and-ownership.md) |
| 8 | Roles | No | No (opt-in) | [patterns/team-and-ownership.md](patterns/team-and-ownership.md) |
| 9 | SLA | No | Yes (≥1 `slaProperty`) | [concepts/sla-section.md](concepts/sla-section.md) |
| 10 | Infra & Servers | No | Recommended (opt-in) | [patterns/servers.md](patterns/servers.md) |
| 11 | Custom Properties | No | Yes (3 required) | [patterns/custom-properties.md](patterns/custom-properties.md) |
| 12 | Authoritative Definitions | No | No | — |

## Top-Level Fundamentals (always required)

| Field | Value / How |
|-------|-------------|
| `apiVersion` | `v3.1.0` (constant) |
| `kind` | `DataContract` (constant) |
| `id` | UUID v5 deterministic (see [patterns/versioning-semver.md](patterns/versioning-semver.md)) |
| `name` | `{database_name}_{table_name}_v1` |
| `version` | `1.0.0` (new) or bumped semver (update) |
| `status` | `draft` (default for new) — see [concepts/contract-lifecycle.md](concepts/contract-lifecycle.md) |
| `domain` | Always asked (editorial decision) |
| `dataProduct` | `{database_name}.{table_name}` |

## SLA Property Vocabulary

| Property | Unit | Typical value | See |
|----------|------|---------------|-----|
| `availability` | percent | `99.9` | [concepts/sla-section.md](concepts/sla-section.md) |
| `frequency` | `d` / `h` / `min` | `1` (daily) | [concepts/sla-section.md](concepts/sla-section.md) |
| `latency` | `h` / `min` | `24` (hours) | [concepts/sla-section.md](concepts/sla-section.md) |
| `retention` | `y` / `d` | `3` (years) | [concepts/sla-section.md](concepts/sla-section.md) |
| `timeToDetect` | `min` | `15` | [concepts/sla-section.md](concepts/sla-section.md) |
| `timeToNotify` | `min` | `5` | [concepts/sla-section.md](concepts/sla-section.md) |
| `timeToRepair` | `min` | `60` | [concepts/sla-section.md](concepts/sla-section.md) |
| `generalAvailability` | ISO 8601 ts | `2025-06-01T00:00:00Z` | [concepts/contract-lifecycle.md](concepts/contract-lifecycle.md) |
| `endOfSupport` | ISO 8601 ts | — | [concepts/contract-lifecycle.md](concepts/contract-lifecycle.md) |
| `endOfLife` | ISO 8601 ts | — | [concepts/contract-lifecycle.md](concepts/contract-lifecycle.md) |

## Quality Rule Types

| Type | When to Use | Portable? |
|------|-------------|-----------|
| `library` | Built-in metrics (`nullValues`, `rowCount`, `duplicateValues`, `invalidValues`, `missingValues`) | Yes (preferred) |
| `sql` | Custom query; uses `{object}` / `{property}` placeholders | Depends on server dialect |
| `custom` | External engine (`engine: greatExpectations`, `soda`, …) | Engine-specific |
| `text` | Human description, later translated | Not executable yet |

## Semver Bump Rules

| Change | Bump |
|--------|------|
| Remove column, change `logicalType`, change PK, change partitioning | **MAJOR** |
| Add column, add server, add quality rule, add SLA property | **MINOR** |
| Description / tags / physicalType / customProperties (except `contractUpdatedTs`) | **PATCH** |
| `contractUpdatedTs` alone | **no bump** (always changes on update) |

## Status Transitions

| From → To | Bump | Notes |
|-----------|------|-------|
| `proposed` → `draft` | PATCH | Discussion closed; implementation starts |
| `draft` → `active` | MINOR or MAJOR | GA; may coincide with first production release |
| `active` → `deprecated` | MAJOR | Announce `endOfSupport` in SLA |
| `deprecated` → `retired` | MAJOR | Reached `endOfLife`; readers must migrate |

## Common Pitfalls

| Don't | Do |
|-------|----|
| Invent fields like `metadata.name` or `schema.columns` | Use real ODCS fields: `name` (top-level) and `schema[].properties` |
| Put enforcement engine config in the contract body | Contract declares `quality[]` rules; engine suites are **derived** |
| Use `status: active` for a brand-new contract | Start in `draft`; promote after review |
| Persist `squad` in `customProperties` | Use `team.name` (1 segment) + owner `customProperties` |
| Change `contractCreatedTs` on update | It is **immutable**; only `contractUpdatedTs` moves |

## Related Documentation

| Topic | Path |
|-------|------|
| Full spec overview | [concepts/odcs-overview.md](concepts/odcs-overview.md) |
| Contracts vs enforcement boundary | [concepts/contracts-vs-enforcement.md](concepts/contracts-vs-enforcement.md) |
| Authoring checklist | [patterns/authoring-checklist.md](patterns/authoring-checklist.md) |
| Derive GE/Soda suite | [patterns/contract-to-enforcement.md](patterns/contract-to-enforcement.md) |
| Fundamentals (top-level) | [patterns/fundamentals.md](patterns/fundamentals.md) |
| Schema / properties | [patterns/schema.md](patterns/schema.md) |
| Team & ownership | [patterns/team-and-ownership.md](patterns/team-and-ownership.md) |
| Support channels | [patterns/support.md](patterns/support.md) |
| Servers & infrastructure | [patterns/servers.md](patterns/servers.md) |
| Custom properties | [patterns/custom-properties.md](patterns/custom-properties.md) |
| References & pricing | [patterns/references-and-pricing.md](patterns/references-and-pricing.md) |
| Localiza conventions | [../platform-patterns/index.md](../platform-patterns/index.md) |
