# Layer Naming (raw / context / semantic)

> **Purpose**: Canonical Data Lake layer vocabulary at Localiza — `raw`, `context`, `semantic` — plus the Medallion alias and the normalization rule every skill must follow.
> **Confidence**: 0.95
> **MCP Validated**: 2026-04-20

## Overview

The team thinks **conceptually** in Medallion terms (bronze / silver / gold), but the **official vocabulary** used in every resource name written by the platform — S3 buckets, Glue databases, paths, Iceberg catalogs, contract `customProperties.targetLayer`, CLI args — is `raw` / `context` / `semantic`. Skills and agents must **accept both inputs** from users but **always normalize to the canonical form** before producing any artifact.

## The Concept

```text
User says / source doc      Canonical (written to artifacts)
──────────────────────      ────────────────────────────────
bronze                 ───▶ raw
silver                 ───▶ context
gold                   ───▶ semantic

Canonical → Canonical (no-op for already-canonical input)
raw       ───▶ raw
context   ───▶ context
semantic  ───▶ semantic
```

Reference implementation (`.cursor/skills/etl-scaffolding/scripts/validators.py`):

```python
LAYER_ALIASES = {"bronze": "raw", "silver": "context", "gold": "semantic"}

def normalize_layer(layer: str) -> str:
    return LAYER_ALIASES.get(layer, layer)
```

## Quick Reference

| Canonical | Medallion alias | Source layer | Purpose |
|-----------|-----------------|--------------|---------|
| `raw` | `bronze` | *(external — landing zone)* | Raw ingestion from source systems, append-only |
| `context` | `silver` | `raw` | Cleaned, conformed, business-ready |
| `semantic` | `gold` | `context` | Analytics-ready marts / KPIs |

The `source_layer` of a job is derived deterministically:

```python
source_layer = "context" if layer == "semantic" else "raw"
```

(`raw` itself has an external source — the landing zone — and has no upstream data-lake layer.)

## Where the Canonical Name Appears

| Artifact | Example |
|----------|---------|
| S3 bucket | `m7-us-east-1-context-hml`, `m7-us-east-1-semantic` |
| Glue database | `m7_dl_context_hal`, `m7_dl_semantic_ds` |
| ODCS `customProperties.targetLayer` | `context` |
| ODCS `tags` | `[domain, layer]` → `["hal", "context"]` |
| Job config (`ETLConfig.layer`) | `"context"` |
| CLI summaries / confirmation messages | "Layer: `context` (você disse 'silver')" |

> **Nothing** written by the platform uses `bronze` / `silver` / `gold`. If you see those words in a generated artifact, it's a bug — fix it to canonical.

## The Normalization Rule

Every skill or agent that takes a layer as input **must**:

1. **Accept** either vocabulary (`bronze|silver|gold` or `raw|context|semantic`) — never reject a medallion input.
2. **Normalize** via `LAYER_ALIASES` (or equivalent) before:
   - calling a generator (`generate.py`),
   - writing to a config file,
   - resolving paths / bucket names,
   - echoing the value back in a confirmation summary.
3. **Confirm** the normalized value to the user so they see what will actually land on disk. Example: *"Você disse 'silver' — vou gerar com `layer=context`. Ok?"*

## Common Mistakes

### Wrong — Writing the Medallion Word to an Artifact

```json
{
  "layer": "silver",
  "database_name": "m7_dl_silver_hal",
  "bucket": "m7-us-east-1-silver"
}
```

### Correct — Always Canonical in the Output

```json
{
  "layer": "context",
  "database_name": "m7_dl_context_hal",
  "bucket": "m7-us-east-1-context"
}
```

### Wrong — Rejecting a Medallion Input from the User

> ❌ *"Invalid layer 'gold'. Please use raw, context, or semantic."*

### Correct — Accept and Normalize, Then Confirm

> ✅ *"Entendi 'gold' → normalizado para `semantic`. Confirma?"*

## Catalog Aliases in Tests (Exception)

The `spark-iceberg-fixtures` skill configures Iceberg **test catalogs** named `bronze` / `silver` / `gold`. These are **local-only** Spark catalog handles used inside `conftest.py` and **do not affect production naming** — production tables live in Glue Catalog under `m7_dl_{canonical_layer}_{domain}` databases regardless of the test catalog name. Treat the test catalog name as an opaque handle; the rest of the platform still uses canonical layers everywhere it matters.

## Related

- [concepts/env-and-naming.md](env-and-naming.md) — environment suffix and the broader naming system that uses `{layer}`
- [patterns/bucket-and-path-conventions.md](../patterns/bucket-and-path-conventions.md) — how `{layer}` plugs into S3 bucket and deploy paths
- [../../medallion/index.md](../../medallion/index.md) — generic Medallion Architecture reference (not Localiza-specific)
