# Onda 4 — Commands + SDD integration Tests

> **Scope**: verify the Wave 4 deliverables of the ETL Scaffolding refactor (see `.cursor/plans/refactor-etl-scaffolding_*.plan.md`).
> **Audience**: whoever reviews the Wave 4 commit (final wave — closes 0.4.0).
> **How to run**: each check is a shell command (`rg` / `ls` / `python3`) executable from the repo root. A check "passes" when its expected result matches.
> If `rg` (ripgrep) is not installed, substitute `grep -nE` (extended regex) in every block — the intent is the same.

This is the **final** battery of the ETL Scaffolding refactor; it must also revalidate Waves 1 + 2 + 3 as non-regression (see §9).

## 1. File-structure checks

New and edited artifacts expected after Wave 4:

```bash
# New thin-wrapper command
ls .cursor/commands/data-engineering/scaffold.md

# Edited files
ls .cursor/commands/data-engineering/pipeline.md
ls .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml
ls .cursor/agents/workflow/build-agent.md
ls CLAUDE.md
ls CHANGELOG.md
ls .cursor/skills/README.md

# This test battery itself (meta)
ls .cursor/sdd/architecture/wave4-etl-tests.md
```

Expected: every `ls` returns the file (exit 0).

## 2. `/scaffold` command — structural sanity

```bash
# Frontmatter parseable and name matches
python3 -c "
import re, yaml
text = open('.cursor/commands/data-engineering/scaffold.md').read()
m = re.match(r'^---\n(.*?)\n---', text, re.DOTALL)
assert m, 'no frontmatter'
data = yaml.safe_load(m.group(1))
assert data.get('name') == 'scaffold', data
assert 'description' in data
print('OK: scaffold.md frontmatter =>', data['name'])
"

# Command delegates to the skill (thin-bridge)
rg -n "skills/etl-scaffolding" .cursor/commands/data-engineering/scaffold.md
rg -n "wrapper|thin.wrapper|thin bridge|Wrapper" .cursor/commands/data-engineering/scaffold.md

# Batch mode is documented (mirrors skill contract)
rg -n -- "--answers" .cursor/commands/data-engineering/scaffold.md

# ODCS prefill integration is mentioned
rg -n "data-contracts/\*\.odcs\.yaml|ODCS|contrato ODCS|odcs" .cursor/commands/data-engineering/scaffold.md

# Relationship table distinguishes /scaffold, /pipeline, /data-contract
rg -n "/pipeline" .cursor/commands/data-engineering/scaffold.md
rg -n "/data-contract" .cursor/commands/data-engineering/scaffold.md
```

Expected: assertion prints `OK:`; each `rg` returns at least one hit.

## 3. `/pipeline` — scope narrowed (orchestration only)

Wave 4 must remove the old scaffolding bullets from `/pipeline`:

```bash
# Old mixed-scope phrasings must be gone
! rg -n "When scaffolding is requested, invokes the ETL scaffolding skill" \
    .cursor/commands/data-engineering/pipeline.md
! rg -n "when pipeline involves Glue ETL jobs or scaffolding" \
    .cursor/commands/data-engineering/pipeline.md
! rg -n "^\|\s*`glue-engineer`\s*\|" \
    .cursor/commands/data-engineering/pipeline.md

# /pipeline no longer lists glue-engineer in its delegation table
! rg -n "glue-engineer" .cursor/commands/data-engineering/pipeline.md

# Redirect to /scaffold must be present for users who ask for code scaffolding
rg -n "/scaffold" .cursor/commands/data-engineering/pipeline.md

# Scope line (orchestration-only) present
rg -n "DAG|orchestration|Workflows|Step Functions|triggers" \
    .cursor/commands/data-engineering/pipeline.md
```

Expected:

- Every `!` returns zero hits (clean).
- Remaining `rg`s hit at least once.

## 4. `CLAUDE.md` — 21 commands, 0.4.0, `/scaffold` documented

```bash
# Top-of-file status line mentions 0.4.0 and the new scaffold wrapper
rg -n "v0\.4\.0" CLAUDE.md
rg -n "/scaffold" CLAUDE.md

# Repository-structure tree shows the 21-command count
rg -n "21 slash commands" CLAUDE.md

# Data Engineering table header bumped from 6 → 7 entries
rg -n "^### Data Engineering \(7\)" CLAUDE.md

# Lineage note updated
rg -n "21 of 29\*\*.*commands retained" CLAUDE.md

# /pipeline description updated (orchestration-only framing)
rg -n "orchestration.*DAG, Workflows, triggers" CLAUDE.md

# /scaffold described as thin wrapper
rg -n "Thin wrapper.*etl-scaffolding|wrapper.*etl-scaffolding" CLAUDE.md

# Version metadata
rg -n '^- \*\*Version:\*\* 0\.4\.0' CLAUDE.md
rg -n '^- \*\*Last Updated:\*\* 2026-04-22' CLAUDE.md
```

Expected: every `rg` returns at least one hit.

### 4.a Structured row count (defensive)

```bash
# Count rows in the "Data Engineering (7)" markdown table. Must be exactly 7
# command rows (excluding header + separator).
python3 - <<'PY'
import re
text = open('CLAUDE.md').read()
block = re.search(r'### Data Engineering \(7\)(.*?)(?=\n### |\n## )', text, re.DOTALL)
assert block, 'Data Engineering (7) section not found'
rows = [l for l in block.group(1).splitlines()
        if l.startswith('| `/') or (l.startswith('|') and l.lstrip('| ').startswith('`/'))]
assert len(rows) == 7, f"expected 7 command rows, got {len(rows)}: {rows}"
print('OK: Data Engineering table has 7 command rows')
PY
```

Expected: prints `OK:` (not an AssertionError).

## 5. `WORKFLOW_CONTRACTS.yaml` — ODCS → answers mapping coherent

```bash
# ODCS contract referenced as conditional input of /build
rg -n "data-contracts/\{database\}\.\{table\}\.odcs\.yaml" \
    .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml

# skill:etl-scaffolding consumer block
rg -n "skill:\s*\"etl-scaffolding\"" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml
rg -n "batch \(--answers" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml

# Mapping structure: odcs_to_answers_mapping + fields_from_design_manifest
rg -n "odcs_to_answers_mapping:" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml
rg -n "fields_from_design_manifest:" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml
rg -n "fields_from_environment:" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml

# Prefill fields present (the four fields odcs_loader.contract_to_answers returns)
rg -n "database_name:" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml
rg -n "table_name:"    .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml
rg -n "layer:"         .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml
rg -n "squad:"         .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml

# Runtime + engine + destination fields listed as design-manifest sourced
rg -n "glue-etl \| emr-spark \| glue-python-shell \| lambda" \
    .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml
```

Expected: every `rg` returns at least one hit.

## 5.a WORKFLOW_CONTRACTS YAML is parseable

```bash
python3 -c "
import yaml
with open('.cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml') as f:
    data = yaml.safe_load(f)
assert isinstance(data, dict), 'not a dict'
build = data.get('build') or {}
cond = build.get('input', {}).get('conditional_files') or []
assert cond, 'build.input.conditional_files missing'
first = cond[0]
assert first['path'].endswith('.odcs.yaml'), first
consumers = first['consumed_by']
names = [c.get('skill') or c.get('agent') for c in consumers]
assert 'etl-scaffolding' in names, names
assert 'data-quality-analyst' in names, names
print('OK: WORKFLOW_CONTRACTS build.input.conditional_files coherent')
"
```

Expected: prints `OK:`.

## 6. `build-agent.md` — "ETL Scaffolding Integration" section

```bash
rg -ni "ETL scaffolding integration" .cursor/agents/workflow/build-agent.md

# Mentions the two inputs the build-agent combines
rg -n "odcs_loader|contract_to_answers" .cursor/agents/workflow/build-agent.md
rg -n "DESIGN manifest|manifest de DESIGN" .cursor/agents/workflow/build-agent.md

# Invokes skill in batch mode
rg -n -- "--answers" .cursor/agents/workflow/build-agent.md
rg -n "skill:etl-scaffolding|skills/etl-scaffolding" .cursor/agents/workflow/build-agent.md
```

Expected: every `rg` returns at least one hit.

## 7. `skills/README.md` — débito marcado como Resolvido em 0.4.0

```bash
# Three lines of the débito table marked resolved in 0.4.0
rg -n "common-conventions.*Resolvido em 0\.4\.0" .cursor/skills/README.md
rg -n "glue-etl.md.*emr-spark.md.*Resolvido em 0\.4\.0" .cursor/skills/README.md
rg -n "getResolvedOptions.*Resolvido em 0\.4\.0" .cursor/skills/README.md
```

Expected: every `rg` returns at least one hit.

## 8. `CHANGELOG.md` — 0.4.0 entry present

```bash
rg -n "^## \[0\.4\.0\]" CHANGELOG.md

# 0.4.0 entry mentions the four-wave scope
rg -n "ETL Scaffolding refactor|four waves|quatro ondas|4 ondas" CHANGELOG.md

# Key deliverables cited
rg -n "kb/aws/emr/|kb/aws/runtime-matrix|runtime-matrix\.md" CHANGELOG.md
rg -n "/scaffold" CHANGELOG.md
rg -n "thin.bridge|thin-bridge|magra" CHANGELOG.md
```

Expected: every `rg` returns at least one hit.

## 9. Smoke end-to-end — ODCS fixture + `/scaffold` batch → projeto válido

This is the end-to-end gate of the Wave 4 and the whole 0.4.0 refactor: **contract → skill batch → generated ETL project**.

Prerequisite: ODCS fixture at
`.cursor/skills/data-contracts-builder/assets/examples/full-example.odcs.yaml`.

> Substitute `$PY` with `python3.12` (or any 3.12+ binary on `$PATH`).
> Substitute `<REPO>` with the absolute path of the repo root (e.g. `$(pwd)`).

```bash
REPO="$(pwd)"
TMP=$(mktemp -d)
cd "$TMP"

# 9.1 — odcs_loader extracts the four prefill fields from the canonical fixture
$PY "$REPO/.cursor/skills/etl-scaffolding/scripts/odcs_loader.py" \
    "$REPO/.cursor/skills/data-contracts-builder/assets/examples/full-example.odcs.yaml"
# Expected stdout contains:
#   database : m7_dl_context_hal
#   table    : inventario_veiculos
#   layer    : context
#   squad    : hal
```

```bash
# 9.2 — build-agent-style derivation: merge ODCS prefill + DESIGN manifest
#       into answers.json and call skill in batch mode.
$PY - <<PY
import json, sys
from pathlib import Path
sys.path.insert(0, "$REPO/.cursor/skills/etl-scaffolding/scripts")
from odcs_loader import load_contract, contract_to_answers

contract = load_contract(Path(
    "$REPO/.cursor/skills/data-contracts-builder/assets/examples/full-example.odcs.yaml"
))
answers = contract_to_answers(contract)

answers.update({
    "runtime": "glue-etl",
    "project_name": "m7-ds-inventario-veiculos",
    "project_description": "Smoke test Wave 4 — contract-driven scaffold",
    "author_name": "wave4-ci",
    "author_email": "wave4-ci@localiza.com",
    "env_default": "dev",
    "include_schema_evolution": True,
    "include_table_maintenance": True,
})

Path("answers.json").write_text(json.dumps(answers, indent=2))
print("answers.json written with", len(answers), "keys")
PY

# 9.3 — run the skill in batch mode
$PY "$REPO/.cursor/skills/etl-scaffolding/scripts/generate.py" \
    --answers answers.json --output-dir .
test $? -eq 0 && echo "PASS: generate.py exit=0"

# 9.4 — generated project layout sanity
PROJ="m7-ds-inventario-veiculos"
test -d "$PROJ"                       && echo "PASS: project dir created"
test -f "$PROJ/pyproject.toml"        && echo "PASS: pyproject.toml"
test -d "$PROJ/pipeline"              && echo "PASS: pipeline/"
test -d "$PROJ/src"                   && echo "PASS: src/"
test -d "$PROJ/tests"                 && echo "PASS: tests/"
test -f "$PROJ/build.sh"              && echo "PASS: build.sh"
test -f "$PROJ/buildspec.yml"         && echo "PASS: buildspec.yml"

# 9.5 — no obsolete bucket pattern bled into the generated project
! rg -n -- "-zone-\{env\}|-zone\{suffix\}" "$PROJ/" \
    && echo "PASS: no obsolete bucket fragments in generated project"

# 9.6 — no getResolvedOptions call leaked from pre-Wave-1 KB/skill content
! rg -n "getResolvedOptions" "$PROJ/" \
    && echo "PASS: no getResolvedOptions in generated project"

cd "$REPO"
```

Expected: every `echo "PASS: …"` fires; every `!` returns zero hits; `generate.py` exits 0.

### 9.a Smoke — erro esperado quando contrato ausente

```bash
# Batch without answers should fail with a clear non-zero exit; never silently
# generate an empty project.
TMP=$(mktemp -d); cd "$TMP"
echo '{}' > empty.json
$PY "$REPO/.cursor/skills/etl-scaffolding/scripts/generate.py" \
    --answers empty.json --output-dir .
test $? -eq 2 && echo "PASS: empty answers => exit 2"
cd "$REPO"
```

Expected: `PASS:` printed.

## 10. Non-regression — Waves 1 + 2 + 3 still intact

### 10.a Wave 1 — KB purity + EMR sub-domain preserved

```bash
# KB purity (no obsolete bucket pattern, no getResolvedOptions as canonical)
! rg -n -g '!tests/**' -- "-zone-\{env\}" .cursor/kb/aws/
! rg -n -g '!tests/**' -- "-zone\{suffix\}" .cursor/kb/aws/

# EMR sub-domain + cross-cutting runtime matrix + lambda data-job still there
test -d .cursor/kb/aws/emr/                                    && echo "OK: kb/aws/emr/"
test -f .cursor/kb/aws/runtime-matrix.md                       && echo "OK: runtime-matrix.md"
test -f .cursor/kb/aws/lambda/patterns/data-job.md             && echo "OK: data-job.md"
test -f .cursor/kb/aws/lambda/concepts/lambda-event-shape.md   && echo "OK: lambda-event-shape.md"

# _index.yaml still registers them
rg -n "emr/concepts/emr-serverless\.md"         .cursor/kb/_index.yaml
rg -n "lambda/patterns/data-job\.md"            .cursor/kb/_index.yaml
rg -n "runtime-matrix"                          .cursor/kb/_index.yaml
```

### 10.b Wave 2 — skill thin-bridge preserved

```bash
# Each reference ≤ 50 lines (thin-bridge contract)
for f in .cursor/skills/etl-scaffolding/references/{glue-etl,emr-spark,glue-python-shell,lambda}.md ; do
  lines=$(wc -l < "$f")
  test "$lines" -le 50 && echo "OK ($lines) $f" || echo "FAIL ($lines) $f"
done

# runtime-matrix.md removed from skill
! ls .cursor/skills/etl-scaffolding/references/runtime-matrix.md 2>/dev/null \
    && echo "OK: runtime-matrix.md not in skill references"

# odcs_loader.py present and batch mode (--answers) still supported
ls .cursor/skills/etl-scaffolding/scripts/odcs_loader.py
rg -n -- "--answers" .cursor/skills/etl-scaffolding/SKILL.md

# kb_domains declared in frontmatter
rg -n "^kb_domains:" .cursor/skills/etl-scaffolding/SKILL.md
```

### 10.c Wave 3 — agents reviewer-only + escalation routing preserved

```bash
# glue-engineer is reviewer-only (no scaffolding capabilities)
! rg -n "^### Capability 1: ETL Pipeline Scaffolding" \
    .cursor/agents/data-engineering/glue-engineer.md
! rg -n "^### Capability 4: Python Shell Job Structure" \
    .cursor/agents/data-engineering/glue-engineer.md
! rg -n "^### Capability 5: Structured Logging Setup" \
    .cursor/agents/data-engineering/glue-engineer.md
rg -n "Capability 1: Glue Job Code Review" \
    .cursor/agents/data-engineering/glue-engineer.md

# pipeline-architect routes scaffolding to the skill, not to glue-engineer
! rg -n "delegate scaffolding to the ETL scaffolding skill or glue-engineer agent" \
    .cursor/agents/architect/pipeline-architect.md
rg -n "skill:etl-scaffolding" .cursor/agents/architect/pipeline-architect.md

# lambda-builder documents the two archetypes and escalates to skill for (b)
rg -n "^## Two Lambda archetypes" .cursor/agents/cloud/lambda-builder.md
rg -n "skill:etl-scaffolding" .cursor/agents/cloud/lambda-builder.md
```

Expected: all `!` return zero hits; all remaining `rg` / `ls` / `echo "OK"` / `echo "PASS"` succeed.

## 11. Cross-artifact coherence (command-count invariant)

Wave 4 is the only wave that moves the **documented** slash-command count from 20 → 21 in `CLAUDE.md`. The invariant must hold in **two** places in the doc (tree line + lineage note), and the new `/scaffold` file must exist on disk.

> **Note**: `CLAUDE.md` enumerates only the user-facing commands grouped in its tables (workflow + data-engineering + core + review + visual). Auxiliary/internal command files under `.cursor/commands/` (e.g. `knowledge/create-kb.md`) are intentionally **not** part of that count. Therefore we assert on the documented count, not on `ls`-enumeration of the directory.

```bash
# CLAUDE.md tree line
rg -n "21 slash commands" CLAUDE.md

# CLAUDE.md lineage note
rg -n "21 of 29" CLAUDE.md

# The new /scaffold file must exist on disk and be documented in CLAUDE.md
test -f .cursor/commands/data-engineering/scaffold.md && echo "OK: scaffold.md on disk"
rg -n "^\|\s*\`/scaffold\`" CLAUDE.md

# Sanity: `.cursor/commands/` enumeration returns a count ≥ 21
count=$(find .cursor/commands -name '*.md' -type f | wc -l)
test "$count" -ge 21 && echo "OK: $count command files on disk (≥ 21)"
```

Expected: both `rg`s hit once; both `echo "OK:"` fire.

## 12. Size sanity (informational)

```bash
wc -l .cursor/commands/data-engineering/scaffold.md \
      .cursor/commands/data-engineering/pipeline.md \
      .cursor/sdd/architecture/wave4-etl-tests.md \
      CLAUDE.md \
      CHANGELOG.md
```

Expected: `scaffold.md` ≤ 70 lines (thin wrapper), `pipeline.md` shrunk vs pre-Wave-4 (scaffolding bullets removed). This test battery itself will be the largest file in the list, which is fine.

## 13. Checklist de commit

Before committing Wave 4:

- [ ] Sections 1-11 all **PASS**.
- [ ] `git diff --stat` touches exactly:
  - `.cursor/commands/data-engineering/scaffold.md` (new)
  - `.cursor/commands/data-engineering/pipeline.md` (trimmed)
  - `.cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml` (ODCS mapping)
  - `.cursor/agents/workflow/build-agent.md` (ETL scaffolding integration section)
  - `.cursor/skills/README.md` (débito marked resolved)
  - `.cursor/sdd/architecture/wave4-etl-tests.md` (this file, new)
  - `CLAUDE.md` (21 commands, 0.4.0, /scaffold)
  - `CHANGELOG.md` (0.4.0 entry)
- [ ] No KB file changed in this wave (isolation between waves — Wave 1 covered KB).
- [ ] No skill source file changed in this wave beyond the débito notes in
      `.cursor/skills/README.md` (Wave 2 covered the skill).
- [ ] No agent file changed beyond `build-agent.md` integration notes (Wave 3
      covered the four peer agents).
- [ ] Smoke §9 executed locally and produced a valid generated project.

## Rollback

`git revert <SHA-onda4>` restores:

- `/pipeline` with mixed scope (DAG + scaffolding entry point).
- `/scaffold` command removed.
- `WORKFLOW_CONTRACTS.yaml` build.conditional_files without the explicit
  `odcs_to_answers_mapping`.
- `build-agent.md` without the "ETL scaffolding integration" section.
- `CLAUDE.md` back to 20 commands / 0.3.x metadata.

Waves 1 + 2 + 3 remain intact — only the command-entry layer and the `/build`
auto-invocation of the skill regress. The skill itself, its thin-bridge
references, the KB consolidation, and the reviewer-only agents all survive the
revert.
