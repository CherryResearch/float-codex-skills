---
name: float-api-pairing-sync-admin
description: Exercise Float pairing and sync-mutation endpoints through direct API calls. Use when Codex needs to create or accept pairing offers, pair a local instance with a remote Float instance, refresh paired-device registration, revoke an existing pair, or inspect remote sync reachability during trusted-device testing.
---

# Float API Pairing and Sync Admin

Use the shared helper script at `../../scripts/float_api.py`. This skill is intentionally mutation-heavy, so begin with overview and reachability checks before creating or revoking trust relationships.

## Read-Only Workflow

Inspect the current sync state first:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py GET /api/sync/overview
python plugins/float-api-test-kit/scripts/float_api.py POST /api/sync/peer/status --json "{\"remote_url\":\"http://peer.local:59185\"}" --expect-status 200 --expect-status 502
```

## Pairing Offer Workflow

Create an offer on the current instance:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/pairing/offers --json "{\"requested_scopes\":[\"sync\"],\"ttl_seconds\":600}"
```

Accepting an offer mutates local trusted-device state on the receiving instance:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/pairing/offers/accept --json "{\"code\":\"ABC123\",\"device_name\":\"Codex Test Device\",\"public_key\":\"codex-test-public-key\",\"requested_scopes\":[\"sync\"]}"
```

## Remote Pair Workflow

Use `/api/sync/pair` when this instance should reach out to a remote Float instance and persist the pair locally:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/sync/pair --json-file pair-request.json
```

A typical `pair-request.json` includes:

```json
{
  "remote_url": "http://peer.local:59185",
  "code": "ABC123",
  "label": "Peer Device",
  "scopes": ["sync"],
  "workspace_mode": "merge"
}
```

## Refresh and Revoke Workflow

These routes require the full `paired_device` object, usually copied from `/api/sync/overview`:

```powershell
python plugins/float-api-test-kit/scripts/float_api.py POST /api/sync/pair/update --json-file paired-device.json
python plugins/float-api-test-kit/scripts/float_api.py POST /api/sync/pair/revoke --json-file revoke-request.json
```

A minimal revoke file looks like:

```json
{
  "paired_device": {
    "id": "peer-id",
    "remote_url": "http://peer.local:59185"
  },
  "remove_local_pair": true
}
```

In practice, prefer using the full paired-device payload returned by the app instead of hand-authoring this object.

## Guardrails

- Pairing and revoke routes change trusted-device state. Do not use them casually.
- Use disposable test labels and keep notes about which device was paired to which endpoint.
- If the task is only to inspect sync data, use the lighter `float-api-conversations-sync` skill instead.
