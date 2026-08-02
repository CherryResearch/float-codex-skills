---
name: float-frontend-ui-testing
description: Launch or reuse Float locally, open its live frontend, capture canonical desktop or Pixel 9 screenshots, run focused browser-driven checks, and expose a verified mobile lane through Tailscale. Use when Codex needs visible UI evidence, route-specific screenshots, responsive/device QA, frontend URL discovery, or a page-and-provider readiness check against a real Float instance.
---

# Float Frontend UI Testing

Use the repository's launcher and capture scripts. Prefer visible, task-focused proof against the real app.

## Find the Float Checkout

Look in this order:

1. The current Git root or nearest parent containing `pyproject.toml` and `scripts/capture_ui.ps1`.
2. `D:\notebooks\float_dev`.
3. `D:\notebooks\float\float`.

If multiple checkouts exist, prefer `float_dev` unless the user names another one. Report the exact repo and branch so a screenshot from a release checkout is not mistaken for development state.

## Start or Reuse Float

From the repo root, prefer the built-in launcher:

```powershell
poetry run float --no-open
```

For a focused UI-only check where background work is irrelevant:

```powershell
poetry run float --no-open --no-worker --no-redis
```

The launcher writes `.dev_state.json` with `frontend_port`, `backend_port`, `launcher_running`, `updated_at_epoch`, and per-process state. Treat those values as hints: confirm both ports before reusing them because stale files can still claim that exited processes are running.

```powershell
$state = Get-Content .dev_state.json -Raw | ConvertFrom-Json
$listener = Get-NetTCPConnection -State Listen -LocalPort $state.backend_port -ErrorAction Stop | Select-Object -First 1
if ($listener.OwningProcess -ne $state.processes.backend.pid) { throw "Recorded backend port belongs to another process." }
Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)" | Select-Object ProcessId, ExecutablePath, CommandLine
Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$($state.backend_port)/api/health"
Invoke-WebRequest -UseBasicParsing "http://localhost:$($state.frontend_port)/"
```

Confirm that the listener command line points at the intended checkout; health alone is not sufficient because a stale port can be reused by another worktree. Reuse a responsive, correctly attributed instance. Start a new one only when the intended checkout is not live, and stop only processes launched by the current task.

## Canonical UI Routes

- Chat: `/`
- Settings: `/settings`
- Activity/write history: `/work-history`
- Threads: `/knowledge?tab=threads`
- Calendar: `/knowledge?tab=calendar`
- Sync and mobile controls: `/knowledge?tab=sync`
- Other Knowledge tabs: `memory`, `visualizations`, `documents`, and `skills`

Use `/?tab=threads` only when intentionally testing legacy/root query behavior. It is not the canonical Threads page.

## Capture Screenshots

Desktop QA targets `1920x1080`; the capture script's smaller default is not representative desktop evidence:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/capture_ui.ps1 -OutputPath data/screenshots/ui-threads-desktop.png -Width 1920 -Height 1080 -Route "/knowledge?tab=threads"
powershell -ExecutionPolicy Bypass -File scripts/capture_ui.ps1 -OutputPath data/screenshots/ui-settings-desktop.png -Width 1920 -Height 1080 -Route "/settings"
```

For real mobile emulation, use the Pixel 9 profile, which sets a `412x924` viewport, DPR `2.625`, touch input, and an Android user agent:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/capture_ui.ps1 -OutputPath data/screenshots/ui-pixel9.png -DeviceProfile Pixel9 -Route "/knowledge?tab=threads"
powershell -ExecutionPolicy Bypass -File scripts/capture_ui.ps1 -OutputPath data/screenshots/ui-pixel9-landscape.png -DeviceProfile Pixel9 -Landscape -Route "/knowledge?tab=threads"
```

A custom `390x844` capture is useful for a responsive breakpoint, but it changes only viewport size and should supplement rather than replace Pixel 9/device evidence.

If `capture_ui.ps1` exits nonzero or does not write the requested file, inspect its readiness error and use browser automation against the discovered frontend URL. In API mode the script also waits for provider inventory, so a usable page can still fail automated capture when the provider is unavailable. Do not restart Float or retry a stale port blindly.

## Browser-Driven Checks

Use the live URL from `.dev_state.json` with the available in-app browser or browser automation workflow. Good bounded checks include:

- confirm one canonical route renders without an offline/error placeholder;
- navigate between the two screens involved in a reported bug;
- reproduce before and after a frontend change;
- capture the exact state after a small interaction sequence.

Use a named browser session when the workflow supports it. Keep broad end-to-end coverage for explicit QA requests.

## Mobile Access over Tailscale

For an already-running Float, prefer the controls at `/knowledge?tab=sync`; they serve the current frontend. When the task needs the scripted fresh mobile lane, run:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start_mobile_float.ps1 -RequireProviderReady
```

The script starts a visible `Mobile Float` PowerShell terminal running the normal launcher, allows the current machine's Tailscale hostname in Vite, configures Tailscale Serve, and validates:

- frontend page load through the mobile URL;
- `/health` through the frontend proxy;
- `/api/settings` and `/api/tools/catalog` through the phone URL;
- provider/model listing when the configured mode supports it.

It avoids sticky launcher ports by default because the stable mobile URL is the Serve port. Use `-StickyPorts` only when previous local ports must be reused. Add `-WithWorker` or `-WithRedis` only when background behavior is in scope.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start_mobile_float.ps1 -RequireProviderReady
powershell -ExecutionPolicy Bypass -File scripts/start_mobile_float.ps1 -ChatProbe
powershell -ExecutionPolicy Bypass -File scripts/start_mobile_float.ps1 -StickyPorts
powershell -ExecutionPolicy Bypass -File scripts/start_mobile_float.ps1 -WithWorker -WithRedis
powershell -ExecutionPolicy Bypass -File scripts/start_mobile_float.ps1 -Stop
```

`-ChatProbe` sends one real chat request. Use it only when page/provider readiness is insufficient. If the phone loads the page but cannot process messages, do not report success; inspect the visible terminal and rerun with `-RequireProviderReady` or an authorized `-ChatProbe`.

Use `-Stop` only when the task owns the exact launcher state in the current shared `.dev_state.json`; it terminates the process IDs recorded there and removes the matching Serve configuration.

The current mobile Serve lane publishes plain HTTP. Page/chat reachability is valid evidence, but microphone, camera, and other secure-origin media capabilities need separate HTTPS/secure-origin verification.

## Reporting

- Report the repo, branch, frontend URL, and whether the instance was reused or started.
- Report the tested route and viewport/device profile.
- Link the saved screenshot path and mention visible blockers.
- Distinguish page load, backend health, provider readiness, chat success, and secure-media success; they are separate claims.
