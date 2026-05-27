"""Load ODCS YAML, validate against the official ODCS v3.1.0 JSON Schema, and extract
Iceberg-oriented ``customProperties`` from the table schema object into typed structures.

Used by the POC pipeline (``odcs_to_pyiceberg.py``, apply scripts). The bundled schema
lives under ``.cursor/skills/data-contracts-builder/assets/schemas/`` in this repo.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import jsonschema
import yaml

# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class OdcsLoaderError(Exception):
    """Base error for this module."""


class OdcsValidationError(OdcsLoaderError):
    """Contract failed JSON Schema validation."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = list(errors)
        preview = "; ".join(self.errors[:8])
        suffix = f" (+{len(self.errors) - 8} more)" if len(self.errors) > 8 else ""
        super().__init__(f"ODCS validation failed ({len(self.errors)} error(s)): {preview}{suffix}")


# ---------------------------------------------------------------------------
# Typed Iceberg extraction (schema-level customProperties)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class IcebergPartitionTransform:
    """One partition field: logical column name + Iceberg transform id (e.g. ``day``)."""

    column: str
    transform: str


@dataclass(frozen=True)
class IcebergPhysicalSpec:
    """Iceberg DDL intent encoded under ``schema[].customProperties`` (``x-iceberg-*``)."""

    format_version: str | None
    tbl_properties: Mapping[str, str]
    partition_transforms: tuple[IcebergPartitionTransform, ...]
    location: str | None


def _repo_root_from_here() -> Path | None:
    """Walk parents from this file until the bundled ODCS schema is found."""
    here = Path(__file__).resolve().parent
    for parent in [here, *here.parents]:
        candidate = (
            parent
            / ".cursor"
            / "skills"
            / "data-contracts-builder"
            / "assets"
            / "schemas"
            / "odcs-v3.1.0.json"
        )
        if candidate.is_file():
            return parent
    return None


def default_odcs_schema_path() -> Path:
    """Return path to ``odcs-v3.1.0.json`` in the workspace."""
    root = _repo_root_from_here()
    if root is None:
        raise OdcsLoaderError(
            "Could not locate odcs-v3.1.0.json — run this POC from the sdd-data-engineering "
            "workspace (expects .cursor/skills/data-contracts-builder/assets/schemas/)."
        )
    return (
        root
        / ".cursor"
        / "skills"
        / "data-contracts-builder"
        / "assets"
        / "schemas"
        / "odcs-v3.1.0.json"
    )


def load_yaml_contract(path: str | Path) -> dict[str, Any]:
    """Parse a YAML (or JSON) ODCS file into a plain dict."""
    p = Path(path)
    raw = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json":
        return json.loads(raw)
    data = yaml.safe_load(raw)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise OdcsLoaderError(f"Contract root must be a mapping, got {type(data).__name__}")
    return data


def validate_against_odcs_schema(
    contract: Mapping[str, Any],
    *,
    schema_path: str | Path | None = None,
) -> list[str]:
    """Validate *contract* against the official ODCS JSON Schema. Returns a list of messages (empty = ok)."""
    sp = Path(schema_path) if schema_path else default_odcs_schema_path()
    with sp.open(encoding="utf-8") as f:
        schema = json.load(f)
    validator = jsonschema.Draft201909Validator(schema)
    errors: list[str] = []
    for err in sorted(validator.iter_errors(contract), key=lambda e: list(e.absolute_path)):
        loc = ".".join(str(p) for p in err.absolute_path) or "<root>"
        errors.append(f"[{loc}] {err.message}")
    return errors


def load_and_validate(
    path: str | Path,
    *,
    schema_path: str | Path | None = None,
) -> dict[str, Any]:
    """Load YAML/JSON from *path*, validate against ODCS schema, raise if invalid."""
    contract = load_yaml_contract(path)
    errs = validate_against_odcs_schema(contract, schema_path=schema_path)
    if errs:
        raise OdcsValidationError(errs)
    return dict(contract)


# --- x-iceberg-* property names (aligned with POC plan / SKILL conventions) ---

PROP_FORMAT_VERSION = "x-iceberg-format-version"
PROP_TBLPROPERTIES = "x-iceberg-tblproperties"
PROP_PARTITION_SPEC = "x-iceberg-partition-spec"
PROP_LOCATION = "x-iceberg-location"


def _index_custom_properties(schema_object: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for entry in schema_object.get("customProperties") or []:
        if not isinstance(entry, dict):
            continue
        key = entry.get("property")
        if key:
            out[str(key)] = entry.get("value")
    return out


def _parse_tbl_properties(raw: Any) -> dict[str, str]:
    """Iceberg table properties are string key/value in metadata; normalize YAML scalars."""
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise OdcsLoaderError(
            f"{PROP_TBLPROPERTIES} must be a mapping (object), got {type(raw).__name__}"
        )
    return {str(k): str(v) for k, v in raw.items()}


def _parse_partition_spec(raw: Any) -> tuple[IcebergPartitionTransform, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise OdcsLoaderError(
            f"{PROP_PARTITION_SPEC} must be a list of {{column, transform}}, got {type(raw).__name__}"
        )
    transforms: list[IcebergPartitionTransform] = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            raise OdcsLoaderError(f"{PROP_PARTITION_SPEC}[{i}] must be an object")
        col = item.get("column")
        trans = item.get("transform")
        if not col or not trans:
            raise OdcsLoaderError(
                f"{PROP_PARTITION_SPEC}[{i}] requires non-empty 'column' and 'transform'"
            )
        transforms.append(
            IcebergPartitionTransform(column=str(col), transform=str(trans).strip().lower())
        )
    return tuple(transforms)


def extract_iceberg_physical_spec(schema_object: Mapping[str, Any]) -> IcebergPhysicalSpec:
    """Parse ``x-iceberg-*`` customProperties from one ODCS schema object (table)."""
    idx = _index_custom_properties(schema_object)
    fmt = idx.get(PROP_FORMAT_VERSION)
    format_version = str(fmt).strip() if fmt is not None and str(fmt).strip() else None

    tbl_properties = _parse_tbl_properties(idx.get(PROP_TBLPROPERTIES))
    partition_transforms = _parse_partition_spec(idx.get(PROP_PARTITION_SPEC))

    loc = idx.get(PROP_LOCATION)
    location = str(loc).strip() if loc is not None and str(loc).strip() else None

    return IcebergPhysicalSpec(
        format_version=format_version,
        tbl_properties=tbl_properties,
        partition_transforms=partition_transforms,
        location=location,
    )


def extract_iceberg_physical_spec_from_contract(
    contract: Mapping[str, Any],
    *,
    schema_index: int = 0,
    require_physical_type_table: bool = True,
) -> IcebergPhysicalSpec:
    """Take the *schema_index* entry from ``contract['schema']`` and extract Iceberg props."""
    schemas = contract.get("schema") or []
    if not schemas:
        raise OdcsLoaderError("contract['schema'] is missing or empty")
    if schema_index < 0 or schema_index >= len(schemas):
        raise OdcsLoaderError(
            f"schema_index {schema_index} out of range (len(schema)={len(schemas)})"
        )
    obj = schemas[schema_index]
    if not isinstance(obj, Mapping):
        raise OdcsLoaderError(f"schema[{schema_index}] must be an object")
    if require_physical_type_table and obj.get("physicalType") != "table":
        raise OdcsLoaderError(
            f"schema[{schema_index}].physicalType must be 'table' (got {obj.get('physicalType')!r})"
        )
    return extract_iceberg_physical_spec(obj)


__all__ = [
    "PROP_FORMAT_VERSION",
    "PROP_LOCATION",
    "PROP_PARTITION_SPEC",
    "PROP_TBLPROPERTIES",
    "IcebergPartitionTransform",
    "IcebergPhysicalSpec",
    "OdcsLoaderError",
    "OdcsValidationError",
    "default_odcs_schema_path",
    "extract_iceberg_physical_spec",
    "extract_iceberg_physical_spec_from_contract",
    "load_and_validate",
    "load_yaml_contract",
    "validate_against_odcs_schema",
]
