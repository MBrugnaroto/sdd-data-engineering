import sys
from dataclasses import asdict, dataclass, field
from datetime import date

from .args import Args


@dataclass
class ETLConfig:
    start_date: date
    end_date: date
    env: str
    evolve_schema: bool

    layer: str
    squad: str
    database_name: str
    table_name: str
    primary_key: list[str] = field(default_factory=list)

    def __post_init__(self):
        bucket_suffix = '-hml' if self.env.upper() != "PROD" else ''
        self.consolidation_date = self.start_date
        self.applied_by: str = sys.argv[0].split("/")[-1]
        self.source_layer: str = "context" if self.layer == "semantic" else "raw"
        self.output_bucket = f's3a://m7-us-east-1-{self.layer}-zone{bucket_suffix}/{self.squad}'

    @property
    def year(self) -> str:
        return str(self.consolidation_date.year)

    @property
    def month(self) -> str:
        return str(self.consolidation_date.month).zfill(2)

    @property
    def day(self) -> str:
        return str(self.consolidation_date.day).zfill(2)

    @classmethod
    def from_args(
        cls,
        args: Args,
        layer: str,
        squad: str,
        database_name: str,
        table_name: str,
        primary_key: list[str] | None = None,
    ) -> "ETLConfig":
        return cls(
            **asdict(args),
            layer=layer,
            squad=squad,
            database_name=database_name,
            table_name=table_name,
            primary_key=primary_key or [],
        )

    def new_consolidation(self, consolidation_date: date):
        self.consolidation_date = consolidation_date
