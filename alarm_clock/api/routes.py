from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Body, Request
from fastapi.responses import JSONResponse

from alarm_clock.api.docs import (
    CREATE_ALARM_RESPONSES,
    DELETE_ALARM_RESPONSES,
    GET_ALARM_RESPONSES,
    HEALTH_RESPONSES,
    LIST_ALARMS_RESPONSES,
)
from alarm_clock.api.errors import ApiError, make_error, raise_api_error
from alarm_clock.api.responses import make_response
from alarm_clock.api.schemas import CreateAlarmRequest
from alarm_clock.core import Alarm, AlarmError
from alarm_clock.service import AlarmNotFoundError, AlarmService


router = APIRouter()


def get_alarm_service(request: Request) -> AlarmService:
    return request.app.state.alarm_service


def serialize_alarm(alarm: Alarm, now: datetime | None = None) -> dict[str, Any]:
    current_time = (now or datetime.now()).replace(microsecond=0)
    remaining_seconds = max(0, int((alarm.when - current_time).total_seconds()))
    return {
        "id": alarm.id,
        "when": alarm.when.isoformat(),
        "message": alarm.message,
        "status": alarm.status,
        "remaining_seconds": remaining_seconds,
        "created_at": alarm.created_at.isoformat(),
    }


def api_error_response(error: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content=make_error(error.code, error.message),
    )


def internal_error_response() -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content=make_error("internal_error"),
    )


@router.get(
    "/health",
    tags=["Health"],
    summary="Check API health",
    description="Returns a simple success response when the API process is running.",
    responses=HEALTH_RESPONSES,
)
def health() -> Any:
    try:
        return make_response({"status": "ok"})
    except ApiError as exc:
        return api_error_response(exc)
    except Exception:
        return internal_error_response()


@router.get(
    "/alarms",
    tags=["Alarms"],
    summary="List active alarms",
    description="Returns all active in-memory alarms sorted by scheduled time.",
    responses=LIST_ALARMS_RESPONSES,
)
def list_alarms(request: Request) -> Any:
    try:
        alarm_service = get_alarm_service(request)
        alarms = [serialize_alarm(alarm) for alarm in alarm_service.list_alarms()]
        return make_response({"alarms": alarms})
    except ApiError as exc:
        return api_error_response(exc)
    except Exception:
        return internal_error_response()


@router.post(
    "/alarms",
    status_code=201,
    tags=["Alarms"],
    summary="Create an alarm",
    description="Creates either a clock-time alarm or a relative alarm. Provide exactly one of time or duration.",
    responses=CREATE_ALARM_RESPONSES,
)
def create_alarm(
    request: Request,
    alarm_request: Annotated[
        CreateAlarmRequest,
        Body(
            openapi_examples={
                "clockTime": {
                    "summary": "Clock-time alarm",
                    "description": "Schedule for the next occurrence of 07:30.",
                    "value": {"time": "07:30", "message": "Wake up"},
                },
                "relativeTime": {
                    "summary": "Relative alarm",
                    "description": "Schedule an alarm ten minutes from now.",
                    "value": {"duration": "10m", "message": "Tea"},
                },
            },
        ),
    ],
) -> Any:
    try:
        alarm_service = get_alarm_service(request)
        if bool(alarm_request.time) == bool(alarm_request.duration):
            raise_api_error("invalid_request", "Provide exactly one of time or duration.")

        if alarm_request.time is not None:
            alarm = alarm_service.create_clock_alarm(alarm_request.time, alarm_request.message)
        else:
            alarm = alarm_service.create_relative_alarm(alarm_request.duration or "", alarm_request.message)

        return make_response({"alarm": serialize_alarm(alarm)})
    except ApiError as exc:
        return api_error_response(exc)
    except AlarmError as exc:
        return JSONResponse(
            status_code=400,
            content=make_error("invalid_alarm_time", str(exc)),
        )
    except Exception:
        return internal_error_response()


@router.get(
    "/alarms/{alarm_id}",
    tags=["Alarms"],
    summary="Get an alarm",
    description="Returns one active alarm by its process-local id.",
    responses=GET_ALARM_RESPONSES,
)
def get_alarm(request: Request, alarm_id: int) -> Any:
    try:
        alarm_service = get_alarm_service(request)
        alarm = alarm_service.get_alarm(alarm_id)
        return make_response({"alarm": serialize_alarm(alarm)})
    except ApiError as exc:
        return api_error_response(exc)
    except AlarmNotFoundError as exc:
        return JSONResponse(
            status_code=404,
            content=make_error("alarm_not_found", str(exc)),
        )
    except Exception:
        return internal_error_response()


@router.delete(
    "/alarms/{alarm_id}",
    tags=["Alarms"],
    summary="Cancel an alarm",
    description="Cancels one active alarm by its process-local id.",
    responses=DELETE_ALARM_RESPONSES,
)
def cancel_alarm(request: Request, alarm_id: int) -> Any:
    try:
        alarm_service = get_alarm_service(request)
        alarm = alarm_service.cancel_alarm(alarm_id)
        return make_response({"alarm": serialize_alarm(alarm)})
    except ApiError as exc:
        return api_error_response(exc)
    except AlarmNotFoundError as exc:
        return JSONResponse(
            status_code=404,
            content=make_error("alarm_not_found", str(exc)),
        )
    except Exception:
        return internal_error_response()
