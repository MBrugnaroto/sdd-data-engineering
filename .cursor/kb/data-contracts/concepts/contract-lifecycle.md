# Contract Lifecycle

> **Purpose**: The 5 ODCS status values, the transitions between them, and which SLA properties mark each phase.
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-21

## Overview

An ODCS contract lives through 5 states: **`proposed` → `draft` → `active` → `deprecated` → `retired`**. Each transition is explicit (a human flips `status`) and carries a semver expectation — the contract's version stays consistent with its maturity. Lifecycle dates (`generalAvailability`, `endOfSupport`, `endOfLife`) are declared in `slaProperties` to give consumers a deprecation calendar.

## The Concept

```yaml
status: draft
version: 1.0.0

slaProperties:
  - id: ga_v1
    property: generalAvailability
    value: "2025-06-01T00:00:00-03:00"
    description: "Planned GA"
  - id: eos_v1
    property: endOfSupport
    value: "2030-06-01T00:00:00-03:00"
  - id: eol_v1
    property: endOfLife
    value: "2032-06-01T00:00:00-03:00"
```

## The 5 Statuses

| Status | Semantic | Who flips it | Expected version |
|--------|----------|--------------|------------------|
| `proposed` | Under discussion; schema may still change radically | Data product owner or business sponsor | `0.x.y` or absent |
| `draft` | Implementation in progress; consumers should not rely on it yet | Technical owner | `1.0.0-rc.N` or `0.x.y` → `1.0.0` |
| `active` | In production; consumers can rely on it within the stated SLA | Technical owner + business sponsor sign-off | `≥ 1.0.0` |
| `deprecated` | Still works, but will be removed; `endOfSupport` is set | Technical owner, publicly announced | Bumped on deprecation (MAJOR typical) |
| `retired` | Data removed or frozen; new reads should fail gracefully | Technical owner | Final version after `endOfLife` |

`draft` is the default for newly generated contracts (the Localiza skill defaults to `status: draft`).

## Transitions

### proposed → draft

Discussion has converged on shape; schema is pinned enough to start ETL. Usually a **PATCH** bump (or the first `1.0.0-rc.1`). Expect open questions in `description.limitations`.

### draft → active

GA day. The contract has been reviewed by business + technical owners and the dataset is being produced in production with the stated SLA. Declare `generalAvailability` in `slaProperties` so downstream knows the clock started.

- Version: typically a **MINOR** bump from the final `draft` (`1.0.0-rc.N` → `1.0.0`), or a **MAJOR** if breaking changes happened during draft stabilization.
- Consumers can now safely build dashboards and downstream products; the contract is the supported interface.

### active → deprecated

A newer version exists (or the dataset is being retired). Announce `endOfSupport` so consumers have a migration window.

- Version: **MAJOR** bump (the deprecation itself is a breaking signal).
- Add a `description.limitations` entry pointing to the replacement contract / dataset.
- The dataset **still produces data** during deprecation — only new consumers are discouraged.

### deprecated → retired

Reached `endOfLife`. The pipeline is stopped, the data may be archived, and reads should fail (or serve a frozen snapshot).

- Version: usually unchanged from the deprecated state (no schema changes between deprecation and retirement).
- `endOfLife` in SLA becomes a hard contract: after this date, consumers cannot expect any data.

## Lifecycle Dates in SLA

Three SLA properties mark the timeline (see [sla-section.md](sla-section.md)):

| Property | What it says | Format |
|----------|--------------|--------|
| `generalAvailability` | "After this instant, the dataset is production-supported." | ISO 8601 timestamp |
| `endOfSupport` | "After this instant, no SLA guarantees; use at your own risk." | ISO 8601 timestamp |
| `endOfLife` | "After this instant, data is gone or frozen; reads may fail." | ISO 8601 timestamp |

A healthy `active` contract has at least `generalAvailability`. A `deprecated` contract **must** have `endOfSupport` (and usually `endOfLife`) to be useful to consumers.

## Quick Reference

| From | To | Trigger | Bump |
|------|----|---------|------|
| `proposed` | `draft` | ETL starts; schema pinned | PATCH or `1.0.0-rc.1` |
| `draft` | `active` | GA; owner sign-off | MINOR or MAJOR |
| `active` | `active` | Evolve schema / rules | PATCH/MINOR/MAJOR per [../patterns/versioning-semver.md](../patterns/versioning-semver.md) |
| `active` | `deprecated` | Replacement exists; `endOfSupport` set | MAJOR |
| `deprecated` | `retired` | Reached `endOfLife` | None (usually) |

## Common Mistakes

### Wrong

```yaml
status: active
version: 0.3.0
```

A contract in `active` with a `0.x.y` version signals "in production but we reserve the right to break it" — the two fields contradict. Pick one: either `draft` + `0.x.y`, or `active` + `≥1.0.0`.

### Correct

```yaml
status: draft
version: 0.3.0   # pre-GA iteration
```

Or:

```yaml
status: active
version: 1.2.0   # GA with two MINOR bumps since release
```

## Related

- [odcs-overview.md](odcs-overview.md) — the `status` field in context
- [sla-section.md](sla-section.md) — where lifecycle dates are declared
- [../patterns/versioning-semver.md](../patterns/versioning-semver.md) — bump rules for each transition
- [../patterns/authoring-checklist.md](../patterns/authoring-checklist.md) — minimum fields per status
