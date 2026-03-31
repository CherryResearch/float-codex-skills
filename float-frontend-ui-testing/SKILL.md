---
name: float-frontend-ui-testing
description: Launch or reuse Float locally, open the live frontend for the user, and capture screenshots or run lightweight browser-driven checks. Use when Codex needs to start Float, discover the frontend URL, open the app, capture screenshots of a route or tab, or verify UI states against a running Float instance.
---

# Float Frontend UI Testing

Use this skill to start Float locally, discover the live frontend URL, capture screenshots, and run focused UI checks against the real app.

Prefer the repository's existing launcher and screenshot workflow over inventing a parallel path.

## Find the Float repo

Look for a Float checkout in this order:

1. The current working directory if it contains both `pyproject.toml` and `scripts/capture_ui.ps1`
2. `C:\Users\kaist\Documents\Notebooks\float_dev`
3. `C:\Users\kaist\Documents\Notebooks\float`

If multiple checkouts exist, prefer `float_dev` unless the user says otherwise.

## Start or reuse Float

From the repo root, prefer the built-in launcher:

```powershell
poetry run float --no-open
```

Notes:

- The launcher writes `.dev_state.json` with `frontend_port` and `backend_port`.
- If `.dev_state.json` already exists, treat it as a hint, not a guarantee. Read it first and probe those ports before restarting anything because stale ports are common after a prior session exits.
- Reuse an already running instance when possible.
- Only stop processes that you started during the current task.

If the user simply asks to "open Float", launch or reuse the app, verify the frontend responds, and open the live frontend URL in the default browser.

## Read app state

Use `.dev_state.json` from the repo root to discover the live ports:

```powershell
Get-Content .dev_state.json -Raw
```

If needed, verify readiness with:

```powershell
Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:<backend_port>/health"
Invoke-WebRequest -UseBasicParsing "http://localhost:<frontend_port>/"
```

## Capture screenshots

Use the repo's script instead of ad hoc browser flags:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/capture_ui.ps1 -OutputPath data/screenshots/ui.png -Route "/?tab=threads"
```

Useful variants:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/capture_ui.ps1 -OutputPath data/screenshots/ui-mobile.png -Width 390 -Height 844 -Route "/?tab=threads"
powershell -ExecutionPolicy Bypass -File scripts/capture_ui.ps1 -OutputPath data/screenshots/ui-settings.png -Route "/?tab=settings"
```

Unless the user says otherwise, save screenshots under `data/screenshots/`.

When the user requests a different route, pass it through `-Route`.

If the user wants a major page and a query-style route does not land on the expected UI state, prefer the canonical route path after startup. For example, `/settings` may be more reliable than `/?tab=settings`.

If `scripts/capture_ui.ps1` exits nonzero or does not write the requested file, fall back to browser automation against the live frontend URL instead of retrying blindly.

On Windows, that fallback may need the local Playwright skill's `npx.cmd` path because `npx.ps1` can be blocked by execution policy and the bash wrapper can fail on systems without a usable WSL bash.

## Browser-driven UI testing

For interaction-heavy checks, use the live frontend URL from `.dev_state.json` and the available browser automation workflow.

Good use cases:

- Confirm a tab or route renders without obvious failure states
- Verify navigation between major screens
- Reproduce a frontend bug before and after a change
- Collect screenshots after reaching a specific UI state

Prefer lightweight, task-focused checks rather than broad end-to-end coverage unless the user explicitly asks for more.

For screenshot capture via browser automation, prefer a named Playwright session so you can open, snapshot, click into the exact UI state, and then save to `data/screenshots/`:

```powershell
& 'C:\Program Files\nodejs\npx.cmd' --yes --package @playwright/cli playwright-cli -s=float-ui open "http://localhost:<frontend_port>/settings" --browser chrome
& 'C:\Program Files\nodejs\npx.cmd' --yes --package @playwright/cli playwright-cli -s=float-ui screenshot --filename "C:\path\to\repo\data\screenshots\ui-settings.png"
```

## Reporting

When you use this skill:

- Report which repo you used
- Report whether Float was already running or whether you started it
- Include the screenshot path or the frontend URL you tested
- Mention any blockers such as missing Poetry dependencies, failed startup, or an unreadable `.dev_state.json`
