from __future__ import annotations

import asyncio
from datetime import datetime
import shlex
import sys

from alarm_clock.core import AlarmBook, AlarmError, format_alarm, parse_add_arguments
from .sound import play_alarm_sound


PROMPT = "alarm> "
HELP_TEXT = """Commands:
  add HH:MM [message]          Schedule for the next occurrence of HH:MM
  add in 10s|5m|2h [message]   Schedule a relative alarm
  list                         Show pending alarms
  cancel ID                    Cancel an alarm
  help                         Show this help
  quit                         Exit
"""


async def run() -> None:
    alarm_book = AlarmBook()
    stop_event = asyncio.Event()
    watcher = asyncio.create_task(watch_alarms(alarm_book, stop_event))

    print("Alarm Clock CLI")
    print("Type 'help' for commands. Use Ctrl+C or 'quit' to exit.")

    try:
        while not stop_event.is_set():
            try:
                line = await asyncio.to_thread(input, PROMPT)
            except EOFError:
                break

            should_continue = handle_command(line, alarm_book)
            if not should_continue:
                break
    except KeyboardInterrupt:
        print("\nExiting.")
    finally:
        stop_event.set()
        watcher.cancel()
        await asyncio.gather(watcher, return_exceptions=True)


def handle_command(line: str, alarm_book: AlarmBook) -> bool:
    try:
        parts = shlex.split(line)
    except ValueError as exc:
        print(f"Invalid command: {exc}")
        return True

    if not parts:
        return True

    command = parts[0].lower()
    arguments = parts[1:]

    if command in {"quit", "exit"}:
        print("Goodbye.")
        return False
    if command == "help":
        print(HELP_TEXT)
        return True
    if command == "add":
        add_alarm(arguments, alarm_book)
        return True
    if command == "list":
        list_alarms(alarm_book)
        return True
    if command == "cancel":
        cancel_alarm(arguments, alarm_book)
        return True

    print(f"Unknown command: {command}. Type 'help' for commands.")
    return True


def add_alarm(arguments: list[str], alarm_book: AlarmBook) -> None:
    try:
        when, message = parse_add_arguments(arguments)
        alarm = alarm_book.add(when, message)
    except AlarmError as exc:
        print(f"Could not add alarm: {exc}")
        return

    print(f"Added alarm {alarm.id} for {alarm.when:%Y-%m-%d %H:%M:%S}: {alarm.message}")


def list_alarms(alarm_book: AlarmBook) -> None:
    alarms = alarm_book.upcoming()
    if not alarms:
        print("No pending alarms.")
        return

    print("ID  Time                 Remaining  Message")
    for alarm in alarms:
        print(format_alarm(alarm))


def cancel_alarm(arguments: list[str], alarm_book: AlarmBook) -> None:
    if len(arguments) != 1:
        print("Usage: cancel ID")
        return

    try:
        alarm_id = int(arguments[0])
        alarm = alarm_book.cancel(alarm_id)
    except ValueError:
        print("Alarm id must be a number.")
        return
    except AlarmError as exc:
        print(f"Could not cancel alarm: {exc}")
        return

    print(f"Cancelled alarm {alarm.id}: {alarm.message}")


async def watch_alarms(alarm_book: AlarmBook, stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        for alarm in alarm_book.pop_due():
            await asyncio.to_thread(play_alarm_sound)
            print(f"\n[{datetime.now():%H:%M:%S}] ALARM {alarm.id}: {alarm.message}")
            print(PROMPT, end="", flush=True)
        await asyncio.sleep(0.25)


def main() -> None:
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        print("\nExiting.")
        sys.exit(0)
