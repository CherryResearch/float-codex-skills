---
name: float-api-health-settings
description: Inspect and smoke-test a running Float backend through health, settings, provider-status, model-listing, and tool-catalog endpoints. Use when Codex needs to confirm the API is reachable, discover the active backend URL or port, inspect current configuration, or gather lightweight status before deeper Float API testing.
---

# Float API Health and Settings

Use the shared helper script at `../../scripts/float_api.py`. It auto-detects the backend URL from `FLOAT_API_BASE_URL`, `FLOAT_DEV_STATE_PATH`, or a nearby Float checkout's `.dev_state.json`, then falls back to `http://127.0.0.1:8000`.

Prefer canonical `/api/...` routes for backend checks, even though Float currently serves many endpoints under both `/` and `/api`.

## Quick Start

Run the smallest possible checks first:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py GET /api/health
python plugins/float-api-test-kit/scripts/float_api.py GET /api/settings
python plugins/float-api-test-kit/scripts/float_api.py GET /api/llm/provider/status
python plugins/float-api-test-kit/scripts/float_api.py GET /api/openai/models
python plugins/float-api-test-kit/scripts/float_api.py GET /api/tools/catalog
python plugins/float-api-test-kit/scripts/float_api.py GET /openapi.json
```

Use `/openapi.json` when a payload shape is uncertain. It is the fastest way to verify the live schema before sending a mutating request.

## Workflow

1. Check `/api/health` first to confirm the backend is up.
2. Read `/api/settings` to understand the active mode, provider URLs, and current local/provider configuration.
3. Read `/api/llm/provider/status` and `/api/openai/models` if the next test depends on chat or model availability.
4. Read `/api/tools/catalog` or `/api/tools/limits` if the next test depends on built-in tools or sandbox limits.
5. Read `/openapi.json` before mutating settings or posting to endpoints with nontrivial payloads.

## Guardrails

- Avoid `POST /api/settings` unless the user explicitly wants persisted configuration changes. That route writes back to the repo `.env`.
- Prefer read-only checks in this skill. If you need to exercise chat, tools, memory, knowledge, or conversation writes, switch to the matching Float API skill instead of mixing workflows.
- If the helper cannot connect, set `FLOAT_API_BASE_URL` explicitly or point `FLOAT_DEV_STATE_PATH` at the desired Float checkout, then fall back to the launcher flow in the Float repo docs: `poetry run float --no-open`.

## Useful Variants

The helper supports explicit base URLs, custom headers, and expected error codes:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py GET /api/health --base-url http://127.0.0.1:59185
python plugins/float-api-test-kit/scripts/float_api.py GET /api/tools/catalog/read_file
python plugins/float-api-test-kit/scripts/float_api.py GET /api/models/jobs --query limit=5
```
