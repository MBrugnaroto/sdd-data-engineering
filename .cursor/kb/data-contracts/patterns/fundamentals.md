# Fundamentals Section

> **Purpose**: Top-level ODCS fields (`apiVersion`, `kind`, `id`, `name`, `version`, `status`, `domain`, `dataProduct`, `description`, `tags`) — required vocabulary, Localiza-specific minimums, and conventions for the immutable `id`.
> **MCP Validated**: 2026-04-21

Spec: https://bitol-io.github.io/open-data-contract-standard/v3.1.0/fundamentals/ (renamed from "demographics" in v3.x).

## When to Use

- Authoring a new contract and wiring up the top-level block
- Reviewing a contract's header for Localiza-required fields
- Debating whether a piece of metadata lives in fundamentals, `tags`, or `customProperties`

## Required Fields

| Field | Required by ODCS | Required by Localiza | Default / How to derive |
|-------|------------------|----------------------|-------------------------|
| `apiVersion` | Yes | Yes | `v3.1.0` (constant) |
| `kind` | Yes | Yes | `DataContract` (constant) |
| `id` | Yes | Yes | UUID v5, deterministic (see below) |
| `name` | No | **Yes** | `{database_name}_{table_name}_v1` |
| `version` | Yes | Yes | `1.0.0` (new) or bumped semver (update) — see [versioning-semver.md](versioning-semver.md) |
| `status` | Yes | Yes | `draft` (default for new contracts) — see [../concepts/contract-lifecycle.md](../concepts/contract-lifecycle.md) |
| `domain` | No | **Yes** | Editorial decision. Localiza codes: `ll`, `ds`, `sp`, `hal`, `cs`, `op`, `sc`, `it`. Business names (e.g., `Hardware Abstract Layer`, `Frota`) also valid. |
| `dataProduct` | No | **Yes** | `{database_name}.{table_name}` (e.g., `m7_dl_semantic_hal.suse_unified`) |
| `tenant` | No | No | Omit if unknown |
| `tags` | No | No | Conventional: `[domain, layer]` |
| `description.purpose` | No | **Yes** | 1-2 sentences; what the dataset is for |
| `description.limitations` | No | No | Known gaps, staleness |
| `description.usage` | No | No | How consumers should use it |
| `authoritativeDefinitions` | No | No | External references to glossaries / docs |

## Status Vocabulary

| Value | Meaning |
|-------|---------|
| `proposed` | Under discussion |
| `draft` | In development (default for new contracts) |
| `active` | Live in production |
| `deprecated` | Scheduled for retirement; `endOfSupport` announced |
| `retired` | No longer usable |

Transitions and semver implications: [../concepts/contract-lifecycle.md](../concepts/contract-lifecycle.md).

## `id` — Deterministic UUID v5

ODCS allows any UUID in `id`. Localiza uses **UUID v5 deterministic** so that the same dataset always resolves to the same contract identifier, even after regeneration:

- **Namespace:** fixed at `6b3f5e20-4c9a-5a7d-9f2e-8b1d3c4f5a6b`. Immutable — changing it would invalidate every existing contract's identity.
- **Input:** `{database_name}.{table_name}` (lowercased).
- **Result:** stable UUID that can be used as a join key in contract catalogs without an external index.

Why deterministic (not random):
1. Contracts are **regenerated** on every update; the `id` must survive regeneration.
2. Consumers can look up the contract by dataset name alone.
3. CI / validators can compare two runs of the generator and confirm identity.

## Implementation — canonical Localiza header

```yaml
apiVersion: v3.1.0
kind: DataContract

id: d148eeb1-2780-5ab6-a688-47b67a6d4709
name: m7_dl_context_hal_inventario_veiculos_v1
version: 1.0.0
status: draft
domain: hal
dataProduct: m7_dl_context_hal.inventario_veiculos

description:
  purpose: "Histórico de posição diária dos veículos da frota."
  limitations: "Atualização diária; defasagem de até 24 h."
  usage: "Análise de ocupação e otimização de rotas."

tags:
  - hal
  - context
  - frota
```

The database `m7_dl_context_hal` follows the M7-DS pattern `m7_dl_{layer}_{domain}` (`layer=context`, `domain=hal`). See [../../platform-patterns/concepts/layer-naming.md](../../platform-patterns/concepts/layer-naming.md) for the canonical layers and [../../platform-patterns/patterns/squad-and-ownership.md](../../platform-patterns/patterns/squad-and-ownership.md) for domain/squad codes.

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `apiVersion` | `v3.1.0` | Never changes until ODCS itself is bumped |
| `kind` | `DataContract` | Constant |
| `status` | `draft` | Always start new contracts in `draft` |
| `version` | `1.0.0` | First production-ready release; pre-release drafts stay below 1.0.0 only if explicit |

## Example — DDL-driven contract header

A contract auto-populated from the introspected DDL of an existing table keeps every field above but inherits `database_name` / `table_name` from the DDL instead of user input:

```yaml
id: 4b2d8c1a-...
name: m7_dl_semantic_op_trips_summary_v1
version: 1.2.0
status: active
domain: op
dataProduct: m7_dl_semantic_op.trips_summary
description:
  purpose: "Agregado diário de trips por cliente e região."
tags: [op, semantic]
```

## See Also

- [schema.md](schema.md) — the `schema[]` block that follows fundamentals
- [team-and-ownership.md](team-and-ownership.md) — `team` and `roles`, which name the accountable squad
- [versioning-semver.md](versioning-semver.md) — how `version` evolves
- [../concepts/odcs-overview.md](../concepts/odcs-overview.md) — spec-wide overview
- [../concepts/contract-lifecycle.md](../concepts/contract-lifecycle.md) — `status` semantics
