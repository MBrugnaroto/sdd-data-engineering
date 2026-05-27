# Data Contracts

> **Purpose**: Pointer to the authoritative `data-contracts` KB + orientation on the contract-vs-enforcement split
> **Confidence**: 0.95

## Where the real content lives

All ODCS v3.1.0 authoring, schema, SLA, quality-section semantics, lifecycle, and versioning rules live in the dedicated domain:

- [.cursor/kb/data-contracts/index.md](../../data-contracts/index.md) — domain entry point
- [.cursor/kb/data-contracts/quick-reference.md](../../data-contracts/quick-reference.md) — 12-section cheat sheet
- [.cursor/kb/data-contracts/concepts/](../../data-contracts/concepts/) — ODCS overview, lifecycle, SLA, quality section
- [.cursor/kb/data-contracts/patterns/](../../data-contracts/patterns/) — authoring checklist, semver, contract-to-enforcement

The generative skill is [.cursor/skills/data-contracts-builder/](../../../skills/data-contracts-builder/) — it is the **only** supported way to produce or evolve an ODCS YAML.

## Contracts vs Enforcement (scope of this domain)

Contracts and runtime checks are two layers. Keep them separate when reasoning:

| Layer | Artifact | Owner | Where it lives |
|-------|----------|-------|----------------|
| **Contract** (what we promise) | ODCS YAML (`slaProperties`, `quality`, `schema`) | producer team | `data-contracts/` domain + skill output |
| **Enforcement** (how we check it) | Great Expectations suite, Soda checks, pipeline asserts | `data-quality-analyst` agent | this domain (`data-quality/`) |

When authoring a contract → route to the `data-contracts` KB and `data-contracts-builder` skill.

When deriving GE/Soda from an existing contract → stay in this domain and see [patterns/contract-to-enforcement](../../data-contracts/patterns/contract-to-enforcement.md).
