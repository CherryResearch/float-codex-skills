---
name: float-api-memory-knowledge
description: Exercise Float memory, knowledge, retrieval-mirror, and targeted attachment-repair endpoints through direct API calls. Use when Codex needs to create or inspect a scoped memory, run deterministic memory search, manage memory lifecycle/RAG inclusion, ingest or query a disposable knowledge document, trace or update a known document, or dry-run a bounded rehydrate operation.
---

# Float API Memory and Knowledge

Run commands from the target Float checkout and resolve the bundled helper:

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE ".codex" }
$floatApi = Join-Path $codexHome "skills\float-codex-skills\scripts\float_api.py"
```

If installed elsewhere, set `$floatApi` to `../scripts/float_api.py` relative to this skill. Generate unique, slash-free identifiers and clean up only artifacts created by the current run.

## Memory Workflow

`/api/memory/{key}` accepts one URL path segment. Do not put `/` in the key.

```powershell
$runId = [Guid]::NewGuid().ToString("N")
$memoryKey = "codex-skill-memory-$runId"
$memoryMarker = "temporary Float skill memory $runId"
$memoryCreated = $false
$memoryPayload = @{
  value = $memoryMarker
  importance = 0.4
  vectorize = $false
  rag_excluded = $true
} | ConvertTo-Json -Compress

python $floatApi GET "/api/memory/$memoryKey" --expect-status 404 --body-only --raw | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Memory key exists or preflight failed; generate a new GUID." }
```

Memory search is deterministic substring search over normalized key, title, hint, and value fields; it is not semantic retrieval.

Create and verify ownership before setting a cleanup flag:

```powershell
$memoryPayload | python $floatApi POST "/api/memory/$memoryKey" --json-file - | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Memory create failed." }
$memoryJson = python $floatApi GET "/api/memory/$memoryKey" --body-only --raw
$memory = $memoryJson | ConvertFrom-Json
if ($memory.key -ne $memoryKey -or $memory.value -ne $memoryMarker) { throw "Memory ownership check failed." }
$memoryCreated = $true
@{ query = $runId; limit = 5 } | ConvertTo-Json -Compress | python $floatApi POST /api/memory/search --json-file -
```

Use explicit setters for lifecycle changes:

```powershell
@{ archived = $true } | ConvertTo-Json -Compress | python $floatApi POST "/api/memory/$memoryKey/archive" --json-file -
@{ archived = $false } | ConvertTo-Json -Compress | python $floatApi POST "/api/memory/$memoryKey/archive" --json-file -
@{ value = $true } | ConvertTo-Json -Compress | python $floatApi POST "/api/memory/$memoryKey/memorize" --json-file -
@{ value = $true } | ConvertTo-Json -Compress | python $floatApi POST "/api/memory/$memoryKey/exclude" --json-file -
@{ new_key = "$memoryKey-renamed" } | ConvertTo-Json -Compress | python $floatApi POST "/api/memory/$memoryKey/rename" --json-file -
python $floatApi DELETE "/api/memory/$memoryKey-renamed"
```

Archive is a setter, not a toggle. `memorize` and `exclude` also require explicit boolean `value`. Other useful read routes are `GET /api/memory?detailed=true` and `GET /api/memory/graph`, but do not dump unrelated personal memory when a targeted key is sufficient.

## Knowledge Workflow

Prefer disposable text ingestion for deterministic API tests:

```powershell
$source = "codex-skill:$runId"
$knowledgePayload = @{
  text = "temporary Float skill knowledge note $runId"
  source = $source
  kind = "note"
  metadata = @{ tag = "codex-skill"; run_id = $runId; disposable = $true }
} | ConvertTo-Json -Depth 4 -Compress

$existing = python $floatApi GET /api/knowledge/query --query "q=$runId" --query k=3 --query mode=text --body-only --raw
if ($LASTEXITCODE -ne 0) { throw "Knowledge preflight failed." }
$existingMatches = $existing | ConvertFrom-Json
```

Before ingesting, inspect `$existingMatches` and abort with a new GUID if an exact `metadata.run_id` or `source` match exists. Text ingestion upserts by source, so uniqueness is an ownership boundary rather than decoration.

```powershell
$createdJson = $knowledgePayload | python $floatApi POST /api/knowledge/text --json-file - --body-only --raw
if ($LASTEXITCODE -ne 0) { throw "Knowledge create failed." }
$created = $createdJson | ConvertFrom-Json
$docId = $created.id
if (-not $docId) { throw "Knowledge create did not return a document ID." }
python $floatApi GET /api/knowledge/query --query "q=$runId" --query k=3 --query mode=text
```

Capture the returned document ID. Prefer targeted inspection and cleanup over dumping the whole knowledge store:

```powershell
python $floatApi GET "/api/knowledge/$docId"
python $floatApi GET "/api/knowledge/trace/$docId"
python $floatApi DELETE "/api/knowledge/$docId"
```

Knowledge query modes are `text`, `clip`, and `hybrid`. `PUT /api/knowledge/{doc_id}` can update metadata and text; when the source is a managed file, changing text can rewrite that file. Do not use it as a casual test.

## Rehydrate and Repair

Start with bounded dry runs:

```powershell
@{
  limit = 10
  dry_run = $true
  allow_protected = $false
  allow_secret = $false
  include_archived = $false
} | ConvertTo-Json -Compress | python $floatApi POST /api/memory/rag/rehydrate --json-file -

@{ limit = 10; dry_run = $true } | ConvertTo-Json -Compress | python $floatApi POST /api/knowledge/rag/rehydrate --json-file -
@{ content_hashes = @("<64-lowercase-hex-hash>"); limit = 1; dry_run = $true } | ConvertTo-Json -Compress | python $floatApi POST /api/attachments/rag/rehydrate --json-file -
```

Remove `dry_run` only when index mutation is intended. Bulk attachment rehydrate can invoke the configured cloud caption provider and send eligible image bytes externally; keep it targeted and confirm that route before running it.

For image, caption, upload, or visual-retrieval validation, use at least one non-empty real image such as `docs/resources/floatlogo.png` and assert meaningful decoded dimensions/content. A generated byte fixture alone is not end-to-end vision evidence.

## Guardrails

- Preflight a generated key and unique `source`; static examples can overwrite an existing artifact and then delete it.
- Treat cleanup as `finally` work: re-read the exact key/document ID and verify this run's marker/source metadata before deleting. If create status or ownership is uncertain, delete nothing and report it for reconciliation.
- Keep protected/secret memory excluded from rehydrate unless the user explicitly authorizes the relevant sensitivity lane.
- `/api/knowledge/add` and `/api/knowledge/ingest-folder` accept only allowed locations; URL ingestion can actively fetch the URL.
- Upload creates a durable managed source file. Deleting only the knowledge row does not necessarily remove that source file.
- Reveal routes open the system file browser on the backend host.
