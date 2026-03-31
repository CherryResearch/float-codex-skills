---
name: float-api-memory-knowledge
description: Exercise Float memory and knowledge endpoints through direct API calls. Use when Codex needs to create, read, search, archive, or delete memory items, ingest text into knowledge, query the knowledge index, inspect stored documents, or verify rehydrate flows during backend testing.
---

# Float API Memory and Knowledge

Use the shared helper script at `../../scripts/float_api.py`. Keep test artifacts clearly namespaced, for example `codex-skill-memory/demo-item`, so cleanup is easy.

## Memory Workflow

Prefer the keyed CRUD endpoints over the older bulk update route:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/memory/codex-skill-memory/demo-item --json "{\"value\":\"temporary memory created by the Float API test kit\",\"importance\":0.4,\"vectorize\":false}"
python plugins/float-api-test-kit/scripts/float_api.py GET /api/memory/codex-skill-memory/demo-item
python plugins/float-api-test-kit/scripts/float_api.py POST /api/memory/search --json "{\"query\":\"temporary memory created by the Float API test kit\",\"limit\":5}"
python plugins/float-api-test-kit/scripts/float_api.py DELETE /api/memory/codex-skill-memory/demo-item
```

Useful follow-ups:

- `POST /api/memory/{key}/archive` to toggle archive state
- `POST /api/memory/{key}/memorize` to opt a memory into RAG
- `POST /api/memory/rag/rehydrate` to backfill vectorized memories
- `GET /api/memory?detailed=true` to inspect the broader store

## Knowledge Workflow

For lightweight tests, use text ingestion instead of file upload:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/knowledge/text --json "{\"text\":\"Float API test kit temporary knowledge note\",\"source\":\"codex-skill\",\"kind\":\"note\",\"metadata\":{\"tag\":\"codex-skill\"}}"
python plugins/float-api-test-kit/scripts/float_api.py GET /api/knowledge/query --query q=temporary --query k=3
python plugins/float-api-test-kit/scripts/float_api.py GET /api/knowledge/list
```

`POST /api/knowledge/text` returns `{\"id\": \"...\"}`. Capture that ID if you plan to inspect or delete the created document:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py GET /api/knowledge/<doc-id>
python plugins/float-api-test-kit/scripts/float_api.py DELETE /api/knowledge/<doc-id>
```

## Rehydrate and Repair

Use these when validating retrieval mirrors after imports or sync:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/knowledge/rag/rehydrate --json "{}"
python plugins/float-api-test-kit/scripts/float_api.py POST /api/memory/rag/rehydrate --json "{}"
```

## Guardrails

- Use delete cleanup for any temporary memory keys or knowledge documents you create.
- Prefer `/api/knowledge/text` for deterministic tests. Use upload and caption endpoints only when the test specifically concerns file or media ingestion.
- If a query comes back empty, verify the ingest succeeded first with `/api/knowledge/list` or `/api/knowledge/{doc_id}` before assuming retrieval is broken.
