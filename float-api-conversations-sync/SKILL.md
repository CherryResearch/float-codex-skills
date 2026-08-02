---
name: float-api-conversations-sync
description: Exercise Float conversation storage and low-risk sync-observation endpoints through direct API calls. Use when Codex needs to inspect an explicitly scoped conversation, create or rename a disposable transcript, preview conversation compaction/import behavior, inspect sync overview or the content-free sync ledger, or probe a known peer before deeper trusted-device mutations.
---

# Float API Conversations and Sync

Run commands from the target Float checkout and resolve the bundled helper:

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE ".codex" }
$floatApi = Join-Path $codexHome "skills\float-codex-skills\scripts\float_api.py"
```

If installed elsewhere, set `$floatApi` to `../scripts/float_api.py` relative to this skill. Conversation content is private session data: inspect only the conversation(s) placed in scope by the user or artifacts created for the current test.

## Disposable Conversation Workflow

Generate a unique storage ID. The URL path is the storage ID; payload `name` is the display name. Nested storage IDs are supported, but simple ASCII IDs are easiest for a disposable test.

```powershell
$runId = [Guid]::NewGuid().ToString("N")
$conversationId = "codex-skill-conversation-$runId"
$renamedId = "$conversationId-renamed"
$conversationMarker = "hello from disposable conversation $runId"
$conversationPayload = @{
  name = "Codex Skill Conversation"
  messages = @(
    @{ role = "user"; content = "hello float" },
    @{ role = "assistant"; content = $conversationMarker }
  )
} | ConvertTo-Json -Depth 5 -Compress

$preflightJson = python $floatApi GET "/api/conversations/$conversationId" --body-only --raw
if ($LASTEXITCODE -ne 0) { throw "Conversation preflight failed." }
$preflight = $preflightJson | ConvertFrom-Json
if (@($preflight.messages).Count -ne 0) { throw "Conversation ID already has content; generate a new GUID." }
```

Create, verify the unique marker, rename, and delete only this generated ID:

```powershell
$conversationPayload | python $floatApi POST "/api/conversations/$conversationId" --json-file -
$savedJson = python $floatApi GET "/api/conversations/$conversationId" --body-only --raw
$saved = $savedJson | ConvertFrom-Json
if (($saved.messages | ConvertTo-Json -Depth 5) -notmatch [regex]::Escape($conversationMarker)) { throw "Conversation ownership check failed." }
@{ new_name = $renamedId } | ConvertTo-Json -Compress | python $floatApi POST "/api/conversations/$conversationId/rename" --json-file -
python $floatApi DELETE "/api/conversations/$renamedId"
```

Missing conversations return HTTP `200` with an empty `messages` list. A GUID makes collision negligible, but never overwrite a preflight with content. If create/rename status is uncertain, reconcile the exact marker before cleanup rather than guessing which path to delete.

`POST /api/conversations/{name}` protects against partial overwrite by default. Do not set `allow_partial_overwrite=true` merely to make a failing save pass.

## Existing Conversation Operations

Use targeted reads first:

```powershell
python $floatApi GET /api/conversations/<storage-id>
python $floatApi GET /api/conversations/<storage-id>/suggest-name
python $floatApi GET /api/conversations/<storage-id>/export
```

`GET /api/conversations?detailed=true` and `/api/conversations/export-all` expose broad private metadata/content; use them only when the user has placed that scope in the task.

Newer preview lanes include:

- `POST /api/conversations/import/preview` for uploaded JSON/ZIP/Markdown/text classification before import.
- `POST /api/conversations/compact/preview` and `/compact/plan` with at least `conversation_id` before any `/compact/write`.
- `POST /api/conversations/import` and `/compact/write` only after reviewing the preview/plan and confirming the intended target.

## Sync Observation

Start with local overview and the content-free deployment/sync ledger:

```powershell
$overviewJson = python $floatApi GET /api/sync/overview --body-only --raw
if ($LASTEXITCODE -ne 0) { throw "Could not read sync overview." }
$overview = $overviewJson | ConvertFrom-Json
python $floatApi GET /api/sync/events --query limit=50
```

Keep the overview in memory and print only the non-secret fields needed for the task. It can contain complete saved-peer authentication material, and reading it refreshes local deployment observation state.

Probe a known private-LAN or Tailnet peer with the required `remote_url` field:

```powershell
@{ remote_url = "http://peer.local:59185" } | ConvertTo-Json -Compress | python $floatApi POST /api/sync/peer/status --json-file - --expect-status 200 --expect-status 502
```

Without `paired_device`, this checks only remote `/health`; it does not verify peer identity. For a trusted diagnostic, copy the complete saved peer object from `sync_defaults.saved_peers` in `/api/sync/overview` into a JSON payload and keep its authentication material out of reports.

Peer status is observational but not strictly read-only: every probe records a sync-operation receipt. A verified payload can refresh saved observations, and `update_saved_peer=true` intentionally updates a moved peer URL after identity verification.

## Guardrails

- Unreachable peer status returns `502`; invalid URLs return `400`, and missing `remote_url` returns `422`.
- Remote sync URLs are restricted to private LAN/Tailnet targets and redirects are rejected.
- Pairing, plan/apply, ingest/export, review decisions, LAN visibility, and revoke operations belong in `float-api-pairing-sync-admin`.
- Do not expose saved peer tokens, public keys, conversation text, or detailed conversation listings in reports unless required by the user's scope.
