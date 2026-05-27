"""Jinja2-based template renderer for the etl-scaffolding skill.

Walks a directory of templates (mix of ``.j2`` files and literal files),
renders ``.j2`` files with the provided context, rewrites path placeholders
(``__LIB__``, ``__JOB__``) and writes everything to the output directory.
"""
from __future__ import annotations

import os
import shutil
import stat
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

EXECUTABLE_FILES = {"build.sh", "pre-push"}
PATH_PLACEHOLDERS = {
    "__LIB__": "lib_name",
    "__JOB__": "job_name",
}


def _rewrite_path(path: str, ctx: dict) -> str:
    for placeholder, key in PATH_PLACEHOLDERS.items():
        path = path.replace(placeholder, str(ctx[key]))
    return path


def _make_env(template_root: Path) -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(template_root)),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
        trim_blocks=False,
        lstrip_blocks=False,
    )
    return env


def render_tree(
    template_dirs: list[Path],
    output_dir: Path,
    ctx: dict,
    skip_if_missing: bool = True,
) -> dict[str, list[Path]]:
    """Render one or more template directories into ``output_dir``.

    Later directories take precedence for files at the same relative path,
    allowing a runtime-specific directory to override ``common/``.

    Returns a dict with two lists:
      - ``all``: every file written
      - ``rendered``: only files produced from ``.j2`` templates
        (these are safe to delete if they ended up empty after
        conditional rendering — plain copies are preserved).
    """

    to_render: dict[str, tuple[Path, Path]] = {}

    for template_root in template_dirs:
        if not template_root.exists():
            if skip_if_missing:
                continue
            raise FileNotFoundError(f"Template root not found: {template_root}")

        for root, _dirs, files in os.walk(template_root):
            for name in files:
                src = Path(root) / name
                rel = src.relative_to(template_root)
                rel_out = _rewrite_path(str(rel), ctx)
                if rel_out.endswith(".j2"):
                    rel_out = rel_out[:-3]
                to_render[rel_out] = (template_root, rel)

    all_written: list[Path] = []
    rendered_written: list[Path] = []

    for rel_out, (template_root, rel) in to_render.items():
        dest = output_dir / rel_out
        dest.parent.mkdir(parents=True, exist_ok=True)

        src = template_root / rel
        if src.name.endswith(".j2"):
            env = _make_env(template_root)
            tpl = env.get_template(str(rel).replace(os.sep, "/"))
            content = tpl.render(**ctx)
            dest.write_text(content, encoding="utf-8")
            rendered_written.append(dest)
        else:
            shutil.copyfile(src, dest)
            shutil.copymode(src, dest)

        if dest.name in EXECUTABLE_FILES:
            mode = dest.stat().st_mode
            dest.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        all_written.append(dest)

    return {"all": all_written, "rendered": rendered_written}
