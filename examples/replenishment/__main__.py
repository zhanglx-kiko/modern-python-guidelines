"""CLI entry point for line-by-line replenishment JSON Lines import.

Exit codes (same table as handbook chapter 17 / PY-CLI-001):
    0: Import succeeded with zero record-level errors (including empty input).
    2: CLI usage error (argparse's own default; kept as-is).
    1: Runtime failure: file I/O failure or UTF-8 decoding error.
    3: Import completed, but one or more records failed validation.

Output encoding:
    Structured JSON is serialized with ``ensure_ascii=True`` (RFC 8259 ASCII-safe
    JSON) and ``allow_nan=False``, so stdout remains valid, lossless, and
    machine-parseable across both UTF-8 and default Windows locale encodings
    (such as GBK on CPython 3.11 / 3.14 without ``PYTHONUTF8=1``).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from examples.replenishment.importer import import_replenishment_file


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m examples.replenishment",
        description="Import replenishment records from a UTF-8 JSON Lines file.",
        epilog=(
            "exit codes: 0 success, 2 usage error, 1 runtime failure "
            "(unreadable file / bad UTF-8), 3 some records rejected"
        ),
    )
    parser.add_argument(
        "input_file",
        help="Path to the UTF-8 JSON Lines replenishment file.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        # argparse already chose the code: 0 for --help, 2 for usage
        # errors. Keep it; remapping 2 would blur usage vs runtime.
        return exc.code if isinstance(exc.code, int) else 2

    try:
        report = import_replenishment_file(args.input_file)
    except (OSError, UnicodeDecodeError) as exc:
        safe_path = ascii(str(args.input_file))
        safe_reason = ascii(str(exc))
        print(
            f"error: failed to read input file {safe_path}: {safe_reason}",
            file=sys.stderr,
        )
        return 1

    serialized = json.dumps(
        report.to_dict(),
        ensure_ascii=True,
        allow_nan=False,
        indent=2,
    )
    print(serialized)
    if report.failed_count > 0:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
