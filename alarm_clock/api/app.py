from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from alarm_clock.api.docs import API_DESCRIPTION, OPENAPI_TAGS
from alarm_clock.api.errors import make_error
from alarm_clock.api.routes import router
from alarm_clock.core import Alarm
from alarm_clock.scheduler import watch_alarms
from alarm_clock.service import AlarmService
from alarm_clock.sound import play_alarm_sound


def ring_alarm(alarm: Alarm) -> None:
    play_alarm_sound()
    print(f"ALARM {alarm.id}: {alarm.message}", flush=True)


def create_app(
    alarm_service: AlarmService | None = None,
    start_scheduler: bool = True,
    on_alarm: Callable[[Alarm], None] = ring_alarm,
) -> FastAPI:
    service = alarm_service or AlarmService()

    @asynccontextmanager
    async def lifespan(api_app: FastAPI) -> AsyncIterator[None]:
        stop_event = asyncio.Event()
        watcher: asyncio.Task[None] | None = None

        if start_scheduler:
            watcher = asyncio.create_task(watch_alarms(service, stop_event, on_alarm))

        try:
            yield
        finally:
            stop_event.set()
            if watcher is not None:
                watcher.cancel()
                await asyncio.gather(watcher, return_exceptions=True)

    api_app = FastAPI(
        title="Alarm Clock API",
        version="0.1.0",
        description=API_DESCRIPTION,
        openapi_tags=OPENAPI_TAGS,
        docs_url="/docs",
        redoc_url="/redoc",
        swagger_ui_parameters={"defaultModelsExpandDepth": -1},
        lifespan=lifespan,
    )
    api_app.state.alarm_service = service
    api_app.include_router(router)

    @api_app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content=make_error("invalid_request", "The request body or parameters are invalid."),
        )

    return api_app


app = create_app()


def main() -> None:
    import uvicorn

    uvicorn.run("alarm_clock.api:app", host="127.0.0.1", port=8000, reload=False)
