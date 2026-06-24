from __future__ import annotations

from dataclasses import dataclass
from typing import Any, TypedDict


class KnownError(TypedDict):
    status_code: int
    message: str


KNOWN_ERRORS: dict[str, KnownError] = {
    "invalid_request": {
        "status_code": 400,
        "message": "The request is invalid.",
    },
    "invalid_alarm_time": {
        "status_code": 400,
        "message": "Alarm time must be in the future.",
    },
    "invalid_duration": {
        "status_code": 400,
        "message": "Relative alarms must look like 10s, 5m, or 2h.",
    },
    "alarm_not_found": {
        "status_code": 404,
        "message": "No alarm found with that id.",
    },
    "internal_error": {
        "status_code": 500,
        "message": "Something went wrong.",
    },
}


@dataclass(frozen=True)
class ApiError(Exception):
    code: str
    message: str | None = None

    @property
    def status_code(self) -> int:
        return KNOWN_ERRORS.get(self.code, KNOWN_ERRORS["internal_error"])["status_code"]


def make_error(code: str, message: str | None = None) -> dict[str, Any]:
    known_error = KNOWN_ERRORS.get(code, KNOWN_ERRORS["internal_error"])
    error_code = code if code in KNOWN_ERRORS else "internal_error"
    return {
        "success": False,
        "data": None,
        "error": {
            "code": error_code,
            "message": message or known_error["message"],
        },
    }


def raise_api_error(code: str, message: str | None = None) -> None:
    raise ApiError(code=code, message=message)
