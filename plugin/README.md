# SDD Data Engineering Plugin

**Spec-Driven Development for Data Engineering on Claude Code**

28 agents | 10 KB domains | 20 commands | 6 skills | 5-phase SDD workflow

Stack: PySpark, Python, Iceberg, SQL, AWS (S3, Glue, Lambda, Athena), Data Contracts

## Install

```bash
claude plugin marketplace add luanmorenommaciel/sdd-data-engineering
claude plugin install sdd-data-engineering
```

## What You Get

### 5-Phase SDD Workflow

```
/sdd-data-engineering:brainstorm → /sdd-data-engineering:define → /sdd-data-engineering:design → /sdd-data-engineering:build → /sdd-data-engineering:ship
```

### Data Engineering Commands

| Command | Purpose |
|---------|---------|
| `/sdd-data-engineering:pipeline` | DAG/pipeline scaffolding |
| `/sdd-data-engineering:schema` | Interactive schema design |
| `/sdd-data-engineering:data-quality` | Quality rules generation |
| `/sdd-data-engineering:sql-review` | SQL optimization review |
| `/sdd-data-engineering:lakehouse` | Table format + catalog guidance |
| `/sdd-data-engineering:data-contract` | Data contract authoring (ODCS) |

### 28 Specialized Agents

| Category | Count | Examples |
|----------|-------|---------|
| Workflow | 6 | brainstorm-agent, define-agent, build-agent |
| Architect | 4 | schema-designer, pipeline-architect, lakehouse-architect, medallion-architect |
| Data Engineering | 5 | spark-engineer, sql-optimizer, glue-engineer |
| Python | 4 | python-developer, code-reviewer, code-cleaner |
| Cloud | 3 | aws-data-architect, aws-deployer |
| Test | 3 | test-generator, data-quality-analyst, data-contracts-engineer |
| Dev | 3 | codebase-explorer, shell-script-specialist, meeting-analyst |

### 9 Knowledge Base Domains

Spark, Python, Lakehouse (Iceberg, Catalog), SQL Patterns, AWS (Glue, Lambda), Testing, Data Quality, Data Modeling, Medallion

### 6 Skills

- **visual-explainer** -- generates visual HTML diagrams and slide decks
- **excalidraw-diagram** -- creates Excalidraw diagram JSON files
- **etl-scaffolding** -- scaffolds Glue ETL, Lambda, and EMR project structures
- **spark-iceberg-fixtures** -- generates PySpark + Iceberg test fixtures
- **sdd-workflow** -- guides through the 5-phase development workflow *(plugin-extra)*
- **data-engineering-guide** -- routes to the right agent for DE tasks *(plugin-extra)*

## Requirements

- Claude Code v1.0.33+
- No external dependencies

## License

MIT
