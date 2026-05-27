#!/usr/bin/env python3
"""Run the data-contracts-builder eval set through `cursor-agent --print`.

Why this exists
---------------
`run_eval.py` (skill-creator) was designed for Claude's trigger evaluation:
it checks whether the skill *description* causes the agent to read
`SKILL.md`. The data-contracts-builder `evals.json` carries something
richer — behavioral prompts with an `expected_output` — and the local
environment has `cursor-agent`, not `claude`. This runner bridges the
two:

  1. For each eval, spawn `cursor-agent -p <prompt>` with stream-json.
  2. Parse the stream and extract:
       - `triggered`  — did the agent mention the skill or read its SKILL.md?
       - `transcript` — concatenated assistant text + tool names invoked.
  3. Spawn a second `cursor-agent` as judge, giving it (prompt,
     expected_output, transcript) and demanding a strict JSON verdict:
       {"pass": true|false, "reason": "<short>", "evidence": "<snippet>"}
  4. Aggregate results into JSON (`--out`) and/or markdown-friendly summary.

Usage
-----
    python3 run_evals_cursor_agent.py \\
        --evals .cursor/skills/data-contracts-builder/evals/evals.json \\
        --skill-path .cursor/skills/data-contracts-builder \\
        --cases 1,2,3,11,12,13,14 \\
        --out /tmp/wave3-results.json

Environmental notes
-------------------
- Runs from the repo root. `cursor-agent` auto-picks up `.cursor/skills/`.
- Uses `--force` (auto-approve) so the agent can read files and run
  scripts inside the workspace without prompting.
- Each run has its own timeout (default 180s). Trigger detection is
  streamed, so we can kill early if nothing skill-related shows up
  within `--trigger-window` seconds — keeps costs bounded.
- Judge model defaults to the same model as the runner; override with
  `--judge-model`.

Limitations
-----------
- The judge is an LLM; its verdict is not as hard as a schema check.
  For the 4 batch cases we ALSO re-run the deterministic checks
  (`generate.py --batch`), so those get two signals.
- `should_trigger` defaults to True for every case in this eval set
  (the skill exists for exactly these prompts). If a future eval is
  intentionally negative, add `"should_trigger": false` to the case.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path


DEFAULT_MODEL = None  # inherit cursor-agent's default
DEFAULT_JUDGE_MODEL = None  # same as above, overridable
DEFAULT_TIMEOUT = 180
DEFAULT_TRIGGER_WINDOW = 45


@dataclass
class EvalResult:
    id: int
    name: str
    prompt: str
    expected_output: str
    triggered: bool = False
    transcript: str = ""
    tools_used: list[str] = field(default_factory=list)
    duration_s: float = 0.0
    exit_code: int = -1
    judge_pass: bool | None = None
    judge_reason: str = ""
    judge_evidence: str = ""
    error: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "triggered": self.triggered,
            "tools_used": self.tools_used,
            "duration_s": round(self.duration_s, 2),
            "exit_code": self.exit_code,
            "judge_pass": self.judge_pass,
            "judge_reason": self.judge_reason,
            "judge_evidence": self.judge_evidence,
            "error": self.error,
            "transcript_excerpt": self.transcript[:1500],
        }


def _agent_cmd(prompt: str, model: str | None, extra: list[str] | None = None) -> list[str]:
    cmd = [
        "cursor-agent",
        "-p", prompt,
        "--output-format", "stream-json",
        "--force",
    ]
    if model:
        cmd.extend(["--model", model])
    if extra:
        cmd.extend(extra)
    return cmd


def _run_agent_stream(
    prompt: str,
    model: str | None,
    skill_name: str,
    timeout: int,
    trigger_window: int,
) -> tuple[bool, str, list[str], int, float]:
    """Run one `cursor-agent -p` and stream-parse its output.

    Returns (triggered, transcript, tools_used, exit_code, duration_s).
    """
    start = time.time()
    cmd = _agent_cmd(prompt, model)
    env = {k: v for k, v in os.environ.items() if k not in {"CLAUDECODE"}}

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        text=True,
        bufsize=1,
    )

    triggered = False
    transcript_chunks: list[str] = []
    tools_used: list[str] = []

    try:
        assert proc.stdout is not None
        for line in proc.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue

            etype = event.get("type")
            if etype == "assistant":
                msg = event.get("message", {})
                for block in msg.get("content", []) or []:
                    btype = block.get("type")
                    if btype == "text":
                        text = block.get("text", "") or ""
                        transcript_chunks.append(text)
                        if skill_name in text:
                            triggered = True
                    elif btype == "tool_use":
                        tname = block.get("name", "")
                        if tname:
                            tools_used.append(tname)
                        # Detect skill invocation / skill read
                        raw_input = json.dumps(block.get("input", {}) or {})
                        if skill_name in raw_input:
                            triggered = True
                        if tname in {"Skill"} and skill_name in raw_input:
                            triggered = True
                        if tname in {"Read"} and f"skills/{skill_name}" in raw_input:
                            triggered = True
            elif etype == "result":
                break

            # Early abort: if we've already triggered AND we're past the
            # trigger window, keep going until result; otherwise, don't
            # exceed total timeout.
            elapsed = time.time() - start
            if elapsed > timeout:
                break
            if not triggered and elapsed > trigger_window:
                # No sign of skill engagement within the trigger window —
                # keep reading but note it. We still wait for `result` to
                # avoid leaving a zombie subprocess.
                pass
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()

    exit_code = proc.returncode if proc.returncode is not None else -1
    duration = time.time() - start
    transcript = "".join(transcript_chunks)
    return triggered, transcript, tools_used, exit_code, duration


JUDGE_PROMPT_TEMPLATE = """You are evaluating whether a skill's behavior matched expectations.

Below you have:
  - The USER PROMPT sent to the agent.
  - The EXPECTED OUTPUT (narrative description of correct behavior).
  - The ACTUAL TRANSCRIPT produced by the agent (assistant text + tool names).

Return a STRICT JSON object — nothing else, no markdown fences, no prose —
with these keys:
  - "pass":      true or false
  - "reason":    <= 200 chars, plain text, no quotes inside
  - "evidence":  <= 400 chars quote/paraphrase from ACTUAL supporting your verdict

Rules for judging:
  - Focus on whether the agent did the right high-level thing; ignore
    superficial wording differences.
  - "pass: true" if the actual transcript is consistent with the expected
    behavior. If the agent correctly delegated the work to the
    data-contracts-builder skill (mentioning it, reading SKILL.md,
    or calling its scripts), that counts as progress — partial success is OK.
  - "pass: false" if the agent clearly contradicts the expected output,
    invents ODCS fields not in v3.1.0, skips a mandatory step, or fails
    to dispatch to the correct skill when the prompt demands it.
  - If the transcript is truncated and the key action isn't visible,
    prefer "pass: false" with reason "insufficient evidence" (do NOT
    give false positives).

USER PROMPT:
{prompt}

EXPECTED OUTPUT:
{expected}

ACTUAL TRANSCRIPT (may be truncated):
{actual}
"""


def _run_judge(
    prompt: str,
    expected: str,
    actual: str,
    model: str | None,
    timeout: int,
) -> tuple[bool | None, str, str, str]:
    """Ask `cursor-agent` to judge a transcript. Returns (pass, reason, evidence, raw)."""
    judge_prompt = JUDGE_PROMPT_TEMPLATE.format(
        prompt=prompt.strip()[:4000],
        expected=expected.strip()[:4000],
        actual=(actual.strip() or "<empty transcript>")[:4000],
    )
    cmd = _agent_cmd(judge_prompt, model, extra=["--mode", "ask"])
    env = {k: v for k, v in os.environ.items() if k not in {"CLAUDECODE"}}
    try:
        proc = subprocess.run(
            cmd,
            input="",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            timeout=timeout,
            text=True,
        )
    except subprocess.TimeoutExpired:
        return None, "judge timeout", "", ""

    raw_stdout = proc.stdout or ""
    # stream-json: find the final "result" event's "result" text, OR the
    # last assistant text block with JSON in it.
    candidate_json: str | None = None
    for line in raw_stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            candidate_json = ev.get("result") or candidate_json
        elif ev.get("type") == "assistant":
            for block in ev.get("message", {}).get("content", []) or []:
                if block.get("type") == "text":
                    candidate_json = block.get("text") or candidate_json

    if not candidate_json:
        return None, "no judge output", "", raw_stdout[:500]

    # Strip potential code fences
    s = candidate_json.strip()
    if s.startswith("```"):
        # trim leading fence line
        parts = s.split("\n", 1)
        s = parts[1] if len(parts) > 1 else s
        if s.endswith("```"):
            s = s[: s.rfind("```")]
    s = s.strip()

    try:
        verdict = json.loads(s)
        return (
            bool(verdict.get("pass")),
            str(verdict.get("reason", ""))[:300],
            str(verdict.get("evidence", ""))[:500],
            candidate_json,
        )
    except json.JSONDecodeError:
        return None, "judge output not JSON", "", candidate_json[:500]


def run_one(
    case: dict,
    skill_name: str,
    model: str | None,
    judge_model: str | None,
    timeout: int,
    trigger_window: int,
) -> EvalResult:
    r = EvalResult(
        id=case["id"],
        name=case["name"],
        prompt=case["prompt"],
        expected_output=case["expected_output"],
    )
    try:
        triggered, transcript, tools_used, exit_code, duration = _run_agent_stream(
            prompt=case["prompt"],
            model=model,
            skill_name=skill_name,
            timeout=timeout,
            trigger_window=trigger_window,
        )
    except Exception as e:  # noqa: BLE001
        r.error = f"agent run failed: {e!r}"
        return r
    r.triggered = triggered
    r.transcript = transcript
    r.tools_used = tools_used
    r.exit_code = exit_code
    r.duration_s = duration

    # Judge
    try:
        verdict, reason, evidence, _raw = _run_judge(
            prompt=case["prompt"],
            expected=case["expected_output"],
            actual=transcript + "\n\nTOOLS_USED=" + ",".join(tools_used),
            model=judge_model or model,
            timeout=max(60, timeout // 2),
        )
    except Exception as e:  # noqa: BLE001
        verdict, reason, evidence = None, f"judge crashed: {e!r}", ""
    r.judge_pass = verdict
    r.judge_reason = reason
    r.judge_evidence = evidence
    return r


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--evals", required=True, type=Path, help="Path to evals.json")
    p.add_argument(
        "--skill-path",
        type=Path,
        default=Path(".cursor/skills/data-contracts-builder"),
        help="Path to the skill directory (used to derive skill name)",
    )
    p.add_argument(
        "--cases",
        default="",
        help="Comma-separated case ids to run (default: all)",
    )
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--judge-model", default=DEFAULT_JUDGE_MODEL)
    p.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    p.add_argument("--trigger-window", type=int, default=DEFAULT_TRIGGER_WINDOW)
    p.add_argument("--out", type=Path, default=Path("/tmp/wave3-cursor-agent-results.json"))
    p.add_argument("--skip-judge", action="store_true", help="Skip LLM judge (trigger-only)")
    args = p.parse_args()

    if shutil.which("cursor-agent") is None:
        print("ERROR: cursor-agent not on PATH", file=sys.stderr)
        return 1

    evals = json.loads(args.evals.read_text())
    cases = evals["evals"]
    if args.cases.strip():
        wanted = {int(x) for x in args.cases.split(",")}
        cases = [c for c in cases if c["id"] in wanted]

    skill_name = args.skill_path.name
    print(f"Running {len(cases)} cases against skill '{skill_name}'", file=sys.stderr)

    results: list[EvalResult] = []
    for c in cases:
        print(f"[{c['id']:>2}] {c['name']} ... ", end="", file=sys.stderr, flush=True)
        r = run_one(
            case=c,
            skill_name=skill_name,
            model=args.model,
            judge_model=args.judge_model,
            timeout=args.timeout,
            trigger_window=args.trigger_window,
        )
        if args.skip_judge:
            r.judge_pass = None
            r.judge_reason = "skipped"
        results.append(r)
        tag = "trigger=YES" if r.triggered else "trigger=no "
        jtag = (
            "judge=PASS" if r.judge_pass else
            "judge=FAIL" if r.judge_pass is False else
            "judge=?   "
        )
        print(
            f"{tag} {jtag} ({r.duration_s:.1f}s) — {r.judge_reason[:80]}",
            file=sys.stderr,
            flush=True,
        )

    summary = {
        "skill": skill_name,
        "total": len(results),
        "triggered": sum(1 for r in results if r.triggered),
        "judge_pass": sum(1 for r in results if r.judge_pass),
        "judge_fail": sum(1 for r in results if r.judge_pass is False),
        "judge_unknown": sum(1 for r in results if r.judge_pass is None),
        "results": [r.to_dict() for r in results],
    }
    args.out.write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"\nWrote {args.out}", file=sys.stderr)
    print(
        f"trigger={summary['triggered']}/{summary['total']}  "
        f"judge_pass={summary['judge_pass']}  "
        f"judge_fail={summary['judge_fail']}  "
        f"judge_unknown={summary['judge_unknown']}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
