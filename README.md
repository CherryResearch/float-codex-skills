# Float Codex skills

These skills help Codex inspect and test a running Float checkout through its current API and UI workflows.

Clone this repository into the Codex skills directory:

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE ".codex" }
git clone https://github.com/CherryResearch/float-codex-skills.git (Join-Path $codexHome "skills\float-codex-skills")
```

The API skills share `scripts/float_api.py`, a dependency-free client that discovers the backend from an explicit URL, Float environment variables, or the target checkout's `.dev_state.json`. Run API examples from the intended Float repo root so checkout discovery remains unambiguous.

The bundle currently covers:

- health, settings, provider, model, and download-job diagnostics;
- chat, tool approval, continuation, memory, and knowledge workflows;
- conversations, calendar, pairing, and trusted-device sync;
- live frontend, desktop/Pixel 9 capture, and Tailscale mobile QA.

Mutating examples are intentionally guarded. Use unique disposable IDs, preview before apply, and clean up only artifacts created by the current task.
