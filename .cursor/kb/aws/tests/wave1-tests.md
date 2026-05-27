# Onda 1 — KB Tests

> **Scope**: verify the Wave 1 KB deliverables of the ETL Scaffolding refactor (see `.cursor/plans/refactor-etl-scaffolding_*.plan.md`).
> **Audience**: whoever reviews the Wave 1 commit.
> **How to run**: each check is a shell command (`rg` / `ls`) executable from the repo root. A check "passes" when its expected result matches. If `rg` is not installed, the equivalent `grep -rn` fallback shown at the end of each section works too.

## 1. File-structure checks

New and existing KB files expected after Wave 1:

```bash
# EMR sub-domain (new)
ls .cursor/kb/aws/emr/index.md
ls .cursor/kb/aws/emr/concepts/emr-serverless.md
ls .cursor/kb/aws/emr/concepts/spark-session-emr.md
ls .cursor/kb/aws/emr/patterns/emr-etl-decomposition.md
ls .cursor/kb/aws/emr/patterns/emr-deploy.md

# Cross-cutting runtime matrix (promoted)
ls .cursor/kb/aws/runtime-matrix.md

# Lambda additions
ls .cursor/kb/aws/lambda/patterns/data-job.md
ls .cursor/kb/aws/lambda/concepts/lambda-event-shape.md

# Existing files touched
ls .cursor/kb/aws/glue/concepts/python-shell.md
ls .cursor/kb/aws/glue/concepts/spark-configs.md
ls .cursor/kb/aws/glue/patterns/etl-pipeline.md
ls .cursor/kb/aws/index.md
ls .cursor/kb/_index.yaml
```

Expected: every `ls` returns the file (exit 0).

## 2. `_index.yaml` coherence

```bash
# EMR sub-domain registered
rg -n "^\s+emr:\s*$" .cursor/kb/_index.yaml
rg -n "emr/concepts/emr-serverless.md" .cursor/kb/_index.yaml
rg -n "emr/patterns/emr-etl-decomposition.md" .cursor/kb/_index.yaml

# Runtime matrix registered as reference
rg -n "runtime-matrix" .cursor/kb/_index.yaml

# Lambda additions registered
rg -n "lambda/patterns/data-job.md" .cursor/kb/_index.yaml
rg -n "lambda/concepts/lambda-event-shape.md" .cursor/kb/_index.yaml

# Version bumped
rg -n '^version: "1\.4"' .cursor/kb/_index.yaml
rg -n '^last_updated: "2026-04-22"' .cursor/kb/_index.yaml
```

Expected: every `rg` returns at least one hit.

`grep` fallback (if `rg` is unavailable):

```bash
grep -nE "^[[:space:]]+emr:[[:space:]]*$" .cursor/kb/_index.yaml
grep -n "emr/concepts/emr-serverless.md" .cursor/kb/_index.yaml
grep -n "emr/patterns/emr-etl-decomposition.md" .cursor/kb/_index.yaml
grep -n "runtime-matrix" .cursor/kb/_index.yaml
grep -n "lambda/patterns/data-job.md" .cursor/kb/_index.yaml
grep -n "lambda/concepts/lambda-event-shape.md" .cursor/kb/_index.yaml
grep -nE '^version: "1\.4"' .cursor/kb/_index.yaml
grep -nE '^last_updated: "2026-04-22"' .cursor/kb/_index.yaml
```

## 3. Purity — obsolete patterns purged from KB

The following strings **must not** appear as a prescribed pattern anywhere under `.cursor/kb/aws/` (excluding `.cursor/kb/aws/tests/`, which legitimately references the forbidden strings as test fixtures):

```bash
# Obsolete bucket pattern fragments (should be zero hits outside tests/)
rg -n -g '!tests/**' -- "-zone-\{env\}" .cursor/kb/aws/ || echo "OK: no -zone-{env} in kb/aws"
rg -n -g '!tests/**' -- "-zone\{suffix\}" .cursor/kb/aws/ || echo "OK: no -zone{suffix} in kb/aws"
rg -n -g '!tests/**' -- "raw-layer|silver-layer|gold-layer" .cursor/kb/aws/ || echo "OK: no medallion-layer bucket suffix in kb/aws"

# getResolvedOptions must only appear as an anti-pattern callout, not as a canonical example:
rg -n -g '!tests/**' "getResolvedOptions" .cursor/kb/aws/
```

Expected:

- First three: either zero hits or the `|| echo "OK:"` fallback fires.
- Last one: hits only in anti-pattern callouts / warnings (currently: `kb/aws/glue/concepts/python-shell.md` heading + anti-pattern blockquote, `kb/aws/glue/concepts/glue-context.md` warning blockquote, `kb/aws/emr/concepts/emr-serverless.md` "what EMR does not provide" list). There must be no code example that uses `getResolvedOptions` as the canonical CLI-parsing pattern.

> **Scope note**: `kb/medallion/patterns/layer-transitions.md` and `kb/lakehouse/iceberg/patterns/ddl-operations.md` still show the `layer_map` idiom; these KBs are **not** part of Wave 1 scope (they live in different domains). A follow-up wave may sync them with the canonical bucket pattern.

`grep` fallback (if `rg` is unavailable):

```bash
(grep -rnE --exclude-dir=tests -- "-zone-\{env\}" .cursor/kb/aws/ || echo "OK: no -zone-{env} in kb/aws")
(grep -rnE --exclude-dir=tests -- "-zone\{suffix\}" .cursor/kb/aws/ || echo "OK: no -zone{suffix} in kb/aws")
(grep -rnE --exclude-dir=tests -- "raw-layer|silver-layer|gold-layer" .cursor/kb/aws/ || echo "OK: no medallion-layer bucket suffix in kb/aws")
grep -rn --exclude-dir=tests "getResolvedOptions" .cursor/kb/aws/
```

## 4. Links inside `kb/aws/` are live

```bash
# Quick manual check: for each link mentioned in the new/edited files, the target exists.
# Use Glob or ls to spot-check:
ls .cursor/kb/platform-patterns/patterns/bucket-and-path-conventions.md
ls .cursor/kb/aws/glue/concepts/spark-configs.md
ls .cursor/kb/aws/glue/patterns/etl-pipeline.md
ls .cursor/kb/aws/lambda/concepts/lambda-handler.md
ls .cursor/kb/aws/lambda/patterns/file-processing.md
ls .cursor/kb/aws/lambda/patterns/powertools-logging.md
ls .cursor/kb/aws/glue/patterns/codebuild-deploy.md
```

Expected: all exist. If any fails, the corresponding link in the new Wave 1 files is stale.

## 5. Non-regression vs `kb/platform-patterns/`

`bucket-and-path-conventions.md` is now referenced from three more places; it must remain the single source of truth and its content must not have changed.

```bash
# Confirm the canonical-form section still exists verbatim
rg -n "m7-us-east-1-\{layer\}\{-hml\|\"\"}" .cursor/kb/platform-patterns/patterns/bucket-and-path-conventions.md
```

Expected: hit at the "Canonical Pattern" section of the file.

`grep` fallback (if `rg` is unavailable):

```bash
grep -nF 'm7-us-east-1-{layer}{-hml|""}' .cursor/kb/platform-patterns/patterns/bucket-and-path-conventions.md
```

## 6. Runtime matrix corrected

The legacy `skills/etl-scaffolding/references/runtime-matrix.md` had `m7-us-east-1-{layer}-zone{suffix}`. The promoted `kb/aws/runtime-matrix.md` must use the canonical form instead:

```bash
rg -n "m7-us-east-1-\{layer\}\{env_suffix\}" .cursor/kb/aws/runtime-matrix.md
rg -n -- "-zone\{suffix\}" .cursor/kb/aws/runtime-matrix.md || echo "OK: no -zone{suffix} in runtime-matrix"
```

Expected: first hits "Bucket pattern" section; second prints "OK:".

`grep` fallback (if `rg` is unavailable):

```bash
grep -nF 'm7-us-east-1-{layer}{env_suffix}' .cursor/kb/aws/runtime-matrix.md
grep -nE -- "-zone\{suffix\}" .cursor/kb/aws/runtime-matrix.md || echo "OK: no -zone{suffix} in runtime-matrix"
```

## 7. `aws/index.md` lists three sub-domains

```bash
rg -n "\| \[Lambda\]" .cursor/kb/aws/index.md
rg -n "\| \[Glue\]" .cursor/kb/aws/index.md
rg -n "\| \[EMR\]" .cursor/kb/aws/index.md
rg -n "runtime-matrix.md" .cursor/kb/aws/index.md
```

Expected: all four hit.

`grep` fallback (if `rg` is unavailable):

```bash
grep -nF "| [Lambda]" .cursor/kb/aws/index.md
grep -nF "| [Glue]" .cursor/kb/aws/index.md
grep -nF "| [EMR]" .cursor/kb/aws/index.md
grep -nF "runtime-matrix.md" .cursor/kb/aws/index.md
```

## 8. Size sanity (informational, not a gate)

KB limits from `_index.yaml`: concepts ≤150 lines, patterns ≤200. This is informational; minor overshoot is acceptable if the content is dense.

```bash
wc -l .cursor/kb/aws/emr/concepts/*.md .cursor/kb/aws/emr/patterns/*.md
wc -l .cursor/kb/aws/lambda/concepts/lambda-event-shape.md
wc -l .cursor/kb/aws/lambda/patterns/data-job.md
wc -l .cursor/kb/aws/glue/concepts/python-shell.md
wc -l .cursor/kb/aws/glue/patterns/etl-pipeline.md
wc -l .cursor/kb/aws/runtime-matrix.md
```

Expected: reasonable line counts — patterns around 150-200, concepts around 100-150, the runtime matrix (a `reference`, not bounded) can be larger.

## Sign-off

If all sections above pass, Wave 1 is ready to commit. If any purity check (section 3 or 6) fails, **do not commit** — the obsolete pattern is the whole point of this wave.
