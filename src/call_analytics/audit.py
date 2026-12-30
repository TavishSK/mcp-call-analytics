"""Audit logging for MCP tool invocations."""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from typing import Any, TypeVar

ROOT_DIR = Path(__file__).resolve().parents[2]
LOG_DIR = ROOT_DIR / "logs"
LOG_PATH = LOG_DIR / "tool_calls.log"

LOG_DIR.mkdir(parents=True, exist_ok=True)

LOGGER = logging.getLogger("call_analytics.audit")
LOGGER.setLevel(logging.INFO)
LOGGER.propagate = False

if not LOGGER.handlers:
    handler = logging.FileHandler(
        LOG_PATH,
        encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter("%(message)s"))
    LOGGER.addHandler(handler)

T = TypeVar("T")

SECRET_PATTERN = re.compile(
    r"password|secret|token|api[_-]?key|authorization|credential",
    re.IGNORECASE,
)


def sanitize_inputs(value: Any) -> Any:
    """Redact secret-like fields before writing audit records."""

    if isinstance(value, Mapping):
        safe = {}

        for key, item in value.items():
            key_string = str(key)

            if SECRET_PATTERN.search(key_string):
                safe[key_string] = "[REDACTED]"
            else:
                safe[key_string] = sanitize_inputs(item)

        return safe

    if isinstance(value, (list, tuple)):
        return [sanitize_inputs(item) for item in value]

    if isinstance(value, str) and len(value) > 512:
        return value[:512] + "...[TRUNCATED]"

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    return str(value)


def get_row_count(result: Any) -> int:
    """Determine the number of returned data rows."""

    if not isinstance(result, dict):
        return 0

    count = result.get("returned_result_rows")

    if count is None:
        count = result.get("event_count")

    if isinstance(count, int) and not isinstance(count, bool):
        return count

    return 0


def execute_audited_tool(
    tool_name: str,
    inputs: dict[str, Any],
    operation: Callable[[], T],
) -> T:
    """Execute a tool and log its outcome, inputs and duration."""

    start_time = perf_counter()

    status = "success"
    row_count = 0
    error_type = None

    try:
        result = operation()
        row_count = get_row_count(result)
        return result

    except Exception as exc:
        status = "error"
        error_type = type(exc).__name__
        raise

    finally:
        elapsed_ms = round(
            (perf_counter() - start_time) * 1000,
            3,
        )

        record = {
            "timestamp": datetime.now(UTC).isoformat(),
            "tool": tool_name,
            "inputs": sanitize_inputs(inputs),
            "row_count": row_count,
            "execution_time_ms": elapsed_ms,
            "status": status,
        }

        if error_type:
            record["error_type"] = error_type

        LOGGER.info(json.dumps(record, ensure_ascii=False))
