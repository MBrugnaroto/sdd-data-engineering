#!/usr/bin/env python3
"""Improve a skill description based on eval results (cursor-agent variant).

Adapted from `.cursor/skills/skill-creator/scripts/improve_description.py`
(which targets the Claude Code `claude -p` CLI). This variant targets
`cursor-agent -p` — the only CLI available on the target workstation.

Key differences vs the Claude Code variant:

1. Subprocess: spawns `cursor-agent -p --output-format text` with --force to
   skip interactive permission prompts.
2. Env scrub: removes `CURSOR_AGENT` / `VSCODE_*` before spawn, mirroring the
   pattern in `run_eval_cursor.py`. Without this, cursor-agent silently
   refuses to start when nested inside another cursor-agent session.
3. Eval results format: accepts either the `run_eval.py` schema (with
   top-level `description`) OR the `run_eval_cursor.py` schema (which omits
   `description`). When missing, the current description is parsed directly
   from the skill's SKILL.md frontmatter.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
_SKILL_CREATOR_SCRIPTS = _THIS_DIR.parent.parent / "skill-creator" / "scripts"
sys.path.insert(0, str(_SKILL_CREATOR_SCRIPTS))

from utils import parse_skill_md  # type: ignore  # noqa: E402


ENV_VARS_TO_SCRUB = (
    "CURSOR_AGENT",
    "CURSOR_TRACE_ID",
    "CURSOR_EXTENSION_HOST_ROLE",
    "CURSOR_WORKSPACE_LABEL",
    "VSCODE_PROCESS_TITLE",
    "VSCODE_CODE_CACHE_PATH",
    "VSCODE_NLS_CONFIG",
    "GIO_LAUNCHED_DESKTOP_FILE",
    "CLAUDECODE",
)


def _call_cursor_agent(prompt: str, model: str | None, timeout: int = 600) -> str:
    """Run `cursor-agent -p` with the prompt on stdin and return the text response.

    cursor-agent accepts the prompt as the positional `prompt` arg, not stdin.
    We pass it via argv but wrap in a here-doc-style string through Python's
    subprocess list form (no shell interpretation needed).
    """
    cmd = ["cursor-agent", "-p", prompt, "--output-format", "text", "--force"]
    if model:
        cmd.extend(["--model", model])

    env = {k: v for k, v in os.environ.items() if k not in ENV_VARS_TO_SCRUB}

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        env=env,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"cursor-agent -p exited {result.returncode}\nstderr: {result.stderr}"
        )
    return result.stdout


def improve_description(
    skill_name: str,
    skill_content: str,
    current_description: str,
    eval_results: dict,
    history: list[dict],
    model: str | None,
    test_results: dict | None = None,
    log_dir: Path | None = None,
    iteration: int | None = None,
) -> str:
    """Call cursor-agent to improve the description based on eval results."""
    failed_triggers = [
        r for r in eval_results["results"]
        if r["should_trigger"] and not r["pass"]
    ]
    false_triggers = [
        r for r in eval_results["results"]
        if not r["should_trigger"] and not r["pass"]
    ]

    train_score = f"{eval_results['summary']['passed']}/{eval_results['summary']['total']}"
    if test_results:
        test_score = f"{test_results['summary']['passed']}/{test_results['summary']['total']}"
        scores_summary = f"Train: {train_score}, Test: {test_score}"
    else:
        scores_summary = f"Train: {train_score}"

    prompt = f"""You are optimizing a skill description for a Cursor skill called "{skill_name}". A "skill" is sort of like a prompt, but with progressive disclosure -- there's a title and description that the agent sees when deciding whether to use the skill, and then if it does use the skill, it reads the .md file which has lots more details and potentially links to other resources in the skill folder like helper files and scripts and additional documentation or examples.

The description appears in the agent's "available_skills" list. When a user sends a query, the agent decides whether to invoke the skill based solely on the title and on this description. Your goal is to write a description that triggers for relevant queries, and doesn't trigger for irrelevant ones.

Here's the current description:
<current_description>
"{current_description}"
</current_description>

Current scores ({scores_summary}):
<scores_summary>
"""
    if failed_triggers:
        prompt += "FAILED TO TRIGGER (should have triggered but didn't):\n"
        for r in failed_triggers:
            prompt += f'  - "{r["query"]}" (triggered {r["triggers"]}/{r["runs"]} times)\n'
        prompt += "\n"

    if false_triggers:
        prompt += "FALSE TRIGGERS (triggered but shouldn't have):\n"
        for r in false_triggers:
            prompt += f'  - "{r["query"]}" (triggered {r["triggers"]}/{r["runs"]} times)\n'
        prompt += "\n"

    if not failed_triggers and not false_triggers:
        prompt += "ALL PASSING — current description already meets every eval case. Your job is to explore whether a structurally different phrasing could keep 100% while being shorter, more distinctive against sibling skills (like `skill-creator`), or clearer about the KB-vs-skill boundary.\n\n"

    if history:
        prompt += "PREVIOUS ATTEMPTS (do NOT repeat these — try something structurally different):\n\n"
        for h in history:
            train_s = f"{h.get('train_passed', h.get('passed', 0))}/{h.get('train_total', h.get('total', 0))}"
            test_s = f"{h.get('test_passed', '?')}/{h.get('test_total', '?')}" if h.get('test_passed') is not None else None
            score_str = f"train={train_s}" + (f", test={test_s}" if test_s else "")
            prompt += f'<attempt {score_str}>\n'
            prompt += f'Description: "{h["description"]}"\n'
            if "results" in h:
                prompt += "Train results:\n"
                for r in h["results"]:
                    status = "PASS" if r["pass"] else "FAIL"
                    prompt += f'  [{status}] "{r["query"][:80]}" (triggered {r["triggers"]}/{r["runs"]})\n'
            if h.get("note"):
                prompt += f'Note: {h["note"]}\n'
            prompt += "</attempt>\n\n"

    prompt += f"""</scores_summary>

Skill content (for context on what the skill does):
<skill_content>
{skill_content}
</skill_content>

Based on the failures (or, if all passing, based on risk of regression on out-of-distribution queries and on boundary clarity vs `skill-creator`), write a new and improved description that is more likely to trigger correctly. When I say "based on the failures", it's a bit of a tricky line to walk because we don't want to overfit to the specific cases you're seeing. So what I DON'T want you to do is produce an ever-expanding list of specific queries that this skill should or shouldn't trigger for. Instead, try to generalize from the failures to broader categories of user intent and situations where this skill would be useful or not useful. The reason for this is twofold:

1. Avoid overfitting
2. The list might get loooong and it's injected into ALL queries and there might be a lot of skills, so we don't want to blow too much space on any given description.

Concretely, your description should not be more than about 100-200 words, even if that comes at the cost of accuracy. There is a hard limit of 1024 characters — descriptions over that will be truncated, so stay comfortably under it.

Here are some tips that we've found to work well in writing these descriptions:
- The skill should be phrased in the imperative -- "Use this skill for" rather than "this skill does"
- The skill description should focus on the user's intent, what they are trying to achieve, vs. the implementation details of how the skill works.
- The description competes with other skills for attention — make it distinctive and immediately recognizable.
- For `kb-creator` specifically: the description MUST keep a clear anti-trigger rule against artifact-generation intents (those belong to `skill-creator` or `etl-scaffolding`/`data-contracts-builder`).
- The description is written in PT-BR to match the rest of the local platform skills — keep it PT-BR.
- If you're getting lots of failures after repeated attempts, change things up. Try different sentence structures or wordings.

I'd encourage you to be creative and mix up the style in different iterations since you'll have multiple opportunities to try different approaches and we'll just grab the highest-scoring one at the end.

Please respond with only the new description text in <new_description> tags, nothing else."""

    text = _call_cursor_agent(prompt, model)

    match = re.search(r"<new_description>(.*?)</new_description>", text, re.DOTALL)
    description = match.group(1).strip().strip('"') if match else text.strip().strip('"')

    transcript: dict = {
        "iteration": iteration,
        "prompt": prompt,
        "response": text,
        "parsed_description": description,
        "char_count": len(description),
        "over_limit": len(description) > 1024,
    }

    if len(description) > 1024:
        shorten_prompt = (
            f"{prompt}\n\n"
            f"---\n\n"
            f"A previous attempt produced this description, which at "
            f"{len(description)} characters is over the 1024-character hard limit:\n\n"
            f'"{description}"\n\n'
            f"Rewrite it to be under 1024 characters while keeping the most "
            f"important trigger words and intent coverage. Respond with only "
            f"the new description in <new_description> tags."
        )
        shorten_text = _call_cursor_agent(shorten_prompt, model)
        match = re.search(r"<new_description>(.*?)</new_description>", shorten_text, re.DOTALL)
        shortened = match.group(1).strip().strip('"') if match else shorten_text.strip().strip('"')

        transcript["rewrite_prompt"] = shorten_prompt
        transcript["rewrite_response"] = shorten_text
        transcript["rewrite_description"] = shortened
        transcript["rewrite_char_count"] = len(shortened)
        description = shortened

    transcript["final_description"] = description

    if log_dir:
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / f"improve_iter_{iteration or 'unknown'}.json"
        log_file.write_text(json.dumps(transcript, indent=2, ensure_ascii=False))

    return description


def main() -> None:
    parser = argparse.ArgumentParser(description="Improve a skill description based on eval results (cursor-agent variant)")
    parser.add_argument("--eval-results", required=True, help="Path to eval results JSON (from run_eval_cursor.py or run_eval.py)")
    parser.add_argument("--skill-path", required=True, help="Path to skill directory")
    parser.add_argument("--history", default=None, help="Path to history JSON (previous attempts)")
    parser.add_argument("--model", default="sonnet-4", help="Model for improvement. Default sonnet-4.")
    parser.add_argument("--log-dir", default=None, help="Directory to write full prompt/response transcript JSON")
    parser.add_argument("--verbose", action="store_true", help="Print progress to stderr")
    args = parser.parse_args()

    skill_path = Path(args.skill_path).resolve()
    if not (skill_path / "SKILL.md").exists():
        print(f"Error: No SKILL.md found at {skill_path}", file=sys.stderr)
        sys.exit(1)

    eval_results = json.loads(Path(args.eval_results).read_text())
    history = []
    if args.history:
        history = json.loads(Path(args.history).read_text())

    name, current_description_from_md, content = parse_skill_md(skill_path)
    current_description = eval_results.get("description") or current_description_from_md

    if args.verbose:
        print(f"Skill: {name}", file=sys.stderr)
        print(f"Current description ({len(current_description)} chars):", file=sys.stderr)
        print(f"  {current_description[:200]}{'…' if len(current_description) > 200 else ''}", file=sys.stderr)
        print(f"Score: {eval_results['summary']['passed']}/{eval_results['summary']['total']}", file=sys.stderr)

    log_dir = Path(args.log_dir) if args.log_dir else None

    new_description = improve_description(
        skill_name=name,
        skill_content=content,
        current_description=current_description,
        eval_results=eval_results,
        history=history,
        model=args.model,
        log_dir=log_dir,
        iteration=len(history) + 1,
    )

    if args.verbose:
        print(f"\nImproved description ({len(new_description)} chars):", file=sys.stderr)
        print(f"  {new_description[:300]}{'…' if len(new_description) > 300 else ''}", file=sys.stderr)

    output = {
        "description": new_description,
        "history": history + [{
            "description": current_description,
            "passed": eval_results["summary"]["passed"],
            "failed": eval_results["summary"]["failed"],
            "total": eval_results["summary"]["total"],
            "results": eval_results["results"],
        }],
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
