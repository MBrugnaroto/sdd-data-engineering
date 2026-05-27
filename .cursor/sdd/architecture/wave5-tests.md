# Onda 5 — Meta-battery (Waves A + B + C + D + non-regression)

> **Scope**: single gate that revalidates the four Wave 5 sub-batteries
> (`wave5a-tests.md`, `wave5b-tests.md`, `wave5c-tests.md`, `wave5d-tests.md`)
> **and** runs Wave E non-regression (re-executes the Wave 4 smoke §9 and
> the Waves 1 + 2 + 3 invariants transitively covered by `wave4-etl-tests.md`,
> plus a structural lint of `_index.yaml`).
> **Audience**: whoever reviews the final Wave 5 commit (`test: wave5 batteries
> + non-regression gate`) before tagging `0.4.1`.
> **How to run**: each check is a shell command (`grep` / `python3` / `test`)
> executable from the repo root. `rg` is accepted where available; every `rg`
> line degrades to `grep -nE` with identical intent.

This is the **final** battery of the Wave 5 consolidation; it is the only
artifact that is expected to go green after *every* sub-wave has landed.
Running it before commit 5 confirms that no wave regressed any earlier wave
and that the end-to-end smoke (ODCS → skill batch → project) still holds.

---

## §1. Re-run Wave A — link-rot stays clean

Delegated checks from [wave5a-tests.md](wave5a-tests.md) §1, §2, §3, §5.
Wave 5 test files themselves legitimately carry the deleted names inside regex
strings, so they are excluded from the scan (same convention as `wave5a`).

```bash
# Path refs (any file under .cursor/ except the Wave 5 batteries themselves)
! grep -rnE --include='*.md' --include='*.yaml' --include='*.yml' \
    --exclude-dir=architecture \
    "sam-templates\.md|iam-policies\.md|sam-template\.yaml" .cursor/
echo "PASS: no stale refs (paths)"

# Title refs (Related/See-Also bullets)
! grep -rnE --include='*.md' \
    --exclude-dir=architecture \
    "SAM Templates|IAM Policies" .cursor/
echo "PASS: no stale refs (titles)"

# _index.yaml does not register the deleted entries
! grep -nE "^\s*-\s*name:\s*(sam-templates|iam-policies|sam-template)\s*$" \
    .cursor/kb/_index.yaml
echo "PASS: _index.yaml cleaned"

# Deleted files stay deleted
! test -f .cursor/kb/aws/lambda/concepts/sam-templates.md
! test -f .cursor/kb/aws/lambda/concepts/iam-policies.md
! test -f .cursor/kb/aws/lambda/specs/sam-template.yaml
echo "PASS: deleted files stay deleted"
```

Expected: four `PASS:` lines printed; every `!`-prefixed command exits non-zero
(no matches).

> The exclusion is `--exclude-dir=architecture` so the test batteries living in
> `.cursor/sdd/architecture/` (which mention the deleted names in regex form)
> do not cause false positives. The real callers — KB docs, agents, commands,
> skills — live outside that directory.

## §2. Re-run Wave B — `lambda-builder` scope stays aligned

Delegated checks from [wave5b-tests.md](wave5b-tests.md) §1, §3, §4, §5.

```bash
# §2.1 SAM/IAM content stays out of the agent
! grep -nE "^### Capability 4" .cursor/agents/cloud/lambda-builder.md
! grep -nE "^SAM TEMPLATE$"    .cursor/agents/cloud/lambda-builder.md
! grep -nE "AWSTemplateFormatVersion" .cursor/agents/cloud/lambda-builder.md
echo "PASS: SAM/IAM content absent from lambda-builder"

# §2.2 No orphan KB refs
! grep -rnE "patterns/s3-handler\.md|patterns/parquet-writer\.md|concepts/lambda-execution-model\.md" \
    .cursor/agents/
echo "PASS: no orphan KB refs in agents/"

# §2.3 Surviving KB refs resolve on disk
for ref in patterns/file-processing.md patterns/parquet-output.md concepts/lambda-handler.md; do
  test -f ".cursor/kb/aws/lambda/$ref" || { echo "FAIL: missing $ref"; exit 1; }
done
echo "PASS: surviving KB refs resolve"

# §2.4 Escalation rules still wired (data-job → skill, SAM/IAM → aws-deployer)
grep -nE "skill:etl-scaffolding" .cursor/agents/cloud/lambda-builder.md >/dev/null
grep -nE "aws-deployer"          .cursor/agents/cloud/lambda-builder.md >/dev/null
echo "PASS: escalation routes preserved"
```

Expected: four `PASS:` lines; no `FAIL:` lines.

## §3. Re-run Wave C — SDD workflow integration intact

Delegated checks from [wave5c-tests.md](wave5c-tests.md) §1–§5.

```bash
# §3.1 /build documents the ETL scaffolding integration
grep -nE "ETL Scaffolding Integration|etl-scaffolding|Capability 5" \
    .cursor/commands/workflow/build.md >/dev/null
grep -nE "batch mode|\-\-answers" \
    .cursor/commands/workflow/build.md >/dev/null
echo "PASS: build.md references the skill"

# §3.2 runtime_selection gate present in DESIGN phase
python3 - <<'PY'
import yaml
d = yaml.safe_load(open('.cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml'))
assert 'runtime_selection' in d['design']['conditional_sections'], 'missing runtime_selection'
assert d['design']['conditional_sections']['runtime_selection']['applies_when'], 'no applies_when'
print('PASS: runtime_selection gate present')
PY

# §3.3 iterate cascade covers runtime/destination changes
grep -nE "changed_runtime" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml >/dev/null
grep -nE "re-scaffold"     .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml >/dev/null
echo "PASS: iterate cascade includes runtime/destination rules"

# §3.4 ship archives answers.json + records project path
grep -nE "answers\.json" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml >/dev/null
grep -nE "project path recorded in BUILD_REPORT" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml >/dev/null
grep -nE "answers\.json|project path|project_path" .cursor/agents/workflow/ship-agent.md >/dev/null
echo "PASS: ship archives answers.json + project path"

# §3.5 CLAUDE.md command count = disk
python3 - <<'PY'
import re, subprocess
text = open('CLAUDE.md').read()
m = re.search(r'(\d+)\s+slash commands', text)
assert m, 'no "N slash commands" line'
documented = int(m.group(1))
disk = int(subprocess.check_output(
    ['bash', '-c', 'find .cursor/commands -name "*.md" -type f | wc -l']
).strip())
assert documented == disk, f"CLAUDE.md says {documented} commands but disk has {disk}"
print(f"PASS: CLAUDE.md = disk = {documented}")
PY
```

Expected: five `PASS:` lines.

## §4. Re-run Wave D — over-engineer consolidation intact

Delegated checks from [wave5d-tests.md](wave5d-tests.md) §1, §2, §3, §4, §6.

```bash
# §4.1 YAML mapping = names + pointer only
python3 - <<'PY'
import yaml
d = yaml.safe_load(open('.cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml'))
cond = d['build']['input']['conditional_files'][0]
mapping = [c for c in cond['consumed_by']
           if c.get('skill') == 'etl-scaffolding'][0]['odcs_to_answers_mapping']
assert 'fields' in mapping, 'fields list missing'
assert 'derivation_source' in mapping, 'code pointer missing'
assert 'contract_to_answers' in mapping['derivation_source'], 'wrong pointer'
assert 'servers[0].database' not in str(mapping), 'old verbose mapping still there'
print('PASS: YAML mapping = names + code pointer')
PY

# §4.2 SKILL.md points to code, not a verbose table
! grep -nE "servers\[0\]\.database|schema\[0\]\.physicalName" \
    .cursor/skills/etl-scaffolding/SKILL.md
grep -nE "odcs_loader\.py|contract_to_answers" \
    .cursor/skills/etl-scaffolding/SKILL.md >/dev/null
echo "PASS: SKILL.md points to code (Passo 2.5)"

# §4.3 build-agent Capability 5: no field/source table, prose points to loader
! grep -nE '^\| `runtime` \| DESIGN' .cursor/agents/workflow/build-agent.md
grep -nE "contract_to_answers" .cursor/agents/workflow/build-agent.md >/dev/null
echo "PASS: build-agent Capability 5 shrunk"

# §4.4 Regras críticas ≤ 4 items + pointer to runtime-matrix
python3 - <<'PY'
import re
t = open('.cursor/skills/etl-scaffolding/SKILL.md').read()
m = re.search(r'## Regras críticas.*?(?=\n## )', t, re.DOTALL)
assert m, "section 'Regras críticas' not found"
sect = m.group(0)
items = re.findall(r'^\d+\.\s+', sect, re.MULTILINE)
assert len(items) <= 4, f"expected <=4 critical rules, got {len(items)}"
assert 'runtime-matrix' in sect, "missing pointer to runtime-matrix"
print(f'PASS: {len(items)} regras críticas (reduced from 11)')
PY

# §4.5 PyYAML hard dep, no fallback parser
! grep -nE "_fallback_parse|_HAS_YAML" \
    .cursor/skills/etl-scaffolding/scripts/odcs_loader.py
grep -nE "^PyYAML" .cursor/skills/etl-scaffolding/requirements.txt >/dev/null
echo "PASS: PyYAML is a hard dep; no fallback parser"
```

Expected: five `PASS:` lines; every `!`-prefixed `grep` exits non-zero.

## §5. Non-regression — Wave 4 smoke §9 (ODCS → skill batch → project)

The smoke end-to-end is the sharpest gate of the whole 0.4.x stream: it
exercises the `odcs_loader` prefill, the `--answers` batch path, and the
template rendering in a single shot.

> Substitute `$PY` with `python3.12` (or any 3.12+ binary on `$PATH`).

```bash
REPO="$(pwd)"
TMP=$(mktemp -d)
cd "$TMP"

# §5.1 odcs_loader extracts the four prefill fields from the canonical fixture
$PY "$REPO/.cursor/skills/etl-scaffolding/scripts/odcs_loader.py" \
    "$REPO/.cursor/skills/data-contracts-builder/assets/examples/full-example.odcs.yaml"
# Expected stdout contains:
#   database : m7_dl_context_hal
#   table    : inventario_veiculos
#   layer    : context
#   squad    : hal

# §5.2 merge ODCS prefill + DESIGN manifest into answers.json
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
    "project_description": "Smoke test Wave 5 — contract-driven scaffold",
    "author_name": "wave5-ci",
    "author_email": "wave5-ci@localiza.com",
    "env_default": "dev",
    "include_schema_evolution": True,
    "include_table_maintenance": True,
})
Path("answers.json").write_text(json.dumps(answers, indent=2))
print("answers.json written with", len(answers), "keys")
PY

# §5.3 run the skill in batch mode
$PY "$REPO/.cursor/skills/etl-scaffolding/scripts/generate.py" \
    --answers answers.json --output-dir .
test $? -eq 0 && echo "PASS: generate.py exit=0"

# §5.4 generated project layout sanity
PROJ="m7-ds-inventario-veiculos"
test -d "$PROJ"                && echo "PASS: project dir created"
test -f "$PROJ/pyproject.toml" && echo "PASS: pyproject.toml"
test -d "$PROJ/pipeline"       && echo "PASS: pipeline/"
test -d "$PROJ/src"            && echo "PASS: src/"
test -d "$PROJ/tests"          && echo "PASS: tests/"
test -f "$PROJ/build.sh"       && echo "PASS: build.sh"
test -f "$PROJ/buildspec.yml"  && echo "PASS: buildspec.yml"

# §5.5 no obsolete bucket pattern bled into the generated project
! grep -rnE -- "-zone-\{env\}|-zone\{suffix\}" "$PROJ/" \
    && echo "PASS: no obsolete bucket fragments in generated project"

# §5.6 no getResolvedOptions call leaked from pre-Wave-1 KB/skill content
! grep -rnE "getResolvedOptions" "$PROJ/" \
    && echo "PASS: no getResolvedOptions in generated project"

cd "$REPO"
```

Expected: every `echo "PASS: …"` fires; `generate.py` exits 0.

### §5.a Smoke — empty answers rejected with exit 2

```bash
TMP=$(mktemp -d); cd "$TMP"
echo '{}' > empty.json
$PY "$REPO/.cursor/skills/etl-scaffolding/scripts/generate.py" \
    --answers empty.json --output-dir .
test $? -eq 2 && echo "PASS: empty answers => exit 2"
cd "$REPO"
```

Expected: `PASS: empty answers => exit 2`.

## §6. YAML parseability (two canonical documents)

Both the workflow contracts and the KB index must stay valid YAML at the end
of every wave. A silent YAML breakage here would mask itself through the whole
`/define → /design → /build → /ship` pipeline.

```bash
python3 -c "
import yaml
yaml.safe_load(open('.cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml'))
print('PASS: WORKFLOW_CONTRACTS.yaml parseable')
"

python3 -c "
import yaml
yaml.safe_load(open('.cursor/kb/_index.yaml'))
print('PASS: _index.yaml parseable')
"
```

Expected: two `PASS:` lines.

## §7. `_index.yaml` path lint — every registered file exists on disk

Walk the domain registry, join each subfile's relative `path:` to the owning
domain's `path:` prefix, and assert the resulting file exists under
`.cursor/kb/`. This catches the class of link-rot fixed in Wave A (deleted
concept/spec files that stayed registered in `_index.yaml`).

> **Note**: `_index.yaml` is a two-level registry — each domain has its own
> `path:` prefix (e.g. `aws/`) and its concepts/patterns/specs carry paths
> relative to that prefix (e.g. `concepts/lambda-handler.md`). The lint joins
> the two before checking the file on disk. Template paths and the top-level
> `templates:` list are rooted directly under `.cursor/kb/`.

```bash
python3 - <<'PY'
import yaml
from pathlib import Path

with open('.cursor/kb/_index.yaml') as f:
    idx = yaml.safe_load(f)

kb_root = Path('.cursor/kb')
errors = []

# Templates block — paths rooted directly at kb/
for tpl in idx.get('templates', []) or []:
    p = kb_root / tpl['path']
    if not p.exists():
        errors.append(f"templates.{tpl['name']}: {p} NOT FOUND")

# Domains block — two-level: domain.path + subfile.path
def check_list(domain_base, items, section):
    for it in items or []:
        rel = it.get('path')
        if not rel or not rel.endswith(('.md', '.yaml', '.yml')):
            continue
        p = kb_root / domain_base / rel
        if not p.exists():
            errors.append(f"{section}.{it.get('name','?')}: {p} NOT FOUND")

for dom_name, dom in (idx.get('domains') or {}).items():
    base = dom.get('path', '')
    # entry_points (index.md, quick-reference.md) live at the domain root
    for ep_name, ep_rel in (dom.get('entry_points') or {}).items():
        p = kb_root / base / ep_rel
        if not p.exists():
            errors.append(f"domains.{dom_name}.entry_points.{ep_name}: {p} NOT FOUND")
    # Top-level lists
    for section in ('concepts', 'patterns', 'specs', 'references'):
        check_list(base, dom.get(section), f"domains.{dom_name}.{section}")
    # Nested sub-domains (e.g. aws.glue, aws.lambda, aws.emr, lakehouse.iceberg, lakehouse.catalog)
    for sub_name, sub in dom.items():
        if sub_name in ('name', 'description', 'path', 'entry_points',
                        'concepts', 'patterns', 'specs', 'references',
                        'dependencies', 'status', 'confidence', 'tags',
                        'maintainer', 'last_updated', 'version'):
            continue
        if not isinstance(sub, dict):
            continue
        sub_base = sub.get('path') or f"{base}{sub_name}/"
        # nested sub-domain entry_points
        for ep_name, ep_rel in (sub.get('entry_points') or {}).items():
            p = kb_root / sub_base / ep_rel
            if not p.exists():
                errors.append(
                    f"domains.{dom_name}.{sub_name}.entry_points.{ep_name}: {p} NOT FOUND"
                )
        for section in ('concepts', 'patterns', 'specs', 'references'):
            check_list(sub_base, sub.get(section),
                       f"domains.{dom_name}.{sub_name}.{section}")

if errors:
    print(f"FAIL: {len(errors)} registered path(s) missing on disk:")
    for e in errors[:30]:
        print("  -", e)
    if len(errors) > 30:
        print(f"  ... and {len(errors) - 30} more")
    raise SystemExit(1)
print("PASS: every _index.yaml path resolves on disk")
PY
```

Expected: `PASS: every _index.yaml path resolves on disk`.

> If this section fails with paths that all map under `kb/concepts/`,
> `kb/patterns/`, or `kb/specs/` (no domain prefix), the registry has a
> malformed entry where the domain's own `path:` is missing — fix the
> registry, not this lint.

## §8. KB purity non-regression (Wave 1 invariants)

The Wave 1 refactor removed obsolete bucket patterns and retired
`getResolvedOptions` as a canonical pattern. Neither may have crept back in
during Waves 5A–5D.

```bash
# Exclude kb/aws/tests/ — the Wave 1 test battery legitimately ships the
# obsolete patterns as *regex strings*; we scan real documentation only.
! grep -rnE --exclude-dir=tests -- "-zone-\{env\}"   .cursor/kb/aws/
! grep -rnE --exclude-dir=tests -- "-zone\{suffix\}" .cursor/kb/aws/
echo "PASS: no obsolete bucket fragments in kb/aws/"

# EMR sub-domain + cross-cutting runtime matrix still present
test -d .cursor/kb/aws/emr/                                  && echo "OK: kb/aws/emr/"
test -f .cursor/kb/aws/runtime-matrix.md                     && echo "OK: runtime-matrix.md"
test -f .cursor/kb/aws/lambda/patterns/data-job.md           && echo "OK: data-job.md"
test -f .cursor/kb/aws/lambda/concepts/lambda-event-shape.md && echo "OK: lambda-event-shape.md"
```

Expected: `PASS: no obsolete bucket fragments`; four `OK:` lines.

## §9. Skill thin-bridge non-regression (Wave 2 invariants)

The four per-runtime references remain thin (≤ 50 lines each) and the skill
no longer ships a `runtime-matrix.md` copy.

```bash
for f in .cursor/skills/etl-scaffolding/references/glue-etl.md \
         .cursor/skills/etl-scaffolding/references/emr-spark.md \
         .cursor/skills/etl-scaffolding/references/glue-python-shell.md \
         .cursor/skills/etl-scaffolding/references/lambda.md ; do
  lines=$(wc -l < "$f")
  test "$lines" -le 50 && echo "OK ($lines) $f" || { echo "FAIL ($lines) $f"; exit 1; }
done

! test -f .cursor/skills/etl-scaffolding/references/runtime-matrix.md \
  && echo "PASS: runtime-matrix.md not in skill references"

test -f .cursor/skills/etl-scaffolding/scripts/odcs_loader.py && echo "OK: odcs_loader.py"
grep -nE -- "--answers" .cursor/skills/etl-scaffolding/SKILL.md >/dev/null && echo "PASS: --answers documented"
grep -nE "^kb_domains:" .cursor/skills/etl-scaffolding/SKILL.md >/dev/null && echo "PASS: kb_domains declared"
```

Expected: four `OK (≤50)` lines; three `PASS:` lines; one `OK: odcs_loader.py`.

## §10. Agent scope non-regression (Wave 3 invariants + Wave B delta)

`glue-engineer` stays reviewer-only; `pipeline-architect` routes scaffolding
to the skill; `lambda-builder` keeps the two-archetype section and escalates
the data-job archetype to the skill.

```bash
# glue-engineer = reviewer only
! grep -nE "^### Capability 1: ETL Pipeline Scaffolding"  .cursor/agents/data-engineering/glue-engineer.md
! grep -nE "^### Capability 4: Python Shell Job Structure" .cursor/agents/data-engineering/glue-engineer.md
! grep -nE "^### Capability 5: Structured Logging Setup"   .cursor/agents/data-engineering/glue-engineer.md
grep -nE "Capability 1: Glue Job Code Review" .cursor/agents/data-engineering/glue-engineer.md >/dev/null \
  && echo "PASS: glue-engineer reviewer-only"

# pipeline-architect: skill routing preserved, mixed phrasing gone
! grep -nE "delegate scaffolding to the ETL scaffolding skill or glue-engineer agent" \
    .cursor/agents/architect/pipeline-architect.md
grep -nE "skill:etl-scaffolding" .cursor/agents/architect/pipeline-architect.md >/dev/null \
  && echo "PASS: pipeline-architect routes to skill"

# lambda-builder archetypes + skill escalation (Wave B delta)
grep -nE "^## Two Lambda archetypes" .cursor/agents/cloud/lambda-builder.md >/dev/null
grep -nE "skill:etl-scaffolding"    .cursor/agents/cloud/lambda-builder.md >/dev/null
echo "PASS: lambda-builder archetype + skill escalation preserved"
```

Expected: three `PASS:` lines; every `!`-prefixed `grep` exits non-zero.

## § Checklist de commit

Pre-commit gate for the final Wave 5 commit
(`test: wave5 batteries + non-regression gate`, closes `0.4.1`):

- [ ] §1 PASS (Wave A — link-rot still clean)
- [ ] §2 PASS (Wave B — `lambda-builder` scope still aligned)
- [ ] §3 PASS (Wave C — SDD workflow integration still wired)
- [ ] §4 PASS (Wave D — ODCS single source + pruned rules still in force)
- [ ] §5 PASS (smoke §9 — ODCS → skill batch → generated project still OK)
- [ ] §5.a PASS (empty answers → exit 2)
- [ ] §6 PASS (both canonical YAML documents parseable)
- [ ] §7 PASS (every `_index.yaml` path resolves on disk)
- [ ] §8 PASS (KB purity — no obsolete bucket fragments, EMR/runtime-matrix
      still present)
- [ ] §9 PASS (skill thin-bridge — references ≤ 50 lines, no re-ship of
      runtime-matrix, `--answers` + `kb_domains` still documented)
- [ ] §10 PASS (agent scope — `glue-engineer` reviewer-only,
      `pipeline-architect` routes to skill, `lambda-builder` archetypes
      intact)
- [ ] `wave4-etl-tests.md` re-executed locally — PASS
- [ ] `CHANGELOG.md` entry `0.4.1` documents Waves 5A → 5D

Only tag `0.4.1` when every box above is checked.

## Rollback

The meta-battery does not itself produce artifacts beyond this document.
Reverting the wave-5 meta test commit (`git revert <SHA-wave5-tests>`) removes
this gate but leaves Waves 5A–5D commits intact. The sub-batteries remain
individually runnable from `.cursor/sdd/architecture/wave5[a-d]-tests.md`.
