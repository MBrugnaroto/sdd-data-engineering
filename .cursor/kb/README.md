# Knowledge Base

> The structured knowledge layer that grounds every agent response in verified, domain-specific content.

```
11 domains | 128 files | MCP-validated 2026-04-21
```

---

## How KB Works — KB-First Architecture

Every agent follows **KB-First Resolution**: local knowledge is always checked before external sources. This is mandatory, not optional.

### Resolution Order

```text
1. KB CHECK        Agent reads index.md of the relevant domain (headings only)
2. ON-DEMAND LOAD  Agent reads specific concept or pattern file matching the task
3. MCP FALLBACK    Only if KB content is insufficient (max 3 MCP calls)
4. CONFIDENCE      Calculated from the Agreement Matrix below
```

### Agreement Matrix

Confidence is determined by how KB content and MCP responses align:

```text
                  | MCP AGREES      | MCP DISAGREES   | MCP SILENT      |
------------------+-----------------+-----------------+-----------------+
KB HAS PATTERN    | HIGH (0.95)     | CONFLICT (0.50) | MEDIUM (0.75)   |
KB SILENT         | MCP-ONLY (0.85) | N/A             | LOW (0.50)      |
```

When confidence falls below an agent's threshold (typically 0.90-0.95), the agent must ask the user for clarification rather than guessing.

---

## Domain Structure

Every KB domain follows this standard layout:

```text
{domain}/
  index.md              Domain overview and navigation
  quick-reference.md    Fast lookup tables (~100 lines)
  concepts/             Core concepts (3-6 files, ~150 lines each)
    concept-1.md
    concept-2.md
  patterns/             Implementation patterns (3-6 files, ~200 lines each)
    pattern-1.md
    pattern-2.md
```

Some domains extend this with additional directories:

- `reference/` -- Reference material with no line limit
- Sub-domain directories -- Nested specializations (e.g., `aws/lambda/`, `aws/glue/`, `lakehouse/iceberg/`)

---

## Domain Catalog

### Core Data Engineering

| Domain | Files | Description | Used By |
|--------|------:|-------------|---------|
| spark | 10 | PySpark, Spark SQL, DataFrames, Real-Time Mode, Iceberg I/O | spark-engineer, spark-troubleshooter, spark-performance-analyzer, lakehouse-architect, pipeline-architect |
| sql-patterns | 9 | Cross-dialect SQL: window functions, CTEs, deduplication, Spark SQL/Athena/Iceberg SQL | code-reviewer, sql-optimizer, spark-engineer, spark-troubleshooter, schema-designer |
| data-modeling | 10 | Dimensional modeling, Data Vault, SCD types, schema evolution | schema-designer, medallion-architect, data-quality-analyst, sql-optimizer, lakehouse-architect |
| data-contracts | 9 | Open Data Contract Standard (ODCS v3.1.0): 12 sections, lifecycle, SLA semantics, semver rules, contract-to-enforcement mapping | data-contracts-builder skill, data-quality-analyst, schema-designer, /design workflow command |
| data-quality | 10 | Soda, Great Expectations, PySpark tests, observability (contract authoring lives in `data-contracts`) | code-reviewer, data-quality-analyst, test-generator, aws-data-architect, medallion-architect, pipeline-architect, schema-designer |
| medallion | 11 | Bronze/Silver/Gold layer design, quality progression, schema evolution | medallion-architect |

### Infrastructure and Platforms

| Domain | Files | Description | Used By |
|--------|------:|-------------|---------|
| lakehouse | 15 | Iceberg v3, DuckLake, AWS Glue Catalog (sub-domains: iceberg, catalog) | lakehouse-architect, glue-engineer, schema-designer, spark-engineer, spark-performance-analyzer, medallion-architect |
| aws | 22 | Lambda, S3, Glue, Athena, SAM deployment, IAM (sub-domains: lambda, glue) | aws-deployer, aws-data-architect, lambda-builder, glue-engineer, pipeline-architect, spark-performance-analyzer |

### Development Foundations

| Domain | Files | Description | Used By |
|--------|------:|-------------|---------|
| python | 12 | Dataclasses, type hints, generators, context managers, ETL exceptions | python-developer, code-cleaner, code-documenter, lambda-builder |
| testing | 11 | pytest, fixtures, mocking, parametrize, Spark + Iceberg + Glue testing | python-developer, test-generator, glue-engineer, lambda-builder |
| platform-patterns | 9 | Localiza conventions: raw/context/semantic layers, `dl_*` audit columns, squad codes, bucket and path patterns, logging and exceptions | `data-contracts-builder` (skill), glue-engineer, lambda-builder, medallion-architect, schema-designer |

---

## How KB Integrates with Agents

Each agent declares a `kb_domains` field in its frontmatter that determines which domains it reads during KB-First Resolution.

### Agent-to-KB Mapping (by agent group)

**Architect agents** (4 agents in `.cursor/agents/architect/`):

| Agent | KB Domains |
|-------|------------|
| lakehouse-architect | lakehouse, spark, data-modeling |
| medallion-architect | medallion, data-modeling, lakehouse, data-quality |
| pipeline-architect | aws, data-quality, spark |
| schema-designer | data-modeling, sql-patterns, data-quality |

> KB structure itself (scaffolding, validation, registration) is handled by the [`kb-creator` skill](../skills/kb-creator/SKILL.md), not by an agent.

**Cloud agents** (3 agents in `.cursor/agents/cloud/`):

| Agent | KB Domains |
|-------|------------|
| aws-data-architect | aws, data-quality |
| aws-deployer | aws |
| lambda-builder | aws, python, testing |

**Data engineering agents** (5 agents in `.cursor/agents/data-engineering/`):

| Agent | KB Domains |
|-------|------------|
| glue-engineer | aws, spark, lakehouse |
| spark-engineer | spark, sql-patterns |
| spark-performance-analyzer | spark, aws, lakehouse |
| spark-troubleshooter | spark, sql-patterns |
| sql-optimizer | sql-patterns, data-modeling |

**Python agents** (4 agents in `.cursor/agents/python/`):

| Agent | KB Domains |
|-------|------------|
| code-cleaner | python |
| code-documenter | python |
| code-reviewer | data-quality, sql-patterns |
| python-developer | python, testing |

**Test agents** (2 agents in `.cursor/agents/test/`):

| Agent | KB Domains |
|-------|------------|
| data-quality-analyst | data-quality, data-contracts, data-modeling |
| test-generator | testing, python, data-quality |

> ODCS contract authoring lives in the [`data-contracts-builder` skill](../skills/data-contracts-builder/SKILL.md) (KB domains: data-contracts, platform-patterns), not in an agent.

**Dev and Workflow agents** (9 agents) do not use KB domains directly.

---

## How KB Integrates with SDD Workflow

The SDD workflow references KB domains at every phase:

```text
DEFINE                     DESIGN                     BUILD
------                     ------                     -----

KB domains specified   ->  Agents pull patterns   ->  Agents consult KB
in requirements            from matched domains       during implementation

Example:                   Example:                   Example:
kb_domains:                spark-engineer reads        Reads patterns/
  - spark                  spark/index.md              read-write-patterns.md
  - lakehouse              for relevant concepts       for working code
```

---

## File Size Limits

Defined in `_index.yaml` and enforced across all domains:

| File Type | Max Lines | Purpose |
|-----------|----------:|---------|
| quick-reference | ~100 | Fast lookup tables, cheat sheets |
| concept | ~150 | Core concept explanation with examples |
| pattern | ~200 | Implementation pattern with production code |
| spec | no limit | Machine-readable specifications |
| reference | no limit | Detailed reference documentation |

---

## Creating a KB Domain

### Option 1: Use the slash command

```bash
/create-kb {domain-name}
```

This scaffolds the full domain structure, copies templates, and registers the domain in `_index.yaml`.

### Option 2: Manual creation

1. Create the directory structure:

```bash
mkdir -p .cursor/kb/{domain}/{concepts,patterns}
```

2. Copy templates from `_templates/`:

```bash
cp .cursor/kb/_templates/index.md.template .cursor/kb/{domain}/index.md
cp .cursor/kb/_templates/quick-reference.md.template .cursor/kb/{domain}/quick-reference.md
cp .cursor/kb/_templates/concept.md.template .cursor/kb/{domain}/concepts/{name}.md
cp .cursor/kb/_templates/pattern.md.template .cursor/kb/{domain}/patterns/{name}.md
```

3. Fill in domain-specific content with working code examples.

4. Register the domain in `_index.yaml` under the `domains:` key.

5. Add the domain to relevant agents' `kb_domains` frontmatter.

---

## Best Practices

1. **Be specific** -- Reference actual code from real projects, not hypothetical examples
2. **Include examples** -- Working code snippets that can be copied and adapted
3. **Keep updated** -- Mark freshness dates; validate with MCP tools when updating
4. **Cite sources** -- Link to official documentation for version-sensitive content
5. **Stay within limits** -- Respect the line limits defined in `_index.yaml`
6. **One concept per file** -- Each file should cover exactly one idea
7. **Cross-reference** -- Link to related concepts and patterns in other domains
8. **Test examples** -- Every code block should be syntactically valid

---

## Registry Reference

The machine-readable registry lives at `.cursor/kb/_index.yaml`. It defines:

- **version** -- Schema version of the index format
- **limits** -- File size limits (single source of truth)
- **templates** -- Paths to scaffolding templates
- **domains** -- Complete registry of all 11 domains with:
  - `name` -- Domain identifier
  - `description` -- One-line summary
  - `path` -- Directory path relative to `.cursor/kb/`
  - `mcp_validated` -- Date of last MCP validation
  - `entry_points` -- Primary files for agent resolution (`index`, `quick_reference`)
  - `concepts` -- List of concept files with confidence scores
  - `patterns` -- List of pattern files with confidence scores
  - `reference` -- (optional) List of reference files with no line limit

Agents resolve KB content by reading `_index.yaml` to discover available domains and their entry points, then loading specific files on demand based on the task at hand.
