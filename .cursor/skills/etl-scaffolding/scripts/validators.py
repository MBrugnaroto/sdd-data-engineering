"""Input validation helpers for the etl-scaffolding skill."""
from __future__ import annotations

import re

VALID_RUNTIMES = {"glue-etl", "emr-spark", "glue-python-shell", "lambda"}
VALID_ENGINES = {"polars", "athena"}
VALID_DESTINATIONS = {"s3-parquet", "iceberg"}
VALID_LAYERS = {"bronze", "silver", "gold", "raw", "context", "semantic"}

# The team works conceptually with a Medallion architecture (bronze/silver/gold),
# but the actual bucket and database nomenclature is raw/context/semantic.
# We accept either form from the user and always normalize to raw/context/semantic
# so that downstream code, bucket paths, and database names stay consistent.
LAYER_ALIASES = {"bronze": "raw", "silver": "context", "gold": "semantic"}

PROJECT_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SNAKE_CASE_RE = re.compile(r"^[a-z][a-z0-9_]*$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ValidationError(Exception):
    pass


def normalize_layer(layer: str) -> str:
    layer = layer.lower().strip()
    return LAYER_ALIASES.get(layer, layer)


def validate_config(cfg: dict) -> dict:
    """Validate and normalize the generation config.

    Returns the normalized dict. Raises ValidationError on any problem.
    The returned dict has ``job_name``, ``lib_name`` and ``table_name_kebab``
    derived for downstream use.
    """

    errors: list[str] = []

    runtime = cfg.get("runtime")
    if runtime not in VALID_RUNTIMES:
        errors.append(f"runtime must be one of {sorted(VALID_RUNTIMES)}, got {runtime!r}")

    project_name = (cfg.get("project_name") or "").strip()
    if not PROJECT_NAME_RE.match(project_name):
        errors.append(
            f"project_name must be kebab-case ([a-z0-9] separated by '-'), got {project_name!r}"
        )

    author_email = (cfg.get("author_email") or "").strip()
    if not EMAIL_RE.match(author_email):
        errors.append(f"author_email is not a valid email: {author_email!r}")

    squad = (cfg.get("squad") or "").strip()
    if not squad:
        errors.append("squad is required")

    env_default = (cfg.get("env_default") or "dev").lower()
    if env_default not in {"dev", "hml", "prod"}:
        errors.append(f"env_default must be dev/hml/prod, got {env_default!r}")

    if runtime in {"glue-python-shell", "lambda"}:
        engine = (cfg.get("engine") or "").lower()
        if engine not in VALID_ENGINES:
            errors.append(
                f"engine must be one of {sorted(VALID_ENGINES)} for runtime={runtime}, got {engine!r}"
            )
    else:
        cfg["engine"] = None

    destination = cfg.get("destination")
    if runtime == "lambda":
        destination = (destination or "").lower()
        if destination not in VALID_DESTINATIONS:
            errors.append(
                f"destination must be one of {sorted(VALID_DESTINATIONS)} for runtime=lambda, got {destination!r}"
            )
    else:
        destination = "iceberg" if runtime in {"glue-etl", "emr-spark", "glue-python-shell"} else None

    layer = cfg.get("layer")
    needs_layer = runtime in {"glue-etl", "emr-spark", "glue-python-shell"} or (
        runtime == "lambda" and destination == "iceberg"
    )
    if needs_layer:
        if not layer:
            errors.append(f"layer is required for runtime={runtime}")
        else:
            layer = normalize_layer(layer)
            if layer not in {"raw", "context", "semantic"}:
                errors.append(
                    f"layer must resolve to raw/context/semantic (accepted aliases: bronze/silver/gold), got {cfg.get('layer')!r}"
                )
    elif runtime == "lambda" and destination == "s3-parquet":
        if layer:
            layer = normalize_layer(layer)

    database_name = cfg.get("database_name")
    table_name = cfg.get("table_name")
    needs_table = runtime in {"glue-etl", "emr-spark", "glue-python-shell"} or (
        runtime == "lambda" and destination == "iceberg"
    )
    if needs_table:
        for field_name, val in [("database_name", database_name), ("table_name", table_name)]:
            if not val:
                errors.append(f"{field_name} is required for runtime={runtime}")
            elif not SNAKE_CASE_RE.match(val):
                errors.append(
                    f"{field_name} must be snake_case ([a-z][a-z0-9_]*), got {val!r}"
                )

    include_schema_evolution = bool(cfg.get("include_schema_evolution", True))
    if destination != "iceberg":
        include_schema_evolution = False

    include_table_maintenance = bool(cfg.get("include_table_maintenance", True))
    if runtime not in {"glue-etl", "emr-spark"}:
        include_table_maintenance = False

    if errors:
        raise ValidationError("\n".join(f"- {e}" for e in errors))

    job_name = project_name.replace("-", "_")
    lib_name = f"{job_name}_lib"
    table_name_kebab = (table_name or "").replace("_", "-")

    normalized = {
        "runtime": runtime,
        "project_name": project_name,
        "project_description": cfg.get("project_description", ""),
        "author_name": cfg.get("author_name", ""),
        "author_email": author_email,
        "squad": squad,
        "env_default": env_default,
        "engine": cfg.get("engine"),
        "destination": destination,
        "layer": layer,
        "database_name": database_name,
        "table_name": table_name,
        "table_name_kebab": table_name_kebab,
        "include_schema_evolution": include_schema_evolution,
        "include_table_maintenance": include_table_maintenance,
        "s3_output_prefix": cfg.get("s3_output_prefix"),
        "job_name": job_name,
        "lib_name": lib_name,
    }
    return normalized
