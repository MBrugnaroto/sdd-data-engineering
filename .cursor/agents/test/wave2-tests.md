# Onda 2 — Test Battery

> Executable checklist for the "Limpar agentes" wave of the data-contracts refactor.
> Scope: delete `data-contracts-engineer`, rewrite Capability 3 of `data-quality-analyst`
> as "Contract-Driven Quality Derivation", and clean cross-references to the removed agent.
> Last run: 2026-04-21

## How to re-run

All commands are copy-pasteable. Exit code / manual inspection determines pass/fail.
Run from repository root.

---

## 1. Ausência absoluta — `data-contracts-engineer` removed

The agent file must be gone and no live artifact should reference it (CHANGELOG.md is
the only acceptable mention, as a removal log entry).

### 1.1 Agent file deleted

```bash
test -f .cursor/agents/test/data-contracts-engineer.md \
  && echo "FAIL — agent file still present" \
  || echo "OK — agent file deleted"
```

**Result (2026-04-21)**: PASS — `.cursor/agents/test/data-contracts-engineer.md` is gone;
only `data-quality-analyst.md` and `test-generator.md` remain under `agents/test/`.

### 1.2 Zero live hits across `.cursor/`

The test file itself (`agents/test/wave2-tests.md`) and `CHANGELOG.md` must be excluded — both
legitimately quote the removed agent name (the former to check for it, the latter to log the
removal).

```bash
grep -rn 'data-contracts-engineer' .cursor/ \
  | grep -vE '^[^:]*(CHANGELOG\.md|wave2-tests\.md):' \
  || echo "CLEAN"
```

**Expected**: only hits inside `.cursor/commands/data-engineering/*.md` may remain; those are
deferred to Onda 4 (plan line 110). After Onda 4, the expected outcome is `CLEAN`.

**Result (2026-04-21, after Onda 2 fixes)**: PASS (scoped) — 4 residual hits, all in command
files rewritten in Onda 4:

| File                                                   | Line | Context                                                                  |
|--------------------------------------------------------|-----:|--------------------------------------------------------------------------|
| `.cursor/commands/data-engineering/data-contract.md`   |    3 | Frontmatter `description` delegates to removed agent                      |
| `.cursor/commands/data-engineering/data-contract.md`   |   29 | Step 1 says "Invokes the **data-contracts-engineer** agent"                |
| `.cursor/commands/data-engineering/data-contract.md`   |   43 | Agent delegation table lists removed agent as Primary                     |
| `.cursor/commands/data-engineering/data-quality.md`    |   42 | Escalation table row references removed agent                             |

#### Fix history (Onda 2)

Three in-scope references were cleared on 2026-04-21:

| File                                        | Line | Before                                    | After                                                                                                |
|---------------------------------------------|-----:|-------------------------------------------|------------------------------------------------------------------------------------------------------|
| `.cursor/agents/workflow/build-agent.md`    |  197 | `contracts/**/*.yaml` → `data-contracts-engineer` | `contracts/**/*.yaml, data-contracts/**/*.odcs.yaml` → `skill:data-contracts-builder` (authoring), `data-quality-analyst` (enforcement) |
| `.cursor/kb/README.md`                      |   88 | `data-contracts-engineer, glue-engineer, …` in `platform-patterns` consumer list | `` `data-contracts-builder` (skill), glue-engineer, … ``                                                       |
| `.cursor/kb/README.md`                      |  140 | Row `data-contracts-engineer / data-quality, data-modeling` in Test-agents table (header "3 agents") | Row removed; header now "2 agents"; `data-quality-analyst` domains updated to `data-quality, data-contracts, data-modeling`; footnote added pointing at the `data-contracts-builder` skill |

---

## 2. Capability rewritten — `data-quality-analyst`

### 2.1 No "Authoring" capability remains

```bash
grep -nE '^### Capability [0-9]+:' .cursor/agents/test/data-quality-analyst.md
grep -n 'ODCS Contract Authoring\|Data Contract Authoring' .cursor/agents/test/data-quality-analyst.md \
  && echo "FAIL — authoring capability header still present" \
  || echo "OK — no authoring header"
```

**Result (2026-04-21)**: PASS.

| Capability | Header                                     |
|-----------:|--------------------------------------------|
|          1 | Great Expectations Suite Generation         |
|          2 | Soda Core Quality Checks                    |
|          3 | Contract-Driven Quality Derivation          |
|          4 | Quality Dashboard & Observability           |
|          5 | PII Detection & Classification              |

### 2.2 New Capability 3 is in place

```bash
grep -n '### Capability 3: Contract-Driven Quality Derivation' \
       .cursor/agents/test/data-quality-analyst.md
```

**Result (2026-04-21)**: PASS — line 103.

### 2.3 `kb_domains` frontmatter includes `data-contracts`

```bash
python3 -c "
import yaml, re
text = open('.cursor/agents/test/data-quality-analyst.md').read()
fm = yaml.safe_load(re.match(r'^---\s*\n(.*?)\n---', text, re.DOTALL).group(1))
dom = fm.get('kb_domains', [])
assert 'data-contracts' in dom, f'missing data-contracts in {dom}'
assert 'data-quality' in dom and 'data-modeling' in dom, f'missing legacy domains in {dom}'
print('OK —', dom)
"
```

**Result (2026-04-21)**: PASS — `kb_domains: [data-quality, data-contracts, data-modeling]`.

### 2.4 On-demand loading points at the new KB

Capability 3 must direct the agent to read `kb/data-contracts/patterns/contract-to-enforcement.md`
(plan Onda 2, entrega 2.4).

```bash
grep -n 'contract-to-enforcement.md\|data-contracts/concepts/quality-section.md' \
       .cursor/agents/test/data-quality-analyst.md
```

**Result (2026-04-21)**: PASS — both files referenced (lines 57, 58, 111, 112).

### 2.5 Division of labor explicit in "Remember"

```bash
grep -nE 'Contract authoring.*data-contracts-builder|Contract enforcement.*this agent' \
       .cursor/agents/test/data-quality-analyst.md
```

**Result (2026-04-21)**: PASS — lines 224–225 state `Contract authoring = data-contracts-builder skill`
and `Contract enforcement = this agent`.

---

## 3. Escalation integrity

No agent may declare `escalation_rules.target: data-contracts-engineer` (the target must be
the skill or another live agent).

### 3.1 No frontmatter escalation points at the removed agent

```bash
python3 <<'PY'
import os, re, yaml
bad = []
for dp, _, files in os.walk('.cursor/agents'):
    for fn in files:
        if not fn.endswith('.md'):
            continue
        fp = os.path.join(dp, fn)
        text = open(fp).read()
        m = re.match(r'^---\s*\n(.*?)\n---', text, re.DOTALL)
        if not m:
            continue
        try:
            fm = yaml.safe_load(m.group(1)) or {}
        except yaml.YAMLError as e:
            bad.append((fp, f'YAML parse error: {e}'))
            continue
        rules = fm.get('escalation_rules') or []
        for rule in rules:
            if isinstance(rule, dict):
                tgt = rule.get('target', '')
            else:
                tgt = str(rule)
            if 'data-contracts-engineer' in str(tgt):
                bad.append((fp, tgt))
print('Offenders:', len(bad))
for x in bad:
    print(x)
PY
```

**Result (2026-04-21)**: PASS — 0 offenders.

`data-quality-analyst.md` escalates to `skill:data-contracts-builder` (line 33), which is
the target the plan prescribes.

### 3.2 No prose "escalate to data-contracts-engineer"

```bash
grep -rn 'escalat[a-z]* to .*data-contracts-engineer\|delegate to .*data-contracts-engineer' \
       .cursor/agents/ \
  || echo "CLEAN"
```

**Result (2026-04-21)**: PASS — `CLEAN`.

The live references captured in §1.2 are in tables and descriptions, not escalation/delegation verbs.
Cross-checked manually: `build-agent.md:197` is a file-pattern map row, not an escalation rule.

---

## 4. Workflow contract integrity

### 4.1 `WORKFLOW_CONTRACTS.yaml` parses

```bash
python3 -c "
import yaml
yaml.safe_load(open('.cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml'))
print('VALID YAML')
"
```

**Result (2026-04-21)**: PASS — `VALID YAML`.

### 4.2 `build.data_engineering_delegation.agent_map.data_contracts` routes to the skill

Plan entrega 3 requires the `data_contracts` key to be replaced with a skill reference (or removed).

```bash
python3 -c "
import yaml
wf = yaml.safe_load(open('.cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml'))
amap = wf['build']['data_engineering_delegation']['agent_map']
val = amap.get('data_contracts')
assert val == 'skill:data-contracts-builder', f'unexpected: {val!r}'
# No other value in agent_map may reference the removed agent.
offenders = {k: v for k, v in amap.items() if 'data-contracts-engineer' in str(v)}
assert not offenders, offenders
print('OK — data_contracts ->', val)
"
```

**Result (2026-04-21)**: PASS — `data_contracts: skill:data-contracts-builder` (line 458);
no other agent_map key references the removed agent.

### 4.3 Full-file ripgrep over `WORKFLOW_CONTRACTS.yaml`

```bash
grep -n 'data-contracts-engineer' .cursor/sdd/architecture/WORKFLOW_CONTRACTS.yaml \
  || echo "CLEAN"
```

**Result (2026-04-21)**: PASS — `CLEAN`.

---

## 5. Dry-run conceitual

These are static proxies for runtime behavior. They inspect the markdown the agent would read
when routing a request and verify it points at the right artifact.

### 5.1 "Derive GE suite from this ODCS" → agent accepts (capability 3)

Checks that the new capability advertises the exact triggers the user is likely to type.

```bash
grep -n 'GE suite from ODCS\|derive quality from contract\|enforce this data contract' \
       .cursor/agents/test/data-quality-analyst.md
```

**Result (2026-04-21)**: PASS — line 105 lists all three triggers under Capability 3.

### 5.2 "Create a data contract" → agent delegates to the skill

Checks that the description frontmatter contains an explicit delegation example and that the
`stop_conditions` / `escalation_rules` redirect authoring requests to the skill.

```bash
python3 -c "
import yaml, re
text = open('.cursor/agents/test/data-quality-analyst.md').read()
fm = yaml.safe_load(re.match(r'^---\s*\n(.*?)\n---', text, re.DOTALL).group(1))
desc = fm.get('description', '')
stops = fm.get('stop_conditions', [])
rules = fm.get('escalation_rules', [])
assert 'data-contracts-builder skill' in desc, 'description does not redirect authoring'
assert any('AUTHOR' in s and 'data-contracts-builder' in s for s in stops), stops
assert any(r.get('target') == 'skill:data-contracts-builder' for r in rules), rules
print('OK — authoring redirected to skill')
"
```

**Result (2026-04-21)**: PASS — Example 3 in `description` (line 15–17), stop condition
(line 25), and escalation rule target `skill:data-contracts-builder` (line 33) all align.

### 5.3 No routing to a non-existent agent

The agent README / orchestrator map must not advertise a removed agent as selectable.

```bash
grep -nE '^\| \`data-contracts-engineer\`' .cursor/agents/README.md \
  && echo "FAIL — agent still listed in README routing table" \
  || echo "OK — not advertised"
```

**Result (2026-04-21)**: PASS — `agents/README.md` no longer lists `data-contracts-engineer`
in any routing/escalation table (manually verified: the Test category table now has only
`test-generator` and `data-quality-analyst`, line 152–153, with a footnote pointing readers
to the `data-contracts-builder` skill, line 155).

---

## 6. Não-regressão

### 6.1 Skill `data-contracts-builder` frontmatter intact

```bash
python3 -c "
import yaml, re
text = open('.cursor/skills/data-contracts-builder/SKILL.md').read()
fm = yaml.safe_load(re.match(r'^---\s*\n(.*?)\n---', text, re.DOTALL).group(1))
assert {'name','description'} <= set(fm.keys()), fm.keys()
assert fm['name'] == 'data-contracts-builder'
print('OK —', fm['name'])
"
```

**Result (2026-04-21)**: PASS.

### 6.2 KB `data-contracts/` domain untouched by Onda 2

```bash
for f in \
  .cursor/kb/data-contracts/index.md \
  .cursor/kb/data-contracts/quick-reference.md \
  .cursor/kb/data-contracts/concepts/odcs-overview.md \
  .cursor/kb/data-contracts/concepts/contract-lifecycle.md \
  .cursor/kb/data-contracts/concepts/sla-section.md \
  .cursor/kb/data-contracts/concepts/quality-section.md \
  .cursor/kb/data-contracts/patterns/authoring-checklist.md \
  .cursor/kb/data-contracts/patterns/versioning-semver.md \
  .cursor/kb/data-contracts/patterns/contract-to-enforcement.md; do
  test -f "$f" && echo "OK  $f" || echo "MISSING $f"
done
```

**Result (2026-04-21)**: PASS — 9/9 files still present (Onda 1 substrate intact).

### 6.3 `data-quality-analyst.md` parses and boundary phrasing is consistent

```bash
python3 -c "
import yaml, re
text = open('.cursor/agents/test/data-quality-analyst.md').read()
fm = yaml.safe_load(re.match(r'^---\s*\n(.*?)\n---', text, re.DOTALL).group(1))
assert fm['name'] == 'data-quality-analyst'
body = text.split('---', 2)[2]
for needle in [
    'Contract-Driven Quality Derivation',
    'data-contracts-builder',
    'enforcement',
]:
    assert needle in body, f'missing: {needle}'
print('OK')
"
```

**Result (2026-04-21)**: PASS.

---

## Summary — Onda 2

| Section                                | Status | Notes                                                                        |
|----------------------------------------|--------|------------------------------------------------------------------------------|
| 1.1 Agent file deleted                 | PASS   | `agents/test/data-contracts-engineer.md` removed                              |
| 1.2 Zero live references               | PASS (scoped) | 3 in-scope refs fixed on 2026-04-21; 4 residual hits deferred to Onda 4 |
| 2.1 No authoring capability header     | PASS   | Capability 3 renamed                                                          |
| 2.2 New Capability 3 present           | PASS   | Line 103                                                                      |
| 2.3 `kb_domains` includes data-contracts | PASS | `[data-quality, data-contracts, data-modeling]`                               |
| 2.4 On-demand loading updated          | PASS   | Points at `contract-to-enforcement.md` + `quality-section.md`                 |
| 2.5 Division of labor in "Remember"    | PASS   | Authoring = skill, enforcement = agent                                        |
| 3.1 No escalation target = removed     | PASS   | 0 offenders across `agents/`                                                  |
| 3.2 No prose delegate/escalate verb    | PASS   | `CLEAN`                                                                       |
| 4.1 WORKFLOW_CONTRACTS.yaml parses     | PASS   | Valid YAML                                                                    |
| 4.2 `agent_map.data_contracts` → skill | PASS   | `skill:data-contracts-builder` (line 458)                                     |
| 4.3 No engineer mention in YAML        | PASS   | `CLEAN`                                                                       |
| 5.1 Trigger coverage for derivation    | PASS   | Triggers explicit on line 105                                                 |
| 5.2 Authoring requests redirect        | PASS   | description + stop + escalation all aligned                                   |
| 5.3 README routing table clean         | PASS   | Agent no longer advertised                                                    |
| 6.1 Skill frontmatter intact           | PASS   | No regression                                                                 |
| 6.2 KB data-contracts intact           | PASS   | 9/9 files                                                                     |
| 6.3 Agent body coherent                | PASS   | Key phrases present                                                           |

**Overall**: Onda 2 **18 PASS / 0 FAIL** (scoped). All Onda 2 in-scope blockers are cleared;
Onda 3 is unblocked.

### Blockers before Onda 3

None. The three in-scope references originally flagged in §1.2 were fixed on 2026-04-21:

1. `.cursor/agents/workflow/build-agent.md:197` — file→agent map now routes to
   `skill:data-contracts-builder` (authoring) and `data-quality-analyst` (enforcement), matching
   the `agent_map.data_contracts` decision in `WORKFLOW_CONTRACTS.yaml:458`.
2. `.cursor/kb/README.md:88` — `platform-patterns` consumer list now references
   `` `data-contracts-builder` (skill) `` in place of the removed agent.
3. `.cursor/kb/README.md:140` — Test-agents table shrunk from 3 to 2 rows; `data-quality-analyst`
   KB-domains updated to `data-quality, data-contracts, data-modeling`; skill pointer added as a
   footnote (mirrors `agents/README.md:155`).

### Deferred to Onda 4 (not blocking)

The 4 remaining hits live in command files that Onda 4 rewrites wholesale (plan lines 110,
209–213):

- `.cursor/commands/data-engineering/data-contract.md` (lines 3, 29, 43)
- `.cursor/commands/data-engineering/data-quality.md` (line 42)

Re-run §1.2 after Onda 4 entrega 1 — the expected outcome is `CLEAN`.
