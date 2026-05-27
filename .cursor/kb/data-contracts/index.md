# Data Contracts (ODCS) Knowledge Base

> **Purpose**: Single source of truth for the Open Data Contract Standard (ODCS) v3.1.0 — 12 sections, required fields, lifecycle, SLA semantics, quality rules, and how contracts relate to GE/Soda enforcement. Localiza-specific authoring conventions live in [platform-patterns](../platform-patterns/); this KB focuses on the **spec itself** and cross-skill patterns.
> **MCP Validated:** 2026-04-21

## When to Consult

Read this KB when you need to decide:

- **Which ODCS section** holds a given piece of metadata (schema vs SLA vs customProperties vs team).
- **Required fields** for a valid ODCS contract (spec minimums and Localiza-specific minimums).
- **SLA semantics** — difference between `frequency`, `latency`, `retention`, `timeToDetect`, etc., and their ISO 8601 units.
- **Quality rules in the contract** vs **enforcement** (GE/Soda) — what goes where.
- **Lifecycle status** — when to use `proposed` / `draft` / `active` / `deprecated` / `retired`.
- **Semver bump** rules for contract evolution (MAJOR/MINOR/PATCH).
- **Contract → enforcement suite** — how to derive GE expectations or Soda checks from `slaProperties` and `quality`.

If you are **generating** or mutating a contract, go through the [data-contracts-builder skill](../../skills/data-contracts-builder/SKILL.md) — it links back here instead of duplicating the spec.

---

## Quick Navigation

### Concepts (< 150 lines each)

| File | Purpose |
|------|---------|
| [concepts/odcs-overview.md](concepts/odcs-overview.md) | What ODCS v3.1.0 is, why it exists, top-level YAML structure, 12 sections, Localiza extensions |
| [concepts/contract-lifecycle.md](concepts/contract-lifecycle.md) | Status transitions (`proposed` → `draft` → `active` → `deprecated` → `retired`), semantics, who flips each |
| [concepts/sla-section.md](concepts/sla-section.md) | `slaProperties[]` — property vocabulary, ISO 8601 units, `element` notation, Localiza minimums |
| [concepts/quality-section.md](concepts/quality-section.md) | Quality in the contract (library/sql/custom/text) vs enforcement; 4 DQ types; dimensions |
| [concepts/contracts-vs-enforcement.md](concepts/contracts-vs-enforcement.md) | The hard boundary between ODCS promise and GE/Soda proof — anchor for the `data-quality-analyst` agent |

### Patterns (< 200 lines each)

Section-by-section patterns (one per ODCS section):

| File | Purpose |
|------|---------|
| [patterns/fundamentals.md](patterns/fundamentals.md) | Top-level block (`apiVersion`, `id`, `name`, `version`, `status`, `domain`, `dataProduct`, description) + UUID v5 rule |
| [patterns/schema.md](patterns/schema.md) | `schema[]` objects / properties / elements, SQL→`logicalType` mapping, `logicalTypeOptions` vocabulary |
| [patterns/team-and-ownership.md](patterns/team-and-ownership.md) | `team` object form, `businessOwner` / `technicalOwner` rules, `team.name` single-segment rule, `roles[]` IAM |
| [patterns/support.md](patterns/support.md) | `support[]` channels, `tool` / `scope` vocabulary, the Localiza base channel every contract must carry |
| [patterns/servers.md](patterns/servers.md) | `servers[]` for `glue` / `athena` / `s3`, canonical `hml` + `prod` pair composition |
| [patterns/custom-properties.md](patterns/custom-properties.md) | Three Localiza-required properties (`contractCreatedTs`, `contractUpdatedTs`, `targetLayer`), why `squad` is not persisted |
| [patterns/references-and-pricing.md](patterns/references-and-pricing.md) | Opt-in sections — FK `relationships[]` notation and monetization `price` fields |

Cross-cutting patterns (workflows that touch multiple sections):

| File | Purpose |
|------|---------|
| [patterns/authoring-checklist.md](patterns/authoring-checklist.md) | Required ODCS fields + Localiza lint — a one-screen checklist for authoring or reviewing a contract |
| [patterns/versioning-semver.md](patterns/versioning-semver.md) | MAJOR/MINOR/PATCH rules, what triggers each, `contractCreatedTs` vs `contractUpdatedTs` |
| [patterns/contract-to-enforcement.md](patterns/contract-to-enforcement.md) | How `data-quality-analyst` derives GE suites / Soda checks from a contract — mapping tables + examples |

---

## Quick Reference

- [quick-reference.md](quick-reference.md) — 12 sections, required fields, SLA vocabulary, semver rules on one screen

---

## Key Concepts

| Concept | Description |
|---------|-------------|
| **Contract = spec, not code** | ODCS YAML describes *what* the dataset promises; enforcement (GE/Soda) describes *how* to verify. Keep them decoupled. |
| **12 sections** | Fundamentals, Schema, References, Data Quality, Support, Pricing, Team, Roles, SLA, Infrastructure/Servers, Custom Properties — plus top-level metadata. Ordering is flexible but Localiza always emits a canonical order. |
| **Lifecycle** | `proposed` → `draft` → `active` → `deprecated` → `retired`. Each transition carries a semver bump expectation. |
| **SLA is declarative** | `slaProperties` is a vocabulary (`frequency`, `latency`, `retention`, `timeToDetect`, …) — not free-form text. Units follow ISO 8601 (`d`, `h`, `min`, `y`). |
| **Quality has 4 types** | `text`, `library` (preferred), `sql`, `custom` (engine: `greatExpectations`, `soda`, …). Library is portable and has no engine lock-in. |
| **Semver drives evolution** | MAJOR = breaking (drop column, change `logicalType`, change PK). MINOR = additive (new column, new rule). PATCH = cosmetic (description, tags, `contractUpdatedTs`). |

---

## Learning Path

| Level | Files |
|-------|-------|
| **Beginner** | concepts/odcs-overview.md, concepts/contract-lifecycle.md, patterns/fundamentals.md |
| **Intermediate** | concepts/sla-section.md, concepts/quality-section.md, patterns/schema.md, patterns/team-and-ownership.md, patterns/authoring-checklist.md |
| **Advanced** | concepts/contracts-vs-enforcement.md, patterns/versioning-semver.md, patterns/contract-to-enforcement.md, patterns/servers.md |

---

## Agent Usage

| Agent / Skill | Primary Files | Use Case |
|---------------|---------------|----------|
| [skills/data-contracts-builder](../../skills/data-contracts-builder/SKILL.md) | All files (section patterns + authoring-checklist) | Author or update an ODCS contract (the only generator) |
| data-quality-analyst | concepts/contracts-vs-enforcement.md, patterns/contract-to-enforcement.md, concepts/quality-section.md, concepts/sla-section.md | Derive GE / Soda enforcement suite from an existing contract |
| schema-designer, data-modeling agents | patterns/schema.md, patterns/fundamentals.md, patterns/authoring-checklist.md | Align schema decisions with contract-visible fields |
| /design workflow command | patterns/authoring-checklist.md, concepts/contract-lifecycle.md | Produce contract as artifact of the design phase |

---

## Related Domains

- [platform-patterns](../platform-patterns/) — Localiza-specific conventions (layer names, audit columns, squad codes, bucket paths, `team.name` rules) referenced by every Localiza contract.
- [data-quality](../data-quality/) — GE / Soda / observability — the *enforcement* side. This KB defines the contract; `data-quality` defines how to verify it.
- [data-modeling](../data-modeling/) — schema design patterns; influences the `schema[]` section of the contract.
