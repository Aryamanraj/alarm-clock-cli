# Proposed Alarm Clock API

This document proposes an HTTP API layer for the alarm clock application. The first implementation should keep alarms in memory for the lifetime of the API process, while shaping the API so a future UI can use it without depending on CLI-specific behavior.

## Goals

- Expose alarm creation, listing, retrieval, cancellation, and due-alarm processing over HTTP.
- Keep the current CLI working by sharing an application service layer rather than duplicating alarm logic.
- Keep storage in memory for now.
- Return structured JSON that is easy for a future UI to render.
- Preserve the existing scheduling features: clock-time alarms and relative alarms.

## Non-Goals For The First API Pass

- Persistent storage across process restarts.
- User accounts or authentication.
- Recurring alarms.
- Multi-device synchronization.
- Browser push notifications.
- WebSocket or Server-Sent Events alarm streams.

## Recommended Stack

Use FastAPI for the API layer.

Suggested development command:

```bash
uvicorn alarm_clock.api:app --reload
```

Suggested project script later:

```toml
[project.scripts]
alarm-clock = "alarm_clock.cli:main"
alarm-clock-api = "alarm_clock.api:main"
```

## Proposed Internal Shape

```text
alarm_clock/
  core.py       # Alarm model, validation, time parsing
  service.py    # In-memory application operations shared by CLI and API
  scheduler.py  # Background due-alarm watcher/runtime
  api/          # HTTP app, routes, JSON models, and common API helpers
    __init__.py
    app.py
    routes.py
    responses.py
    errors.py
  cli.py        # CLI presentation layer using the service
  sound.py      # Sound side effects
```

The API should call the service layer. It should not call CLI command handlers or parse CLI command strings.

If the first implementation stays very small, `api.py` is acceptable. If we are adding shared response and error helpers now, an `alarm_clock/api/` package is cleaner and will scale better for a future UI.

## Resource Model

### Alarm

```json
{
  "id": 1,
  "when": "2026-06-24T07:30:00",
  "message": "Wake up",
  "status": "scheduled",
  "remaining_seconds": 3600,
  "created_at": "2026-06-24T06:30:00"
}
```

Field notes:

- `id`: Process-local alarm ID.
- `when`: ISO 8601 local datetime for when the alarm should ring.
- `message`: User-visible alarm label.
- `status`: Initially `scheduled`. More statuses can be added later.
- `remaining_seconds`: Computed response field for UI convenience.
- `created_at`: Useful for UI ordering and future history support.

### Alarm Status

Initial status values:

```text
scheduled
cancelled
ringing
```

The first implementation can remove cancelled alarms from the active alarm list, but the API contract should leave room for richer lifecycle state later.

Future status values:

```text
dismissed
snoozed
expired
```

## Error Shape

All API errors should return a consistent JSON object:

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "invalid_alarm_time",
    "message": "Alarm time must be in the future."
  }
}
```

Common error codes:

```text
invalid_request
invalid_alarm_time
invalid_duration
alarm_not_found
internal_error
```

## Common API Helpers

Add shared helpers so every route returns the same response and error structure.

Python module names and functions should use snake case to match the rest of the codebase. These are the Python equivalents of the requested `makeResponse` and `makeError` helpers.

```text
alarm_clock/api/
  responses.py  # make_response
  errors.py     # make_error, known errors, API exception type
```

### responses.py

`make_response` should wrap every successful API response.

Recommended shape:

```json
{
  "success": true,
  "data": {
    "alarm": {
      "id": 1,
      "when": "2026-06-24T07:30:00",
      "message": "Wake up",
      "status": "scheduled",
      "remaining_seconds": 3600,
      "created_at": "2026-06-24T06:30:00"
    }
  },
  "error": null
}
```

Suggested helper contract:

```python
def make_response(data: dict[str, object] | None = None) -> dict[str, object]:
  return {
    "success": True,
    "data": data or {},
    "error": None,
  }
```

Examples:

```python
make_response({"alarm": alarm_response})
make_response({"alarms": alarm_responses})
make_response({"status": "ok"})
```

### errors.py

`errors.py` should define known errors in one place so routes can choose errors consistently.

Suggested known error registry:

```python
KNOWN_ERRORS = {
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
```

Suggested error helper contract:

```python
def make_error(code: str, message: str | None = None) -> dict[str, object]:
  known_error = KNOWN_ERRORS.get(code, KNOWN_ERRORS["internal_error"])
  return {
    "success": False,
    "data": None,
    "error": {
      "code": code if code in KNOWN_ERRORS else "internal_error",
      "message": message or known_error["message"],
    },
  }
```

Routes should not hand-build error responses. They should choose a known error code and call `make_error`.

### Route Try/Except Pattern

Every route handler should follow the same try/except shape:

```python
@router.post("/alarms", status_code=201)
def create_alarm(request: CreateAlarmRequest) -> dict[str, object]:
  try:
    alarm = alarm_service.create_alarm(request)
    return make_response({"alarm": serialize_alarm(alarm)})
  except AlarmNotFoundError as exc:
    raise HTTPException(
      status_code=404,
      detail=make_error("alarm_not_found", str(exc)),
    ) from exc
  except AlarmError as exc:
    raise HTTPException(
      status_code=400,
      detail=make_error("invalid_alarm_time", str(exc)),
    ) from exc
  except Exception as exc:
    raise HTTPException(
      status_code=500,
      detail=make_error("internal_error"),
    ) from exc
```

For FastAPI, we may later replace repeated route-level `except` blocks with shared exception handlers. The first pass should still keep the same explicit pattern so error behavior is easy to review.

## Endpoints

### GET /health

Returns service health.

Response `200 OK`:

```json
{
  "success": true,
  "data": {
    "status": "ok"
  },
  "error": null
}
```

## Alarms

### GET /alarms

Lists active alarms in scheduled order.

Response `200 OK`:

```json
{
  "success": true,
  "data": {
    "alarms": [
      {
        "id": 1,
        "when": "2026-06-24T07:30:00",
        "message": "Wake up",
        "status": "scheduled",
        "remaining_seconds": 3600,
        "created_at": "2026-06-24T06:30:00"
      }
    ]
  },
  "error": null
}
```

Optional future query parameters:

```text
status=scheduled
include_due=true
```

### POST /alarms

Creates an alarm. The request must provide exactly one scheduling mode: `time` or `duration`.

Clock-time request:

```json
{
  "time": "07:30",
  "message": "Wake up"
}
```

Relative-time request:

```json
{
  "duration": "10m",
  "message": "Tea"
}
```

Request fields:

- `time`: Clock time in `HH:MM` format. If the time has already passed today, schedule it for tomorrow.
- `duration`: Relative delay using the existing `10s`, `5m`, or `2h` format.
- `message`: Optional alarm message. Defaults to `Alarm`.

Response `201 Created`:

```json
{
  "success": true,
  "data": {
    "alarm": {
      "id": 2,
      "when": "2026-06-24T07:30:00",
      "message": "Wake up",
      "status": "scheduled",
      "remaining_seconds": 3600,
      "created_at": "2026-06-24T06:30:00"
    }
  },
  "error": null
}
```

Validation responses:

- `400 Bad Request` when both `time` and `duration` are missing.
- `400 Bad Request` when both `time` and `duration` are provided.
- `400 Bad Request` when `time` is not valid `HH:MM`.
- `400 Bad Request` when `duration` is not valid.
- `400 Bad Request` when the computed alarm time is not in the future.

### GET /alarms/{alarm_id}

Returns one active alarm.

Response `200 OK`:

```json
{
  "success": true,
  "data": {
    "alarm": {
      "id": 1,
      "when": "2026-06-24T07:30:00",
      "message": "Wake up",
      "status": "scheduled",
      "remaining_seconds": 3600,
      "created_at": "2026-06-24T06:30:00"
    }
  },
  "error": null
}
```

Response `404 Not Found`:

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "alarm_not_found",
    "message": "No alarm found with id 1."
  }
}
```

### DELETE /alarms/{alarm_id}

Cancels an active alarm.

Response `200 OK`:

```json
{
  "success": true,
  "data": {
    "alarm": {
      "id": 1,
      "when": "2026-06-24T07:30:00",
      "message": "Wake up",
      "status": "cancelled",
      "remaining_seconds": 0,
      "created_at": "2026-06-24T06:30:00"
    }
  },
  "error": null
}
```

Response `404 Not Found`:

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "alarm_not_found",
    "message": "No alarm found with id 1."
  }
}
```

## Future UI-Oriented Endpoints

These are not required for the first API pass, but the initial structure should leave room for them.

### POST /alarms/{alarm_id}/snooze

Snoozes a ringing or scheduled alarm by a relative duration.

Request:

```json
{
  "duration": "5m"
}
```

Response `200 OK`:

```json
{
  "success": true,
  "data": {
    "alarm": {
      "id": 1,
      "when": "2026-06-24T07:35:00",
      "message": "Wake up",
      "status": "scheduled",
      "remaining_seconds": 300,
      "created_at": "2026-06-24T06:30:00"
    }
  },
  "error": null
}
```

### POST /alarms/{alarm_id}/dismiss

Dismisses a ringing alarm.

Response `200 OK`:

```json
{
  "success": true,
  "data": {
    "alarm": {
      "id": 1,
      "when": "2026-06-24T07:30:00",
      "message": "Wake up",
      "status": "dismissed",
      "remaining_seconds": 0,
      "created_at": "2026-06-24T06:30:00"
    }
  },
  "error": null
}
```

### GET /alarms/events

Future real-time event stream for UI updates. This could be implemented with Server-Sent Events before moving to WebSockets.

Example event payload:

```json
{
  "type": "alarm.ringing",
  "alarm": {
    "id": 1,
    "when": "2026-06-24T07:30:00",
    "message": "Wake up",
    "status": "ringing",
    "remaining_seconds": 0,
    "created_at": "2026-06-24T06:30:00"
  }
}
```

## Service Layer Contract

The API and CLI should share a service with operations like:

```python
class AlarmService:
    def create_clock_alarm(self, time_text: str, message: str | None = None) -> Alarm: ...
    def create_relative_alarm(self, duration_text: str, message: str | None = None) -> Alarm: ...
    def list_alarms(self) -> list[Alarm]: ...
    def get_alarm(self, alarm_id: int) -> Alarm: ...
    def cancel_alarm(self, alarm_id: int) -> Alarm: ...
    def pop_due_alarms(self) -> list[Alarm]: ...
```

The first version can wrap the existing `AlarmBook`. Later, if persistence is needed, the service can delegate to a repository without changing the API routes.

## Background Runtime

The API process should own an in-memory `AlarmService` instance and start a background scheduler when the application starts.

The scheduler should:

- Check for due alarms on a short interval.
- Mark due alarms as ringing or remove them from the active list for the first implementation.
- Trigger the existing sound behavior only when appropriate for the running environment.
- Eventually publish events for a UI.

For the first API pass, the scheduler can be minimal. A UI can initially poll `GET /alarms`.

## In-Memory Behavior

Important constraints to document for users and future UI work:

- Alarms are lost when the API process restarts.
- Alarm IDs reset when the API process restarts.
- Multiple API worker processes should not be used with in-memory state.
- The first deployment should run a single process.

Recommended local run command:

```bash
uvicorn alarm_clock.api:app --reload
```

## First Implementation Checklist

1. Add `AlarmService` around the existing `AlarmBook`.
2. Update the CLI to use `AlarmService`.
3. Add FastAPI dependency and API module.
4. Add `responses.py` with `make_response`.
5. Add `errors.py` with `make_error` and known error codes.
6. Implement route handlers with the shared try/except pattern.
7. Implement `GET /health`.
8. Implement `GET /alarms`.
9. Implement `POST /alarms`.
10. Implement `GET /alarms/{alarm_id}`.
11. Implement `DELETE /alarms/{alarm_id}`.
12. Add API tests for success and validation cases.
13. Update the README with API run instructions.
