"""Pure renderer: validated ODCS contract dict → PyIceberg ``Schema``, ``PartitionSpec``, and DDL knobs.

Consumes Iceberg-oriented ``customProperties`` (see ``odcs_loader``) and a Glue server entry for namespace.
No catalog I/O.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Mapping

from pyiceberg.partitioning import PARTITION_FIELD_ID_START, UNPARTITIONED_PARTITION_SPEC, PartitionField, PartitionSpec
from pyiceberg.schema import Schema
from pyiceberg.transforms import (
    BucketTransform,
    DayTransform,
    HourTransform,
    IdentityTransform,
    MonthTransform,
    Transform,
    TruncateTransform,
    UnknownTransform,
    VoidTransform,
    YearTransform,
    parse_transform,
)
from pyiceberg.types import (
    BinaryType,
    BooleanType,
    DateType,
    DecimalType,
    DoubleType,
    FixedType,
    FloatType,
    IntegerType,
    LongType,
    NestedField,
    StringType,
    TimestampType,
    TimestamptzType,
    UUIDType,
)

from odcs_loader import (
    IcebergPartitionTransform,
    OdcsLoaderError,
    extract_iceberg_physical_spec,
)

# Iceberg table property key for format version (metadata / Glue parameters).
_FORMAT_VERSION_PROP = "format-version"


@dataclass(frozen=True)
class CreateTablePlan:
    """Everything ``GlueCatalog.create_table`` needs besides sort order and catalog config."""

    namespace: str
    table_name: str
    schema: Schema
    partition_spec: PartitionSpec
    properties: dict[str, str]
    location: str | None


def _first_glue_database(contract: Mapping[str, Any]) -> str:
    for server in contract.get("servers") or []:
        if not isinstance(server, Mapping):
            continue
        if str(server.get("type") or "").lower() != "glue":
            continue
        db = server.get("database")
        if db is not None and str(db).strip():
            return str(db).strip()
    raise OdcsLoaderError("No server with type 'glue' and non-empty 'database' found in contract['servers']")


def _table_schema_object(contract: Mapping[str, Any], schema_index: int) -> Mapping[str, Any]:
    schemas = contract.get("schema") or []
    if not schemas:
        raise OdcsLoaderError("contract['schema'] is missing or empty")
    if schema_index < 0 or schema_index >= len(schemas):
        raise OdcsLoaderError(f"schema_index {schema_index} out of range (len(schema)={len(schemas)})")
    obj = schemas[schema_index]
    if not isinstance(obj, Mapping):
        raise OdcsLoaderError(f"schema[{schema_index}] must be an object")
    if obj.get("physicalType") != "table":
        raise OdcsLoaderError(
            f"schema[{schema_index}].physicalType must be 'table' (got {obj.get('physicalType')!r})"
        )
    return obj


def _table_name(table_obj: Mapping[str, Any]) -> str:
    for key in ("physicalName", "name"):
        raw = table_obj.get(key)
        if raw is not None and str(raw).strip():
            return str(raw).strip()
    raise OdcsLoaderError("Table schema object must set 'physicalName' or 'name'")


_DECIMAL_RE = re.compile(r"decimal\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)", re.IGNORECASE)
_FIXED_RE = re.compile(r"fixed\s*\[\s*(\d+)\s*\]", re.IGNORECASE)
# Athena/Trino dialect: ``timestamp(6)`` / ``timestamp(6) with time zone``. PyIceberg / Iceberg only
# supports microsecond precision, so the precision number is parsed but not used to build the type.
_TIMESTAMP_PRECISION_RE = re.compile(
    r"timestamp\s*\(\s*\d+\s*\)(?P<tz>\s+with\s+time\s+zone)?", re.IGNORECASE
)


def _iceberg_type_for_column(prop: Mapping[str, Any]) -> Any:
    """Map ODCS ``logicalType`` + ``physicalType`` to a PyIceberg primitive type."""
    logical = str(prop.get("logicalType") or "").strip().lower()
    physical = str(prop.get("physicalType") or "").strip().lower()

    if not physical:
        raise OdcsLoaderError(f"Column {prop.get('name')!r} is missing physicalType")

    dec_m = _DECIMAL_RE.match(physical)
    if dec_m:
        return DecimalType(precision=int(dec_m.group(1)), scale=int(dec_m.group(2)))

    fixed_m = _FIXED_RE.match(physical)
    if fixed_m:
        return FixedType(int(fixed_m.group(1)))

    # physical aliases
    if physical in ("int", "integer", "int32"):
        return IntegerType()
    if physical in ("long", "bigint", "int64"):
        return LongType()
    if physical == "float":
        return FloatType()
    if physical == "double":
        return DoubleType()
    if physical == "boolean":
        return BooleanType()
    if physical == "date":
        return DateType()
    if physical in ("string", "varchar"):
        return StringType()
    if physical in ("binary", "bytes"):
        return BinaryType()
    if physical == "uuid":
        return UUIDType()

    if physical == "timestamp":
        if logical in ("timestamptz", "timestamp_tz", "timestamp with time zone"):
            return TimestamptzType()
        return TimestampType()
    if physical in ("timestamptz", "timestamp_tz"):
        return TimestamptzType()

    ts_m = _TIMESTAMP_PRECISION_RE.fullmatch(physical)
    if ts_m:
        if ts_m.group("tz") or logical in ("timestamptz", "timestamp_tz", "timestamp with time zone"):
            return TimestamptzType()
        return TimestampType()

    raise OdcsLoaderError(
        f"Unsupported type mapping for column {prop.get('name')!r}: "
        f"logicalType={prop.get('logicalType')!r}, physicalType={prop.get('physicalType')!r}"
    )


def _partition_field_name(source_column: str, transform: Transform[Any, Any]) -> str:
    """Mirror PyIceberg's internal partition naming for new specs (see ``_PartitionNameGenerator``)."""
    if isinstance(transform, IdentityTransform):
        return source_column
    if isinstance(transform, BucketTransform):
        return f"{source_column}_bucket_{transform.num_buckets}"
    if isinstance(transform, TruncateTransform):
        return source_column + "_trunc_" + str(transform.width)
    if isinstance(transform, YearTransform):
        return source_column + "_year"
    if isinstance(transform, MonthTransform):
        return source_column + "_month"
    if isinstance(transform, DayTransform):
        return source_column + "_day"
    if isinstance(transform, HourTransform):
        return source_column + "_hour"
    if isinstance(transform, VoidTransform):
        return source_column + "_null"
    if isinstance(transform, UnknownTransform):
        raise OdcsLoaderError(f"Unsupported or unknown partition transform: {transform!r}")
    raise OdcsLoaderError(f"Unsupported partition transform type: {type(transform).__name__}")


def _build_partition_spec(
    iceberg_schema: Schema,
    partition_transforms: tuple[IcebergPartitionTransform, ...],
) -> PartitionSpec:
    if not partition_transforms:
        return UNPARTITIONED_PARTITION_SPEC

    fields: list[PartitionField] = []
    names_seen: set[str] = set()
    for pos, pt in enumerate(partition_transforms):
        col = pt.column
        trans_raw = pt.transform
        transform = parse_transform(trans_raw) if isinstance(trans_raw, str) else trans_raw
        if not isinstance(transform, Transform):
            raise OdcsLoaderError(f"Partition transform for {col!r} must be a string or Transform, got {type(trans_raw).__name__}")

        try:
            source = iceberg_schema.find_field(col)
        except ValueError as e:
            raise OdcsLoaderError(f"Partition column {col!r} not found in Iceberg schema") from e

        pname = _partition_field_name(col, transform)
        if pname in names_seen:
            raise OdcsLoaderError(f"Duplicate partition field name {pname!r} after naming convention")
        names_seen.add(pname)

        fields.append(
            PartitionField(
                source_id=source.field_id,
                field_id=PARTITION_FIELD_ID_START + pos,
                transform=transform,
                name=pname,
            )
        )

    spec = PartitionSpec(*fields)
    spec.check_compatible(iceberg_schema)
    return spec


def _identifier_field_ids(column_props: list[Mapping[str, Any]], field_id_by_name: dict[str, int]) -> list[int]:
    ids: list[int] = []
    for prop in column_props:
        if prop.get("primaryKey"):
            name = prop.get("name")
            if name is None:
                continue
            fid = field_id_by_name.get(str(name))
            if fid is not None:
                ids.append(fid)
    return ids


def render(contract: Mapping[str, Any], *, schema_index: int = 0) -> CreateTablePlan:
    """Build a :class:`CreateTablePlan` from a parsed ODCS contract dict (ideally schema-validated)."""
    table_obj = _table_schema_object(contract, schema_index)
    phys = extract_iceberg_physical_spec(table_obj)

    namespace = _first_glue_database(contract)
    table_name = _table_name(table_obj)

    raw_props = list(table_obj.get("properties") or [])
    columns: list[Mapping[str, Any]] = [p for p in raw_props if isinstance(p, Mapping)]
    if not columns:
        raise OdcsLoaderError("Table schema object has no column definitions in 'properties'")

    nested_fields: list[NestedField] = []
    field_id_by_name: dict[str, int] = {}
    for i, prop in enumerate(columns, start=1):
        cname = prop.get("name")
        if cname is None or not str(cname).strip():
            raise OdcsLoaderError(f"schema[{schema_index}].properties[{i - 1}] missing non-empty 'name'")
        name = str(cname).strip()
        if name in field_id_by_name:
            raise OdcsLoaderError(f"Duplicate column name {name!r}")

        field_type = _iceberg_type_for_column(prop)
        required = bool(prop.get("required"))
        doc = prop.get("description")
        doc_s = str(doc) if doc is not None and str(doc).strip() else None

        nested_fields.append(
            NestedField(
                field_id=i,
                name=name,
                field_type=field_type,
                required=required,
                doc=doc_s,
            )
        )
        field_id_by_name[name] = i

    identifier_ids = _identifier_field_ids(columns, field_id_by_name)
    iceberg_schema = Schema(*nested_fields, identifier_field_ids=identifier_ids)

    partition_spec = _build_partition_spec(iceberg_schema, phys.partition_transforms)

    properties: dict[str, str] = dict(phys.tbl_properties)
    if phys.format_version:
        properties[_FORMAT_VERSION_PROP] = phys.format_version

    return CreateTablePlan(
        namespace=namespace,
        table_name=table_name,
        schema=iceberg_schema,
        partition_spec=partition_spec,
        properties=properties,
        location=phys.location,
    )


__all__ = ["CreateTablePlan", "render"]
