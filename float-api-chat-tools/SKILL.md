---
name: float-api-chat-tools
description: Exercise Float chat and tool endpoints through the backend API. Use when Codex needs to send a direct chat request, continue a tool-interrupted response, inspect available built-in tools, register a built-in tool, or invoke a tool for backend testing without going through the UI.
---

# Float API Chat and Tools

Use the shared helper script at `../../scripts/float_api.py`. Start with the health/settings skill if provider readiness is unknown.

## Chat Workflow

Send the smallest possible prompt first:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/chat --json "{\"message\":\"Reply with the single word pong.\",\"session_id\":\"codex-skill-chat\",\"mode\":\"api\",\"use_rag\":false}"
```

Use a short `session_id` like `codex-skill-chat` so follow-up requests can reuse the same conversation when needed.

If the backend returns a provider or model error, stop and inspect `/api/settings`, `/api/llm/provider/status`, and `/api/openai/models` before retrying.

## Tool Workflow

Inspect the tool surface before invoking anything:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py GET /api/tools/
python plugins/float-api-test-kit/scripts/float_api.py GET /api/tools/specs
python plugins/float-api-test-kit/scripts/float_api.py GET /api/tools/catalog
python plugins/float-api-test-kit/scripts/float_api.py GET /api/tools/catalog/tool_info
```

Register a built-in tool explicitly if you are not sure it is already active:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/tools/register --json "{\"name\":\"tool_info\"}"
python plugins/float-api-test-kit/scripts/float_api.py POST /api/tools/invoke --json "{\"name\":\"tool_info\",\"args\":{\"tool_name\":\"read_file\",\"include_schema\":true},\"session_id\":\"codex-skill-chat\"}"
```

`/api/tools/invoke` generates the required tool signature server-side, so you only need the tool name and argument payload.

## Continue Workflow

Use `/api/chat/continue` only when the backend already emitted a tool interruption and you have the `session_id` plus `message_id` for the paused response:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/chat/continue --json-file payload.json
```

Keep that payload in a JSON file whenever it includes tool outputs. Inline quoting becomes brittle fast.

## Guardrails

- Prefer `tool_info` and `tool_help` for first-pass tool tests because they are safe and introspective.
- Use a dedicated `session_id` for skill-driven tests so results do not mix with real user chats.
- If the goal is memory, knowledge, or conversation persistence, switch to the corresponding skill instead of burying state changes inside chat calls.
