"""CLI: load ODCS contract, render PyIceberg plan, call GlueCatalog.create_table (DEV).

After a successful CREATE, reloads the table, writes ``results/metadata-after-create.json``
(P2: format-version + TBLPROPERTIES vs contract), and exits 6 if validation fails.

Environment variables (Glue / boto3):

  AWS_PROFILE       Optional. Mapped to PyIceberg ``glue.profile-name``.
  AWS_REGION        Optional but recommended. Mapped to ``glue.region`` (else boto3 default chain).

POC overrides:

  POC_GLUE_DATABASE If set, replaces the Glue namespace/database taken from the contract's
                    first ``servers[type=glue].database`` entry (same database string passed to
                    ``create_table`` identifier).
  POC_S3_BASE       If set, overrides Iceberg table ``location``. Convention: base prefix
                    ``s3://bucket/prefix`` becomes ``.../prefix/<table_name>``. If the base path
                    already ends with ``/<table_name>``, it is used as-is (no duplicate segment).

  POC_GLUE_CATALOG_NAME  Optional label for :class:`GlueCatalog` (default: ``glue``).

Example::

    cd .cursor/tmp/poc-odcs-ddl
    export AWS_PROFILE=my-dev AWS_REGION=us-east-1
    export POC_GLUE_DATABASE=m7_dl_context_poc
    python src/apply_create.py --contract contracts/poc_table.v1.odcs.yaml

"""
from __future__ import annotations

import argparse
import os
import sys
from dataclasses import replace
from pathlib import Path, PurePosixPath

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from metadata_snapshot import (
    collect_iceberg_metadata_snapshot,
    validate_format_version_and_tblproperties,
    write_metadata_after_create,
)
from odcs_loader import (
    OdcsLoaderError,
    OdcsValidationError,
    extract_iceberg_physical_spec_from_contract,
    load_and_validate,
)
from odcs_to_pyiceberg import CreateTablePlan, render
from pyiceberg.catalog.glue import GlueCatalog
from pyiceberg.exceptions import TableAlreadyExistsError

_GLUE_REGION = "glue.region"
_GLUE_PROFILE = "glue.profile-name"
_S3_REGION = "s3.region"


def _poc_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _default_contract_path() -> Path:
    return _poc_root() / "contracts" / "poc_table.v1.odcs.yaml"


def _location_from_poc_s3_base(base: str, table_name: str) -> str:
    """Resolve table root under POC_S3_BASE without duplicating ``table_name``."""
    b = base.strip().rstrip("/")
    if PurePosixPath(b).name == table_name:
        return b
    return f"{b}/{table_name}"


def _glue_catalog_properties() -> dict[str, str]:
    props: dict[str, str] = {}
    region = os.environ.get("AWS_REGION", "").strip()
    if region:
        props[_GLUE_REGION] = region
        # Required so PyArrowFileIO knows the S3 bucket region without an extra
        # GetBucketLocation call (which fails as HTTP 400 / "Unable to resolve region"
        # when the role lacks s3:GetBucketLocation or the default endpoint is wrong).
        props[_S3_REGION] = region
    profile = os.environ.get("AWS_PROFILE", "").strip()
    if profile:
        props[_GLUE_PROFILE] = profile
    return props


def _s3_filio_props_from_catalog_props(catalog_props: dict[str, str]) -> dict[str, str]:
    """Subset of catalog props that must also live on the table (so FileIO instantiated from
    table metadata sees them). Without this, PyArrowFileIO falls back to ``GetBucketLocation``
    and may fail with an opaque HTTP 400 even when ``s3.region`` was set on the catalog.
    """
    return {k: v for k, v in catalog_props.items() if k.startswith("s3.")}


def _apply_poc_env_overrides(plan: CreateTablePlan) -> CreateTablePlan:
    db = os.environ.get("POC_GLUE_DATABASE", "").strip()
    s3_base = os.environ.get("POC_S3_BASE", "").strip()

    namespace = db if db else plan.namespace
    location = plan.location
    if s3_base:
        location = _location_from_poc_s3_base(s3_base, plan.table_name)

    if namespace == plan.namespace and location == plan.location:
        return plan
    return replace(plan, namespace=namespace, location=location)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Apply CREATE TABLE Iceberg via PyIceberg GlueCatalog from an ODCS contract.",
    )
    parser.add_argument(
        "--contract",
        type=Path,
        default=_default_contract_path(),
        help="Path to ODCS YAML/JSON (default: contracts/poc_table.v1.odcs.yaml under this POC).",
    )
    parser.add_argument(
        "--schema-index",
        type=int,
        default=0,
        help="Index of the table object in contract['schema'] (default: 0).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print resolved plan and catalog config; do not call Glue.",
    )
    parser.add_argument(
        "--metadata-out",
        type=Path,
        default=_poc_root() / "results" / "metadata-after-create.json",
        help="After CREATE, reload table and write metadata snapshot + P2 validation JSON here.",
    )
    parser.add_argument(
        "--no-metadata-snapshot",
        action="store_true",
        help="Skip writing metadata-after-create.json and skip P2 validation (not recommended).",
    )
    parser.add_argument(
        "--catalog-name",
        default=os.environ.get("POC_GLUE_CATALOG_NAME", "").strip() or "glue",
        help="Name passed to GlueCatalog (default: glue, or POC_GLUE_CATALOG_NAME).",
    )
    args = parser.parse_args(argv)

    contract_path = args.contract
    if not contract_path.is_absolute():
        contract_path = (Path.cwd() / contract_path).resolve()
    else:
        contract_path = contract_path.resolve()

    if not contract_path.is_file():
        print(f"error: contract file not found: {contract_path}", file=sys.stderr)
        return 2

    try:
        contract = load_and_validate(contract_path)
        plan = render(contract, schema_index=args.schema_index)
    except OdcsValidationError as e:
        print("error: ODCS validation failed:", file=sys.stderr)
        for msg in e.errors:
            print(f"  {msg}", file=sys.stderr)
        return 1
    except OdcsLoaderError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    plan = _apply_poc_env_overrides(plan)
    catalog_props = _glue_catalog_properties()

    if args.dry_run:
        print(f"contract: {contract_path}")
        print(f"identifier: ({plan.namespace!r}, {plan.table_name!r})")
        print(f"location: {plan.location!r}")
        print(f"partition_spec_id: {plan.partition_spec.spec_id}")
        print(f"table_properties: {plan.properties}")
        print(f"glue_catalog_properties: {catalog_props or '(default boto3 chain)'}")
        print("dry-run: no Glue API calls.")
        return 0

    catalog = GlueCatalog(args.catalog_name, **catalog_props)
    # Merge S3 FileIO props into the table-level properties so the FileIO that PyIceberg
    # spins up to write metadata.json on S3 sees the same region/profile/credentials as
    # the catalog client. Table-level user properties take precedence if both define a key.
    s3_props = _s3_filio_props_from_catalog_props(catalog_props)
    table_properties = {**s3_props, **plan.properties}
    try:
        catalog.create_table(
            identifier=(plan.namespace, plan.table_name),
            schema=plan.schema,
            location=plan.location,
            partition_spec=plan.partition_spec,
            properties=table_properties,
        )
    except TableAlreadyExistsError as e:
        print(f"error: table already exists ({plan.namespace}.{plan.table_name}): {e}", file=sys.stderr)
        return 3
    except Exception as e:
        print(f"error: create_table failed: {e}", file=sys.stderr)
        return 1

    loc = plan.location or "(default warehouse)"
    print(f"ok: created Iceberg table {plan.namespace}.{plan.table_name} location={loc!r}")

    if not args.no_metadata_snapshot:
        identifier = (plan.namespace, plan.table_name)
        try:
            loaded = catalog.load_table(identifier)
        except Exception as e:
            print(f"error: post-CREATE load_table failed (cannot snapshot metadata): {e}", file=sys.stderr)
            return 1

        phys = extract_iceberg_physical_spec_from_contract(contract, schema_index=args.schema_index)
        snapshot = collect_iceberg_metadata_snapshot(loaded, identifier)
        p2_errors = validate_format_version_and_tblproperties(
            snapshot,
            expected_format_version=phys.format_version,
            expected_tbl_properties=phys.tbl_properties,
        )

        out_path = args.metadata_out
        if not out_path.is_absolute():
            out_path = (Path.cwd() / out_path).resolve()
        write_metadata_after_create(
            out_path,
            contract_path=str(contract_path),
            snapshot=snapshot,
            validation_errors=p2_errors,
        )
        print(f"wrote: {out_path}")
        if p2_errors:
            print("error: P2 validation failed (format-version and/or TBLPROPERTIES vs contract):", file=sys.stderr)
            for msg in p2_errors:
                print(f"  {msg}", file=sys.stderr)
            return 6

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
