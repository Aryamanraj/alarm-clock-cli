from __future__ import annotations

from typing import Any


def make_response(data: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "success": True,
        "data": data or {},
        "error": None,
    }
