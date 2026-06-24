from __future__ import annotations

import asyncio
from collections.abc import Callable

from alarm_clock.core import Alarm
from alarm_clock.service import AlarmService


AlarmHandler = Callable[[Alarm], None]


async def watch_alarms(
    alarm_service: AlarmService,
    stop_event: asyncio.Event,
    on_alarm: AlarmHandler,
    poll_interval_seconds: float = 0.25,
) -> None:
    while not stop_event.is_set():
        for alarm in alarm_service.pop_due_alarms():
            await asyncio.to_thread(on_alarm, alarm)

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=poll_interval_seconds)
        except TimeoutError:
            pass
