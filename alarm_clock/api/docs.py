from __future__ import annotations

from typing import Any

API_DESCRIPTION = """
In-memory HTTP API for the Alarm Clock application.

Alarms are stored in process memory, so they are reset when the API process restarts.
Use a single API worker while the app uses in-memory state.
"""

OPENAPI_TAGS = [
    {
        "name": "Health",
        "description": "Service health and readiness checks.",
    },
    {
        "name": "Alarms",
        "description": "Create, inspect, and cancel in-memory alarms.",
    },
]

HEALTH_RESPONSE_EXAMPLE: dict[str, Any] = {
    "success": True,
    "data": {"status": "ok"},
    "error": None,
}

ALARM_EXAMPLE: dict[str, Any] = {
    "id": 1,
    "when": "2026-06-24T07:30:00",
    "message": "Wake up",
    "status": "scheduled",
    "remaining_seconds": 3600,
    "created_at": "2026-06-24T06:30:00",
}

ALARM_RESPONSE_EXAMPLE: dict[str, Any] = {
    "success": True,
    "data": {"alarm": ALARM_EXAMPLE},
    "error": None,
}

ALARMS_RESPONSE_EXAMPLE: dict[str, Any] = {
    "success": True,
    "data": {"alarms": [ALARM_EXAMPLE]},
    "error": None,
}

CANCELLED_ALARM_RESPONSE_EXAMPLE: dict[str, Any] = {
    "success": True,
    "data": {
        "alarm": {
            **ALARM_EXAMPLE,
            "status": "cancelled",
            "remaining_seconds": 0,
        },
    },
    "error": None,
}

INVALID_REQUEST_RESPONSE_EXAMPLE: dict[str, Any] = {
    "success": False,
    "data": None,
    "error": {
        "code": "invalid_request",
        "message": "Provide exactly one of time or duration.",
    },
}

ALARM_NOT_FOUND_RESPONSE_EXAMPLE: dict[str, Any] = {
    "success": False,
    "data": None,
    "error": {
        "code": "alarm_not_found",
        "message": "No alarm found with id 99.",
    },
}

INTERNAL_ERROR_RESPONSE_EXAMPLE: dict[str, Any] = {
    "success": False,
    "data": None,
    "error": {
        "code": "internal_error",
        "message": "Something went wrong.",
    },
}

HEALTH_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {
        "description": "API process is running.",
        "content": {"application/json": {"example": HEALTH_RESPONSE_EXAMPLE}},
    },
    500: {
        "description": "Unexpected server error.",
        "content": {"application/json": {"example": INTERNAL_ERROR_RESPONSE_EXAMPLE}},
    },
}

LIST_ALARMS_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {
        "description": "Active alarms sorted by scheduled time.",
        "content": {"application/json": {"example": ALARMS_RESPONSE_EXAMPLE}},
    },
    500: {
        "description": "Unexpected server error.",
        "content": {"application/json": {"example": INTERNAL_ERROR_RESPONSE_EXAMPLE}},
    },
}

CREATE_ALARM_RESPONSES: dict[int | str, dict[str, Any]] = {
    201: {
        "description": "Alarm created.",
        "content": {"application/json": {"example": ALARM_RESPONSE_EXAMPLE}},
    },
    400: {
        "description": "Invalid alarm creation request.",
        "content": {"application/json": {"example": INVALID_REQUEST_RESPONSE_EXAMPLE}},
    },
    500: {
        "description": "Unexpected server error.",
        "content": {"application/json": {"example": INTERNAL_ERROR_RESPONSE_EXAMPLE}},
    },
}

GET_ALARM_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {
        "description": "Alarm found.",
        "content": {"application/json": {"example": ALARM_RESPONSE_EXAMPLE}},
    },
    404: {
        "description": "Alarm id does not exist.",
        "content": {"application/json": {"example": ALARM_NOT_FOUND_RESPONSE_EXAMPLE}},
    },
    500: {
        "description": "Unexpected server error.",
        "content": {"application/json": {"example": INTERNAL_ERROR_RESPONSE_EXAMPLE}},
    },
}

DELETE_ALARM_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {
        "description": "Alarm cancelled.",
        "content": {"application/json": {"example": CANCELLED_ALARM_RESPONSE_EXAMPLE}},
    },
    404: {
        "description": "Alarm id does not exist.",
        "content": {"application/json": {"example": ALARM_NOT_FOUND_RESPONSE_EXAMPLE}},
    },
    500: {
        "description": "Unexpected server error.",
        "content": {"application/json": {"example": INTERNAL_ERROR_RESPONSE_EXAMPLE}},
    },
}
