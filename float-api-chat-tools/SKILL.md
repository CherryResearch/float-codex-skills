---
name: float-api-chat-tools
description: Exercise Float chat, built-in tool discovery, approval, invocation, and continuation endpoints through the backend API. Use when Codex needs an isolated chat canary, exact model/runtime evidence, tool-schema inspection, a safe introspection-tool call, or validation of a real saved tool proposal and continuation without going through the UI.
---

# Float API Chat and Tools

Run commands from the target Float checkout and resolve the bundled helper:

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE ".codex" }
$floatApi = Join-Path $codexHome "skills\float-codex-skills\scripts\float_api.py"
```

If installed elsewhere, set `$floatApi` to `../scripts/float_api.py` relative to this skill. Use `float-api-health-settings` first if provider readiness is unknown.

## Isolated Chat Canary

Use a unique session and message ID. Disable every RAG lane so an exact-model canary does not inherit memory or retrieval context:

```powershell
$runId = [Guid]::NewGuid().ToString("N")
$sessionId = "codex-skill-chat-$runId"
$messageId = "canary-$runId"
$payload = @{
  message = "Reply with the single word pong."
  session_id = $sessionId
  message_id = $messageId
  use_rag = $false
  use_text_rag = $false
  use_vision_rag = $false
  patience = 1
  force_tool_review = $true
} | ConvertTo-Json -Compress
$payload | python $floatApi POST /api/chat --json-file -
```

Omit `mode` and `model` to test the saved configuration. Set them explicitly only when the task targets a specific lane or model; current modes are `api`, `local`, and `server`. Useful optional controls include `thinking`, `max_output_tokens`, `workflow`, `modules`, attachments, `vision_workflow`, and `force_tool_review`.

`POST /api/chat` performs a real provider call and persists conversation state. Use a disposable session, report the actual response metadata, and clean up only the exact generated session with `DELETE /api/conversations/{session_id}` when the current task owns it. Duplicate ordinary `message_id` values return `409`; do not retry blindly with the same ID.

For exact compatibility checks, report native tool emission, invocation and continuation counts, identity, dedupe/fallback markers, and terminal state rather than relying only on final prose.

## Tool Discovery

Read the catalog before executing anything:

```powershell
python $floatApi GET /api/tools/
python $floatApi GET /api/tools/specs
python $floatApi GET /api/tools/catalog
python $floatApi GET /api/tools/catalog/help
python $floatApi GET /api/tools/catalog/tool_info
python $floatApi GET /api/tools/limits
```

Normal startup registers every built-in tool. Use `/api/tools/register` only as a recovery diagnostic when a known built-in is unexpectedly missing.

For a direct safe introspection call:

```powershell
@{
  name = "help"
  args = @{ detail = "brief"; max_tools = 10 }
  session_id = "codex-skill-tool-inspection"
} | ConvertTo-Json -Depth 4 -Compress | python $floatApi POST /api/tools/invoke --json-file -

@{
  name = "tool_info"
  args = @{ tool_name = "read_file"; include_schema = $true }
  session_id = "codex-skill-tool-inspection"
} | ConvertTo-Json -Depth 4 -Compress | python $floatApi POST /api/tools/invoke --json-file -
```

Prefer `help`, then `tool_info`. `tool_help` remains a compatibility alias. `/api/tools/invoke` executes immediately and bypasses proposal approval, so keep direct calls introspective/read-only unless a write is explicitly authorized.

## Approval and Continue Workflow

Use `/api/chat/continue` only after `/api/chat` emitted a saved proposal for the exact assistant turn:

1. Preserve the proposal's `id`, canonical `name`, `args`, `session_id`, and `message_id`. Preserve `chain_id` only if Float actually returned one; do not invent it.
2. Resolve it through `/api/tools/decision`, `/api/tools/client-resolve`, or `/api/tools/schedule` as appropriate.
3. Merge the decision endpoint's unedited terminal `status` and `result` into the unchanged proposal binding fields, then forward that exact event in `tools`; do not invent or edit a result.
4. Continue the same saved assistant turn.

Keep decision and continuation payloads in JSON files:

```powershell
python $floatApi POST /api/tools/decision --json-file tool-decision.json
python $floatApi POST /api/chat/continue --json-file chat-continue.json
```

A continuation requires `session_id`, `message_id`, and a non-empty terminal tool batch. Terminal states include `invoked`, `denied`, `error`, `cancelled`, `timeout`, and `scheduled`. The server rehydrates and verifies terminal results against its saved proposal record; fabricated or mismatched events return `409`.

Exact replay of an already-completed batch is idempotent. A semantically similar batch with different request IDs is not interchangeable, and a newer conversation turn stops an older continuation as partial. Do not work around these guards.

For programmatic parsing, add `--body-only --raw` and capture stdout before `ConvertFrom-Json`; ordinary helper output intentionally starts with an `HTTP ...` status line.

## Guardrails

- Use `force_tool_review=true` when testing approval behavior so the host cannot auto-decide the initial proposal.
- `/api/tools/propose` creates approval state; use it only when deliberately simulating the proposal lane.
- Preserve session/message bindings on decision, client-resolution, schedule, and continuation calls.
- Switch to the memory, knowledge, conversation, calendar, model, or pairing skill for domain mutations instead of hiding them inside a generic tool call.
