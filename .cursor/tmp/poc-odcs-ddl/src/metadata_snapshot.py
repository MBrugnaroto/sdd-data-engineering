"""Post-CREATE Iceberg metadata capture and P2 checks (format-version, TBLPROPERTIES).

Builds a JSON-serializable view of the table metadata after ``GlueCatalog.create_table`` +
``load_table``, aligned with what you would inspect in the Iceberg ``metadata.json`` file
(format version, ``properties``, location, partition specs).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping


def collect_iceberg_metadata_snapshot(table: Any, identifier: tuple[str, str]) -> dict[str, Any]:
    """Return a JSON-friendly dict from a PyIceberg :class:`Table` (post-CREATE reload)."""
    meta = table.metadata
    props: dict[str, str] = {}
    raw_props = getattr(meta, "properties", None)
    if isinstance(raw_props, Mapping):
        props = {str(k): str(v) for k, v in raw_props.items()}

    serialized_specs: list[Any] = []
    for spec in getattr(meta, "partition_specs", None) or []:
        if hasattr(spec, "model_dump"):
            try:
                serialized_specs.append(spec.model_dump(mode="json"))
                continue
            except Exception:  # pragma: no cover - defensive
                pass
        serialized_specs.append(repr(spec))

    schemas_summary: list[dict[str, Any]] = []
    for sch in getattr(meta, "schemas", None) or []:
        names: list[str] = []
        cols = getattr(sch, "columns", None) or ()
        for f in cols:
            nm = getattr(f, "name", None)
            if nm is not None:
                names.append(str(nm))
        schemas_summary.append(
            {
                "schema_id": getattr(sch, "schema_id", None),
                "field_names": names,
            }
        )

    return {
        "identifier": [identifier[0], identifier[1]],
        "metadata_location": getattr(table, "metadata_location", None),
        "format_version": getattr(meta, "format_version", None),
        "location": getattr(meta, "location", None),
        "table_uuid": str(meta.table_uuid) if getattr(meta, "table_uuid", None) is not None else None,
        "current_schema_id": getattr(meta, "current_schema_id", None),
        "default_spec_id": getattr(meta, "default_spec_id", None),
        "properties": props,
        "partition_specs": serialized_specs,
        "schemas_summary": schemas_summary,
    }


def validate_format_version_and_tblproperties(
    snapshot: Mapping[str, Any],
    *,
    expected_format_version: str | None,
    expected_tbl_properties: Mapping[str, str],
) -> list[str]:
    """P2: compare loaded metadata to ODCS ``x-iceberg-format-version`` and ``x-iceberg-tblproperties``."""
    errors: list[str] = []

    exp_fmt = str(expected_format_version).strip() if expected_format_version is not None else ""
    if exp_fmt:
        try:
            exp_int = int(exp_fmt)
        except ValueError:
            errors.append(f"contract format-version is not an integer string: {expected_format_version!r}")
            exp_int = None
        if exp_int is not None:
            actual_fmt = snapshot.get("format_version")
            if actual_fmt != exp_int:
                errors.append(
                    f"format-version mismatch: metadata has {actual_fmt!r}, contract expects {exp_int!r}"
                )

    props = snapshot.get("properties")
    if not isinstance(props, dict):
        errors.append("snapshot.properties is missing or not a dict")
        return errors

    for k, v in expected_tbl_properties.items():
        key = str(k)
        expected_val = str(v)
        actual_val = props.get(key)
        if actual_val is None:
            errors.append(f"missing TBLPROPERTY {key!r} (expected {expected_val!r})")
            continue
        if str(actual_val) != expected_val:
            errors.append(
                f"TBLPROPERTY {key!r} mismatch: metadata={str(actual_val)!r}, contract={expected_val!r}"
            )

    return errors


def write_metadata_after_create(
    path: Path,
    *,
    contract_path: str,
    snapshot: Mapping[str, Any],
    validation_errors: list[str],
) -> None:
    """Write ``results/metadata-after-create.json`` (or custom path)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "contract": contract_path,
        "snapshot_kind": "post_create_pyiceberg_load_table",
        "iceberg_metadata": dict(snapshot),
        "validation": {
            "p2_format_version_and_tblproperties_ok": len(validation_errors) == 0,
            "errors": list(validation_errors),
        },
    }
    path.write_text(json.dumps(doc, indent=2, sort_keys=False), encoding="utf-8")


__all__ = [
    "collect_iceberg_metadata_snapshot",
    "validate_format_version_and_tblproperties",
    "write_metadata_after_create",
]
