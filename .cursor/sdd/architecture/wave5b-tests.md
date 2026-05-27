# Onda 5B — `lambda-builder` scope alignment Tests (Wave B)

> **Scope**: verify the Wave B deliverables of the Wave 5 consolidation plan (see `.cursor/plans/etl_scaffolding_consolidation_wave5_*.plan.md`).
> **Audience**: whoever reviews the Wave B commit (`refactor(agents): remove SAM/IAM from lambda-builder`).
> **How to run**: each check is a shell command (`rg` / `grep` / `test`) executable from the repo root. A check "passes" when its expected result matches.
> If `rg` (ripgrep) is not installed, substitute `grep -nE` (extended regex) in every block — the intent is the same.

This battery gates the Wave B commit. It confirms that `lambda-builder` no longer owns SAM/IAM content (those belong to `aws-deployer`), that the 3 broken KB refs (`s3-handler.md`, `parquet-writer.md`, `lambda-execution-model.md`) were fixed, and that the escalation rules that route SAM/IAM work and data-job scaffolding to the correct owners are preserved.

## §1. SAM/IAM content removed from agent scope

The Capability 4 block, the SAM TEMPLATE section of the Quality Checklist, and any inline CloudFormation template must be gone.

```bash
# Capability 4 heading removed
! rg -n "^### Capability 4" .cursor/agents/cloud/lambda-builder.md
echo "PASS: Capability 4 heading removed"

# SAM TEMPLATE block in Quality Checklist removed
! rg -n "^SAM TEMPLATE$" .cursor/agents/cloud/lambda-builder.md
echo "PASS: SAM TEMPLATE checklist section removed"

# No CloudFormation / SAM YAML template inlined in the agent
! rg -n "AWSTemplateFormatVersion" .cursor/agents/cloud/lambda-builder.md
echo "PASS: CloudFormation/SAM template body removed"
```

Expected: every `rg` invocation exits non-zero; all three `PASS` lines print.

## §2. KB references point to existing files

The references the agent keeps must resolve on disk.

```bash
for ref in patterns/file-processing.md patterns/parquet-output.md concepts/lambda-handler.md; do
  test -f ".cursor/kb/aws/lambda/$ref" && echo "OK: $ref"
done
```

Expected: all three lines print `OK: <ref>`.

## §3. No orphan KB references remain

The three broken refs identified in the plan must not appear anywhere under `.cursor/agents/`.

```bash
! rg -n "patterns/s3-handler\.md|patterns/parquet-writer\.md|concepts/lambda-execution-model\.md" .cursor/agents/
echo "PASS: no orphan KB refs in agents/"
```

Expected: `rg` exits non-zero; `PASS` is printed.

## §4. Archetype routing preserved (S3-trigger stays, data-job escalates)

The "Two Lambda archetypes" section and the escalation rule that routes data-job Lambdas to `skill:etl-scaffolding` must be intact.

```bash
rg -n "^## Two Lambda archetypes" .cursor/agents/cloud/lambda-builder.md
rg -n "skill:etl-scaffolding" .cursor/agents/cloud/lambda-builder.md
```

Expected: at least one match for each (non-zero exit only if neither found).

## §5. `aws-deployer` escalation for SAM/IAM preserved

SAM templates and IAM policy changes must still route to `aws-deployer` via the existing escalation rules.

```bash
rg -n "aws-deployer" .cursor/agents/cloud/lambda-builder.md
rg -n "SAM template or IAM changes needed" .cursor/agents/cloud/lambda-builder.md
```

Expected: at least one match for each.

## §6. Extension Points no longer advertises SAM

The "Trigger type | Add SAM event pattern" row must be gone.

```bash
! rg -n "Trigger type \| Add SAM event pattern" .cursor/agents/cloud/lambda-builder.md
echo "PASS: SAM Extension Point removed"
```

Expected: `rg` exits non-zero; `PASS` is printed.

## §7. Frontmatter description reflects the single archetype

The agent description must clarify that infrastructure (SAM/IAM) is out of scope.

```bash
rg -n "Infrastructure.*(SAM|IAM).*out of scope|out of scope.*(SAM|IAM)" .cursor/agents/cloud/lambda-builder.md
```

Expected: at least one match.

## Gate — § Checklist de commit

Pre-commit gate for Wave B:

- [ ] §1 PASS (Capability 4 heading, SAM TEMPLATE checklist section, and `AWSTemplateFormatVersion` all absent)
- [ ] §2 all 3 surviving KB refs resolve on disk
- [ ] §3 PASS (no orphan refs `s3-handler` / `parquet-writer` / `lambda-execution-model` under `.cursor/agents/`)
- [ ] §4 "Two Lambda archetypes" section + `skill:etl-scaffolding` escalation preserved
- [ ] §5 `aws-deployer` escalation for SAM/IAM preserved
- [ ] §6 SAM Extension Point row removed
- [ ] §7 frontmatter marks infrastructure as out of scope

Only proceed to **Commit 2** (`refactor(agents): remove SAM/IAM from lambda-builder (Wave B)`) when every box is checked.
