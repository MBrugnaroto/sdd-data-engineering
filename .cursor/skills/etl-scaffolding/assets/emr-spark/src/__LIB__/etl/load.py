from dataclasses import dataclass

from ..config import ETLConfig
from ..context import ETLContext
from ..utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class Load:
    """Loading stage — persist transformed data to the target Iceberg table.

    Class skeleton only. Implement your own write method(s) using the
    write strategy that fits your use case:

    - ``INSERT OVERWRITE`` for dimensions / full recomputation.
    - Partition-level overwrite (``INSERT OVERWRITE ... WHERE partition``)
      for history/fact tables.
    - ``MERGE INTO ... WHEN MATCHED ... WHEN NOT MATCHED INSERT`` for upserts.
      (Requires ``config.primary_key``.)

    Keep the implementation close to SQL strings (``self.ctx.spark.sql(SQL)``)
    — this makes the write semantics explicit and easy to review.
    """

    ctx: ETLContext
    config: ETLConfig
