from logging import INFO, Logger, StreamHandler, getLogger

from pythonjsonlogger import jsonlogger


def setup_logging(level: int = INFO) -> None:
    """Configure structured JSON logging optimized for CloudWatch.

    Sets up the root logger with JSON formatting so that all modules
    using ``get_logger(__name__)`` automatically emit structured logs.

    This function should be called once at the entry point of the application
    (e.g., ``main()`` in the pipeline script or ``lambda_handler`` for Lambda).
    """
    handler = StreamHandler()
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
        rename_fields={"asctime": "timestamp", "levelname": "level"},
    )
    handler.setFormatter(formatter)

    root = getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(handler)


def get_logger(name: str) -> Logger:
    """Return a named logger (thin wrapper over the stdlib getLogger)."""
    return getLogger(name)
