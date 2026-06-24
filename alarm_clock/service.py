from __future__ import annotations

from dataclasses import replace
from datetime import datetime

from alarm_clock.core import Alarm, AlarmBook, AlarmError, parse_clock_time, parse_relative_duration


class AlarmNotFoundError(AlarmError):
    """Raised when an alarm id does not exist."""


class AlarmService:
    def __init__(self, alarm_book: AlarmBook | None = None) -> None:
        self._alarm_book = alarm_book or AlarmBook()

    def create_alarm(self, when: datetime, message: str | None = None) -> Alarm:
        return self._alarm_book.add(when, message or "")

    def create_clock_alarm(
        self,
        time_text: str,
        message: str | None = None,
        now: datetime | None = None,
    ) -> Alarm:
        when = parse_clock_time(time_text, now=now)
        return self._alarm_book.add(when, message or "")

    def create_relative_alarm(
        self,
        duration_text: str,
        message: str | None = None,
        now: datetime | None = None,
    ) -> Alarm:
        current_time = now or datetime.now()
        when = current_time + parse_relative_duration(duration_text)
        return self._alarm_book.add(when.replace(microsecond=0), message or "")

    def list_alarms(self) -> list[Alarm]:
        return self._alarm_book.upcoming()

    def get_alarm(self, alarm_id: int) -> Alarm:
        alarm = self._alarm_book.get(alarm_id)
        if alarm is None:
            raise AlarmNotFoundError(f"No alarm found with id {alarm_id}.")
        return alarm

    def cancel_alarm(self, alarm_id: int) -> Alarm:
        try:
            alarm = self._alarm_book.cancel(alarm_id)
        except AlarmError as exc:
            raise AlarmNotFoundError(str(exc)) from exc
        return replace(alarm, status="cancelled")

    def pop_due_alarms(self, now: datetime | None = None) -> list[Alarm]:
        return [replace(alarm, status="ringing") for alarm in self._alarm_book.pop_due(now)]
