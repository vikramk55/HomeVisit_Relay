"""Operator migration and explicit synthetic seed entry points."""

import argparse

from .case_store import SqlCaseStore
from .config import Settings
from .database import Database
from .migrations import initialize


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["init-schema", "seed-demo"])
    parser.add_argument("--confirm-synthetic", action="store_true")
    args = parser.parse_args()
    settings = Settings.from_env()
    settings.validate()
    database = Database(settings.database_path, settings.database_url)
    if args.action == "init-schema":
        initialize(database)
    elif args.confirm_synthetic:
        SqlCaseStore(database).seed_if_empty()
    else:
        parser.error("Use --confirm-synthetic for the fictional demonstration dataset.")


if __name__ == "__main__":
    main()
