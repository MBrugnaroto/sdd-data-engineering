#!/usr/bin/env python3
"""
mcp_validate.py — Apply the KB Agreement Matrix to annotate confidence scores
for concepts/patterns/specs in a KB domain.

The actual MCP queries are performed by the calling agent (the skill flow,
Passo 5). This script is the *book-keeping* layer: given a table of observations
of the form (file, kb_has_pattern, mcp_answer), it applies the Agreement Matrix
described in `.cursor/kb/README.md` and produces a JSON/YAML file that can be
fed into `register_domain.py --scores-file`.

Agreement Matrix (from .cursor/kb/README.md):

                  | MCP AGREES      | MCP DISAGREES   | MCP SILENT
    KB HAS PATTERN | HIGH (0.95)     | CONFLICT (0.50) | MEDIUM (0.75)
    KB SILENT      | MCP-ONLY (0.85) | N/A             | LOW (0.50)

Two input modes are supported:

1. **Interactive (default)** — the script walks through every concept/pattern
   under the domain and asks the user, for each file, what the MCP response
   looked like. Useful during Passo 5 of the `kb-creator` skill flow.

2. **Batch** — the user supplies a JSON/YAML file with entries of the form
   `{ "concepts": { "<name>": { "kb": "has"|"silent", "mcp": "agrees"|"disagrees"|"silent" } } }`
   and the script produces the scores file directly (no prompts).

Usage:

    # Interactive mode (prompts for each file)
    python mcp_validate.py --domain platform \\
        --out .cursor/skills/kb-creator/out/platform-scores.json

    # Batch mode
    python mcp_validate.py --domain platform \\
        --observations observations.json \\
        --out .cursor/skills/kb-creator/out/platform-scores.json

Exit codes:
    0 = completed (check output file for CONFLICT entries!)
    1 = conflict detected and --fail-on-conflict was set
    2 = invocation error
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    sys.stderr.write("PyYAML is required. Install with `pip install pyyaml`.\n")
    sys.exit(2)


AGREEMENT_MATRIX: dict[tuple[str, str], tuple[str, float]] = {
    ("has", "agrees"): ("HIGH", 0.95),
    ("has", "disagrees"): ("CONFLICT", 0.50),
    ("has", "silent"): ("MEDIUM", 0.75),
    ("silent", "agrees"): ("MCP-ONLY", 0.85),
    ("silent", "disagrees"): ("INVALID", 0.0),  # nonsense: KB silent but MCP disagrees with what?
    ("silent", "silent"): ("LOW", 0.50),
}

VALID_KB = {"has", "silent"}
VALID_MCP = {"agrees", "disagrees", "silent"}


def score_observation(kb: str, mcp: str) -> tuple[str, float]:
    key = (kb.lower(), mcp.lower())
    if key[0] not in VALID_KB:
        raise ValueError(f"Invalid `kb` value: {kb!r} (expected one of {sorted(VALID_KB)})")
    if key[1] not in VALID_MCP:
        raise ValueError(f"Invalid `mcp` value: {mcp!r} (expected one of {sorted(VALID_MCP)})")
    label, score = AGREEMENT_MATRIX[key]
    if label == "INVALID":
        raise ValueError("Agreement Matrix: (KB silent, MCP disagrees) is not meaningful")
    return label, score


def discover_files(domain_root: Path) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {"concepts": [], "patterns": [], "specs": []}
    for section, suffix in (("concepts", ".md"), ("patterns", ".md"), ("specs", ".yaml")):
        folder = domain_root / section
        if folder.is_dir():
            out[section] = sorted(p.stem for p in folder.iterdir() if p.is_file() and p.suffix == suffix)
    return out


def interactive_prompt(name: str, section: str) -> tuple[str, str, str]:
    print(f"\n[{section}] {name}")
    while True:
        kb = input("  KB content (has/silent) [has]: ").strip().lower() or "has"
        if kb in VALID_KB:
            break
        print(f"    invalid — expected one of {sorted(VALID_KB)}")
    while True:
        mcp = input("  MCP says (agrees/disagrees/silent) [agrees]: ").strip().lower() or "agrees"
        if mcp in VALID_MCP:
            break
        print(f"    invalid — expected one of {sorted(VALID_MCP)}")
    note = input("  Note (optional, freeform): ").strip()
    return kb, mcp, note


def load_observations(path: Path) -> dict[str, dict[str, dict[str, str]]]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        data = yaml.safe_load(text) or {}
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError(f"Observations file must be a mapping: {path}")
    clean: dict[str, dict[str, dict[str, str]]] = {}
    for section in ("concepts", "patterns", "specs"):
        raw = data.get(section) or {}
        if not isinstance(raw, dict):
            raise ValueError(f"Observations: `{section}` must be a mapping")
        clean[section] = {}
        for name, obs in raw.items():
            if not isinstance(obs, dict):
                raise ValueError(f"Observations: {section}.{name} must be a mapping")
            clean[section][str(name)] = {
                "kb": str(obs.get("kb", "has")),
                "mcp": str(obs.get("mcp", "silent")),
                "note": str(obs.get("note", "")),
            }
    return clean


def build_report(
    domain: str,
    files: dict[str, list[str]],
    observations: dict[str, dict[str, dict[str, str]]],
) -> dict[str, Any]:
    """Returns a dict with top-level `concepts`/`patterns`/`specs` maps of name -> confidence,
    plus a sibling `details` block preserving labels, raw observations, and conflicts."""
    scores: dict[str, dict[str, float]] = {"concepts": {}, "patterns": {}, "specs": {}}
    details: dict[str, dict[str, dict[str, Any]]] = {"concepts": {}, "patterns": {}, "specs": {}}
    conflicts: list[str] = []

    for section, names in files.items():
        for name in names:
            obs = (observations.get(section) or {}).get(name)
            if obs is None:
                label, score = "LOW", 0.50
                kb, mcp, note = "silent", "silent", "no observation — defaulted"
            else:
                kb = obs["kb"]
                mcp = obs["mcp"]
                note = obs.get("note", "")
                label, score = score_observation(kb, mcp)
            scores[section][name] = score
            details[section][name] = {
                "label": label,
                "confidence": score,
                "kb": kb,
                "mcp": mcp,
                "note": note,
            }
            if label == "CONFLICT":
                conflicts.append(f"{section}/{name}")

    return {
        "domain": domain,
        "concepts": scores["concepts"],
        "patterns": scores["patterns"],
        "specs": scores["specs"],
        "details": details,
        "conflicts": conflicts,
    }


def write_output(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() in {".yaml", ".yml"}:
        path.write_text(yaml.safe_dump(report, sort_keys=False, allow_unicode=True), encoding="utf-8")
    else:
        path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--domain", required=True, help="Domain name (under --kb-root).")
    parser.add_argument("--kb-root", default=".cursor/kb", help="Root of the KB (default: .cursor/kb).")
    parser.add_argument("--observations", help="Path to a JSON/YAML file with observations (batch mode).")
    parser.add_argument("--out", required=True, help="Output scores file (JSON or YAML, by extension).")
    parser.add_argument(
        "--fail-on-conflict",
        action="store_true",
        help="Exit with code 1 if any file lands in the CONFLICT cell of the Agreement Matrix.",
    )
    args = parser.parse_args(argv)

    domain_root = Path(args.kb_root) / args.domain
    if not domain_root.is_dir():
        print(f"Domain directory not found: {domain_root}", file=sys.stderr)
        return 2

    files = discover_files(domain_root)
    if not any(files.values()):
        print(f"No concepts/patterns/specs found under {domain_root}", file=sys.stderr)
        return 2

    if args.observations:
        try:
            observations = load_observations(Path(args.observations))
        except (FileNotFoundError, ValueError, json.JSONDecodeError, yaml.YAMLError) as exc:
            print(f"[mcp-validate] error: {exc}", file=sys.stderr)
            return 2
    else:
        observations = {"concepts": {}, "patterns": {}, "specs": {}}
        print(f"Interactive MCP validation for domain `{args.domain}`.")
        print("For each file, describe the KB/MCP agreement. Press Ctrl-C to abort.\n")
        try:
            for section, names in files.items():
                for name in names:
                    kb, mcp, note = interactive_prompt(name, section)
                    observations[section][name] = {"kb": kb, "mcp": mcp, "note": note}
        except KeyboardInterrupt:
            print("\nAborted.", file=sys.stderr)
            return 2

    try:
        report = build_report(args.domain, files, observations)
    except ValueError as exc:
        print(f"[mcp-validate] error: {exc}", file=sys.stderr)
        return 2

    out_path = Path(args.out)
    write_output(out_path, report)

    print(f"[mcp-validate] wrote scores to {out_path}")
    if report["conflicts"]:
        print(
            f"[mcp-validate] CONFLICTS detected ({len(report['conflicts'])}): "
            + ", ".join(report["conflicts"]),
            file=sys.stderr,
        )
        if args.fail_on_conflict:
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
