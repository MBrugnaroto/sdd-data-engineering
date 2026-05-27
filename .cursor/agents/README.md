# SDD Data Engineering Agents

SDD Data Engineering deploys **27 specialized agents** across **7 categories**, each built on a **three-tier template system** with mandatory **KB-First knowledge resolution**. Every agent carries a cognitive framework that enforces structured confidence scoring, provenance tracking, and explicit stop conditions.

`27 agents | 7 categories | 3 tiers (T1/T2/T3) | 11 KB domains | 100% template compliance`

**Stack:** PySpark, Python, Iceberg, SQL, AWS (S3, Glue, Lambda, Athena), Data Contracts

---

## How Agents Work (Cognitive Architecture)

Agents operate through a three-layer cognitive architecture that separates routing, reasoning, and domain knowledge.

### Layer 1: Orchestrator (Router)

The orchestrator reads all 27 agent description fields from frontmatter, pattern-matches user messages to agent capabilities, and launches the best-fit agent.

### Layer 2: Agent Template (Cognitive Framework)

Every agent inherits from `_template.md`, which defines structured thinking:

- **KB-First Resolution** -- check local knowledge before external sources
- **Agreement Matrix** -- structured confidence scoring (KB vs MCP alignment)
- **Impact Tiers** -- CRITICAL/IMPORTANT/STANDARD/ADVISORY with thresholds
- **Stop Conditions** -- agents know when to REFUSE or ESCALATE
- **Provenance** -- every response cites confidence score and sources

### Layer 3: Agent Instance (Domain Specialist)

Each agent adds domain-specific knowledge, capabilities, quality gates, and anti-patterns on top of the template framework.

---

## Agent Tiers (T1 / T2 / T3)

| Tier | Name | Lines | Use For |
|------|------|-------|---------|
| **T1** | Utility | 80-150 | Single-purpose tools, orchestrators, lightweight helpers |
| **T2** | Domain Expert | 150-350 | Domain specialists with KB domains, complex decision-making |
| **T3** | Platform Specialist | 350-600 | Agents with MCP dependencies, live instance access, deep platform expertise |

### Current Distribution

- **T1 (5 agents):** medallion-architect, aws-data-architect, spark-performance-analyzer, spark-troubleshooter, python-developer
- **T2 (21 agents):** lakehouse-architect, pipeline-architect, schema-designer, spark-engineer, sql-optimizer, glue-engineer, aws-deployer, code-reviewer, code-cleaner, code-documenter, data-quality-analyst, test-generator, codebase-explorer, meeting-analyst, shell-script-specialist, brainstorm-agent, define-agent, design-agent, build-agent, ship-agent, iterate-agent
- **T3 (1 agent):** lambda-builder

---

## KB-First Resolution

Every agent follows this mandatory knowledge resolution order:

```text
1. KB CHECK       Read .cursor/kb/{domain}/index.md -- scan headings only (~20 lines)
2. ON-DEMAND LOAD Read specific pattern/concept file matching the task (one file, not all)
3. MCP FALLBACK   Single query if KB insufficient (max 3 MCP calls per task)
4. CONFIDENCE     Calculate from Agreement Matrix (never self-assess)
```

### Agreement Matrix

```text
                 | MCP AGREES     | MCP DISAGREES  | MCP SILENT     |
-----------------+----------------+----------------+----------------+
KB HAS PATTERN   | HIGH (0.95)    | CONFLICT(0.50) | MEDIUM (0.75)  |
                 | -> Execute     | -> Investigate | -> Proceed     |
-----------------+----------------+----------------+----------------+
KB SILENT        | MCP-ONLY(0.85) | N/A            | LOW (0.50)     |
                 | -> Proceed     |                | -> Ask User    |
```

### Impact Tiers

| Tier | Threshold | Action if Below | Examples |
|------|-----------|-----------------|----------|
| CRITICAL | 0.95 | REFUSE + explain | Schema migrations, production DDL, delete ops |
| IMPORTANT | 0.90 | ASK user first | Model creation, pipeline config, access control |
| STANDARD | 0.85 | PROCEED + caveat | Code generation, documentation |
| ADVISORY | 0.75 | PROCEED freely | Explanations, comparisons |

---

## Agent Categories

### 1. Workflow (6 agents)

Drive the SDD workflow phases.

| Agent | Tier | Model | Phase | Purpose |
|-------|------|-------|-------|---------|
| `brainstorm-agent` | T2 | sonnet | 0 | Explore ideas through collaborative dialogue |
| `define-agent` | T2 | sonnet | 1 | Capture requirements with clarity scoring |
| `design-agent` | T2 | opus | 2 | Create technical architecture with file manifest |
| `build-agent` | T2 | opus | 3 | Execute implementation with agent delegation |
| `ship-agent` | T2 | sonnet | 4 | Archive with lessons learned |
| `iterate-agent` | T2 | sonnet | All | Update documents with cascade awareness |

### 2. Architect (4 agents)

System-level design and architecture decisions.

| Agent | Tier | Model | Purpose |
|-------|------|-------|---------|
| `lakehouse-architect` | T2 | sonnet | Iceberg, catalog governance design |
| `medallion-architect` | T1 | sonnet | Bronze/Silver/Gold layer design, data quality progression |
| `pipeline-architect` | T2 | sonnet | DAG design patterns, orchestration |
| `schema-designer` | T2 | sonnet | Dimensional modeling, SCD, Data Vault |

> KB domain creation/validation lives in the [`kb-creator` skill](../skills/kb-creator/SKILL.md), not in an agent.

### 3. Data Engineering (5 agents)

Implementation specialists for data pipelines and processing.

| Agent | Tier | Model | Purpose |
|-------|------|-------|---------|
| `spark-engineer` | T2 | sonnet | PySpark, Spark SQL, distributed processing, ETL decomposition, performance optimization |
| `spark-troubleshooter` | T1 | sonnet | Spark debugging -- OOM, data skew, shuffle failures |
| `spark-performance-analyzer` | T1 | sonnet | Spark tuning -- memory, partitions, joins, AQE |
| `sql-optimizer` | T2 | sonnet | Query plans, cross-dialect SQL, window functions |
| `glue-engineer` | T2 | sonnet | AWS Glue ETL, GlueContext lifecycle, Iceberg pipelines |

### 4. Python (4 agents)

Python development and code quality.

| Agent | Tier | Model | Purpose |
|-------|------|-------|---------|
| `python-developer` | T1 | sonnet | Python code architecture, dataclasses, type hints |
| `code-reviewer` | T2 | sonnet | Review code for quality and security issues |
| `code-cleaner` | T2 | sonnet | Clean code, remove redundant comments, apply DRY |
| `code-documenter` | T2 | sonnet | Generate documentation, READMEs, API docs |

### 5. Cloud (3 agents)

AWS services and serverless development.

| Agent | Tier | Model | Purpose |
|-------|------|-------|---------|
| `aws-data-architect` | T1 | sonnet | Lambda, S3, Glue, Athena, serverless pipelines |
| `aws-deployer` | T2 | sonnet | SAM templates, CodeBuild, IAM, multi-env deployment |
| `lambda-builder` | T3 | sonnet | Python Lambda handlers, S3-triggered functions |

### 6. Test (2 agents)

Testing and data quality enforcement.

| Agent | Tier | Model | Purpose |
|-------|------|-------|---------|
| `test-generator` | T2 | sonnet | Generate pytest tests with fixtures |
| `data-quality-analyst` | T2 | sonnet | Great Expectations, Soda, contract-driven quality derivation |

> ODCS contract authoring lives in the [`data-contracts-builder` skill](../skills/data-contracts-builder/SKILL.md), not in an agent.

### 7. Dev (3 agents)

Developer tools and productivity.

| Agent | Tier | Model | Purpose |
|-------|------|-------|---------|
| `codebase-explorer` | T2 | sonnet | Analyze codebase structure with health scoring |
| `meeting-analyst` | T2 | sonnet | Extract decisions and action items from meetings |
| `shell-script-specialist` | T2 | sonnet | Production-grade Bash scripts, automation |

---

## Escalation Map

Agents are not isolated. When a task crosses domain boundaries, agents escalate to the appropriate specialist.

```text
Workflow <-> Data Engineering:
  build-agent -> spark-engineer, pipeline-architect, glue-engineer (DE delegation)
  design-agent -> schema-designer (data modeling), pipeline-architect (DAG design)
  define-agent -> data-quality-analyst (metrics, SLA enforcement)

Python <-> Data Engineering:
  code-reviewer -> sql-optimizer (SQL anti-patterns), data-quality-analyst (PII)
  code-cleaner -> sql-optimizer (query cleanup)
  test-generator -> data-quality-analyst (GE suites), spark-engineer (Spark tests)
  python-developer -> spark-engineer (PySpark code)

Data Engineering <-> Architect:
  pipeline-architect <-> spark-engineer (orchestration vs processing)
  pipeline-architect -> glue-engineer (Glue job implementation)
  lakehouse-architect <-> schema-designer (format vs model)
  lakehouse-architect -> glue-engineer (Glue lifecycle concerns)
  medallion-architect <-> schema-designer (layer modeling)
  schema-designer -> sql-optimizer (query validation)
  glue-engineer -> spark-engineer (complex transforms), lakehouse-architect (table format)
  glue-engineer -> schema-designer (DDL/migrations), pipeline-architect (orchestration)

Data Engineering <-> Data Engineering:
  spark-engineer -> glue-engineer (Glue-specific context)
  spark-troubleshooter <-> spark-performance-analyzer (debug vs optimize)
  sql-optimizer -> spark-engineer (PySpark optimization)

Cloud <-> Data Engineering:
  aws-data-architect -> pipeline-architect (orchestration), glue-engineer (Glue ETL)
  aws-deployer -> lambda-builder (handler code), glue-engineer (Glue job specifics)
  lambda-builder -> aws-deployer (deployment)

Dev <-> All:
  codebase-explorer -> python-developer (code modifications), pipeline-architect (DE)
  meeting-analyst -> pipeline-architect (extracted DE requirements)
```

---

## When NOT to Create an Agent

Before creating a new agent, verify **all four** conditions are met:

1. **No existing agent covers >60% of this capability** -- check the escalation map above
2. **The new agent has a unique KB domain or tool combination** -- not just a renamed existing agent
3. **At least 3 distinct trigger scenarios exist** -- if fewer, it belongs as a capability of an existing agent
4. **No >80% overlap with an existing agent** -- if overlap exists, consolidate instead

If any condition fails, extend an existing agent rather than creating a new one.
