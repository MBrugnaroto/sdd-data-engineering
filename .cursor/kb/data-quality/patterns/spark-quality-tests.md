# Spark Quality Tests

> **Purpose**: PySpark quality assertions, DataFrame validation, GE with Spark, reusable quality checks
> **MCP Validated**: 2026-03-26

## When to Use

- Validating data quality within PySpark ETL pipelines
- Enforcing primary key uniqueness and not-null constraints on DataFrames
- Checking referential integrity between Spark tables
- Building reusable quality assertion libraries for Spark jobs
- Running Great Expectations with a Spark backend

## Implementation

### PySpark Quality Assertions

```python
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F


class DataQualityChecker:
    """Reusable quality assertions for PySpark DataFrames."""

    def __init__(self, df: DataFrame, table_name: str):
        self.df = df
        self.table_name = table_name
        self.errors: list[str] = []

    def assert_not_null(self, *columns: str) -> "DataQualityChecker":
        for col in columns:
            null_count = self.df.filter(F.col(col).isNull()).count()
            if null_count > 0:
                self.errors.append(
                    f"{self.table_name}.{col}: {null_count} null values")
        return self

    def assert_unique(self, *columns: str) -> "DataQualityChecker":
        total = self.df.count()
        distinct = self.df.select(*columns).distinct().count()
        if total != distinct:
            self.errors.append(
                f"{self.table_name}[{','.join(columns)}]: "
                f"{total - distinct} duplicate rows")
        return self

    def assert_values_in(self, column: str, valid: list) -> "DataQualityChecker":
        invalid = self.df.filter(~F.col(column).isin(valid)).count()
        if invalid > 0:
            self.errors.append(
                f"{self.table_name}.{column}: {invalid} invalid values")
        return self

    def assert_min(self, column: str, min_val: float) -> "DataQualityChecker":
        actual_min = self.df.agg(F.min(column)).collect()[0][0]
        if actual_min is not None and actual_min < min_val:
            self.errors.append(
                f"{self.table_name}.{column}: min={actual_min} < {min_val}")
        return self

    def assert_row_count_between(
        self, min_rows: int, max_rows: int
    ) -> "DataQualityChecker":
        count = self.df.count()
        if not (min_rows <= count <= max_rows):
            self.errors.append(
                f"{self.table_name}: row_count={count} "
                f"not in [{min_rows}, {max_rows}]")
        return self

    def assert_referential_integrity(
        self, column: str, ref_df: DataFrame, ref_column: str
    ) -> "DataQualityChecker":
        orphans = (
            self.df.join(ref_df, self.df[column] == ref_df[ref_column], "left_anti")
            .count()
        )
        if orphans > 0:
            self.errors.append(
                f"{self.table_name}.{column}: {orphans} orphan records")
        return self

    def assert_freshness_hours(
        self, column: str, max_hours: float
    ) -> "DataQualityChecker":
        max_ts = self.df.agg(F.max(column)).collect()[0][0]
        if max_ts is not None:
            from datetime import datetime, timezone
            staleness = (datetime.now(timezone.utc) - max_ts).total_seconds() / 3600
            if staleness > max_hours:
                self.errors.append(
                    f"{self.table_name}.{column}: "
                    f"staleness={staleness:.1f}h > {max_hours}h")
        return self

    def validate(self) -> bool:
        if self.errors:
            raise AssertionError(
                f"Quality check failed for {self.table_name}:\n"
                + "\n".join(f"  - {e}" for e in self.errors))
        return True
```

### Usage in a Pipeline

```python
spark = SparkSession.builder.getOrCreate()

orders = spark.table("silver.orders")
customers = spark.table("silver.customers")

(
    DataQualityChecker(orders, "silver.orders")
    .assert_not_null("order_id", "customer_id", "amount")
    .assert_unique("order_id")
    .assert_values_in("status", ["pending", "completed", "cancelled", "refunded"])
    .assert_min("amount", 0)
    .assert_row_count_between(1_000, 10_000_000)
    .assert_referential_integrity("customer_id", customers, "customer_id")
    .assert_freshness_hours("updated_at", max_hours=2.0)
    .validate()
)
```

### Great Expectations with Spark

```python
import great_expectations as gx
from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
orders_df = spark.table("silver.orders")

context = gx.get_context()

datasource = context.data_sources.add_spark("spark_source", spark_config={})
data_asset = datasource.add_dataframe_asset("orders")
batch = data_asset.add_batch_definition_whole_dataframe("full_batch")

suite = context.suites.add(gx.ExpectationSuite(name="orders_spark_quality"))

suite.add_expectation(
    gx.expectations.ExpectColumnValuesToNotBeNull(column="order_id"))
suite.add_expectation(
    gx.expectations.ExpectColumnValuesToBeUnique(column="order_id"))
suite.add_expectation(
    gx.expectations.ExpectColumnValuesToBeInSet(
        column="status",
        value_set=["pending", "completed", "cancelled", "refunded"]))
suite.add_expectation(
    gx.expectations.ExpectColumnValuesToBeBetween(
        column="amount", min_value=0, max_value=1_000_000))

validation_def = context.validation_definitions.add(
    gx.ValidationDefinition(
        name="orders_spark_validation",
        data=batch,
        suite=suite))

checkpoint = context.checkpoints.add(
    gx.Checkpoint(
        name="orders_spark_checkpoint",
        validation_definitions=[validation_def]))

result = checkpoint.run(batch_parameters={"dataframe": orders_df})
print(f"Success: {result.success}")
```

### pytest Integration

```python
import pytest
from pyspark.sql import SparkSession


@pytest.fixture(scope="session")
def spark():
    return (
        SparkSession.builder
        .master("local[*]")
        .config("spark.sql.shuffle.partitions", "2")
        .getOrCreate()
    )


def test_orders_completeness(spark):
    orders = spark.table("silver.orders")
    null_count = orders.filter("order_id IS NULL").count()
    assert null_count == 0, f"Found {null_count} null order_ids"


def test_orders_uniqueness(spark):
    orders = spark.table("silver.orders")
    total = orders.count()
    distinct = orders.select("order_id").distinct().count()
    assert total == distinct, f"{total - distinct} duplicate order_ids"


def test_orders_referential_integrity(spark):
    orders = spark.table("silver.orders")
    customers = spark.table("silver.customers")
    orphans = orders.join(
        customers,
        orders.customer_id == customers.customer_id,
        "left_anti"
    ).count()
    assert orphans == 0, f"{orphans} orphan orders without matching customer"


def test_orders_freshness(spark):
    from pyspark.sql import functions as F
    from datetime import datetime, timezone

    orders = spark.table("silver.orders")
    max_ts = orders.agg(F.max("updated_at")).collect()[0][0]
    staleness_hours = (
        datetime.now(timezone.utc) - max_ts
    ).total_seconds() / 3600
    assert staleness_hours < 2.0, f"Data is {staleness_hours:.1f}h stale"
```

## Configuration

| Approach | Best For | Complexity |
|----------|----------|------------|
| `DataQualityChecker` class | Inline pipeline validation | Low |
| Great Expectations + Spark | Rich reporting, expectation suites | Medium |
| pytest + PySpark | CI/CD test suites, pre-merge checks | Low |
| Soda + Spark SQL | Contract-based quality checks | Low |

## Common Mistakes

### Wrong

```python
# Checking quality AFTER writing to gold — too late
gold_df = transform(silver_df)
gold_df.write.mode("overwrite").saveAsTable("gold.orders")
assert gold_df.count() > 0  # damage already done if bad data
```

### Correct

```python
# Validate BEFORE writing — fail fast
silver_df = spark.table("silver.orders")
(
    DataQualityChecker(silver_df, "silver.orders")
    .assert_not_null("order_id", "customer_id")
    .assert_unique("order_id")
    .assert_row_count_between(100, 10_000_000)
    .validate()
)
gold_df = transform(silver_df)
gold_df.write.mode("overwrite").saveAsTable("gold.orders")
```

## See Also

- [great-expectations](../patterns/great-expectations.md)
- [schema-validation](../patterns/schema-validation.md)
