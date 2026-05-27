"""Entry point for the etl-scaffolding skill.

Usage::

    python3 scripts/generate.py --answers /path/to/answers.json --output-dir /path/to/cwd

The ``answers.json`` should contain all answers collected from the user
(see SKILL.md for the expected fields).  The generator writes a new project
at ``<output-dir>/<project_name>/``.

The legacy ``--config`` flag is deprecated (to be removed in 0.5.0); it still
accepts the same JSON but emits a deprecation warning on stderr.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
ASSETS_DIR = SKILL_DIR / "assets"

sys.path.insert(0, str(SCRIPT_DIR))

from render import render_tree  # noqa: E402
from validators import ValidationError, validate_config  # noqa: E402


NEXT_STEPS_COMMON = """\
Next steps:

1. Review the generated project at: {project_path}
2. Customize the ETL to match your domain:
{customize_bullets}
3. Run tests locally:
   cd {project_path}
   python -m pytest tests/ -v --tb=short
4. Build artifacts:
   cd {project_path}
   ./build.sh
"""

CUSTOMIZE_BULLETS = {
    "glue-etl": [
        "pipeline/{job_name}.py            (main() + job() orchestration)",
        "src/{lib_name}/etl/extract.py     (implement get_data())",
        "src/{lib_name}/etl/transform.py   (implement your transformations)",
        "src/{lib_name}/etl/load.py        (implement your write strategy)",
        "migrations/0001-create-table.sql  (adjust columns and partition)",
    ],
    "emr-spark": [
        "pipeline/{job_name}.py            (main() + job() orchestration)",
        "src/{lib_name}/etl/extract.py     (implement get_data())",
        "src/{lib_name}/etl/transform.py   (implement your transformations)",
        "src/{lib_name}/etl/load.py        (implement your write strategy)",
        "migrations/0001-create-table.sql  (adjust columns and partition)",
    ],
    "glue-python-shell": {
        "polars": [
            "pipeline/{job_name}.py            (main() orchestration)",
            "src/{lib_name}/etl/extract.py     (implement get_data())",
            "src/{lib_name}/etl/transform.py   (implement consolidate())",
            "src/{lib_name}/etl/load.py        (implement persist())",
        ],
        "athena": [
            "pipeline/{job_name}.py            (main() orchestration)",
            "src/{lib_name}/etl/handler.py     (implement run(config) with Athena SQL)",
        ],
    },
    "lambda": {
        "polars": [
            "pipeline/{job_name}.py            (lambda_handler)",
            "src/{lib_name}/etl/extract.py     (implement get_data())",
            "src/{lib_name}/etl/transform.py   (implement consolidate())",
            "src/{lib_name}/etl/load.py        (implement persist())",
        ],
        "athena": [
            "pipeline/{job_name}.py            (lambda_handler)",
            "src/{lib_name}/etl/handler.py     (implement run(config, event) with Athena SQL)",
        ],
    },
}


def _customize_bullets(cfg: dict) -> str:
    runtime = cfg["runtime"]
    engine = cfg.get("engine")
    bullets = CUSTOMIZE_BULLETS[runtime]
    if isinstance(bullets, dict):
        bullets = bullets[engine]
    rendered = [
        "   - " + b.format(job_name=cfg["job_name"], lib_name=cfg["lib_name"])
        for b in bullets
    ]
    return "\n".join(rendered)


def _cleanup_empty(root: Path, rendered_files: list[Path]) -> None:
    """Delete rendered .j2 files that ended up empty, and prune empty dirs.

    Only files listed in ``rendered_files`` are candidates for deletion.
    Plain copied files (notably empty ``__init__.py``) are preserved.
    """
    for path in rendered_files:
        if not path.exists():
            continue
        try:
            if not path.read_text(encoding="utf-8").strip():
                path.unlink()
        except (UnicodeDecodeError, OSError):
            continue

    for path in sorted(root.rglob("*"), key=lambda p: -len(p.parts)):
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()


def _init_git(project_path: Path) -> None:
    try:
        if not (project_path / ".git").exists():
            subprocess.run(
                ["git", "init"], cwd=project_path, check=True, capture_output=True
            )
        subprocess.run(
            ["git", "config", "core.hooksPath", ".githooks"],
            cwd=project_path,
            check=True,
            capture_output=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        print(f"[warn] could not init git in {project_path}: {exc}", file=sys.stderr)


def generate(cfg: dict, output_dir: Path) -> Path:
    cfg = validate_config(cfg)
    project_path = output_dir / cfg["project_name"]

    if project_path.exists() and any(project_path.iterdir()):
        raise FileExistsError(
            f"Target directory is not empty: {project_path}. "
            "Refusing to overwrite. Move or delete it first."
        )

    project_path.mkdir(parents=True, exist_ok=True)

    template_dirs = [ASSETS_DIR / "common", ASSETS_DIR / cfg["runtime"]]
    written = render_tree(template_dirs, project_path, cfg)

    _cleanup_empty(project_path, written["rendered"])
    remaining = [p for p in written["all"] if p.exists()]

    _init_git(project_path)

    print(f"Generated {len(remaining)} files in: {project_path}")
    print()
    print(
        NEXT_STEPS_COMMON.format(
            project_path=project_path,
            customize_bullets=_customize_bullets(cfg),
        )
    )

    return project_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Generate an ETL project scaffold. Pass --answers with a JSON file "
            "containing all answers (full-batch mode; zero prompts). "
            "The legacy --config flag is deprecated and will be removed in 0.5.0."
        )
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--answers",
        help=(
            "Path to JSON file with ALL answers pre-filled (full-batch mode; zero prompts). "
            "Fails with exit 2 if any required field is missing, exit 3 if file cannot be read."
        ),
    )
    source.add_argument(
        "--config",
        help="DEPRECATED alias of --answers (kept for back-compat; to be removed in 0.5.0).",
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        help="Directory where the new project folder will be created",
    )
    args = parser.parse_args()

    if args.config is not None:
        print(
            "[etl-scaffolding] DEPRECATED: --config is deprecated and will be removed in 0.5.0; "
            "use --answers instead.",
            file=sys.stderr,
        )

    source_path = args.answers or args.config
    batch_mode = args.answers is not None

    try:
        with open(source_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except (FileNotFoundError, PermissionError) as exc:
        print(f"Could not read answers file: {exc}", file=sys.stderr)
        return 3
    except json.JSONDecodeError as exc:
        print(f"Answers file is not valid JSON: {exc}", file=sys.stderr)
        return 3

    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        generate(cfg, output_dir)
    except ValidationError as exc:
        msg = "Configuration validation failed"
        if batch_mode:
            msg += " (batch mode: zero prompts; supply missing fields in the JSON and re-run)"
        print(msg + ":", file=sys.stderr)
        print(str(exc), file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Generation failed: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
