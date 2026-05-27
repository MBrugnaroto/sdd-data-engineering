#!/usr/bin/env python3
"""Build a `generate_review.py`-compatible workspace from kb-creator eval results.

The `skill-creator/eval-viewer/generate_review.py` expects a workspace layout:

    workspace/
      <run_id>/
        eval_metadata.json   (prompt, eval_id)
        outputs/
          <file>.md / .json  (files the reviewer inspects)

Our kb-creator eval driver (`run_eval_cursor.py`) produces a flat aggregate JSON
with per-query trigger rates. This script fuses that JSON with the rich metadata
from `evals.json` (expected_behavior, name) + `trigger-eval.json` (should_trigger)
so the viewer can render a per-run review page for human sign-off.

Usage:
    python3 build_review_workspace.py \
        --results .cursor/skills/kb-creator/evals/results/run-2026-04-20-cursor-improved.json \
        --evals   .cursor/skills/kb-creator/evals/evals.json \
        --out     .cursor/skills/kb-creator/evals/review-workspace
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


def build_run_dir(
    out_root: Path,
    eval_id: int,
    name: str,
    prompt: str,
    should_trigger: bool,
    observed: dict,
    expected_behavior: str,
) -> Path:
    run_dir = out_root / f"{eval_id:02d}-{name}"
    run_dir.mkdir(parents=True, exist_ok=True)

    (run_dir / "eval_metadata.json").write_text(
        json.dumps(
            {
                "eval_id": eval_id,
                "name": name,
                "prompt": prompt,
                "should_trigger": should_trigger,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )

    outputs = run_dir / "outputs"
    outputs.mkdir(exist_ok=True)

    trigger_rate = observed.get("trigger_rate", 0.0)
    triggers = observed.get("triggers", 0)
    runs = observed.get("runs", 0)
    pass_ = observed.get("pass", False)

    summary_md = [
        f"# Eval #{eval_id}: {name}",
        "",
        f"**Expected trigger:** `{should_trigger}`",
        f"**Observed triggers:** {triggers}/{runs} (rate {trigger_rate:.2f})",
        f"**Pass:** {'PASS' if pass_ else 'FAIL'}",
        "",
        "## Prompt",
        "",
        "```",
        prompt,
        "```",
        "",
        "## Expected behavior",
        "",
        expected_behavior or "_(not specified)_",
        "",
        "## Review checklist",
        "",
        "- [ ] Triggering decision is correct (matches `should_trigger`).",
        "- [ ] When triggered, the internal flow (Passo 0 → 7) is followed.",
        "- [ ] Scope check (Passo 2) produces the outcome described in `Expected behavior`.",
        "- [ ] No regression vs previous iteration.",
    ]
    (outputs / "summary.md").write_text("\n".join(summary_md) + "\n")

    (outputs / "observed.json").write_text(
        json.dumps(observed, indent=2, ensure_ascii=False) + "\n"
    )

    grading = {
        "pass": pass_,
        "trigger_rate": trigger_rate,
        "triggers": triggers,
        "runs": runs,
        "should_trigger": should_trigger,
    }
    (run_dir / "grading.json").write_text(
        json.dumps(grading, indent=2, ensure_ascii=False) + "\n"
    )

    return run_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--evals", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Wipe the output dir before building (keeps feedback.json).",
    )
    args = parser.parse_args()

    results = json.loads(args.results.read_text())
    evals_meta = json.loads(args.evals.read_text())

    meta_by_prompt = {e["prompt"]: e for e in evals_meta.get("evals", [])}

    if args.clean and args.out.exists():
        feedback = args.out / "feedback.json"
        saved = feedback.read_text() if feedback.exists() else None
        shutil.rmtree(args.out)
        args.out.mkdir(parents=True)
        if saved is not None:
            feedback.write_text(saved)
    else:
        args.out.mkdir(parents=True, exist_ok=True)

    for observed in results.get("results", []):
        prompt = observed["query"]
        meta = meta_by_prompt.get(prompt)
        if not meta:
            print(f"WARN: no evals.json entry for prompt: {prompt[:60]}...")
            continue
        build_run_dir(
            out_root=args.out,
            eval_id=meta["id"],
            name=meta["name"],
            prompt=prompt,
            should_trigger=observed["should_trigger"],
            observed=observed,
            expected_behavior=meta.get("expected_behavior", ""),
        )

    summary = results.get("summary", {})
    benchmark = {
        "skill": results.get("skill_marker", "kb-creator"),
        "source_run": str(args.results.name),
        "summary": summary,
        "per_query": [
            {
                "query": r["query"][:120],
                "should_trigger": r["should_trigger"],
                "trigger_rate": r["trigger_rate"],
                "pass": r["pass"],
            }
            for r in results.get("results", [])
        ],
    }
    (args.out / "benchmark.json").write_text(
        json.dumps(benchmark, indent=2, ensure_ascii=False) + "\n"
    )

    print(f"Built {len(results.get('results', []))} runs in {args.out}")


if __name__ == "__main__":
    main()
