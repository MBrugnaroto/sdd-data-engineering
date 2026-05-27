# ODCS v3.1.0 — Overview

> **Purpose**: What the Open Data Contract Standard is, its 12 sections, top-level YAML shape, and where Localiza conventions extend it.
> **Confidence**: 0.95
> **MCP Validated**: 2026-04-21

## Overview

The **Open Data Contract Standard (ODCS)** is an open specification maintained by the Bitol project (Linux Foundation AI & Data) for describing what a dataset **promises** to its consumers — schema, quality, SLA, ownership, support, pricing. It is YAML- or JSON-based, engine-agnostic, and versioned (current: **v3.1.0**).

Spec: https://bitol-io.github.io/open-data-contract-standard/v3.1.0/

A contract is **declarative**: it describes the dataset's expected shape and behavior. It does **not** execute or enforce — enforcement engines (Great Expectations, Soda, custom SQL) read the contract and produce test suites. See [quality-section.md](quality-section.md) and [../patterns/contract-to-enforcement.md](../patterns/contract-to-enforcement.md).

## The Concept

Top-level YAML structure:

```yaml
apiVersion: v3.1.0
kind: DataContract

id: <uuid>                        # Localiza: UUID v5 deterministic
name: <str>                       # Localiza: {db}_{table}_v1
version: <semver>                 # 1.0.0, 1.1.0, 2.0.0, ...
status: <proposed|draft|active|deprecated|retired>
domain: <str>                     # Localiza: always asked (editorial)
dataProduct: <str>                # Localiza: {db}.{table}
tenant: <str>                     # optional

description:
  purpose: <str>                  # Localiza: required
  limitations: <str>              # optional
  usage: <str>                    # optional

tags: [ ... ]

schema:         [ ... ]           # 1. objects + properties
references:     [ ... ]           # 3. FK relationships (opt-in)
support:        [ ... ]           # 5. support channels (≥1 for Localiza)
price:          { ... }           # 6. pricing (off by default)
team:           { ... }           # 7. ownership
roles:          [ ... ]           # 8. IAM roles (opt-in)
slaProperties:  [ ... ]           # 9. SLA (≥1 for Localiza)
servers:        [ ... ]           # 10. infrastructure (opt-in)
customProperties: [ ... ]         # 11. Localiza extensions
authoritativeDefinitions: [ ... ] # 12. external refs
```

Section **ordering is flexible** in the spec, but the Localiza generator always emits this canonical order for diff stability.

## 12 Sections at a Glance

| # | Section | Purpose | Required (ODCS) | Required (Localiza) |
|---|---------|---------|-----------------|---------------------|
| 1 | **Fundamentals** | `apiVersion`, `kind`, `id`, `name`, `version`, `status`, `domain`, `dataProduct`, `description.purpose` | Partial | Yes |
| 2 | **Schema** | Objects (tables) + properties (columns) | Yes | Yes (≥1 object, ≥1 property) |
| 3 | **References** | Foreign keys between properties | No | Opt-in |
| 4 | **Data Quality** | `quality[]` rules at object or property level | No | Recommended |
| 5 | **Support** | Communication channels for consumers | No | Yes (≥1 channel) |
| 6 | **Pricing** | `priceAmount`, `priceCurrency`, `priceUnit` | No | Off by default |
| 7 | **Team** | Owner object (v3.1 shape, not the v2 array) | No | Yes |
| 8 | **Roles** | IAM roles with access levels | No | Opt-in |
| 9 | **SLA** | `slaProperties[]` — vocabulary, see [sla-section.md](sla-section.md) | No | Yes (≥1 property) |
| 10 | **Infra & Servers** | Where data physically lives (glue/athena/s3/…) | No | Recommended |
| 11 | **Custom Properties** | Extensions outside the standard | No | Yes (3 required) |
| 12 | **Authoritative Definitions** | Links to business glossary / external specs | No | No |

## Why ODCS (not home-grown)

- **Interoperability**: tools (Great Expectations Cloud, Soda, DataHub, Collibra) already ingest ODCS.
- **Versioned spec**: migrations between `v2.x` → `v3.x` → `v3.1.0` are documented; home-grown formats drift silently.
- **Separation of concerns**: contract = what; engine suite = how. Keeps both sides replaceable.
- **Review-friendly**: YAML with named sections reviews better than JSON Schema or ad-hoc documents.

## Localiza Extensions

The Localiza convention **extends** (never contradicts) the spec:

- **Stricter minimums** — see [../patterns/authoring-checklist.md](../patterns/authoring-checklist.md).
- **Three required `customProperties`**: `contractCreatedTs`, `contractUpdatedTs`, `targetLayer`.
- **Deterministic `id`** (UUID v5) so the contract survives regeneration.
- **`team.name`** is one segment (not the full squad path) — see [../../platform-patterns/patterns/squad-and-ownership.md](../../platform-patterns/patterns/squad-and-ownership.md).

All other Localiza rules (layer names, bucket pattern, audit columns) live in [`platform-patterns`](../../platform-patterns/) — this KB does **not** duplicate them.

## Common Mistakes

### Wrong — invented structure

A home-grown YAML that wraps the table name in a `metadata` block and lists columns under a nested `columns` key (instead of ODCS's top-level `name` and `schema[].properties[]`) is **not** an ODCS contract, even if it uses the word "schema". GE/Soda/DataHub cannot consume it because the field paths do not match the spec. Any field outside the 12 official sections belongs in `customProperties`, not in invented top-level keys.

### Correct

```yaml
apiVersion: v3.1.0
kind: DataContract
name: m7_dl_context_hal_inventario_veiculos_v1
schema:
  - id: inventario_veiculos_obj
    name: inventario_veiculos
    logicalType: object
    physicalType: table
    properties:
      - id: vehicle_id_prop
        name: vehicle_id
        logicalType: integer
        physicalType: int
        required: true
```

## Related

- [contract-lifecycle.md](contract-lifecycle.md) — status transitions across the contract's life
- [sla-section.md](sla-section.md) — `slaProperties[]` vocabulary
- [quality-section.md](quality-section.md) — 4 DQ types + dimensions
- [../patterns/authoring-checklist.md](../patterns/authoring-checklist.md) — required-field checklist
- [../../platform-patterns/index.md](../../platform-patterns/index.md) — Localiza conventions consumed by the spec
