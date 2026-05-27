"""Parse ``datacontract changelog --format json`` output into minimal Iceberg ALTER plans (POC).

Only **ADD COLUMN** is in scope: entries with ``type: "added"`` whose path marks a new
``schema.<tableKey>.properties.<column>`` root, plus nested ``added`` rows for that column's
attributes (``logicalType``, ``physicalType``, ``required``, ``description``).

Other changelog events (contract metadata updates, column removals, type changes, etc.) are
**ignored** when building the action list — the POC applies additive schema evolution only.

Example::

    cd .cursor/tmp/poc-odcs-ddl
    python src/changelog_to_alter.py results/changelog-v1-v2.json

Or pipe JSON on stdin::

    datacontract changelog --format json ... | python src/changelog_to_alter.py -
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))


@dataclass(frozen=True)
class AddColumnAction:
    """Single ``ADD COLUMN`` derived from ODCS-style field metadata in the changelog."""

    column_name: str
    """Iceberg / SQL column name (ODCS ``properties[].name``)."""

    schema_object_key: str
    """Second segment of ``schema.<key>.properties...`` (ODCS table object id/name in paths)."""

    logical_type: str | None
    physical_type: str
    required: bool
    description: str | None = None


# POC: only additive column actions are represented.
AlterAction = AddColumnAction

_COLUMN_ROOT_RE = re.compile(
    r"^schema\.(?P<table_key>[^.]+)\.properties\.(?P<column>[^.]+)$",
)


class ChangelogParseError(ValueError):
    """Invalid or inconsistent ``datacontract changelog`` JSON for this POC."""


def _coerce_bool(raw: Any) -> bool:
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        s = raw.strip().lower()
        if s in ("false", "0", "no", ""):
            return False
        if s in ("true", "1", "yes"):
            return True
    return bool(raw)


def _as_odcs_field_dict(*, column: str, attrs: dict[str, Any]) -> dict[str, Any]:
    """Build a property object compatible with :func:`odcs_to_pyiceberg._iceberg_type_for_column`."""
    out: dict[str, Any] = {"name": column}
    if "logicalType" in attrs and attrs.get("logicalType") is not None:
        lt = attrs["logicalType"]
        if str(lt).strip():
            out["logicalType"] = str(lt).strip()
    if "physicalType" in attrs and attrs.get("physicalType") is not None:
        out["physicalType"] = attrs["physicalType"]
    if "required" in attrs:
        out["required"] = _coerce_bool(attrs["required"])
    if "description" in attrs and attrs["description"] is not None:
        out["description"] = attrs["description"]
    return out


def _gather_added_column_attrs(entries: list[Mapping[str, Any]], *, table_key: str, column: str) -> dict[str, Any]:
    """Collect ``logicalType`` / ``physicalType`` / ``required`` / ``description`` from nested added paths."""
    prefix = f"schema.{table_key}.properties.{column}."
    attrs: dict[str, Any] = {}
    for e in entries:
        if str(e.get("type") or "").lower() != "added":
            continue
        path = str(e.get("path") or "")
        if not path.startswith(prefix):
            continue
        sub = path[len(prefix) :]
        # Only direct field attributes (ignore deeper nesting in future ODCS shapes).
        if "." in sub:
            continue
        if not sub:
            continue
        attrs[sub] = e.get("new_value")
    return attrs


def parse_changelog(diff_json: Mapping[str, Any]) -> list[AlterAction]:
    """Convert ``datacontract changelog`` JSON into ``ADD COLUMN`` actions (POC subset).

    * Processes only ``entries`` (falls back to ``summary`` if ``entries`` is missing).
    * Emits one :class:`AddColumnAction` per new column root path
      ``schema.<tableKey>.properties.<column>`` with ``type == "added"``.
    * Ignores removals, type updates, and non-schema paths.
    """
    raw_entries = diff_json.get("entries")
    if raw_entries is None:
        raw_entries = diff_json.get("summary") or []
    if not isinstance(raw_entries, list):
        raise ChangelogParseError("'entries' (or 'summary') must be a list when present")

    entries: list[Mapping[str, Any]] = [e for e in raw_entries if isinstance(e, Mapping)]

    roots: dict[tuple[str, str], None] = {}
    for e in entries:
        if str(e.get("type") or "").lower() != "added":
            continue
        path = str(e.get("path") or "")
        m = _COLUMN_ROOT_RE.match(path)
        if not m:
            continue
        table_key = m.group("table_key")
        column = m.group("column")
        roots[(table_key, column)] = None

    actions: list[AddColumnAction] = []
    for (table_key, column) in roots:
        attrs = _gather_added_column_attrs(entries, table_key=table_key, column=column)
        phys = attrs.get("physicalType")
        if phys is None or not str(phys).strip():
            raise ChangelogParseError(
                f"Added column {column!r} under schema.{table_key} has no 'physicalType' in changelog entries; "
                "cannot build ADD COLUMN for Iceberg."
            )
        logical = attrs.get("logicalType")
        logical_s = str(logical).strip() if logical is not None and str(logical).strip() else None
        desc_raw = attrs.get("description")
        desc = str(desc_raw) if desc_raw is not None and str(desc_raw).strip() else None
        required = _coerce_bool(attrs["required"]) if "required" in attrs else False

        actions.append(
            AddColumnAction(
                column_name=column,
                schema_object_key=table_key,
                logical_type=logical_s,
                physical_type=str(phys).strip(),
                required=required,
                description=desc,
            )
        )

    # Stable order for deterministic CLI / tests.
    actions.sort(key=lambda a: (a.schema_object_key, a.column_name))
    return actions


def column_property_dict(action: AddColumnAction) -> dict[str, Any]:
    """ODCS-like column mapping for reuse with ``odcs_to_pyiceberg._iceberg_type_for_column``."""
    return _as_odcs_field_dict(
        column=action.column_name,
        attrs={
            "logicalType": action.logical_type,
            "physicalType": action.physical_type,
            "required": action.required,
            "description": action.description,
        },
    )


def _load_json_input(path: str) -> dict[str, Any]:
    raw: str
    if path == "-":
        raw = sys.stdin.read()
    else:
        p = Path(path)
        raw = p.read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ChangelogParseError("Top-level JSON value must be an object")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="POC: changelog JSON → ADD COLUMN action list (JSON on stdout).")
    parser.add_argument(
        "changelog_json",
        nargs="?",
        default="-",
        help="Path to datacontract changelog JSON, or '-' for stdin (default: stdin).",
    )
    args = parser.parse_args(argv)

    try:
        diff = _load_json_input(args.changelog_json)
        actions = parse_changelog(diff)
    except (ChangelogParseError, json.JSONDecodeError, OSError) as e:
        print(f"changelog_to_alter: {e}", file=sys.stderr)
        return 2

    print(json.dumps([asdict(a) for a in actions], indent=2))
    return 0


__all__ = [
    "AddColumnAction",
    "AlterAction",
    "ChangelogParseError",
    "column_property_dict",
    "parse_changelog",
]


if __name__ == "__main__":
    raise SystemExit(main())
