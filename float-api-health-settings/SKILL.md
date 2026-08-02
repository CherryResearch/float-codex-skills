---
name: float-api-health-settings
description: Inspect and smoke-test a running Float backend through health, instance identity, settings, provider/server status, model inventory, and tool-catalog endpoints. Use when Codex needs to locate or verify a Float API, distinguish stale launcher state from a live instance, inspect masked configuration, or gather lightweight readiness evidence before deeper Float testing.
---

# Float API Health and Settings

Run commands from the intended Float checkout so the helper can find its `.dev_state.json`. Resolve the bundled helper once:

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE ".codex" }
$floatApi = Join-Path $codexHome "skills\float-codex-skills\scripts\float_api.py"
```

If the bundle is installed elsewhere, set `$floatApi` to `../scripts/float_api.py` relative to this skill. The helper prefers `--base-url`, then `FLOAT_API_BASE_URL`, then `FLOAT_DEV_STATE_PATH`, then the nearest `.dev_state.json`, and finally `http://127.0.0.1:8000`.

## Quick Start

Probe liveness before any broader status call:

```powershell
python $floatApi GET /api/health
python $floatApi GET /api/settings
python $floatApi GET /api/tools/catalog
python $floatApi GET /api/tools/limits
python $floatApi GET /openapi.json
```

`/api/health` proves only that the backend answers. It does not prove that a model provider, RAG service, worker, or frontend is ready.

Treat `.dev_state.json` as a locator hint. Check `launcher_running`, `updated_at_epoch`, and per-process state, then probe the recorded port. If the helper reports stale state, pass the intended origin explicitly instead of silently testing another checkout:

```powershell
python $floatApi GET /api/health --base-url http://127.0.0.1:59185
python $floatApi GET /api/health --dev-state D:\notebooks\float_dev\.dev_state.json
```

The helper rejects recorded launcher/backend PIDs that no longer exist. On Windows, also verify that the listener owner matches the recorded backend PID before attributing a successful health response to this checkout; old ports can be reused by another Float worktree:

```powershell
$state = Get-Content .dev_state.json -Raw | ConvertFrom-Json
$listener = Get-NetTCPConnection -State Listen -LocalPort $state.backend_port -ErrorAction Stop | Select-Object -First 1
if ($listener.OwningProcess -ne $state.processes.backend.pid) { throw "Recorded Float port belongs to another process." }
Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)" | Select-Object ProcessId, ExecutablePath, CommandLine
```

Confirm that the command line points at the intended checkout. `--base-url` deliberately bypasses dev-state PID checks, so use it only after this identity check.

## Mode-Aware Readiness

Read `/api/settings` first, then choose the matching lane:

```powershell
# Cloud/API inventory; requires a configured API key.
python $floatApi GET /api/openai/models --query include_non_chat=false

# Managed local-provider status and inventory.
python $floatApi GET /api/llm/provider/status --query provider=lmstudio --query quick=true
python $floatApi GET /api/llm/provider/models --query provider=lmstudio --query refresh=false

# Direct Transformers runtime status.
python $floatApi GET /api/llm/local-status --query model=<direct-model-alias>

# Server/LAN inventory; this contacts the configured or supplied server.
python $floatApi GET /api/llm/server/models --query server_url=http://127.0.0.1:1234 --query refresh=false
```

Use `/api/openai/models` only for the API lane; it is not a generic readiness endpoint and can contact the configured external API on a cache miss. `/api/llm/local-status` is a hybrid resolver unless you supply an explicit direct-model alias. Provider names currently include `lmstudio`, `ollama`, and `custom-openai-compatible`, although lifecycle controls depend on the provider's capabilities.

## Optional Diagnostics

Use these only when the related subsystem is in scope:

```powershell
python $floatApi GET /api/mcp/status
python $floatApi GET /api/celery/status
python $floatApi GET /api/rag/status
python $floatApi GET /api/instance
python $floatApi GET /api/tools/catalog/read_file --expect-status 200 --expect-status 404
```

`GET /api/instance` refreshes Float's machine-local deployment registry, so it is not a strictly side-effect-free probe.

## Startup Fallback

If the chosen checkout is not running, use its launcher. For an API-only probe:

```powershell
poetry run float --no-open --backend-only --no-worker --no-redis
```

Use the normal `poetry run float --no-open` flow when the frontend or background services are part of the test.

## Guardrails

- `GET /api/settings` masks configured secrets but still exposes local paths and runtime configuration; do not paste it wholesale into public reports.
- `POST /api/settings` changes live configuration and persists to the stable dotenv path returned as `dotenv_path`. Repo-root `.env` is only the default; `FLOAT_ENV_FILE` can override it.
- Prefer loopback backend calls. Direct LAN access is intentionally limited to health and paired-device routes; normal remote UI traffic should go through the frontend proxy.
- Switch to the matching domain skill before chat, tool, memory, knowledge, conversation, provider-control, or sync mutations.
