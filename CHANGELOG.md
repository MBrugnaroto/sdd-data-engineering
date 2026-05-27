# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.4.1] - 2026-04-22

Post-0.4.0 consolidation pass — delivered in 4 sequential waves (Wave 5A link-rot cleanup → 5B `lambda-builder` scope alignment → 5C SDD workflow integration → 5D over-engineer consolidation) plus a Wave E meta-battery that gates the release.

### Added

**Wave 5C — SDD workflow integration:**

- `WORKFLOW_CONTRACTS.yaml` `design.conditional_sections.runtime_selection` gate — declares runtime / engine / destination / project flags as a required DESIGN section whenever the feature is a dataset that will invoke `etl-scaffolding` in `/build`
- `WORKFLOW_CONTRACTS.yaml` `iterate.cascade_rules.design_to_code`: `changed_runtime` (full re-scaffold) and `changed_destination_or_engine` (partial re-scaffold touching `context.py`, `etl/`, `build.sh`)
- `WORKFLOW_CONTRACTS.yaml` `ship.archive_contents`: archives `.cursor/tmp/etl-scaffolding-answers.json` and records the generated project path from BUILD_REPORT (reference only, not copied)
- `ship-agent.md` process step: copy `answers.json` + extract generated project path when `/build` invoked the skill
- `commands/workflow/build.md` — new "ETL Scaffolding Integration" section referencing `build-agent.md` Capability 5

**Wave E — meta-battery and per-wave gates:**

- `sdd/architecture/wave5a-tests.md` — link-rot gate (Wave A)
- `sdd/architecture/wave5b-tests.md` — agent-scope gate (Wave B)
- `sdd/architecture/wave5c-tests.md` — workflow-integrity gate (Wave C)
- `sdd/architecture/wave5d-tests.md` — over-engineer gate (Wave D)
- `sdd/architecture/wave5-tests.md` — meta-battery that re-runs A+B+C+D + non-regression (Wave 4 smoke §9, KB purity Wave 1 invariants, skill thin-bridge Wave 2 invariants, agent-scope Wave 3 + Wave B invariants, parseable YAML, and a corrected `_index.yaml` path lint that joins domain + subfile paths)

### Changed

**Wave 5A — link-rot cleanup:**

- `kb/aws/index.md` — removed "Specs" row pointing to deleted `sam-template.yaml`; removed `sam-templates`, `iam-policies` tokens from the Concepts row
- `kb/aws/lambda/{concepts/lambda-handler.md,concepts/s3-triggers.md,concepts/layers.md,patterns/error-handling.md}` — removed Related bullets pointing to deleted `sam-templates.md` / `iam-policies.md`
- `kb/_index.yaml` — removed `sam-templates`, `iam-policies`, `sam-template` registrations from `aws.lambda.concepts` and `aws.lambda.specs`

**Wave 5B — `lambda-builder` scope alignment:**

- `agents/cloud/lambda-builder.md` — removed Capability 4 "SAM Template Integration" (SAM/IAM ownership belongs to `aws-deployer`); removed "SAM TEMPLATE" section from the Quality Checklist; removed inlined CloudFormation template body; removed "Trigger type | Add SAM event pattern" from Extension Points; fixed 3 broken KB refs (`s3-handler.md` → `file-processing.md`, `parquet-writer.md` → `parquet-output.md`, removed non-existent `lambda-execution-model.md`); frontmatter description clarifies infrastructure (SAM/IAM) is out of scope

**Wave 5D — over-engineer consolidation:**

- `WORKFLOW_CONTRACTS.yaml` `build.input.conditional_files.consumed_by.skill:etl-scaffolding.odcs_to_answers_mapping` — reduced to a `fields:` list + `derivation_source:` code pointer (`skills/etl-scaffolding/scripts/odcs_loader.py::contract_to_answers`). Removed duplicated verbose mapping (`servers[0].database` etc.) — the code is now the single source of truth
- `skills/etl-scaffolding/SKILL.md` Passo 2.5 — replaced 4-line verbose table with a one-line pointer to `scripts/odcs_loader.py::contract_to_answers`
- `skills/etl-scaffolding/SKILL.md` "Regras críticas" — reduced from 11 items to 3 policy-level rules (signatures-only, no-infra, normalize layers); runtime-specific invariants moved to [kb/aws/runtime-matrix.md](kb/aws/runtime-matrix.md) + `validators.py`; removed the "Aliases `--config` vs `--answers`" subsection
- `agents/workflow/build-agent.md` Capability 5 — removed the Field/Source markdown table; prose now points to `contract_to_answers()` + DESIGN manifest
- `skills/etl-scaffolding/scripts/generate.py` — `--config` is now deprecated (emits a `DEPRECATED` warning on stderr); `--answers` is the canonical flag; will be removed in `0.5.0`
- `skills/etl-scaffolding/scripts/odcs_loader.py` — removed `_fallback_parse` and `_HAS_YAML`; `import yaml` is top-level; PyYAML is a hard dependency
- New `skills/etl-scaffolding/requirements.txt` declaring `PyYAML>=6.0` and `Jinja2>=3.1`

### Fixed

- Stale `_index.yaml` registration of `data-quality.patterns.data-contract-authoring` (the file was deleted in 0.4.0-Wave-1 but the registration lingered; caught by the Wave E `_index.yaml` path lint)

## [0.4.0] - 2026-04-22

ETL Scaffolding refactor — delivered in 4 sequential waves (KB → Skill → Agents → Commands + SDD). Eliminates the 4 critical duplications identified in the diagnostic (bucket pattern, `getResolvedOptions`, ETL decomposition duplicated in 4 places, EMR absent from KB), makes the `etl-scaffolding` skill lean (bridge over KB), and wires `/scaffold` + `/build` batch mode on top of auto-detected ODCS contracts.

### Added

**Wave 1 — KB consolidation:**

- New KB sub-domain `kb/aws/emr/` mirroring `kb/aws/glue/`:
  - `index.md`, `concepts/emr-serverless.md`, `concepts/spark-session-emr.md`, `patterns/emr-etl-decomposition.md`, `patterns/emr-deploy.md`
- New cross-cutting reference `kb/aws/runtime-matrix.md` — canonical comparison of the 4 AWS runtimes (Glue ETL 5.0, Glue Python Shell 3.9, Lambda, EMR Serverless Spark). Consumed by `pipeline-architect`, `aws-data-architect`, and the `etl-scaffolding` skill
- New `kb/aws/lambda/patterns/data-job.md` — Lambda as a data job (Polars/Athena + optional Iceberg) with `LambdaConfig` pattern
- New `kb/aws/lambda/concepts/lambda-event-shape.md` — canonical event payload (`start_date`, `end_date`, `env`, `evolve_schema`) + platform limits
- Updated `kb/_index.yaml` and `kb/aws/index.md` to register the new sub-domain and entry points

**Wave 2 — Skill leanness:**

- `skills/etl-scaffolding/scripts/odcs_loader.py` — scans `<cwd>/data-contracts/*.odcs.yaml` and exposes `discover_contracts()` + `contract_to_answers()` for Step 2.5 prefill
- `skills/etl-scaffolding/scripts/generate.py --answers <file.json>` — **batch mode** (alias for `--config`, explicit zero-prompts contract). Fails with exit `2` on any missing/invalid field; exit `3` on JSON read errors
- `kb_domains` frontmatter in `etl-scaffolding/SKILL.md`: `[aws, medallion, platform-patterns, data-contracts]`

**Wave 4 — Commands + SDD integration:**

- New command `/scaffold` — thin wrapper over the `etl-scaffolding` skill (mirrors the `/data-contract` → `data-contracts-builder` pattern)
- `build-agent` gains **Capability 5: ETL Scaffolding Integration (batch mode)** — when DESIGN manifest cites `skill:etl-scaffolding`, the agent derives `answers.json` from (a) ODCS contract prefill via `odcs_loader` + (b) manifest fields (runtime, engine, destination, flags) + (c) environment (`git config`), then invokes `generate.py --answers`. No interactive fallback — validation failure escalates via `/iterate`
- `WORKFLOW_CONTRACTS.yaml` version 1.2.0: documents the full ODCS → `answers.json` mapping under `build.conditional_files.consumed_by.skill:etl-scaffolding`, lists `odcs_to_answers_mapping`, `fields_from_design_manifest`, `fields_from_environment`

### Changed

- `/pipeline` command **slimmed down** to pipeline orchestration only (DAG, Workflows, triggers). Removed bullet "When scaffolding is requested, invokes the ETL scaffolding skill"; removed `glue-engineer` escalation for scaffolding. Users who want to generate a project structure are redirected to `/scaffold`
- `skills/etl-scaffolding/references/` reduced to **thin-bridges** (~30-50 lines each): `glue-etl.md`, `emr-spark.md`, `glue-python-shell.md`, `lambda.md`, `common-conventions.md`. All technical knowledge now lives in KB; references only hold skill-specific generation checklists
- `skills/etl-scaffolding/references/runtime-matrix.md` **deleted** — promoted to `kb/aws/runtime-matrix.md`
- `skills/etl-scaffolding/references/common-conventions.md` — removed "Event shape (Lambda)" section (moved to `kb/aws/lambda/concepts/lambda-event-shape.md`)
- `kb/aws/glue/patterns/etl-pipeline.md` — bucket pattern corrected from obsolete `m7-us-east-1-{layer}-zone-{env}` to canonical `m7-us-east-1-{layer}{-hml|""}` via link to `kb/platform-patterns/patterns/bucket-and-path-conventions.md`; "ETLConfig — Runtime Derivation" section shrunk from 60+ lines of code to concept + link to skill as canonical template source
- `kb/aws/glue/concepts/python-shell.md` — `getResolvedOptions` example replaced with `argparse + parse_known_args`; added "Anti-pattern" callout box
- `agents/data-engineering/glue-engineer.md` — reduced to **reviewer/consultant** scope. Removed Capability 1 (ETL Pipeline Scaffolding), Capability 4 (Python Shell Job Structure), Capability 5 (Structured Logging Setup). Added escalation rule: `"scaffolding / new job"` → `skill:etl-scaffolding`
- `agents/architect/pipeline-architect.md` — Capability 2 rewritten: orchestration stays with the agent; scaffolding always goes to the skill via `/scaffold`
- `agents/cloud/lambda-builder.md` — added "Two Lambda archetypes" section (S3-trigger + Powertools vs. data job Polars/Iceberg) with explicit escalation to skill for the data-job archetype
- `commands/data-engineering/` README/index and `skills/README.md` table "Exemplos dos casos atuais" — items `common-conventions.md`, `glue-etl.md`, `emr-spark.md` marked as **Resolvido** (refactor completed in 0.4.0)
- `WORKFLOW_CONTRACTS.yaml` `build.data_engineering_delegation.agent_map`: renamed `glue_etl` → `glue_etl_review`; added `etl_project_scaffolding: skill:etl-scaffolding (batch mode via --answers)`
- Command count: 20 → 21 (added `/scaffold`)

### Removed

- `skills/etl-scaffolding/references/runtime-matrix.md` (promoted to KB)

## [0.3.0] - 2026-04-22

### Added

- New KB domain `data-contracts/` (11th domain) with 5 concepts + 10 patterns covering ODCS v3.1.0: overview, lifecycle, SLA section, quality section, contracts-vs-enforcement, fundamentals, schema, team-and-ownership, support, servers, custom-properties, references-and-pricing, authoring-checklist, versioning-semver, contract-to-enforcement
- `data-contracts-builder` skill registered as the sole authority for ODCS contract generation, with:
  - Batch mode (`generate.py --batch --answers X.json`) for CI and programmatic use
  - JSON Schema (`assets/schemas/answers.schema.json`) validating input in batch mode
  - `kb_domains: [data-contracts, platform-patterns]` frontmatter declaration
- SDD workflow integration of data contract as first-class artifact:
  - `/define` captures `Data Contract Requirements` (columns, grain, SLA, owners, PII)
  - `/define` detects existing `data-contracts/*.odcs.yaml` and offers REVERSE / FAST-FORWARD skip-ahead
  - `/design` invokes `data-contracts-builder` to generate ODCS YAML; fast-forward runs `validate.py` only
  - `/build` consumes the contract as input when the feature is a dataset
  - `/ship` archives the contract alongside DEFINE/DESIGN/BUILD artifacts
- `DEFINE_TEMPLATE.md` section "Data Contract Requirements"
- `DESIGN_TEMPLATE.md` section "Data Contract" linking the generated YAML
- `SHIPPED_TEMPLATE.md` lists the contract in archived artifacts
- `data-quality-analyst` capability "Contract-Driven Quality Derivation" (ODCS YAML → GE/Soda suite), with `kb_domains` including `data-contracts`

### Changed

- `/data-contract` command reduced to a thin wrapper that invokes the `data-contracts-builder` skill (no more authoring logic in the command)
- `WORKFLOW_CONTRACTS.yaml`: `design.output` lists contract artifact; `build.input.files` accepts contract; `build.data_engineering_delegation.agent_map.data_contracts` points to the skill
- `kb/data-quality/concepts/data-contracts.md` reduced to a pointer into `kb/data-contracts/`; `kb/data-quality/patterns/data-contract-authoring.md` removed (was inventing ODCS structure)
- `data-contracts-builder/references/localiza-conventions.md` trimmed to ~60 lines (links to KB + skill-specific derivations + local defaults)
- KB domain count: 10 → 11
- Agent count: 28 → 27
- Skill count: 6 → 7 (added `data-contracts-builder`, `skill-creator`)

### Removed

- Agent `data-contracts-engineer` (authoring absorbed by the skill; enforcement absorbed by `data-quality-analyst`)
- 12 `references/*.md` files from `data-contracts-builder/references/` (promoted to KB): odcs-overview, fundamentals, schema, support, team, sla, data-quality, custom-properties, infrastructure-servers, references, roles, pricing

## [0.2.0] - 2026-04-16

### Added

- AWS Glue sub-domain (`aws/glue/`) with GlueContext lifecycle, ETL pipeline decomposition, Spark configs, structured logging, CodeBuild deploy, Python Shell, and testing patterns
- Iceberg sub-domain (`lakehouse/iceberg/`) with format spec, DDL operations, merge operations, table maintenance, schema evolution, testing, time travel, and migration patterns
- Catalog sub-domain (`lakehouse/catalog/`) with AWS Glue Catalog configuration
- `glue-engineer` agent — Glue ETL pipeline scaffolding and lifecycle management
- `aws-deployer` agent — consolidated deployment agent (SAM, CodeBuild, IAM, multi-environment)
- ETL scaffolding skill (`etl-scaffolding/`) — generates complete Glue ETL, Python Shell, Lambda, and EMR project structures
- PySpark+Iceberg test fixtures skill (`spark-iceberg-fixtures/`) — generates conftest.py with multi-catalog SparkSession and cleanup fixtures
- ETL exception hierarchy pattern (`python/patterns/etl-exceptions.md`)
- Iceberg migration SQL generation capability to `schema-designer` agent
- ETL decomposition capability to `spark-engineer` agent
- Glue KB references to `pipeline-architect` and `lakehouse-architect` agents

### Changed

- Lakehouse KB restructured: Iceberg-focused with sub-domains (iceberg/, catalog/) replacing flat file layout
- AWS KB restructured: added Glue and Lambda sub-domains
- `lakehouse-architect` agent refactored: removed Delta Lake, focused on Iceberg + Glue Catalog
- `spark-engineer` agent: removed Delta references, added Iceberg patterns
- `pipeline-architect` agent: added Glue KB references and scaffolding awareness
- `schema-designer` agent: added lakehouse KB domain and Iceberg migration generation
- Medallion `layer-transitions.md`: replaced Delta code with Iceberg equivalents
- Spark `read-write-patterns.md`: removed Delta section, expanded Iceberg section
- Domain count reduced from 10 to 9
- Agent count reduced from 30 to 29

### Removed

- Terraform KB domain (15 files)
- AWS deployment sub-domain (9 files)
- Delta Lake content from Lakehouse KB (`delta-lake.md`, `delta-operations.md`, `catalog-wars.md`)
- Delta integration from Spark KB (`delta-integration.md`)
- `aws-lambda-architect`, `ci-cd-specialist` agents (consolidated into `aws-deployer`)
- All Delta Lake references across KB, agents, and commands

## [0.1.0] - 2026-04-13

### Added

- Initial scaffolding derived from [AgentSpec v3.0.0](https://github.com/luanmorenommaciel/agentspec)
- 30 specialized agents across 7 categories (architect, cloud, data-eng, dev, python, test, workflow)
- 20 slash commands (workflow, data-engineering, core, review, visual-explainer)
- 10 KB domains: spark, python, lakehouse, sql-patterns, aws, terraform, testing, data-quality, data-modeling, medallion
- 2 skills: visual-explainer, excalidraw-diagram
- 5-phase SDD workflow (brainstorm, define, design, build, ship)
- SDD templates and workflow contracts
- Plugin build pipeline (`build-plugin.sh`)

### Removed

- 12 KB domains not relevant to the target stack (dbt, streaming, cloud-platforms, ai-data-engineering, modern-stack, gcp, microsoft-fabric, lakeflow, prompt-engineering, genai, pydantic, airflow)
- 28 agents for unsupported platforms (Fabric, GCP, Databricks, Lakeflow)
- 9 commands for removed domains

[0.4.1]: https://github.com/luanmorenommaciel/sdd-data-engineering/releases/tag/v0.4.1
[0.4.0]: https://github.com/luanmorenommaciel/sdd-data-engineering/releases/tag/v0.4.0
[0.3.0]: https://github.com/luanmorenommaciel/sdd-data-engineering/releases/tag/v0.3.0
[0.2.0]: https://github.com/luanmorenommaciel/sdd-data-engineering/releases/tag/v0.2.0
[0.1.0]: https://github.com/luanmorenommaciel/sdd-data-engineering/releases/tag/v0.1.0
