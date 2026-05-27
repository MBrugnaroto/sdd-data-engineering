<div align="center">

# SDD Data Engineering

**Spec-Driven Development for PySpark + Iceberg + AWS Data Pipelines**

<br/>

[![Cursor Plugin](https://img.shields.io/badge/Cursor-Plugin-blueviolet?style=flat-square)](plugin/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)
[![Version](https://img.shields.io/badge/v0.2.0-green?style=flat-square)](CHANGELOG.md)

A focused fork of [AgentSpec](https://github.com/luanmorenommaciel/agentspec) trimmed to a single stack:<br/>
**PySpark · Python · Iceberg · SQL · AWS · Data Contracts**

<br/>

[Install](#install) · [Quick Start](#quick-start) · [Commands](#commands) · [Agents](#agents) · [Stack](#target-stack)

</div>

<br/>

## Why This Exists

AgentSpec ships 58 agents covering every data platform imaginable. That breadth is powerful for exploration but adds noise when your company runs a single stack. This project inherits the **5-phase SDD workflow** and strips everything else to the 10 KB domains, 29 agents, and 20 commands that matter for a PySpark + Iceberg + AWS pipeline team.

<br/>

## Target Stack

| Layer | Technology |
|:--|:--|
| **Processing** | PySpark, Spark SQL |
| **Storage** | Apache Iceberg v3 |
| **Cloud** | AWS — S3, Glue, Lambda, Athena |
| **Language** | Python |
| **Quality** | Data Contracts (ODCS), Great Expectations, Soda |
| **Modeling** | Star Schema, SCD, Medallion (Bronze/Silver/Gold) |

<br/>

## Install

```bash
# Clone and point Cursor at the plugin
git clone https://github.com/your-org/sdd-data-engineering.git
cursor --plugin-dir ./sdd-data-engineering/plugin
```

<br/>

## Quick Start

### Build a data pipeline in 5 phases

```bash
/brainstorm "Daily orders pipeline from Postgres to Iceberg on S3"
/define ORDERS_PIPELINE
/design ORDERS_PIPELINE
/build ORDERS_PIPELINE
/ship ORDERS_PIPELINE
```

### Or jump straight to what you need

```bash
/schema "Star schema for fleet analytics"
/pipeline "Hourly ingestion from S3 events to Iceberg"
/pipeline "Create new Glue ETL job for fleet positions processing"
/data-quality jobs/silver/fleet_events.py
/sql-review queries/marts/
/data-contract "Contract between ingestion and analytics teams"
```

<br/>

## Commands

### SDD Workflow (7)

| Command | Purpose |
|:--|:--|
| `/brainstorm` | Explore ideas (Phase 0) |
| `/define` | Capture requirements (Phase 1) |
| `/design` | Create architecture (Phase 2) |
| `/build` | Execute implementation (Phase 3) |
| `/ship` | Archive completed work (Phase 4) |
| `/iterate` | Update existing docs (Cross-phase) |
| `/create-pr` | Create pull request |

### Data Engineering (6)

| Command | Purpose |
|:--|:--|
| `/pipeline` | DAG / pipeline scaffolding |
| `/schema` | Interactive schema design |
| `/data-quality` | Quality rules generation |
| `/lakehouse` | Iceberg table format + catalog guidance |
| `/sql-review` | SQL-specific code review |
| `/data-contract` | Contract authoring (ODCS) |

### Core & Utilities (5)

| Command | Purpose |
|:--|:--|
| `/review` | Code review |
| `/meeting` | Meeting transcript analysis |
| `/memory` | Save session insights |
| `/sync-context` | Update CLAUDE.md |
| `/readme-maker` | Generate README |

### Visual (2)

| Command | Purpose |
|:--|:--|
| `/generate-web-diagram` | Standalone HTML diagram |
| `/generate-slides` | Magazine-quality slide deck |

<br/>

## Agents

**29 agents across 7 categories:**

| Category | Count | Focus |
|:--|:--|:--|
| **Workflow** | 6 | Brainstorm, define, design, build, ship, iterate |
| **Architect** | 5 | Schema design, pipeline architecture, medallion, lakehouse, KB |
| **Data Engineering** | 5 | PySpark, Spark SQL, Glue ETL, performance tuning, SQL optimization |
| **Python** | 4 | Code review, documentation, cleaning, development |
| **Cloud** | 3 | AWS deployment, Lambda, S3/Glue |
| **Test** | 3 | Data contracts, data quality, test generation |
| **Dev** | 3 | Codebase exploration, shell scripting, meeting analysis |

<br/>

## Knowledge Base (9 Domains)

| Category | Domains |
|:--|:--|
| **Core DE** | `spark` · `sql-patterns` |
| **Data Design** | `data-modeling` · `data-quality` · `medallion` |
| **Infrastructure** | `lakehouse` (iceberg, catalog sub-domains) |
| **Cloud** | `aws` (glue, lambda sub-domains) |
| **Foundations** | `python` · `testing` |

<br/>

## Project Structure

```text
sdd-data-engineering/
├── .cursor/
│   ├── agents/              # 29 specialized agents (7 categories)
│   ├── commands/            # 20 slash commands
│   ├── skills/              # 4 skills (visual, diagrams, ETL scaffolding, test fixtures)
│   ├── kb/                  # 9 knowledge base domains
│   └── sdd/                 # Templates, contracts, features, archive
│
├── plugin/                  # Distributable Cursor plugin
│   ├── .claude-plugin/      # Manifest + marketplace config
│   └── ...
│
├── plugin-extras/           # Plugin-only content (merged by build)
├── build-plugin.sh          # Packages .cursor/ → plugin/
├── CLAUDE.md                # Project context for AI
└── README.md
```

<br/>

## Lineage

Derived from [AgentSpec v3.0.0](https://github.com/luanmorenommaciel/agentspec). Changes:

- **Removed** 13 KB domains (dbt, GCP, Fabric, Lakeflow, Databricks, Airflow, streaming, AI/GenAI, modern-stack, prompt-engineering, pydantic, cloud-platforms, terraform)
- **Removed** 29 agents (all platform/, GCP, Supabase, dbt, streaming, AI/LLM, Airflow, prompt-crafter, redundant cloud agents)
- **Removed** 9 commands (ai-pipeline, migrate, create-kb, and 6 visual-explainer commands)
- **Added** Glue ETL patterns, Iceberg sub-domain, ETL scaffolding skill, PySpark+Iceberg test fixtures
- **Kept** the full 5-phase SDD workflow, quality gates, and agent cognitive framework

<br/>

## License

MIT — see [LICENSE](LICENSE).

---

<div align="center">

Built on [AgentSpec](https://github.com/luanmorenommaciel/agentspec) · Powered by [Cursor](https://cursor.com)

</div>
