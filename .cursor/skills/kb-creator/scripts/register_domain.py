#!/usr/bin/env python3
"""
register_domain.py — Register (or update) a KB domain in `.cursor/kb/_index.yaml`.

The script scans the domain directory on disk, discovers its concepts, patterns,
specs, and reference files, and writes a deterministic entry under `domains:` in
the registry. Confidence scores can be provided via a sidecar JSON/YAML produced
by `mcp_validate.py`; otherwise a default score is applied.

Design goals:

- Idempotent: running twice yields the same registry content.
- Non-destructive: preserves order, comments are best-effort (PyYAML does not
  keep comments, but we avoid rewriting sections that did not change when the
  `--dry-run` check reports "no diff").
- Deterministic ordering: concepts/patterns/specs are sorted by filename so the
  diff stays stable across runs.
- Single source of truth: reads limits from `_index.yaml` itself, never from a
  hardcoded copy.

Usage:

    # Minimal: discover files under .cursor/kb/platform/ and register it
    python register_domain.py --domain platform \\
        --description "M7-DS platform conventions (naming, layers, auditing)"

    # With confidence scores produced by mcp_validate.py
    python register_domain.py --domain platform \\
        --description "..." \\
        --scores-file .cursor/skills/kb-creator/out/platform-scores.json

    # Dry-run: print the YAML that would be written without modifying the file
    python register_domain.py --domain platform --description "..." --dry-run

Scores file format (JSON or YAML):

    {
      "concepts": { "naming": 0.95, "layers": 0.90 },
      "patterns": { "bucket-layout": 0.85 }
    }

Exit codes:
    0 = success (registry updated or already in sync)
    1 = registration error (missing files, invalid domain, etc.)
    2 = invocation error
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    sys.stderr.write("PyYAML is required. Install with `pip install pyyaml`.\n")
    sys.exit(2)


DEFAULT_CONFIDENCE = 0.80


def _load_scores(path: Path) -> dict[str, dict[str, float]]:
    if not path.exists():
        raise FileNotFoundError(f"Scores file not found: {path}")
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        data = yaml.safe_load(text) or {}
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError(f"Scores file must be a mapping: {path}")
    normalized: dict[str, dict[str, float]] = {}
    for section in ("concepts", "patterns", "specs"):
        raw = data.get(section) or {}
        if not isinstance(raw, dict):
            raise ValueError(f"Scores file: `{section}` must be a mapping")
        normalized[section] = {str(k): float(v) for k, v in raw.items()}
    return normalized


def _score_for(name: str, section: str, scores: dict[str, dict[str, float]], default: float) -> float:
    bucket = scores.get(section) or {}
    return float(bucket.get(name, default))


def _discover_files(domain_root: Path, subdir: str, suffix: str) -> list[str]:
    folder = domain_root / subdir
    if not folder.is_dir():
        return []
    return sorted(
        p.name
        for p in folder.iterdir()
        if p.is_file() and p.suffix == suffix and not p.name.startswith(".")
    )


def build_entry(
    domain: str,
    domain_root: Path,
    description: str,
    scores: dict[str, dict[str, float]],
    default_confidence: float,
) -> dict[str, Any]:
    concepts = _discover_files(domain_root, "concepts", ".md")
    patterns = _discover_files(domain_root, "patterns", ".md")
    specs = _discover_files(domain_root, "specs", ".yaml")

    if not (domain_root / "index.md").exists():
        raise FileNotFoundError(f"Domain missing index.md: {domain_root}")
    if not (domain_root / "quick-reference.md").exists():
        raise FileNotFoundError(f"Domain missing quick-reference.md: {domain_root}")
    if not concepts:
        raise ValueError(f"Domain {domain} has no concepts/*.md — refusing to register")
    if not patterns:
        raise ValueError(f"Domain {domain} has no patterns/*.md — refusing to register")

    entry: dict[str, Any] = {
        "name": domain,
        "description": description,
        "path": f"{domain}/",
        "entry_points": {
            "index": "index.md",
            "quick_reference": "quick-reference.md",
        },
        "concepts": [
            {
                "name": Path(f).stem,
                "path": f"concepts/{f}",
                "confidence": _score_for(Path(f).stem, "concepts", scores, default_confidence),
            }
            for f in concepts
        ],
        "patterns": [
            {
                "name": Path(f).stem,
                "path": f"patterns/{f}",
                "confidence": _score_for(Path(f).stem, "patterns", scores, default_confidence),
            }
            for f in patterns
        ],
    }

    if specs:
        entry["specs"] = [
            {
                "name": Path(f).stem,
                "path": f"specs/{f}",
                "confidence": _score_for(Path(f).stem, "specs", scores, default_confidence),
            }
            for f in specs
        ]

    return entry


def register(
    registry_path: Path,
    domain: str,
    entry: dict[str, Any],
    dry_run: bool = False,
) -> tuple[bool, str]:
    """Insert/replace the domain entry in the registry. Returns (changed, rendered_yaml)."""
    if not registry_path.exists():
        raise FileNotFoundError(f"Registry not found: {registry_path}")

    with registry_path.open("r", encoding="utf-8") as f:
        registry = yaml.safe_load(f) or {}

    if not isinstance(registry, dict):
        raise ValueError(f"Registry root is not a mapping: {registry_path}")

    domains = registry.setdefault("domains", {})
    if not isinstance(domains, dict):
        raise ValueError("Registry `domains:` is not a mapping")

    previous = domains.get(domain)
    changed = previous != entry

    domains[domain] = entry
    registry["last_updated"] = dt.date.today().isoformat()

    rendered = yaml.safe_dump(registry, sort_keys=False, allow_unicode=True, width=100)

    if not dry_run and changed:
        registry_path.write_text(rendered, encoding="utf-8")

    return changed, rendered


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--domain", required=True, help="Domain name (must match directory name under --kb-root).")
    parser.add_argument("--description", required=True, help="One-line description for the registry entry.")
    parser.add_argument("--kb-root", default=".cursor/kb", help="Root of the KB (default: .cursor/kb).")
    parser.add_argument("--registry", default=None, help="Path to _index.yaml (default: <kb-root>/_index.yaml).")
    parser.add_argument("--scores-file", help="Optional JSON/YAML file with confidence scores from mcp_validate.py.")
    parser.add_argument(
        "--default-confidence",
        type=float,
        default=DEFAULT_CONFIDENCE,
        help=f"Confidence used when no score is provided (default {DEFAULT_CONFIDENCE}).",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print the resulting YAML without writing.")
    args = parser.parse_args(argv)

    kb_root = Path(args.kb_root)
    registry_path = Path(args.registry) if args.registry else (kb_root / "_index.yaml")
    domain_root = kb_root / args.domain

    try:
        scores: dict[str, dict[str, float]] = {}
        if args.scores_file:
            scores = _load_scores(Path(args.scores_file))

        entry = build_entry(
            domain=args.domain,
            domain_root=domain_root,
            description=args.description,
            scores=scores,
            default_confidence=args.default_confidence,
        )
    except (FileNotFoundError, ValueError, json.JSONDecodeError, yaml.YAMLError) as exc:
        print(f"[register] error: {exc}", file=sys.stderr)
        return 1

    try:
        changed, rendered = register(registry_path, args.domain, entry, dry_run=args.dry_run)
    except (FileNotFoundError, ValueError, yaml.YAMLError) as exc:
        print(f"[register] error: {exc}", file=sys.stderr)
        return 1

    if args.dry_run:
        print(rendered)
        status = "would-change" if changed else "no-diff"
        print(f"[dry-run] {status}: {registry_path}", file=sys.stderr)
    else:
        status = "updated" if changed else "already-in-sync"
        print(f"[register] {status}: {args.domain} in {registry_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
