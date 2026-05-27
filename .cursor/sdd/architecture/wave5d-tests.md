# Onda 5D — Over-engineer consolidation Tests (Wave D)

> **Scope**: verify the Wave D deliverables of the Wave 5 consolidation plan (see `.cursor/plans/etl_scaffolding_consolidation_wave5_*.plan.md`).
> **Audience**: whoever reviews the Wave D commit (`refactor(skill): ODCS single source + prune rules`).
> **How to run**: each check is a shell command (`rg` / `python3` / `grep`) executable from the repo root. A check "passes" when its expected result matches.
> If `rg` (ripgrep) is not installed, substitute `grep -nE` (extended regex) in every block — the intent is the same.

This battery gates the Wave D commit. It confirms that:

1. `WORKFLOW_CONTRACTS.yaml` now carries the ODCS→answers mapping as **names + code pointer only** (no duplicated derivation logic).
2. `SKILL.md` (Passo 2.5) no longer ships the 4-line verbose mapping table — it points to `odcs_loader.py::contract_to_answers` instead.
3. `build-agent.md` (Capability 5) no longer ships a Field/Source table; it points to the DESIGN manifest + `contract_to_answers()` in prose.
4. SKILL.md's "Regras críticas" section is reduced from 11 items to ≤ 4 (policy-level only) and points to [runtime-matrix](../../kb/aws/runtime-matrix.md) for per-runtime invariants.
5. `generate.py --config` is deprecated (warning on stderr) and `--answers` is the canonical flag.
6. `odcs_loader.py` no longer ships `_fallback_parse` / `_HAS_YAML`; PyYAML is a hard dependency declared in `requirements.txt`.

## §1. YAML mapping = names + pointer only

`build.input.conditional_files.consumed_by.skill:etl-scaffolding.odcs_to_answers_mapping` must carry a `fields:` list and a `derivation_source:` pointer — no verbose `servers[0].database` lines.

```bash
python3 - <<'PY'
import yaml
d = yaml.safe_load(open('.cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml'))
cond = d['build']['input']['conditional_files'][0]
mapping = [c for c in cond['consumed_by'] if c.get('skill') == 'etl-scaffolding'][0]['odcs_to_answers_mapping']
assert 'fields' in mapping, 'fields list missing'
assert 'derivation_source' in mapping, 'code pointer missing'
assert 'contract_to_answers' in mapping['derivation_source'], 'wrong pointer'
assert 'servers[0].database' not in str(mapping), 'old verbose mapping still there'
print('PASS: YAML mapping = names + pointer only')
PY
```

Expected: `PASS: YAML mapping = names + pointer only`.

## §2. SKILL.md points to code, not a table

Passo 2.5 must reference `odcs_loader.py::contract_to_answers` and must not re-document the YAML paths (`servers[0].database`, `schema[0].physicalName`).

```bash
# Verbose mapping terms gone
! rg -n "servers\[0\]\.database|schema\[0\]\.physicalName" .cursor/skills/etl-scaffolding/SKILL.md \
  || { echo "FAIL: verbose ODCS mapping still there"; exit 1; }

# Code pointer present
rg -n "odcs_loader\.py|contract_to_answers" .cursor/skills/etl-scaffolding/SKILL.md
```

Expected: first `rg` exits non-zero (no matches — invert with `!`), second `rg` prints at least one line referencing the loader.

## §3. `build-agent.md` Capability 5 shrunk (field/source table removed)

The field-by-field markdown table ( `| \`runtime\` | DESIGN (…) |`) is replaced by prose that references `contract_to_answers` + DESIGN manifest.

```bash
# Old table header must be gone
! rg -n "^\| \`runtime\` \| DESIGN" .cursor/agents/workflow/build-agent.md \
  || { echo "FAIL: old field/source table still present"; exit 1; }

# Prose reference to the code pointer present
rg -n "contract_to_answers" .cursor/agents/workflow/build-agent.md
```

Expected: first `rg` exits non-zero; second `rg` prints at least one line.

## §4. "Regras críticas" reduced to ≤ 4 items + pointer to runtime-matrix

Runtime-specific invariants (`context.py`, `atlas.aws.glue`, `atlas.spark.iceberg`, entry point rules, migrations condicionais) moved to [runtime-matrix.md](../../kb/aws/runtime-matrix.md) + validators. Only policy-level rules (signatures, no-infra, layer naming) remain.

```bash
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
```

Expected: `PASS: 3 regras críticas (reduced from 11)` (or any count between 1 and 4).

## §5. `--config` is deprecated (warning on stderr, `--answers` is canonical)

Invoking the generator with `--config` must emit a deprecation signal (either explicit warning on stderr or a non-zero exit). `--answers` remains the canonical flag.

```bash
python3 - <<'PY'
import json, subprocess, tempfile, os
with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
    json.dump({"runtime": "glue-etl"}, f)
    cfg = f.name
try:
    r = subprocess.run(
        ['python3', '.cursor/skills/etl-scaffolding/scripts/generate.py',
         '--config', cfg, '--output-dir', '/tmp/wave5d-out'],
        capture_output=True, text=True,
    )
    signal = 'deprecat' in (r.stderr + r.stdout).lower() or r.returncode != 0
    assert signal, f'no deprecation signal; stderr={r.stderr!r}'
    print('PASS: --config deprecated (exit=%d)' % r.returncode)
finally:
    os.unlink(cfg)
PY
```

Expected: `PASS: --config deprecated (exit=2)` with stderr containing a `DEPRECATED` warning.

Also verify the SKILL.md doc no longer describes `--config` as an equal-rank alias:

```bash
# The legacy "Aliases --config vs --answers" note is gone
! rg -n "Aliases \`--config\` vs \`--answers\`" .cursor/skills/etl-scaffolding/SKILL.md \
  || { echo "FAIL: aliases section still present"; exit 1; }

# The canonical invocation uses --answers
rg -n '\-\-answers' .cursor/skills/etl-scaffolding/SKILL.md
```

Expected: first check passes (no match); second `rg` prints at least one line.

## §6. PyYAML is a hard dep, no fallback parser

`odcs_loader.py` no longer ships `_fallback_parse` or `_HAS_YAML`. Missing PyYAML must fail on import with a clear hint (we do not test the missing-dep path here; we only verify the fallback code is gone).

```bash
! rg -n "_fallback_parse|_HAS_YAML" .cursor/skills/etl-scaffolding/scripts/odcs_loader.py \
  || { echo "FAIL: fallback YAML parser still present"; exit 1; }
echo "PASS: YAML fallback removed"

# requirements.txt declares PyYAML as a hard dep
rg -n "^PyYAML" .cursor/skills/etl-scaffolding/requirements.txt
```

Expected: first check passes with `PASS: YAML fallback removed`; second prints at least one line starting with `PyYAML`.

## §7. Non-regression — module still imports and YAML still parses

Quick sanity checks so the Wave D refactor doesn't break the existing machinery.

```bash
# odcs_loader imports with PyYAML available
python3 -c "
import sys
sys.path.insert(0, '.cursor/skills/etl-scaffolding/scripts')
import odcs_loader
assert callable(odcs_loader.contract_to_answers)
assert callable(odcs_loader.discover_contracts)
print('PASS: odcs_loader imports and exposes public API')
"

# WORKFLOW_CONTRACTS.yaml still parseable
python3 -c "
import yaml
yaml.safe_load(open('.cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml'))
print('PASS: WORKFLOW_CONTRACTS.yaml parseable')
"

# --answers flag still works (happy path: invalid config → exit 2, not exit 1)
python3 - <<'PY'
import json, subprocess, tempfile, os
with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
    json.dump({"runtime": "glue-etl"}, f)
    ans = f.name
try:
    r = subprocess.run(
        ['python3', '.cursor/skills/etl-scaffolding/scripts/generate.py',
         '--answers', ans, '--output-dir', '/tmp/wave5d-out-answers'],
        capture_output=True, text=True,
    )
    assert r.returncode == 2, f'expected exit 2 on invalid config, got {r.returncode}; stderr={r.stderr!r}'
    print('PASS: --answers validation path intact (exit 2)')
finally:
    os.unlink(ans)
PY
```

Expected: three `PASS:` lines.

## § Checklist de commit

- [ ] §1 passes — YAML `odcs_to_answers_mapping` is `fields` + `derivation_source` + `note` only; no verbose mapping.
- [ ] §2 passes — SKILL.md points to `odcs_loader.py::contract_to_answers`; no verbose mapping table.
- [ ] §3 passes — `build-agent.md` Field/Source table removed; `contract_to_answers` prose reference present.
- [ ] §4 passes — "Regras críticas" reduced to ≤ 4 items with pointer to `runtime-matrix`.
- [ ] §5 passes — `generate.py --config` emits deprecation signal; SKILL.md "Aliases" section removed.
- [ ] §6 passes — `odcs_loader.py` has no `_fallback_parse` / `_HAS_YAML`; `requirements.txt` declares `PyYAML`.
- [ ] §7 passes — non-regression (module imports, YAML parseable, `--answers` path intact).

Once every item is checked, Wave D is safe to commit as:

```text
refactor(skill): ODCS single source + prune rules (Wave D)
```
