from argparse import ArgumentParser
from dataclasses import dataclass
from datetime import date, datetime, timedelta


@dataclass
class Args:
    start_date: date
    end_date: date
    env: str
    evolve_schema: bool

    def __post_init__(self) -> None:
        if self.start_date > self.end_date:
            raise ValueError(
                f"start_date ({self.start_date}) must be <= end_date ({self.end_date})"
            )

    @staticmethod
    def _read_date(s: str) -> date:
        return datetime.strptime(s, "%Y-%m-%d").date()

    @classmethod
    def parse(cls) -> "Args":
        yesterday: date = (datetime.now() - timedelta(days=1)).date()

        parser = ArgumentParser()
        parser.add_argument("--start-date", type=Args._read_date, required=False, default=yesterday)
        parser.add_argument("--end-date", type=Args._read_date, required=False, default=datetime.now().date())
        parser.add_argument("--env", type=str, required=False, default="dev")
        parser.add_argument("--evolve-schema", action="store_true")
        args, _others = parser.parse_known_args()

        return cls(**vars(args))
