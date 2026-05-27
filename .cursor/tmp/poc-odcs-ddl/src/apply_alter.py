"""CLI: apply Iceberg **ADD COLUMN** from ``datacontract changelog`` JSON or an actions list (P6).

Uses PyIceberg :meth:`Table.transaction` + :meth:`Transaction.update_schema` +
:meth:`UpdateSchema.add_column`, then a single catalog commit (batched adds).

Input (one of):

* **Changelog object** — same shape as ``datacontract changelog --format json`` (with ``entries``
  or ``summary``), parsed by :func:`changelog_to_alter.parse_changelog`.
* **Actions list** — JSON array emitted by ``python src/changelog_to_alter.py …`` (objects with
  ``column_name``, ``schema_object_key``, ``logical_type``, ``physical_type``, ``required``,
  ``description``).

Optional ``--contract`` narrows actions to the table object at ``schema[schema_index]`` by matching
``schema_object_key`` to that object's ``name`` or ``id`` (changelog paths use the short name, e.g.
``contract_driven_test``).

Environment variables match :mod:`apply_create` (Glue / boto3):

  AWS_PROFILE, AWS_REGION, POC_GLUE_DATABASE, POC_GLUE_CATALOG_NAME

Identifier resolution:

* If ``--database`` and ``--table`` are set, they define the Glue identifier (database may still be
  overridden by ``POC_GLUE_DATABASE`` when ``--contract`` is also passed — same convention as CREATE).
* Else ``--contract`` is required; namespace and table name come from :func:`odcs_to_pyiceberg.render`
  plus POC env overrides on the namespace.

Example::

    cd .cursor/tmp/poc-odcs-ddl
    export AWS_PROFILE=my-dev AWS_REGION=us-east-1 POC_GLUE_DATABASE=m7_dl_context_poc
    python src/apply_alter.py results/changelog-v1-v2.json --contract contracts/poc_table.v2.odcs.yaml

"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any, Mapping

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from changelog_to_alter import AddColumnAction, ChangelogParseError, column_property_dict, parse_changelog
from metadata_snapshot import collect_iceberg_metadata_snapshot
from odcs_loader import OdcsLoaderError, OdcsValidationError, load_and_validate
from odcs_to_pyiceberg import CreateTablePlan, _iceberg_type_for_column, render
from pyiceberg.catalog.glue import GlueCatalog

_GLUE_REGION = "glue.region"
_GLUE_PROFILE = "glue.profile-name"
_S3_REGION = "s3.region"


def _poc_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _glue_catalog_properties() -> dict[str, str]:
    props: dict[str, str] = {}
    region = os.environ.get("AWS_REGION", "").strip()
    if region:
        props[_GLUE_REGION] = region
        # Mirror apply_create: PyArrowFileIO needs s3.region to skip GetBucketLocation.
        props[_S3_REGION] = region
    profile = os.environ.get("AWS_PROFILE", "").strip()
    if profile:
        props[_GLUE_PROFILE] = profile
    return props


def _apply_poc_namespace_override(plan: CreateTablePlan) -> CreateTablePlan:
    db = os.environ.get("POC_GLUE_DATABASE", "").strip()
    if not db or db == plan.namespace:
        return plan
    return replace(plan, namespace=db)


def _load_json_file(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _actions_from_parsed_json(data: Any) -> list[AddColumnAction]:
    if isinstance(data, list):
        out: list[AddColumnAction] = []
        for i, item in enumerate(data):
            if not isinstance(item, Mapping):
                raise ValueError(f"actions[{i}] must be an object")
            out.append(
                AddColumnAction(
                    column_name=str(item["column_name"]),
                    schema_object_key=str(item["schema_object_key"]),
                    logical_type=item.get("logical_type"),
                    physical_type=str(item["physical_type"]),
                    required=bool(item.get("required", False)),
                    description=item.get("description"),
                )
            )
        return out
    if isinstance(data, dict):
        return parse_changelog(data)
    raise ValueError("JSON must be a changelog object or a list of ADD COLUMN actions")


def _table_schema_object(contract: Mapping[str, Any], schema_index: int) -> Mapping[str, Any]:
    schemas = contract.get("schema") or []
    if not schemas:
        raise OdcsLoaderError("contract['schema'] is missing or empty")
    if schema_index < 0 or schema_index >= len(schemas):
        raise OdcsLoaderError(f"schema_index {schema_index} out of range (len(schema)={len(schemas)})")
    obj = schemas[schema_index]
    if not isinstance(obj, Mapping):
        raise OdcsLoaderError(f"schema[{schema_index}] must be an object")
    return obj


def _schema_object_match_keys(table_obj: Mapping[str, Any]) -> set[str]:
    keys: set[str] = set()
    for k in ("name", "id"):
        raw = table_obj.get(k)
        if raw is not None and str(raw).strip():
            keys.add(str(raw).strip())
    return keys


def _filter_actions_for_contract(
    actions: list[AddColumnAction],
    contract: Mapping[str, Any],
    *,
    schema_index: int,
) -> list[AddColumnAction]:
    if not actions:
        return actions
    table_obj = _table_schema_object(contract, schema_index)
    allowed = _schema_object_match_keys(table_obj)
    filtered = [a for a in actions if a.schema_object_key in allowed]
    return filtered


def _resolve_identifier(
    *,
    contract_path: Path | None,
    schema_index: int,
    database: str | None,
    table: str | None,
) -> tuple[str, str]:
    if database and table:
        ns = database.strip()
        if os.environ.get("POC_GLUE_DATABASE", "").strip():
            ns = os.environ.get("POC_GLUE_DATABASE", "").strip()
        return ns, table.strip()

    if contract_path is None:
        raise ValueError("Provide --database and --table, or --contract to resolve the table identifier")

    contract = load_and_validate(contract_path)
    plan = _apply_poc_namespace_override(render(contract, schema_index=schema_index))
    return plan.namespace, plan.table_name


def _write_post_alter_snapshot(
    path: Path,
    *,
    source_input: str,
    identifier: tuple[str, str],
    table: Any,
    applied: list[AddColumnAction],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    snap = collect_iceberg_metadata_snapshot(table, identifier)
    doc = {
        "input": source_input,
        "identifier": [identifier[0], identifier[1]],
        "snapshot_kind": "post_alter_pyiceberg_schema_update",
        "applied_add_columns": [asdict(a) for a in applied],
        "iceberg_metadata": dict(snap),
    }
    path.write_text(json.dumps(doc, indent=2, sort_keys=False), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="POC: apply ADD COLUMN from changelog or actions JSON via PyIceberg update_schema().add_column().",
    )
    parser.add_argument(
        "input_json",
        type=str,
        nargs="?",
        default="-",
        help="Path to changelog JSON or actions list JSON, or '-' for stdin (default: stdin).",
    )
    parser.add_argument(
        "--contract",
        type=Path,
        default=None,
        help="ODCS contract used to resolve Glue identifier and/or filter actions by schema object name/id.",
    )
    parser.add_argument(
        "--schema-index",
        type=int,
        default=0,
        help="Index of the table object in contract['schema'] for filtering / identifier (default: 0).",
    )
    parser.add_argument(
        "--database",
        default=None,
        help="Glue database name (with --table). Overridden by POC_GLUE_DATABASE when set.",
    )
    parser.add_argument(
        "--table",
        default=None,
        help="Iceberg table name in Glue (with --database).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print resolved identifier and planned ADD COLUMN ops; no Glue writes.",
    )
    parser.add_argument(
        "--allow-incompatible",
        action="store_true",
        help="Pass allow_incompatible_changes=True to update_schema (e.g. required columns on older formats).",
    )
    parser.add_argument(
        "--no-skip-existing",
        action="store_true",
        help="Fail if a column already exists instead of skipping that action.",
    )
    parser.add_argument(
        "--metadata-out",
        type=Path,
        default=_poc_root() / "results" / "metadata-after-alter.json",
        help="After ALTER, reload table and write a metadata snapshot JSON here.",
    )
    parser.add_argument(
        "--no-metadata-snapshot",
        action="store_true",
        help="Skip writing metadata-after-alter.json.",
    )
    parser.add_argument(
        "--catalog-name",
        default=os.environ.get("POC_GLUE_CATALOG_NAME", "").strip() or "glue",
        help="GlueCatalog name (default: glue, or POC_GLUE_CATALOG_NAME).",
    )
    args = parser.parse_args(argv)

    contract_path = args.contract
    if contract_path is not None:
        if not contract_path.is_absolute():
            contract_path = (Path.cwd() / contract_path).resolve()
        else:
            contract_path = contract_path.resolve()
        if not contract_path.is_file():
            print(f"error: contract file not found: {contract_path}", file=sys.stderr)
            return 2

    in_arg = args.input_json
    try:
        if in_arg == "-":
            raw = sys.stdin.read()
            data = json.loads(raw) if raw.strip() else None
        else:
            p = Path(in_arg)
            if not p.is_absolute():
                p = (Path.cwd() / p).resolve()
            if not p.is_file():
                print(f"error: input JSON not found: {p}", file=sys.stderr)
                return 2
            data = _load_json_file(p)
            input_display = str(p)
        if in_arg == "-":
            input_display = "(stdin)"
    except json.JSONDecodeError as e:
        print(f"error: invalid JSON: {e}", file=sys.stderr)
        return 2

    if data is None:
        print("error: empty JSON input", file=sys.stderr)
        return 2

    try:
        actions = _actions_from_parsed_json(data)
    except (ChangelogParseError, ValueError, KeyError, TypeError) as e:
        print(f"error: could not build ADD COLUMN actions: {e}", file=sys.stderr)
        return 2

    contract_dict: Mapping[str, Any] | None = None
    if contract_path is not None:
        try:
            contract_dict = load_and_validate(contract_path)
        except OdcsValidationError as e:
            print("error: ODCS validation failed:", file=sys.stderr)
            for msg in e.errors:
                print(f"  {msg}", file=sys.stderr)
            return 1
        except OdcsLoaderError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        before = len(actions)
        actions = _filter_actions_for_contract(actions, contract_dict, schema_index=args.schema_index)
        if not actions and before > 0:
            table_obj = _table_schema_object(contract_dict, args.schema_index)
            keys = _schema_object_match_keys(table_obj)
            print(
                f"error: no actions left after filtering by contract schema object keys {sorted(keys)!r} "
                f"(had {before} action(s) from changelog)",
                file=sys.stderr,
            )
            return 4

    try:
        namespace, table_name = _resolve_identifier(
            contract_path=contract_path,
            schema_index=args.schema_index,
            database=args.database,
            table=args.table,
        )
    except (OdcsLoaderError, OdcsValidationError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    identifier = (namespace, table_name)
    catalog_props = _glue_catalog_properties()

    if args.dry_run:
        print(f"input: {input_display}")
        print(f"identifier: {identifier!r}")
        print(f"glue_catalog_properties: {catalog_props or '(default boto3 chain)'}")
        for a in actions:
            prop = column_property_dict(a)
            try:
                field_type = _iceberg_type_for_column(prop)
            except OdcsLoaderError as e:
                print(f"error: type mapping for column {a.column_name!r}: {e}", file=sys.stderr)
                return 1
            print(
                f"  ADD COLUMN {a.column_name!r} type={field_type} required={a.required} doc={a.description!r}"
            )
        print("dry-run: no Glue API calls.")
        return 0

    catalog = GlueCatalog(args.catalog_name, **catalog_props)
    try:
        tbl = catalog.load_table(identifier)
    except Exception as e:
        print(f"error: load_table failed for {namespace}.{table_name}: {e}", file=sys.stderr)
        return 1

    current_names = {f.name for f in tbl.metadata.schema().fields}

    staged: list[AddColumnAction] = []
    skipped: list[str] = []

    try:
        with tbl.transaction() as txn:
            update = txn.update_schema(allow_incompatible_changes=args.allow_incompatible)
            for a in actions:
                if a.column_name in current_names:
                    if args.no_skip_existing:
                        print(f"error: column already exists: {a.column_name!r}", file=sys.stderr)
                        return 5
                    skipped.append(a.column_name)
                    continue
                prop = column_property_dict(a)
                field_type = _iceberg_type_for_column(prop)
                doc = a.description if (a.description and str(a.description).strip()) else None
                update.add_column(a.column_name, field_type, doc=doc, required=a.required)
                staged.append(a)
                current_names.add(a.column_name)
            if staged:
                update.commit()
    except Exception as e:
        print(f"error: schema update failed: {e}", file=sys.stderr)
        return 1

    if skipped:
        print(f"warning: skipped existing columns: {', '.join(skipped)}", file=sys.stderr)
    if not staged:
        print(f"ok: no new columns to add on {namespace}.{table_name} (all already present or empty action list)")
        return 0

    print(f"ok: applied {len(staged)} ADD COLUMN operation(s) on {namespace}.{table_name}")

    if not args.no_metadata_snapshot:
        try:
            reloaded = catalog.load_table(identifier)
        except Exception as e:
            print(f"error: post-ALTER load_table failed (cannot snapshot metadata): {e}", file=sys.stderr)
            return 1
        out_path = args.metadata_out
        if not out_path.is_absolute():
            out_path = (Path.cwd() / out_path).resolve()
        _write_post_alter_snapshot(
            out_path,
            source_input=input_display,
            identifier=identifier,
            table=reloaded,
            applied=staged,
        )
        print(f"wrote: {out_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
