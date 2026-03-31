---
name: float-api-models-jobs
description: Exercise Float model, provider, and download-job endpoints through direct API calls. Use when Codex needs to inspect supported or registered models, query provider runtime state, start or stop provider processes, load or unload managed provider models, or inspect, create, pause, resume, or cancel model download jobs for backend testing.
---

# Float API Models and Jobs

Use the shared helper script at `../../scripts/float_api.py`. Start with read-only inspection before mutating provider state or creating download jobs.

## Read-Only Workflow

Check the current model surface first:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py GET /api/models/supported
python plugins/float-api-test-kit/scripts/float_api.py GET /api/models/registered
python plugins/float-api-test-kit/scripts/float_api.py GET /api/transformers/models
python plugins/float-api-test-kit/scripts/float_api.py GET /api/models/jobs --query limit=10
python plugins/float-api-test-kit/scripts/float_api.py GET /api/llm/provider/status --query provider=lmstudio
python plugins/float-api-test-kit/scripts/float_api.py GET /api/llm/provider/models --query provider=ollama
```

Use explicit provider names. The current provider routes expect `lmstudio` or `ollama`.

## Provider Control Workflow

These routes mutate the managed local-provider runtime:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/llm/provider/start --json "{\"provider\":\"lmstudio\"}"
python plugins/float-api-test-kit/scripts/float_api.py POST /api/llm/provider/load --json "{\"provider\":\"lmstudio\",\"model\":\"gpt-oss-20b\",\"context_length\":8192}"
python plugins/float-api-test-kit/scripts/float_api.py POST /api/llm/provider/unload --json "{\"provider\":\"lmstudio\",\"model\":\"gpt-oss-20b\"}"
python plugins/float-api-test-kit/scripts/float_api.py POST /api/llm/provider/stop --json "{\"provider\":\"lmstudio\"}"
```

Run these only when the user actually wants runtime state changed. They can start or stop local processes and switch the active model.

## Registered Local Models

Use the registration endpoints for local model aliases rather than editing config by hand:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/models/registered --json "{\"alias\":\"codex-skill-model\",\"path\":\"C:/models/example\",\"model_type\":\"transformers\"}"
python plugins/float-api-test-kit/scripts/float_api.py DELETE /api/models/registered/codex-skill-model
```

## Download Job Workflow

Treat model jobs as high-cost operations because they can trigger large Hugging Face downloads:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/models/jobs --json "{\"model\":\"gpt-oss-20b\"}"
python plugins/float-api-test-kit/scripts/float_api.py GET /api/models/jobs
python plugins/float-api-test-kit/scripts/float_api.py GET /api/models/jobs/<job-id>
python plugins/float-api-test-kit/scripts/float_api.py POST /api/models/jobs/<job-id>/pause --json "{}"
python plugins/float-api-test-kit/scripts/float_api.py POST /api/models/jobs/<job-id>/resume --json "{}"
python plugins/float-api-test-kit/scripts/float_api.py POST /api/models/jobs/<job-id>/cancel --json "{}"
```

Use `/api/models/supported` or the UI settings surface first so you do not guess an unsupported model alias.

## Guardrails

- Avoid creating model jobs unless the user explicitly wants a download started or resumed.
- Prefer read-only status routes when debugging provider setup problems.
- Use disposable aliases when testing `/api/models/registered`, and delete them after verification.
