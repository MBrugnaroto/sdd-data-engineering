from dataclasses import dataclass

from pyspark.sql import SparkSession

from ..config import ETLConfig
from ..utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class Transform:
    """Transformation stage — apply business logic and add audit columns.

    Class skeleton only. Implement your own methods (e.g. ``consolidate``,
    ``build_table``, ``build_table_history_structure``) according to the
    needs of your pipeline. Remember that every final row must carry the
    audit columns ``dl_applied_by``, ``dl_created_at`` and ``dl_updated_at``.
    """

    spark: SparkSession
    config: ETLConfig
