---
name: float-api-calendar-tasks
description: Exercise Float calendar event, recurrence, reminder, Activity-receipt, import, and event-action endpoints through direct API calls. Use when Codex needs to inspect calendar state, create or update a disposable future event, expand occurrences, acknowledge or skip a prompt, inspect durable run receipts, dry-run calendar rehydration, or intentionally trigger reminder/action behavior.
---

# Float API Calendar and Tasks

Run commands from the target Float checkout and resolve the bundled helper:

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE ".codex" }
$floatApi = Join-Path $codexHome "skills\float-codex-skills\scripts\float_api.py"
```

If installed elsewhere, set `$floatApi` to `../scripts/float_api.py` relative to this skill. Generate a unique event ID and future timestamps; fixed example epochs age into the past.

Saving an event also writes a `calendar_event:<event_id>` retrieval mirror into Knowledge. Calendar deletion preserves Activity receipts but does not remove that Knowledge row. For a genuinely disposable end-to-end run, use an isolated Float data directory or plan exact post-delete cleanup of only the Knowledge document whose metadata has this generated `event_id`.

## Inspect Calendar State

```powershell
python $floatApi GET /api/calendar/events
python $floatApi GET /api/calendar/events --query detailed=true
```

To inspect recurrence expansion, provide a bounded Unix-second range:

```powershell
$rangeStart = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
$rangeEnd = [DateTimeOffset]::UtcNow.AddDays(7).ToUnixTimeSeconds()
python $floatApi GET /api/calendar/occurrences --query "range_start=$rangeStart" --query "range_end=$rangeEnd" --query limit_per_event=128
```

Occurrence ranges cannot exceed two years. Dense or invalid recurrence series are reported through `truncated` and `errors`; do not treat a partial list as complete.

## Scoped Event Workflow

The minimal required `CalendarEvent` fields are `id`, `title`, and `start_time`; `timezone` defaults to UTC, but use the intended IANA zone explicitly for meaningful tests.

```powershell
$runId = [Guid]::NewGuid().ToString("N")
$eventId = "codex-skill-event-$runId"
$start = [DateTimeOffset]::UtcNow.AddHours(2).ToUnixTimeSeconds()
$end = $start + 3600
$eventPayload = @{
  id = $eventId
  title = "Codex skill calendar test"
  start_time = $start
  end_time = $end
  timezone = "America/Vancouver"
  status = "pending"
} | ConvertTo-Json -Depth 6 -Compress

python $floatApi GET "/api/calendar/events/$eventId"
$eventPayload | python $floatApi POST "/api/calendar/events/$eventId" --json-file -
python $floatApi GET "/api/calendar/events/$eventId"
python $floatApi GET /api/calendar/runs --query "event_id=$eventId" --query limit=20 --query offset=0
python $floatApi DELETE "/api/calendar/events/$eventId"
python $floatApi GET "/api/calendar/events/$eventId"
```

The preflight and post-delete reads return HTTP `200`; absence is represented by `event:null`. Stop if the preflight contains an event. This cleans up the calendar row, not the retained Activity receipts or Knowledge mirror described above. Event saves merge omitted optional fields and preserve server-owned run history/action state, but every save/update body still requires `id`, `title`, and `start_time`. Do not round-trip runtime fields as a replacement payload. Invalid IANA zones, RRULE values, and duplicate or mismatched action IDs can return `422`.

Deletion preserves durable Activity receipts first and fails closed with `503` if preservation fails. Do not bypass that failure; diagnose receipt storage.

## Prompt, Reminder, and Action Workflows

Prompt actions are explicit state changes:

```powershell
@{ action = "acknowledged" } | ConvertTo-Json -Compress | python $floatApi POST "/api/calendar/events/$eventId/prompt" --json-file -
@{ action = "skipped" } | ConvertTo-Json -Compress | python $floatApi POST "/api/calendar/events/$eventId/prompt" --json-file -
```

Use one action that matches the intended test. Do not send both merely as a smoke sequence.

`POST /api/calendar/reminders/flush` takes no body and is global: it can prompt every due event, not just a disposable test event.

```powershell
python $floatApi POST /api/calendar/reminders/flush
```

Manual run executes attached scheduled actions and can create external effects:

```powershell
python $floatApi POST "/api/calendar/events/$eventId/run" --query action_id=<action-id> --query force=false
```

Use it only when the event has reviewed actions and execution is explicitly authorized. `force=true` requires separate intent because it can bypass ordinary due-state checks.

## Rehydrate and Imports

Start calendar retrieval repair with a bounded dry run:

```powershell
@{ limit = 20; dry_run = $true } | ConvertTo-Json -Compress | python $floatApi POST /api/calendar/rag/rehydrate --json-file -
```

Remove `dry_run` only when reindexing is intended. `/api/calendar/import/google` accepts a JSON export payload, while `/api/calendar/import/ics` is multipart file upload; both persist imported events, so preview the source and avoid duplicate imports.

## Guardrails

- Use dynamic future timestamps and delete only events created by the current task.
- Reconcile or remove only the exact generated Knowledge mirror when the test is supposed to leave no persistent artifact.
- Treat reminder flush as a global mutation and manual run as an external-effect boundary.
- Review `GET /api/calendar/runs` after action tests; receipts remain after their source event is deleted.
- Keep event IDs, action IDs, and body `id` aligned.
