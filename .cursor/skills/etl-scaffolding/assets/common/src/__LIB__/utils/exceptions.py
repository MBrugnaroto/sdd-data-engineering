"""Custom exception hierarchy for ETL pipelines."""


class ETLException(Exception):
    """Base exception for all ETL errors."""


class DataValidationError(ETLException):
    """Data validation failure."""


class SchemaValidationError(DataValidationError):
    """Schema mismatch between expected and actual."""

    def __init__(self, expected_schema: str, actual_schema: str) -> None:
        self.expected = expected_schema
        self.actual = actual_schema
        super().__init__(f"Schema mismatch. Expected: {expected_schema}, Got: {actual_schema}")


class DataQualityError(DataValidationError):
    """Data quality check failure."""

    def __init__(self, metric: str, expected: float, actual: float) -> None:
        self.metric = metric
        self.expected = expected
        self.actual = actual
        super().__init__(
            f"Quality check failed for {metric}. Expected >= {expected}, Got: {actual}"
        )


class ExternalSystemError(ETLException):
    """Communication failure with external system."""


class APIConnectionError(ExternalSystemError):
    """API connection failure."""


class S3AccessError(ExternalSystemError):
    """S3 access failure."""
