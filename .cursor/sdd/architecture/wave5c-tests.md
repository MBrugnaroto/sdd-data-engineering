# Onda 5C — SDD workflow integration Tests (Wave C)

> **Scope**: verify the Wave C deliverables of the Wave 5 consolidation plan (see `.cursor/plans/etl_scaffolding_consolidation_wave5_*.plan.md`).
> **Audience**: whoever reviews the Wave C commit (`feat(sdd): runtime_selection gate + ship archival`).
> **How to run**: each check is a shell command (`rg` / `python3` / `grep`) executable from the repo root. A check "passes" when its expected result matches.
> If `rg` (ripgrep) is not installed, substitute `grep -nE` (extended regex) in every block — the intent is the same.

This battery gates the Wave C commit. It confirms that:

1. `/build` command documentation now mentions the `etl-scaffolding` integration (batch mode + answers.json).
2. `WORKFLOW_CONTRACTS.yaml` carries a new `design.conditional_sections.runtime_selection` gate.
3. `iterate.cascade_rules.design_to_code` includes the `changed_runtime` / `changed_destination_or_engine` rules.
4. `ship.archive_contents` (YAML) + `ship-agent.md` (docs + process) archive the `answers.json` and reference the generated project path.
5. `CLAUDE.md` command count (`N slash commands`) matches the number of `*.md` files under `.cursor/commands/`.

## §1. `build.md` documents the ETL scaffolding integration

The command docs must reference the skill integration so users understand the automatic batch invocation.

```bash
rg -n "ETL Scaffolding Integration|etl-scaffolding|Capability 5" .cursor/commands/workflow/build.md
rg -n "batch mode|--answers" .cursor/commands/workflow/build.md
```

Expected: first `rg` prints at least one line with `ETL Scaffolding Integration`; second `rg` prints at least one line mentioning `batch mode` or `--answers`.

## §2. `runtime_selection` conditional section present in DESIGN phase

The new gate must be declared so `design-agent` knows it applies to dataset features.

```bash
python3 - <<'PY'
import yaml
d = yaml.safe_load(open('.cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml'))
assert 'runtime_selection' in d['design']['conditional_sections'], 'missing runtime_selection'
assert d['design']['conditional_sections']['runtime_selection']['applies_when'], 'no applies_when'
print('PASS: runtime_selection gate present')
PY
```

Expected: `PASS: runtime_selection gate present`.

## §3. `iterate` cascade rules cover runtime / destination changes

Changing runtime or destination after `/build` must trigger an explicit re-scaffold cascade rule.

```bash
rg -n "changed_runtime" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml
rg -n "re-scaffold" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml
```

Expected: both `rg` invocations print at least one matching line.

## §4. `/ship` archives `answers.json` and records the generated project path

The YAML manifest and the agent docs must both describe the new archival behavior.

```bash
# WORKFLOW_CONTRACTS: archive_contents lists answers.json + project path note
rg -n "answers\.json" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml
rg -n "project path recorded in BUILD_REPORT" .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml

# ship-agent: process step + archive structure mention answers.json / project path
rg -n "answers\.json|project path|project_path" .cursor/agents/workflow/ship-agent.md
```

Expected: each `rg` prints at least one matching line.

## §5. `CLAUDE.md` command count matches disk

The documented total (`N slash commands`) must equal the number of `*.md` files under `.cursor/commands/`. This prevents the count from drifting when new commands (e.g., `/create-kb`) are added.

```bash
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

Expected: `PASS: CLAUDE.md = disk = 22` (or whatever the current disk count is).

## §6. Non-regression — earlier waves still parse

A quick sanity check that Wave C edits did not break YAML or remove previously-validated structures.

```bash
python3 -c "
import yaml
d = yaml.safe_load(open('.cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml'))
assert 'data_contract' in d['design']['conditional_sections'], 'data_contract gate lost'
assert 'conditional_files' in d['build']['input'], 'build conditional_files lost'
print('PASS: non-regression (existing gates intact)')
"
```

Expected: `PASS: non-regression (existing gates intact)`.

## § Checklist de commit

- [ ] §1 passes — `build.md` mentions `ETL Scaffolding Integration` / `--answers` / `batch mode`.
- [ ] §2 passes — `design.conditional_sections.runtime_selection` present with `applies_when`.
- [ ] §3 passes — `changed_runtime` + `re-scaffold` found in `WORKFLOW_CONTRACTS.yaml`.
- [ ] §4 passes — `answers.json` archival described in both YAML and `ship-agent.md`; project path recorded (not copied).
- [ ] §5 passes — `CLAUDE.md` "N slash commands" equals `find .cursor/commands -name '*.md' | wc -l`.
- [ ] §6 passes — non-regression check OK (YAML parseable, existing gates intact).

Once every item is checked, Wave C is safe to commit as:

```text
feat(sdd): runtime_selection gate + ship archival (Wave C)
```
