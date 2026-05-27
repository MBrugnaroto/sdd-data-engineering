# Onda 5A — Link-rot cleanup Tests (Wave A)

> **Scope**: verify the Wave A deliverables of the Wave 5 consolidation plan (see `.cursor/plans/etl_scaffolding_consolidation_wave5_*.plan.md`).
> **Audience**: whoever reviews the Wave A commit (finishes residual P2.4 cleanup).
> **How to run**: each check is a shell command (`rg` / `ls` / `python3`) executable from the repo root. A check "passes" when its expected result matches.
> If `rg` (ripgrep) is not installed, substitute `grep -nE` (extended regex) in every block — the intent is the same.

This battery gates the Wave A commit. It confirms zero residual references to the KB files deleted in P2.4 (`sam-templates.md`, `iam-policies.md`, `sam-template.yaml`) anywhere under `.cursor/`, and that `_index.yaml` no longer registers them.

## §1. Link-rot — zero residual references

No file under `.cursor/` may mention the deleted KB artifacts by path or title. The Wave 5 test batteries themselves (`wave5*-tests.md`) legitimately mention the deleted names inside the regex strings, so they are excluded from the scan.

```bash
# Paths
! rg -n --glob '!**/wave5*-tests.md' "sam-templates\.md|iam-policies\.md|sam-template\.yaml" .cursor/
echo "PASS: no stale refs (paths)"

# Human-readable titles (catches Related/See-Also bullets)
! rg -n --glob '!**/wave5*-tests.md' "SAM Templates|IAM Policies" .cursor/
echo "PASS: no stale refs (titles)"
```

Expected: both `rg` invocations exit with a non-zero status (no matches); the two `PASS` lines are printed.

## §2. `_index.yaml` no longer registers the deleted entries

```bash
! rg -n "^\s*-\s*name:\s*(sam-templates|iam-policies|sam-template)\s*$" .cursor/kb/_index.yaml
echo "PASS: _index.yaml cleaned"
```

Expected: `rg` exits non-zero; `PASS` is printed.

## §3. `_index.yaml` is still valid YAML

```bash
python3 -c "import yaml; yaml.safe_load(open('.cursor/kb/_index.yaml'))" && echo "PASS: yaml OK"
```

Expected: `PASS: yaml OK`.

## §4. Lambda KB no longer cites the deleted files

```bash
! rg -n --glob '!**/wave5*-tests.md' "SAM Templates|IAM Policies|sam-template" .cursor/kb/aws/lambda/
echo "PASS: lambda KB clean"
```

Expected: `rg` exits non-zero; `PASS` is printed.

## §5. Deleted files stay deleted (paranoia)

```bash
! test -f .cursor/kb/aws/lambda/concepts/sam-templates.md
! test -f .cursor/kb/aws/lambda/concepts/iam-policies.md
! test -f .cursor/kb/aws/lambda/specs/sam-template.yaml
echo "PASS: deleted files stay deleted"
```

Expected: every `test -f` exits non-zero (file absent); `PASS` is printed.

## §6. Remaining Lambda concepts are intact

Sanity check: the surviving concept/pattern files must still exist and be referenced in `_index.yaml`.

```bash
for f in \
  .cursor/kb/aws/lambda/concepts/lambda-handler.md \
  .cursor/kb/aws/lambda/concepts/s3-triggers.md \
  .cursor/kb/aws/lambda/concepts/layers.md \
  .cursor/kb/aws/lambda/concepts/lambda-event-shape.md \
  .cursor/kb/aws/lambda/patterns/file-processing.md \
  .cursor/kb/aws/lambda/patterns/error-handling.md \
  .cursor/kb/aws/lambda/patterns/powertools-logging.md \
  .cursor/kb/aws/lambda/patterns/parquet-output.md \
  .cursor/kb/aws/lambda/patterns/data-job.md; do
  test -f "$f" && echo "OK: $f"
done
```

Expected: every line prints `OK: <path>`.

## Gate — § Checklist de commit

Pre-commit gate for Wave A:

- [ ] §1 PASS (no stale refs — paths + titles)
- [ ] §2 PASS (`_index.yaml` cleaned)
- [ ] §3 PASS (YAML parseable)
- [ ] §4 PASS (lambda KB clean)
- [ ] §5 PASS (deleted files absent)
- [ ] §6 all 9 surviving files reported `OK`

Only proceed to **Commit 1** (`chore(kb): finish P2.4 cleanup (Wave A)`) when every box is checked.
