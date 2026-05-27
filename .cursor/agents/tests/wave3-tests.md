# Onda 3 — Agents Tests

> **Scope**: verify the Wave 3 agent deliverables of the ETL Scaffolding refactor (see `.cursor/plans/refactor-etl-scaffolding_*.plan.md`).
> **Audience**: whoever reviews the Wave 3 commit.
> **How to run**: each check is a shell command (`rg` / `ls` / `python`). A check "passes" when its expected result matches. Run from the repo root.
> If `rg` (ripgrep) is not installed, substitute `grep -nE` (extended regex) and drop the `-g '!tests/**'` flag in §8 (use `| grep -v '/tests/'` instead). Same logic applies.

## 1. File-structure checks

Agents touched in Wave 3 still exist and are parseable:

```bash
ls .cursor/agents/data-engineering/glue-engineer.md
ls .cursor/agents/architect/pipeline-architect.md
ls .cursor/agents/cloud/lambda-builder.md
ls .cursor/agents/cloud/aws-deployer.md
```

Expected: every `ls` returns the file (exit 0).

## 2. Frontmatter YAML is valid

```bash
for f in \
  .cursor/agents/data-engineering/glue-engineer.md \
  .cursor/agents/architect/pipeline-architect.md \
  .cursor/agents/cloud/lambda-builder.md \
  .cursor/agents/cloud/aws-deployer.md ; do
  python3 -c "
import sys, yaml, re
text = open('$f').read()
m = re.match(r'^---\n(.*?)\n---', text, re.DOTALL)
assert m, 'no frontmatter in $f'
data = yaml.safe_load(m.group(1))
assert isinstance(data, dict) and 'name' in data, 'bad frontmatter in $f'
print('OK: $f =>', data['name'])
"
done
```

Expected: four `OK:` lines, no assertion error.

## 3. `glue-engineer` — Capabilities 1, 4, 5 removed; reviewer-only

```bash
# Headings for removed capabilities must be gone
! rg -n "^### Capability 1: ETL Pipeline Scaffolding" .cursor/agents/data-engineering/glue-engineer.md
! rg -n "^### Capability 4: Python Shell Job Structure" .cursor/agents/data-engineering/glue-engineer.md
! rg -n "^### Capability 5: Structured Logging Setup" .cursor/agents/data-engineering/glue-engineer.md

# New review-focused capability is present
rg -n "Capability 1: Glue Job Code Review" .cursor/agents/data-engineering/glue-engineer.md

# Description must no longer promise scaffolding proactively
! rg -n "I'll use the glue-engineer agent to scaffold" .cursor/agents/data-engineering/glue-engineer.md

# Scaffolding explicitly listed as a stop condition and escalation to the skill
rg -n "skill:etl-scaffolding" .cursor/agents/data-engineering/glue-engineer.md
rg -n "Scaffolding.*OUT OF SCOPE|Scaffolding a new project" .cursor/agents/data-engineering/glue-engineer.md

# Identity reframed as reviewer/consultant
rg -n "reviewer/consultant|Glue ETL reviewer" .cursor/agents/data-engineering/glue-engineer.md
```

Expected:

- First three: zero hits (headings removed).
- Fourth: zero hits (old example gone).
- Remaining `rg`s: at least one hit each.

## 4. `pipeline-architect` — Capability 2 no longer has ambiguous delegation

```bash
# Old ambiguous phrase removed
! rg -n "delegate scaffolding to the ETL scaffolding skill or glue-engineer agent" \
  .cursor/agents/architect/pipeline-architect.md

# New routing: scaffolding goes to skill, not glue-engineer
rg -n "skill:etl-scaffolding" .cursor/agents/architect/pipeline-architect.md
rg -n "/scaffold" .cursor/agents/architect/pipeline-architect.md

# Capability 2 still exists, but with orchestration-only scope boundary
rg -n "^### Capability 2: Glue Job Orchestration" .cursor/agents/architect/pipeline-architect.md
rg -n "orchestration only|Scope boundary" .cursor/agents/architect/pipeline-architect.md

# kb_domains still includes aws (pipeline-architect consumes runtime-matrix.md)
rg -n "^kb_domains:.*aws" .cursor/agents/architect/pipeline-architect.md
```

Expected: first `!` returns zero hits; everything else hits at least once.

## 5. `lambda-builder` — "Two Lambda archetypes" section present

```bash
rg -n "^## Two Lambda archetypes" .cursor/agents/cloud/lambda-builder.md

# Both archetypes described
rg -n "S3-trigger file processor" .cursor/agents/cloud/lambda-builder.md
rg -n "Lambda as data job" .cursor/agents/cloud/lambda-builder.md

# Route to skill for archetype (b)
rg -n "skill:etl-scaffolding" .cursor/agents/cloud/lambda-builder.md

# Escalation rule for data-job archetype present in frontmatter
rg -n "Lambda data job.*Polars|Polars/Iceberg" .cursor/agents/cloud/lambda-builder.md
```

Expected: every `rg` returns at least one hit.

## 6. `aws-deployer` — scoping note about scaffolding-sourced buildspec

```bash
# Note that scaffolded buildspec/build.sh come from the skill
rg -n "etl-scaffolding" .cursor/agents/cloud/aws-deployer.md

# Capability 2 still exists; structural shape unchanged
rg -n "^### Capability 2: CodeBuild Pipeline Setup" .cursor/agents/cloud/aws-deployer.md
rg -n "buildspec\.yml" .cursor/agents/cloud/aws-deployer.md

# Frontmatter still has aws kb_domain
rg -n "^kb_domains:.*aws" .cursor/agents/cloud/aws-deployer.md
```

Expected: every `rg` returns at least one hit.

## 7. Cross-agent escalation coherence

No agent should delegate scaffolding to `glue-engineer` any more — it all routes to the skill:

```bash
# pipeline-architect must not hand off scaffolding to glue-engineer
! rg -n "delegate scaffolding to .* glue-engineer" .cursor/agents/architect/pipeline-architect.md

# Build-agent (Wave 4 scope) not validated here; this wave only touches the four agents above
```

Expected: zero hits.

## 8. Non-regression — Waves 1 + 2 still intact

```bash
# Wave 1: KB purity (bucket pattern, getResolvedOptions)
! rg -n -g '!tests/**' -- "-zone-\{env\}" .cursor/kb/aws/
! rg -n -g '!tests/**' -- "-zone\{suffix\}" .cursor/kb/aws/

# Wave 1 artifacts still exist
test -d .cursor/kb/aws/emr/ && echo "OK: kb/aws/emr/ preserved"
test -f .cursor/kb/aws/runtime-matrix.md && echo "OK: runtime-matrix preserved"
test -f .cursor/kb/aws/lambda/patterns/data-job.md && echo "OK: data-job preserved"

# Wave 2: skill references are still thin-bridge (≤ 50 lines)
for f in .cursor/skills/etl-scaffolding/references/{glue-etl,emr-spark,glue-python-shell,lambda}.md ; do
  lines=$(wc -l < "$f")
  test "$lines" -le 50 && echo "OK ($lines) $f" || echo "FAIL ($lines) $f"
done

# Wave 2: odcs_loader.py still exists
ls .cursor/skills/etl-scaffolding/scripts/odcs_loader.py
```

Expected: all `!` return zero hits; all `echo "OK"` and `ls` succeed.

## 9. Size sanity (informational)

```bash
wc -l .cursor/agents/data-engineering/glue-engineer.md \
      .cursor/agents/architect/pipeline-architect.md \
      .cursor/agents/cloud/lambda-builder.md \
      .cursor/agents/cloud/aws-deployer.md
```

Expected: `glue-engineer.md` should have **shrunk** compared to pre-Wave-3 (Capabilities 1/4/5 removed, roughly -40 to -70 lines net after adding the new review capability). Other three agents have modest additions.

## 10. Checklist de commit

Before committing Wave 3:

- [ ] Sections 1-9 all **PASS**.
- [ ] `git diff --stat .cursor/agents/` touches exactly four files (`glue-engineer.md`, `pipeline-architect.md`, `lambda-builder.md`, `aws-deployer.md`) plus this new `wave3-tests.md`.
- [ ] No KB file changed in this wave (isolation between waves).
- [ ] No skill file changed in this wave.
- [ ] `.cursor/agents/README.md` — review separately whether its routing map needs a Wave 4 touch-up (out of scope here; Wave 4 updates commands + build-agent).

## Rollback

`git revert <SHA-onda3>` restores the old `glue-engineer` (with scaffolding duplication), the ambiguous `pipeline-architect` Capability 2, and drops the "Two Lambda archetypes" clarification. Waves 1 + 2 remain intact (KB consolidated, skill thin-bridged) — only the agent routing reverts.
