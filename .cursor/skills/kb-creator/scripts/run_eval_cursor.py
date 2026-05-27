#!/usr/bin/env python3
"""Run trigger evaluation for a skill description against `cursor-agent`.

Adapted from `.cursor/skills/skill-creator/scripts/run_eval.py` (which targets
the Claude Code `claude -p` CLI). This variant targets `cursor-agent -p`.

Key differences vs the Claude Code variant:

1. Skill discovery: cursor-agent picks up skills from `.cursor/skills/` directly,
   so we do NOT create a temp command file. The skill must already exist on disk.
2. Trigger signal: we look for tool-use events whose tool name is `Skill` or
   `Read` and whose target contains the skill folder path (e.g. `kb-creator`).
3. Stream schema: cursor-agent's stream-json schema is not identical to Claude
   Code's. This script is defensive — it tries multiple plausible event shapes
   and falls back to substring matching on the raw line when needed.

Use `--dump-events` to dump the raw stream to disk for one query, so the
schema can be inspected and the detection tightened later.
"""

from __future__ import annotations

import argparse
import json
import os
import select
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path


def _parse_frontmatter_name(skill_md: Path) -> str:
    content = skill_md.read_text()
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{skill_md} missing opening frontmatter '---'")
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip().strip('"').strip("'")
    raise ValueError(f"{skill_md} missing 'name:' in frontmatter")


SKILL_TOOL_KEYS = (
    "readToolCall",
    "skillToolCall",
    "loadSkillToolCall",
    "loadSkill",
)


def _event_signals_skill_trigger(event: dict, skill_marker: str) -> bool | None:
    """Check whether a single cursor-agent stream event signals skill triggering.

    Returns True if a tool_call event is reading/loading the skill, False if
    the stream has ended without a trigger, None if inconclusive.

    cursor-agent stream-json shape (discovered empirically, 2026-04):
      - `system` (subtype=init)
      - `user` (message.content)
      - `assistant` (message.content with text blocks)
      - `tool_call` (subtype=started|completed, tool_call.<toolName>.args.<...>)
      - `result` (subtype=success|error)
    """
    t = event.get("type", "")

    if t == "tool_call" and event.get("subtype") == "started":
        tc = event.get("tool_call", {}) or {}
        for key in SKILL_TOOL_KEYS:
            if key in tc:
                payload_blob = json.dumps(tc[key])
                if skill_marker in payload_blob:
                    return True
        payload_blob = json.dumps(tc)
        if skill_marker in payload_blob:
            if any(k in tc for k in ("readToolCall", "skillToolCall", "loadSkillToolCall")):
                return True
        return None

    if t == "result":
        return False

    if t == "assistant":
        msg = event.get("message", {})
        for item in msg.get("content", []):
            if item.get("type") != "tool_use":
                continue
            tool_input = item.get("input", {}) or {}
            if skill_marker in json.dumps(tool_input):
                return True
        return None

    return None


ENV_VARS_TO_SCRUB = (
    "CURSOR_AGENT",
    "CURSOR_TRACE_ID",
    "CURSOR_EXTENSION_HOST_ROLE",
    "CURSOR_WORKSPACE_LABEL",
    "VSCODE_PROCESS_TITLE",
    "VSCODE_CODE_CACHE_PATH",
    "VSCODE_NLS_CONFIG",
    "GIO_LAUNCHED_DESKTOP_FILE",
)


def run_single_query(
    query: str,
    skill_marker: str,
    timeout: int,
    project_root: str,
    model: str | None = None,
    dump_path: str | None = None,
) -> bool:
    """Run a single query through `cursor-agent -p` and detect skill triggering.

    Scrubs CURSOR_AGENT and related VSCode env vars before spawning the
    subprocess — cursor-agent refuses to start (silently, no stderr) when it
    detects it's being nested inside another cursor-agent session.
    """
    cmd = [
        "cursor-agent",
        "-p", query,
        "--output-format", "stream-json",
        "--force",
    ]
    if model:
        cmd.extend(["--model", model])

    env = {k: v for k, v in os.environ.items() if k not in ENV_VARS_TO_SCRUB}

    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        cwd=project_root,
        env=env,
    )

    triggered = False
    start = time.time()
    buffer = ""
    dump_fh = open(dump_path, "w") if dump_path else None

    try:
        while time.time() - start < timeout:
            if process.poll() is not None:
                remaining = process.stdout.read()
                if remaining:
                    buffer += remaining.decode("utf-8", errors="replace")
                break

            ready, _, _ = select.select([process.stdout], [], [], 1.0)
            if not ready:
                continue

            chunk = os.read(process.stdout.fileno(), 8192)
            if not chunk:
                break
            buffer += chunk.decode("utf-8", errors="replace")

            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                if not line:
                    continue

                if dump_fh:
                    dump_fh.write(line + "\n")
                    dump_fh.flush()

                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    if skill_marker in line:
                        triggered = True
                    continue

                signal = _event_signals_skill_trigger(event, skill_marker)
                if signal is True:
                    triggered = True
                    if not dump_fh:
                        return True
                elif signal is False and not dump_fh:
                    return triggered
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        if dump_fh:
            dump_fh.close()

    return triggered


def run_eval(
    eval_set: list[dict],
    skill_marker: str,
    num_workers: int,
    timeout: int,
    project_root: Path,
    runs_per_query: int = 1,
    trigger_threshold: float = 0.5,
    model: str | None = None,
) -> dict:
    results = []

    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        future_to_info: dict = {}
        for item in eval_set:
            for run_idx in range(runs_per_query):
                future = executor.submit(
                    run_single_query,
                    item["query"],
                    skill_marker,
                    timeout,
                    str(project_root),
                    model,
                    None,
                )
                future_to_info[future] = (item, run_idx)

        query_triggers: dict[str, list[bool]] = {}
        query_items: dict[str, dict] = {}
        for future in as_completed(future_to_info):
            item, _ = future_to_info[future]
            q = item["query"]
            query_items[q] = item
            query_triggers.setdefault(q, [])
            try:
                query_triggers[q].append(future.result())
            except Exception as e:
                print(f"Warning: query failed: {e}", file=sys.stderr)
                query_triggers[q].append(False)

    for q, triggers in query_triggers.items():
        item = query_items[q]
        rate = sum(triggers) / len(triggers)
        should = item["should_trigger"]
        did_pass = rate >= trigger_threshold if should else rate < trigger_threshold
        results.append({
            "query": q,
            "should_trigger": should,
            "trigger_rate": rate,
            "triggers": sum(triggers),
            "runs": len(triggers),
            "pass": did_pass,
        })

    passed = sum(1 for r in results if r["pass"])
    return {
        "skill_marker": skill_marker,
        "results": results,
        "summary": {"total": len(results), "passed": passed, "failed": len(results) - passed},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run trigger eval against cursor-agent")
    parser.add_argument("--eval-set", required=True)
    parser.add_argument("--skill-path", required=True,
                        help="Path to the skill directory (must exist on disk so cursor-agent discovers it)")
    parser.add_argument("--num-workers", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=180,
                        help="Per-query timeout in seconds. Default 180 — cursor-agent skill invocations can take 30-60s each and the stream stays open until the session closes.")
    parser.add_argument("--runs-per-query", type=int, default=3)
    parser.add_argument("--trigger-threshold", type=float, default=0.5)
    parser.add_argument("--model", default="sonnet-4",
                        help="Model to use. Default 'sonnet-4'. Note: 'Composer 2 Fast' (cursor-agent default) does not reliably invoke skills — use sonnet-4 or gpt-5.")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--dump-events",
                        help="Run only the first query once, dump all raw stream events to this path, then exit. "
                             "Use for schema inspection before running the full eval.")
    args = parser.parse_args()

    skill_path = Path(args.skill_path).resolve()
    if not (skill_path / "SKILL.md").exists():
        print(f"Error: no SKILL.md at {skill_path}", file=sys.stderr)
        sys.exit(1)

    skill_name = _parse_frontmatter_name(skill_path / "SKILL.md")
    skill_marker = skill_path.name

    eval_set = json.loads(Path(args.eval_set).read_text())
    project_root = skill_path
    while project_root != project_root.parent:
        if (project_root / ".cursor").is_dir():
            break
        project_root = project_root.parent

    if args.verbose:
        print(f"Skill: {skill_name}", file=sys.stderr)
        print(f"Marker (substring matched in tool inputs): {skill_marker}", file=sys.stderr)
        print(f"Project root: {project_root}", file=sys.stderr)

    if args.dump_events:
        first = eval_set[0]
        if args.verbose:
            print(f"Dumping events for: {first['query'][:80]!r}", file=sys.stderr)
        triggered = run_single_query(
            query=first["query"],
            skill_marker=skill_marker,
            timeout=args.timeout,
            project_root=str(project_root),
            model=args.model,
            dump_path=args.dump_events,
        )
        print(f"Dump written to {args.dump_events}. Triggered (by current heuristic): {triggered}",
              file=sys.stderr)
        return

    output = run_eval(
        eval_set=eval_set,
        skill_marker=skill_marker,
        num_workers=args.num_workers,
        timeout=args.timeout,
        project_root=project_root,
        runs_per_query=args.runs_per_query,
        trigger_threshold=args.trigger_threshold,
        model=args.model,
    )

    if args.verbose:
        s = output["summary"]
        print(f"Results: {s['passed']}/{s['total']} passed", file=sys.stderr)
        for r in output["results"]:
            status = "PASS" if r["pass"] else "FAIL"
            print(f"  [{status}] rate={r['triggers']}/{r['runs']} expected={r['should_trigger']}: {r['query'][:70]}",
                  file=sys.stderr)

    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
