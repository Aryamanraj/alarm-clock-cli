from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import re


DEFAULT_MESSAGE = "Alarm"
RELATIVE_DURATION_PATTERN = re.compile(r"^(?P<amount>\d+)(?P<unit>[smh])$")


class AlarmError(ValueError):
    """Raised when a user-facing alarm command is invalid."""


@dataclass(frozen=True)
class Alarm:
    id: int
    when: datetime
    message: str = DEFAULT_MESSAGE
    status: str = "scheduled"
    created_at: datetime = field(default_factory=lambda: datetime.now().replace(microsecond=0))


class AlarmBook:
    def __init__(self) -> None:
        self._alarms: dict[int, Alarm] = {}
        self._next_id = 1

    def add(self, when: datetime, message: str = DEFAULT_MESSAGE) -> Alarm:
        if when <= datetime.now().replace(microsecond=0):
            raise AlarmError("Alarm time must be in the future.")

        clean_message = message.strip() or DEFAULT_MESSAGE
        alarm = Alarm(id=self._next_id, when=when.replace(microsecond=0), message=clean_message)
        self._alarms[alarm.id] = alarm
        self._next_id += 1
        return alarm

    def cancel(self, alarm_id: int) -> Alarm:
        try:
            return self._alarms.pop(alarm_id)
        except KeyError as exc:
            raise AlarmError(f"No alarm found with id {alarm_id}.") from exc

    def get(self, alarm_id: int) -> Alarm | None:
        return self._alarms.get(alarm_id)

    def upcoming(self) -> list[Alarm]:
        return sorted(self._alarms.values(), key=lambda alarm: (alarm.when, alarm.id))

    def pop_due(self, now: datetime | None = None) -> list[Alarm]:
        current_time = (now or datetime.now()).replace(microsecond=0)
        due = [alarm for alarm in self._alarms.values() if alarm.when <= current_time]
        for alarm in due:
            self._alarms.pop(alarm.id, None)
        return sorted(due, key=lambda alarm: (alarm.when, alarm.id))


def parse_relative_duration(value: str) -> timedelta:
    match = RELATIVE_DURATION_PATTERN.fullmatch(value.strip().lower())
    if not match:
        raise AlarmError("Relative alarms must look like 10s, 5m, or 2h.")

    amount = int(match.group("amount"))
    if amount <= 0:
        raise AlarmError("Relative alarm duration must be greater than zero.")

    unit = match.group("unit")
    if unit == "s":
        return timedelta(seconds=amount)
    if unit == "m":
        return timedelta(minutes=amount)
    return timedelta(hours=amount)


def parse_clock_time(value: str, now: datetime | None = None) -> datetime:
    current_time = now or datetime.now()
    try:
        hour_text, minute_text = value.split(":", maxsplit=1)
        hour = int(hour_text)
        minute = int(minute_text)
    except ValueError as exc:
        raise AlarmError("Clock alarms must use HH:MM format.") from exc

    if not 0 <= hour <= 23 or not 0 <= minute <= 59:
        raise AlarmError("Clock time must be between 00:00 and 23:59.")

    alarm_time = current_time.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if alarm_time <= current_time:
        alarm_time += timedelta(days=1)
    return alarm_time


def parse_add_arguments(arguments: list[str], now: datetime | None = None) -> tuple[datetime, str]:
    if not arguments:
        raise AlarmError("Usage: add HH:MM [message] or add in 10s|5m|2h [message]")

    current_time = now or datetime.now()
    if arguments[0].lower() == "in":
        if len(arguments) < 2:
            raise AlarmError("Usage: add in 10s|5m|2h [message]")
        when = current_time + parse_relative_duration(arguments[1])
        message = " ".join(arguments[2:]) or DEFAULT_MESSAGE
        return when.replace(microsecond=0), message

    when = parse_clock_time(arguments[0], now=current_time)
    message = " ".join(arguments[1:]) or DEFAULT_MESSAGE
    return when, message


def format_alarm(alarm: Alarm, now: datetime | None = None) -> str:
    current_time = (now or datetime.now()).replace(microsecond=0)
    seconds = max(0, int((alarm.when - current_time).total_seconds()))
    return f"{alarm.id:>2}  {alarm.when:%Y-%m-%d %H:%M:%S}  in {format_duration(seconds):>8}  {alarm.message}"


def format_duration(total_seconds: int) -> str:
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}h {minutes}m"
    if minutes:
        return f"{minutes}m {seconds}s"
    return f"{seconds}s"
