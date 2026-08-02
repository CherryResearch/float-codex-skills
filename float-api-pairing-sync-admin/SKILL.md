---
name: float-api-pairing-sync-admin
description: Exercise Float trusted-device pairing, identity-aware peer diagnostics, sync preview/apply, review decisions, cancellation, LAN visibility, and mobile-serve administration through direct API calls. Use when Codex needs to intentionally create, refresh, or revoke trust; preview selected sync sections; apply a fresh reviewed plan; resolve an inbound review; or diagnose private LAN/Tailnet sync state.
---

# Float API Pairing and Sync Admin

Run commands from the target Float checkout and resolve the bundled helper:

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE ".codex" }
$floatApi = Join-Path $codexHome "skills\float-codex-skills\scripts\float_api.py"
```

If installed elsewhere, set `$floatApi` to `../scripts/float_api.py` relative to this skill. This skill changes trust or synchronized data; begin with overview and identify both Float instances before mutating anything.

## Inspect and Verify

```powershell
$overviewJson = python $floatApi GET /api/sync/overview --body-only --raw
if ($LASTEXITCODE -ne 0) { throw "Could not read sync overview." }
$overview = $overviewJson | ConvertFrom-Json
python $floatApi GET /api/sync/events --query limit=50
python $floatApi GET /api/sync/mobile-serve/status
```

Keep the overview in memory and print only the peer labels/IDs needed for selection. The full payload can contain authentication material and `/api/sync/overview` refreshes local deployment observation state.

For an identity-aware peer probe, copy the complete saved peer from `sync_defaults.saved_peers` in `/api/sync/overview` into a JSON file:

```powershell
python $floatApi POST /api/sync/peer/status --json-file peer-status.json --expect-status 200 --expect-status 502
```

The payload requires `remote_url`; include the full `paired_device` when identity matters. A URL-only probe checks remote health but not identity. Every probe records a sync-operation receipt, so it is observational rather than strictly read-only.

## Pairing Workflow

Create a one-time offer on the instance that will receive the pairing:

```powershell
@{ requested_scopes = @("sync"); ttl_seconds = 600 } | ConvertTo-Json -Compress | python $floatApi POST /api/pairing/offers --json-file -
```

On the second real Float instance, call its local `/api/sync/pair` with the returned code and the receiving instance's private LAN/Tailnet URL:

```powershell
python $floatApi POST /api/sync/pair --json-file pair-request.json
```

A typical request includes `remote_url`, `code`, optional `label`, `scopes`, workspace selections, and `workspace_mode`. This contacts the remote `/pairing/offers/accept` protocol endpoint and persists trust on both sides.

Do not hand-author a direct `/pairing/offers/accept` call or fake public-key material. It registers trusted-device state and invalid examples can pollute the registry.

## Preview Before Apply

Use the complete saved peer object and explicitly chosen sections in `sync-plan.json`:

```powershell
python $floatApi POST /api/sync/plan --json-file sync-plan.json
```

Current sections are `conversations`, `memories`, `knowledge`, `graph`, `attachments`, `calendar`, and `settings`. Review `pull_sections`, `push_sections`, conflicts, and selected item IDs. Then build `sync-apply.json` from that exact response, including:

- the same `remote_url`, paired device, workspace scope, and direction;
- explicit `sections` and `item_selections` rather than bulk defaults;
- the fresh `plan_receipt` returned by the preview.

```powershell
python $floatApi POST /api/sync/apply --json-file sync-apply.json
```

Apply without a receipt returns `409`. A stale or drifted receipt requires a new preview; do not bypass this guard.

## Refresh, Revoke, Reviews, and Cancellation

Refresh and revoke require the complete saved peer object, including remote identity and authentication material:

```powershell
python $floatApi POST /api/sync/pair/update --json-file paired-device.json
python $floatApi POST /api/sync/pair/revoke --json-file revoke-request.json
```

Do not use a hand-authored minimal `{id, remote_url}` revoke payload. It cannot safely authenticate remote deletion. Choose `remove_local_pair` intentionally and keep all peer secrets out of reports.

Pending inbound reviews appear under `sync_reviews.pending` in the overview:

```powershell
@{ note = "Reviewed and approved." } | ConvertTo-Json -Compress | python $floatApi POST /api/sync/reviews/<review-id>/approve --json-file -
@{ note = "Rejected after review." } | ConvertTo-Json -Compress | python $floatApi POST /api/sync/reviews/<review-id>/reject --json-file -
python $floatApi POST /api/sync/operations/<operation-id>/cancel
```

Cancel records cancellation intent; it does not guarantee rollback of work already completed remotely.

## LAN and Mobile Controls

`POST /api/sync/lan-visibility` persists network visibility and may restart the backend. `/api/sync/mobile-serve/start` and `/stop` change Tailscale Serve configuration. Use the `float-frontend-ui-testing` workflow or the UI's `/knowledge?tab=sync` controls unless direct administration is the task.

## Guardrails

- Remote URLs are restricted to private LAN/Tailnet targets, redirects are rejected, and identity mismatch returns `409`.
- Pairing offers are mutable one-time state; never post codes or peer credentials in public logs.
- Use explicit item selections for apply. Do not infer bulk sync authorization from a request to inspect or pair.
- Preserve the full current peer object from overview rather than reconstructing its authentication fields.
