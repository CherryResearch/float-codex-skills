---
name: float-api-models-jobs
description: Inspect or exercise Float model catalogs, provider/server runtimes, registered model aliases, local-model files, and background download jobs through direct API calls. Use when Codex needs to diagnose model availability, inspect or control a provider, register an existing local or Hugging Face model, verify local files, or create and manage an explicitly authorized download job.
---

# Float API Models and Jobs

Run commands from the target Float checkout and resolve the bundled helper:

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE ".codex" }
$floatApi = Join-Path $codexHome "skills\float-codex-skills\scripts\float_api.py"
```

If installed elsewhere, set `$floatApi` to `../scripts/float_api.py` relative to this skill. Start with read-only discovery; provider controls and download jobs can start processes, consume substantial disk/VRAM, or contact external services.

## Catalog and Runtime Inspection

```powershell
python $floatApi GET /api/models/supported
python $floatApi GET /api/models/downloadable
python $floatApi GET /api/models/registered
python $floatApi GET /api/transformers/models --query include_cache_unfiltered=false
python $floatApi GET /api/models/jobs --query limit=10 --query include_finished=true
python $floatApi GET /api/llm/provider/status --query provider=lmstudio --query quick=true
python $floatApi GET /api/llm/provider/models --query provider=ollama --query refresh=false
python $floatApi GET /api/llm/provider/logs --query provider=lmstudio --query cursor=0 --query limit=200
```

Current provider markers are `lmstudio`, `ollama`, and `custom-openai-compatible`. Inputs may derive from the selected model or saved configuration, but explicit provider names make diagnostics reproducible.

Use `/api/models/downloadable` as the allowlist for background download jobs. `/api/models/supported` is the direct-local catalog filtered against detected hardware.

For a user-managed OpenAI-compatible server, use the server lane rather than managed-provider controls:

```powershell
python $floatApi GET /api/llm/server/models --query server_url=http://127.0.0.1:1234 --query refresh=false
```

The server inventory call contacts the supplied endpoint. Do not send it an untrusted public URL or leak a preset/token context.

For direct Transformers, supply an explicit direct-model alias because `/api/llm/local-status` otherwise uses hybrid provider resolution:

```powershell
python $floatApi GET /api/llm/local-status --query model=gemma-4-E2B-it
```

## Provider Control

Use a model returned by the target provider. These calls are meaningful only for supported local-managed capabilities; remote-unmanaged providers can return `409`:

```powershell
@{ provider = "lmstudio" } | ConvertTo-Json -Compress | python $floatApi POST /api/llm/provider/start --json-file -
@{ provider = "lmstudio"; model = "<provider-model-id>"; context_length = 8192 } | ConvertTo-Json -Compress | python $floatApi POST /api/llm/provider/load --json-file -
@{ provider = "lmstudio"; model = "<provider-model-id>" } | ConvertTo-Json -Compress | python $floatApi POST /api/llm/provider/unload --json-file -
@{ provider = "lmstudio" } | ConvertTo-Json -Compress | python $floatApi POST /api/llm/provider/stop --json-file -
```

Run these only when the user wants that runtime state changed. Direct Transformers also has `/api/llm/load-local` and `/api/llm/unload-local`; loading can allocate large model weights, so inspect `/api/llm/local-status` first.

## Registered Models

Register only an existing path and use canonical `model_type` values: `transformer`, `stt`, `tts`, `vision`, `voice`, or `other`.

```powershell
$runId = [Guid]::NewGuid().ToString("N")
$modelAlias = "codex-skill-model-$runId"
$hfAlias = "codex-skill-hf-model-$runId"
@{ alias = $modelAlias; path = "C:/existing/model"; model_type = "transformer" } | ConvertTo-Json -Compress | python $floatApi POST /api/models/registered --json-file -
@{ url = "owner/repo"; alias = $hfAlias; model_type = "transformer"; runtime = "direct" } | ConvertTo-Json -Compress | python $floatApi POST /api/models/registered/huggingface --json-file -
python $floatApi DELETE "/api/models/registered/$modelAlias"
python $floatApi DELETE "/api/models/registered/$hfAlias"
```

Hugging Face `runtime` is `direct` or `provider`, and that example contacts the Hub. Unregistering removes catalog metadata only; it does not delete external model files. Remove only aliases created by the current task.

## Local File Inspection

Substitute a model alias returned by the catalog:

```powershell
python $floatApi GET /api/models/exists/<model-alias>
python $floatApi GET /api/models/local-size/<model-alias>
```

`/api/models/info/{model_name}`, `/summary/{model_name}`, and `/verify/{model_name}` can consult Hugging Face metadata; use them only when that network check is intended. `GET /api/models/reveal/{model_name}` opens Explorer/Finder on the backend host. `DELETE /api/models/{model_name}` can recursively delete managed model data. Do not treat either as an ordinary read-only diagnostic.

## Download Jobs

Creating or resuming a job can download a large Hugging Face repository. Choose an alias from `/api/models/downloadable` and get explicit authorization first:

```powershell
@{ model = "<downloadable-alias>" } | ConvertTo-Json -Compress | python $floatApi POST /api/models/jobs --json-file -
python $floatApi GET /api/models/jobs --query limit=10 --query include_finished=false
python $floatApi GET /api/models/jobs/<job-id>
python $floatApi POST /api/models/jobs/<job-id>/pause
python $floatApi POST /api/models/jobs/<job-id>/resume
python $floatApi POST /api/models/jobs/<job-id>/cancel
```

An optional `path` is a models root; the backend appends the canonical alias. Duplicate create requests for the same model/root reuse a running job or resume a paused/error job. Progress `percent` is a `0.0` to `1.0` fraction. An unknown job ID returns HTTP `200` with `job.status="unknown"`, and the job registry itself is process-memory-only. Pause/cancel leaves partial files in place.
