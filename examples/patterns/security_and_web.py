"""Compliant configuration security/redaction and HTTP precondition/conflict patterns.

Covers PY-SEC-001 (A2) and PY-WEB-001 (A6).
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal


class ConfigValidationError(ValueError):
    """Startup configuration error carrying only the config key and safe reason."""

    def __init__(self, key: str, reason: str) -> None:
        super().__init__(f"Invalid configuration for {key}: {reason}")
        self.key = key
        self.reason = reason


@dataclass(frozen=True, slots=True)
class ServiceConfig:
    """Validated immutable service config with ``repr=False`` on secret fields.

    Ref: PY-SEC-001. Note that ``field(repr=False)`` suppresses the secret in
    ``repr(cfg)`` only; external logs and error boundaries must still enforce
    explicit redaction and never serialize raw config objects or exception
    internals.
    """

    api_base_url: str
    api_token: str = field(repr=False)
    timeout_seconds: float = 5.0


def load_service_config(env: Mapping[str, str]) -> ServiceConfig:
    """Parse and fail-fast validate startup configuration without leaking raw values.

    Ref: PY-SEC-001. Uses ``raise ConfigValidationError(...) from None`` when
    parsing fails so neither ``str(err)`` nor default ``traceback.format_exception``
    echoes raw secret or untrusted configuration values. Note that ``from None``
    sets ``__suppress_context__ = True`` for default formatting rather than
    deleting ``__context__``; external boundaries must never inspect/serialize
    exception internals or frame locals.
    """
    base_url = env.get("APP_API_BASE_URL", "").strip()
    if not base_url.startswith("https://"):
        raise ConfigValidationError("APP_API_BASE_URL", "must use https://")

    token = env.get("APP_API_TOKEN", "").strip()
    if not token:
        raise ConfigValidationError("APP_API_TOKEN", "missing required secret value")

    raw_timeout = env.get("APP_TIMEOUT_SECONDS", "5.0").strip()
    try:
        timeout = float(raw_timeout)
    except ValueError:
        raise ConfigValidationError(
            "APP_TIMEOUT_SECONDS",
            "must be a valid decimal float",
        ) from None

    if not math.isfinite(timeout) or not (0.1 <= timeout <= 60.0):
        raise ConfigValidationError(
            "APP_TIMEOUT_SECONDS",
            "must be finite and between 0.1 and 60.0",
        )

    return ServiceConfig(
        api_base_url=base_url,
        api_token=token,
        timeout_seconds=timeout,
    )


def format_public_config_error(exc: ConfigValidationError) -> str:
    """Format a safe public/log error string containing only key name and safe reason."""
    return f"config_error key={exc.key} reason={exc.reason}"


@dataclass(frozen=True, slots=True)
class OrderResourceState:
    """Persisted server-side state of an order resource exposed over HTTP."""

    order_no: str
    etag: str
    version: int
    boxes: int
    last_idempotency_key: str | None = None
    last_idempotency_boxes: int | None = None
    last_expected_version: int | None = None


@dataclass(frozen=True, slots=True)
class OrderUpdateRequest:
    """Incoming HTTP update request separating header preconditions from body fields."""

    new_boxes: int
    if_match: str | None = None
    expected_version: int | None = None
    idempotency_key: str | None = None


@dataclass(frozen=True, slots=True)
class HttpUpdateDecision:
    """Explicit HTTP status, write decision, and client recovery action (RFC 9110)."""

    status_code: Literal[200, 400, 409, 412]
    should_write: bool
    error_code: str | None
    client_action: str


# RFC 9110 §8.8.3. The caller combines repeated field lines and limits size.
_ENTITY_TAG = re.compile(r'(?:W/)?"[\x21\x23-\x7e\x80-\xff]*"')


def matches_existing_if_match(field: str, etag: str) -> bool:
    """Parse one combined field for an existing resource, validating even after a hit."""
    value = field.strip(" \t")
    if value == "*":
        return True
    matched = seen = False
    pos = 0
    while pos < len(value):
        if value[pos] in " \t,":  # OWS or empty list member (§5.6.1)
            pos += 1
            continue
        tag = _ENTITY_TAG.match(value, pos)
        if tag is None:
            raise ValueError("invalid If-Match member")
        seen = True
        if not tag[0].startswith("W/") and tag[0] == etag:
            matched = True
        pos = tag.end()
        while pos < len(value) and value[pos] in " \t":
            pos += 1
        if pos < len(value) and value[pos] != ",":
            raise ValueError("missing If-Match separator")
    if not seen:
        raise ValueError("empty If-Match")
    return matched


def evaluate_order_update_request(
    current: OrderResourceState,
    req: OrderUpdateRequest,
) -> HttpUpdateDecision:
    """PY-WEB-001. Decide for an authorized request and an existing order.

    The last successful key and payload are scoped to this caller and order.
    This offline decision assumes an atomic check and write by its caller.
    """
    try:
        matches = req.if_match is None or matches_existing_if_match(
            req.if_match, current.etag
        )
    except ValueError:
        return HttpUpdateDecision(400, False, "invalid_if_match", "correct_condition")

    if (
        req.idempotency_key is not None
        and req.idempotency_key == current.last_idempotency_key
    ):
        if not req.idempotency_key.strip() or (req.new_boxes, req.expected_version) != (
            current.last_idempotency_boxes,
            current.last_expected_version,
        ):
            return HttpUpdateDecision(
                409, False, "idempotency_key_payload_mismatch", "review_request"
            )
        if req.new_boxes == current.boxes:
            return HttpUpdateDecision(
                200, False, None, "replay_cached_success_response"
            )
        return HttpUpdateDecision(409, False, "replay_state_changed", "reconcile_order")

    # Normal request checks precede evaluation of HTTP preconditions (§13.2).
    if req.expected_version is not None and req.expected_version != current.version:
        return HttpUpdateDecision(
            409, False, "order_version_conflict", "reload_latest_version_and_resubmit"
        )
    if not matches:
        return HttpUpdateDecision(
            412,
            False,
            "precondition_failed",
            "refresh_resource_etag_and_reconcile_before_retry",
        )
    return HttpUpdateDecision(200, True, None, "apply_update")
