#!/usr/bin/env python3
"""
validate_kb.py — Validate a KB domain against the rules defined in `.cursor/kb/_index.yaml`.

Checks performed (per file or per domain, as applicable):

1. Required files exist: `index.md`, `quick-reference.md`, at least one concept and
   one pattern.
2. Line-count limits from `_index.yaml.limits` are respected:
     - quick-reference.md <= limits.quick_reference (default 100)
     - concepts/*.md      <= limits.concept          (default 150)
     - patterns/*.md      <= limits.pattern          (default 200)
     - specs/*.yaml       unlimited
     - reference/*.md     unlimited
3. No template placeholders of the form `{{...}}` remain in the generated files.
4. Relative cross-references (e.g. `[label](concepts/foo.md)`) resolve to real
   files inside the domain.
5. `_index.yaml` registry coherence (only when `--registry` is passed):
     - The domain referenced by `--domain` is present under `domains:`.
     - Every `path` listed under its `concepts`, `patterns`, `specs`, and
       `entry_points` exists on disk.

Usage:

    # Validate a single domain (looked up under .cursor/kb/<domain>)
    python validate_kb.py --domain spark

    # Validate a single domain by explicit path, with registry coherence check
    python validate_kb.py --path .cursor/kb/spark --registry .cursor/kb/_index.yaml

    # Validate every registered domain (CI-friendly)
    python validate_kb.py --all --registry .cursor/kb/_index.yaml

Exit codes:
    0 = valid
    1 = validation failures (list printed to stderr)
    2 = invocation error (bad args, missing files, malformed YAML, etc.)
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

try:
    import yaml
except ImportError:
    sys.stderr.write(
        "PyYAML is required. Install with `pip install pyyaml`.\n"
    )
    sys.exit(2)


PLACEHOLDER_RE = re.compile(r"\{\{[^}]+\}\}")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
FENCED_CODE_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")


def _strip_code(text: str) -> str:
    """Remove fenced code blocks and inline code spans so they do not trigger
    false positives in cross-ref / placeholder checks."""
    text = FENCED_CODE_RE.sub("", text)
    text = INLINE_CODE_RE.sub("", text)
    return text

DEFAULT_LIMITS = {
    "quick_reference": 100,
    "concept": 150,
    "pattern": 200,
    "spec": None,
    "reference": None,
}


@dataclass
class ValidationReport:
    domain: str
    path: Path
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def fail(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


def load_registry(registry_path: Path) -> dict:
    if not registry_path.exists():
        raise FileNotFoundError(f"Registry not found: {registry_path}")
    with registry_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Registry root must be a mapping: {registry_path}")
    return data


def resolve_limits(registry: dict | None) -> dict:
    limits = dict(DEFAULT_LIMITS)
    if registry:
        raw = registry.get("limits") or {}
        for k, v in raw.items():
            limits[k] = v
    return limits


def count_lines(path: Path) -> int:
    with path.open("r", encoding="utf-8") as f:
        return sum(1 for _ in f)


def check_placeholders(path: Path, report: ValidationReport) -> None:
    text = _strip_code(path.read_text(encoding="utf-8"))
    for match in PLACEHOLDER_RE.finditer(text):
        report.fail(
            f"{path}: unresolved template placeholder `{match.group(0)}`"
        )


def check_line_limit(path: Path, limit: int | None, kind: str, report: ValidationReport) -> None:
    if limit is None:
        return
    lines = count_lines(path)
    if lines > limit:
        report.fail(
            f"{path}: {kind} file has {lines} lines, exceeds limit of {limit}"
        )


def check_cross_refs(path: Path, domain_root: Path, report: ValidationReport) -> None:
    text = _strip_code(path.read_text(encoding="utf-8"))
    for match in MD_LINK_RE.finditer(text):
        target = match.group(1).split("#", 1)[0].strip()
        if not target or target.startswith(("http://", "https://", "mailto:", "/")):
            continue
        resolved = (path.parent / target).resolve()
        try:
            resolved.relative_to(domain_root.resolve())
        except ValueError:
            continue
        if not resolved.exists():
            report.fail(
                f"{path}: broken cross-ref `{target}` -> {resolved}"
            )


def iter_files(root: Path, subdir: str, suffix: str = ".md") -> Iterable[Path]:
    folder = root / subdir
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix == suffix)


def validate_domain(
    domain: str,
    domain_root: Path,
    limits: dict,
    registry: dict | None = None,
) -> ValidationReport:
    report = ValidationReport(domain=domain, path=domain_root)

    if not domain_root.is_dir():
        report.fail(f"Domain directory does not exist: {domain_root}")
        return report

    index_md = domain_root / "index.md"
    quick_ref = domain_root / "quick-reference.md"

    if not index_md.exists():
        report.fail(f"Missing required file: {index_md}")
    if not quick_ref.exists():
        report.fail(f"Missing required file: {quick_ref}")

    concepts = list(iter_files(domain_root, "concepts"))
    patterns = list(iter_files(domain_root, "patterns"))

    if not concepts:
        report.fail(f"{domain_root}/concepts/ must contain at least one .md file")
    if not patterns:
        report.fail(f"{domain_root}/patterns/ must contain at least one .md file")

    if index_md.exists():
        check_placeholders(index_md, report)
        check_cross_refs(index_md, domain_root, report)
    if quick_ref.exists():
        check_placeholders(quick_ref, report)
        check_line_limit(quick_ref, limits.get("quick_reference"), "quick-reference", report)
        check_cross_refs(quick_ref, domain_root, report)

    for concept in concepts:
        check_placeholders(concept, report)
        check_line_limit(concept, limits.get("concept"), "concept", report)
        check_cross_refs(concept, domain_root, report)

    for pattern in patterns:
        check_placeholders(pattern, report)
        check_line_limit(pattern, limits.get("pattern"), "pattern", report)
        check_cross_refs(pattern, domain_root, report)

    for spec in iter_files(domain_root, "specs", suffix=".yaml"):
        check_placeholders(spec, report)

    if registry is not None:
        _check_registry_coherence(domain, domain_root, registry, report)

    return report


def _check_registry_coherence(
    domain: str,
    domain_root: Path,
    registry: dict,
    report: ValidationReport,
) -> None:
    domains = registry.get("domains") or {}
    entry = domains.get(domain)
    if entry is None:
        report.fail(
            f"Registry: domain `{domain}` not present under `domains:` in _index.yaml"
        )
        return

    for section in ("concepts", "patterns", "specs"):
        for item in entry.get(section) or []:
            rel = item.get("path")
            if not rel:
                report.fail(
                    f"Registry: {domain}.{section} has an entry without `path`"
                )
                continue
            target = (domain_root / rel).resolve()
            if not target.exists():
                report.fail(
                    f"Registry: {domain}.{section} references missing file {target}"
                )

    entry_points = entry.get("entry_points") or {}
    for key, rel in entry_points.items():
        if not rel:
            continue
        target = (domain_root / rel).resolve()
        if not target.exists():
            report.fail(
                f"Registry: {domain}.entry_points.{key} references missing file {target}"
            )


def print_report(report: ValidationReport) -> None:
    if report.ok:
        suffix = f" ({len(report.warnings)} warnings)" if report.warnings else ""
        print(f"[OK] {report.domain} @ {report.path}{suffix}")
    else:
        print(f"[FAIL] {report.domain} @ {report.path}", file=sys.stderr)
        for err in report.errors:
            print(f"  - {err}", file=sys.stderr)
    for w in report.warnings:
        print(f"  (warn) {w}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--domain", help="Domain name (resolved under --kb-root).")
    parser.add_argument("--path", help="Explicit path to the domain directory (overrides --domain lookup).")
    parser.add_argument("--kb-root", default=".cursor/kb", help="Root of the KB (default: .cursor/kb).")
    parser.add_argument("--registry", help="Path to _index.yaml to enable registry coherence checks.")
    parser.add_argument("--all", action="store_true", help="Validate every domain listed in the registry.")
    args = parser.parse_args(argv)

    kb_root = Path(args.kb_root)

    registry = None
    if args.registry:
        try:
            registry = load_registry(Path(args.registry))
        except (FileNotFoundError, ValueError, yaml.YAMLError) as exc:
            print(f"Failed to load registry: {exc}", file=sys.stderr)
            return 2

    limits = resolve_limits(registry)

    targets: list[tuple[str, Path]] = []

    if args.all:
        if registry is None:
            print("--all requires --registry", file=sys.stderr)
            return 2
        for name, entry in (registry.get("domains") or {}).items():
            rel = (entry or {}).get("path") or f"{name}/"
            targets.append((name, kb_root / rel))
    elif args.path:
        name = args.domain or Path(args.path).name
        targets.append((name, Path(args.path)))
    elif args.domain:
        targets.append((args.domain, kb_root / args.domain))
    else:
        parser.error("Provide --domain, --path, or --all.")
        return 2

    any_failure = False
    for domain_name, domain_path in targets:
        report = validate_domain(domain_name, domain_path, limits, registry)
        print_report(report)
        if not report.ok:
            any_failure = True

    return 1 if any_failure else 0


if __name__ == "__main__":
    sys.exit(main())
