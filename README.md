# Alarm Clock CLI

A small interactive alarm clock built as a Python command-line application.

This project was scoped for a 30-minute build exercise. The prompt required CLI only, no web UI, no React, and no database, so the implementation intentionally uses only the Python standard library.

## What It Does

- Adds alarms for the next occurrence of a clock time, such as `add 07:30 Wake up`
- Adds relative alarms, such as `add in 10s Stretch` or `add in 5m Tea`
- Lists pending alarms
- Cancels alarms by ID
- Rings by playing a short generated tone where supported, with terminal bell fallback
- Exits cleanly with `quit`, `exit`, `Ctrl+D`, or `Ctrl+C`

## Why This Scope

The core user problem is: a user should be able to start a terminal program, schedule a future alarm, inspect pending alarms, and receive a visible terminal notification when an alarm is due.

I chose an interactive CLI instead of a one-shot command because it supports a complete loop: create, list, cancel, and wait for alarms in one session. I kept state in memory because persistence was not part of the requirement and would add complexity that does not improve the core exercise.

I avoided Django, Flask, databases, OS notifications, and audio dependencies because they would make the project harder to run and review while adding platform-specific failure modes. For this problem, the standard library is enough.

## Engineering Decisions

- `asyncio` lets the app keep accepting commands while a background task checks for due alarms.
- `datetime` handles clock-time and relative-time scheduling.
- `dataclasses` keeps the alarm model explicit and lightweight.
- `shlex` makes command parsing friendlier for quoted messages.
- `wave` generates a tiny alarm tone at runtime, avoiding bundled audio files or third-party packages.
- `unittest` provides dependency-free validation.

## Requirements

- Python 3.11+

No third-party packages are required.

## Run

From the repository root:

```bash
python -m alarm_clock
```

Or through the cross-platform developer helper:

```bash
python scripts/dev.py run
```

Make is also available as a Unix-like convenience wrapper:

```bash
make run
```

Or, after installing the project locally:

```bash
python -m pip install -e .
alarm-clock
```

## Run API

The project also exposes an in-memory HTTP API. Alarms are stored for the lifetime of the API process and are reset when the process restarts.

From the repository root:

```bash
python scripts/dev.py api
```

Make is also available as a Unix-like convenience wrapper:

```bash
make api
```

Or, after installing the project locally:

```bash
python -m pip install -e .
alarm-clock-api
```

The API is served by default at `http://127.0.0.1:8000`.

Swagger API docs are available at `http://127.0.0.1:8000/docs`. The raw OpenAPI schema is available at `http://127.0.0.1:8000/openapi.json`.

When an API alarm is due, the sound plays from the API server process. For local development, that means the machine running `python scripts/dev.py api` plays the alarm.

## Commands

```text
add HH:MM [message]          Schedule for the next occurrence of HH:MM
add in 10s|5m|2h [message]   Schedule a relative alarm
list                         Show pending alarms
cancel ID                    Cancel an alarm
help                         Show help
quit                         Exit
```

Examples:

```text
alarm> add in 10s Demo alarm
alarm> add 07:30 Wake up
alarm> list
alarm> cancel 2
alarm> quit
```

## Test

Install the project dependencies first:

```bash
python -m pip install -e .
```

```bash
python -m unittest discover -s tests
```

`python -m unittest` also works in environments that discover package tests from the repository root.

Or through the cross-platform developer helper:

```bash
python scripts/dev.py test
python scripts/dev.py precommit
```

Make is also available as a convenience wrapper:

```bash
make test
make precommit
```

## Build

```bash
python scripts/dev.py build
```

The build command creates an isolated local build virtual environment so it works on systems that block global `pip install` operations.

Make can call the same workflow on systems where `make` is installed:

```bash
make build
```

## Clean

```bash
python scripts/dev.py clean
```

This removes generated build artifacts, Python caches, package metadata, and the local build virtual environment. `make clean` is available as a convenience wrapper.

## Cross-Platform Validation

The project includes a GitHub Actions workflow that runs the precommit checks on Linux, macOS, and Windows with Python 3.11 and 3.12.

## Commit Helper

```bash
make commit
```

The commit helper stages changes on request and walks through a conventional commit message. It also supports non-interactive use:

```bash
make commit TYPE=feat SCOPE=cli MSG="add interactive alarm commands"
```


## Validation Checklist

Manual checks used while building:

- `add in 5s test alarm` rings after roughly five seconds
- alarm sound uses a generated tone when a system player is available, otherwise terminal bell fallback
- `list` shows pending alarms in time order
- `cancel ID` removes an alarm
- invalid times like `25:00` produce a helpful error
- elapsed clock times schedule for tomorrow
- `quit` and `Ctrl+C` exit cleanly

## Future Improvements

- Persist alarms to a small JSON file
- Add recurring alarms
- Add snooze support
- Integrate optional desktop notifications
