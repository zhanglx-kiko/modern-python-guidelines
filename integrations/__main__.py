"""Run explicitly requested optional suites. Never report missing tests as passing."""

import argparse
import asyncio
import importlib.metadata
import platform
import sys
import traceback
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "suite",
        choices=("all", "django", "mysql", "postgres"),
        default="all",
        nargs="?",
    )
    args = parser.parse_args()
    if (
        sys.prefix == sys.base_prefix
        or sys.implementation.name != "cpython"
        or sys.version_info.releaselevel != "final"
        or platform.python_version() != "3.14.11"
        or not __debug__
    ):
        print("NOT RUN: use an isolated CPython 3.14.11 final without optimization")
        return 2
    lock = Path(__file__).with_name("requirements.txt")
    for line in lock.read_text(encoding="utf-8").splitlines():
        if "==" in line:
            package, version = line.split()[0].split("==")
            try:
                if importlib.metadata.version(package) == version:
                    continue
            except importlib.metadata.PackageNotFoundError:
                pass
            print(f"NOT RUN: install locked {package} in the integrations venv")
            return 2
    from .check_django import check_django
    from .check_orders import check_http
    from .databases import MYSQL, POSTGRES, fresh_database

    if args.suite in ("all", "django"):
        check_django()
        print("PASS django: async client, ORM, transaction rollback, lazy evaluation")
    for suite, database in (("mysql", MYSQL), ("postgres", POSTGRES)):
        if args.suite in ("all", suite):
            with fresh_database(database) as engine:
                asyncio.run(check_http(engine))
            print(
                f"PASS {suite}: HTTP decisions, replay, rollback, FK, unique and CAS races"
            )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        # DB drivers can include credentials, statement parameters and host names.
        print(f"FAILED: {type(exc).__name__}", file=sys.stderr)
        for frame in traceback.extract_tb(exc.__traceback__):
            if Path(frame.filename).parent == Path(__file__).parent:
                print(
                    f"{Path(frame.filename).name}:{frame.lineno} {frame.name}",
                    file=sys.stderr,
                )
        sys.exit(1)
