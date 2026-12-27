"""Maintenance wrapper for the offline AI router shipped in ``ai/route.py``."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    # Keep ``python tools/ai_route.py ...`` usable for maintainers as well as
    # the module form.  The distributed router remains dependency-free.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# This import intentionally follows the direct-script bootstrap above.
from ai.route import RouteResult, main, route_task  # noqa: E402

__all__ = ["RouteResult", "main", "route_task"]


if __name__ == "__main__":
    raise SystemExit(main())
