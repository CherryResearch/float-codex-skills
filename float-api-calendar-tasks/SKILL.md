---
name: float-api-calendar-tasks
description: Exercise Float calendar, reminder, and event-action endpoints through direct API calls. Use when Codex needs to inspect calendar events, create or update a test event, acknowledge or skip prompted reminders, trigger due reminder flushes, or validate calendar rehydrate behavior during backend testing.
---

# Float API Calendar and Tasks

Use the shared helper script at `../../scripts/float_api.py`. Keep event IDs disposable and unique, for example `codex-skill-event-1`.

## Read-Only Workflow

Start with event listing and inspection:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py GET /api/calendar/events
python plugins/float-api-test-kit/scripts/float_api.py GET /api/calendar/events --query detailed=true
python plugins/float-api-test-kit/scripts/float_api.py GET /api/calendar/events/codex-skill-event-1
```

## Event CRUD Workflow

The save route expects the `CalendarEvent` shape. A minimal payload includes `id`, `title`, `start_time`, and `timezone`:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/calendar/events/codex-skill-event-1 --json "{\"id\":\"codex-skill-event-1\",\"title\":\"Codex skill calendar test\",\"start_time\":1760000000,\"end_time\":1760003600,\"timezone\":\"America/Vancouver\",\"status\":\"pending\"}"
python plugins/float-api-test-kit/scripts/float_api.py GET /api/calendar/events/codex-skill-event-1
python plugins/float-api-test-kit/scripts/float_api.py DELETE /api/calendar/events/codex-skill-event-1
```

If you need notes, location, recurrence, or actions, use a JSON file instead of inline JSON.

## Reminder and Action Workflow

Use these routes when testing reminder state transitions or catch-up behavior:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/calendar/events/codex-skill-event-1/prompt --json "{\"action\":\"acknowledged\"}"
python plugins/float-api-test-kit/scripts/float_api.py POST /api/calendar/events/codex-skill-event-1/prompt --json "{\"action\":\"skipped\"}"
python plugins/float-api-test-kit/scripts/float_api.py POST /api/calendar/reminders/flush --json "{}"
python plugins/float-api-test-kit/scripts/float_api.py POST /api/calendar/rag/rehydrate --json "{\"dry_run\":true}"
```

Use `/api/calendar/events/{event_id}/run` only when the event already has attached actions to execute.

## Guardrails

- `POST /api/calendar/reminders/flush` can emit pending reminders immediately. Use it intentionally.
- `POST /api/calendar/events/{event_id}/run` may trigger real scheduled actions. Do not use it for a plain event that only needs CRUD validation.
- Delete disposable test events after you finish.
