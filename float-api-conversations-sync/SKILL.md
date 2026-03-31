---
name: float-api-conversations-sync
description: Exercise Float conversation and sync endpoints through direct API calls. Use when Codex needs to inspect saved conversations, create or rename a test conversation, fetch or store a transcript, inspect sync overview state, or validate low-risk sync metadata before deeper trusted-device testing.
---

# Float API Conversations and Sync

Use the shared helper script at `../../scripts/float_api.py`. Prefer simple ASCII conversation names without spaces when creating disposable test data.

## Conversation Workflow

Start with read-only inspection:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py GET /api/conversations --query detailed=true
python plugins/float-api-test-kit/scripts/float_api.py GET /api/conversations/demo-conversation
python plugins/float-api-test-kit/scripts/float_api.py GET /api/conversations/demo-conversation/suggest-name
```

Create a disposable test conversation with a minimal transcript:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/conversations/codex-skill-conversation --json "{\"name\":\"Codex Skill Conversation\",\"messages\":[{\"role\":\"user\",\"content\":\"hello float\"},{\"role\":\"assistant\",\"content\":\"hello from a test conversation\"}]}"
python plugins/float-api-test-kit/scripts/float_api.py POST /api/conversations/codex-skill-conversation/rename --json "{\"new_name\":\"codex-skill-conversation-renamed\"}"
python plugins/float-api-test-kit/scripts/float_api.py DELETE /api/conversations/codex-skill-conversation-renamed
```

Use `/api/conversations/{name}/export` only when the task actually needs a serialized export artifact.

## Sync Workflow

For low-risk sync inspection, stay on overview or status routes first:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py GET /api/sync/overview
python plugins/float-api-test-kit/scripts/float_api.py POST /api/sync/peer/status --json "{\"url\":\"http://peer.local:59185\"}" --expect-status 200 --expect-status 503
```

Treat pairing, apply, ingest, and revoke endpoints as higher-risk. Only call them when the user explicitly wants trusted-device state mutated.

## Guardrails

- Conversation names are path components. Avoid spaces and special characters unless you intentionally want to test path encoding.
- Clean up disposable conversations after creating them.
- Keep sync testing read-only unless the user explicitly wants to pair devices, apply a plan, or mutate remote trust state.
