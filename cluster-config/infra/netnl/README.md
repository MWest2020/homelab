# netnl facade

Public batch API v2 facade in front of the VPS Internet.nl batch instance.
Independent instance — not internet.nl, not Platform Internetstandaarden.
Code and design: [MWest2020/internetnl-cli](https://github.com/MWest2020/internetnl-cli)
(`src/netnl/`, `openspec/changes/add-measurement-api/`).

## Topology

```
internet ──443──▶ Tailscale Funnel ──▶ Service netnl:8000 (this cluster)
                                          │  HTTP Basic per tenant
                                          ▼
                              VPS batch instance (tailnet-only)
```

The facade runs here; the batch instance runs on a VPS with a fixed public
IPv4+IPv6 (a NAT'd homelab cannot host the instance) and is reached over the
tailnet. See `docs/how-to/deploy-instance-vps.md` in the internetnl-cli repo.

## Out-of-band Secret (never in Git)

The upstream credential is NOT stored here. Create it once, in the `netnl`
namespace, before/after first sync:

```sh
kubectl -n netnl create secret generic netnl-upstream \
  --from-literal=NETNL_UPSTREAM_USERNAME='<batch-user>' \
  --from-literal=NETNL_UPSTREAM_PASSWORD='<batch-pass>'
```

These are the credentials of a batch user created on the VPS instance with
upstream's `user_manage.sh`. Rotate by recreating the Secret and restarting
the Deployment. (OpenBao-backed injection is the later hardening step, matching
the wordsworth pattern.)

### BMC bridge and Bazibo keys: Secret `netnl-bridge`

The BMC webhook bridge (`NETNL_BMC_WEBHOOK_SECRET`, `NETNL_PUBLIC_ENDPOINT`,
`NETNL_SMTP_*`, `NETNL_SUPPORTER_NOTIFY`) and the Bazibo unlock-code keys
live in the out-of-band Secret `netnl-bridge` (mounted `optional: true`):

- `NETNL_BAZIBO_SIGNING_KEY`: base64 raw 32-byte Ed25519 seed. Operator
  copy: `~/.config/bazibo-unlock/ed25519.key` on agent-lxc (0600). Never
  rotate casually: every sold code is verified in Bazibo against its
  public key (`NETNL_BAZIBO_PUBLIC_KEY` in `configmap.yaml`).
- `NETNL_BAZIBO_DEVICE_SALT`: server secret for the device hashes
  (`openssl rand -hex 32`). Losing it only means devices are counted
  afresh.

- `NETNL_STRIPE_WEBHOOK_SECRET`: the live Stripe endpoint's `whsec_…`
  (operator copy `~/.config/stripe/bazibo-live.env` on agent-lxc, 0600).
- `NETNL_STRIPE_API_KEY` (since 2026-12-01): the Stripe key the claim page
  (`GET /bazibo/claim`) reads Checkout Sessions with. It needs only
  "Checkout Sessions: Read". Without it the claim page does not exist and
  buyers depend on the mail alone. Operator copy in the same file.

- `NETNL_BAZIBO_SMTP_HOST/PORT/MODE/USERNAME/PASSWORD/FROM` (**not set**, removed
  again on 2026-12-01): Bazibo's own relay for the buyer's code mail. Without them
  the code mail goes through the bridge relay (Soverin) as
  `Bazibo <mark@westerweel.work>`, Reply-To `hallo@bazibo.nl` (ConfigMap). PORT/MODE/USERNAME/PASSWORD without HOST are refused at startup (a half-configured
  relay); `FROM` alone is allowed and keeps the bridge relay (runbook, "Later" step 4). See the
  runbook `bazibo-nl`, "Bazibo code mail from netnl", for why Yourhosting's relay
  was dropped (Spamhaus).

Add or change a key without printing it (from a host with the value in a
file; the patch travels on stdin):

```sh
python3 -c 'import base64,json,sys; print(json.dumps({"data":{sys.argv[1]: base64.b64encode(open(sys.argv[2]).read().strip().encode()).decode()}}))' \
  NETNL_BAZIBO_SIGNING_KEY ~/.config/bazibo-unlock/ed25519.key \
  | ssh jumpy 'kubectl -n netnl patch secret netnl-bridge --type merge --patch-file /dev/stdin'
kubectl -n netnl rollout restart deploy/netnl
```

Bazibo is dormant until `NETNL_BAZIBO_EXTRA_ID` is set in `configmap.yaml`
(see the comment there).

### Nines: four more keys in `netnl-bridge` (preview phase, Stripe test mode)

Nines' web unlock (internetnl-cli#29; MWest2020/nines #50 and #82) is off until
these four keys are in `netnl-bridge`. For the preview they are the **test**
values; nothing live. The values are files on agent-lxc (0600); the ConfigMap
already carries the public half and the test Payment Link.

| Key | Operator copy on agent-lxc |
| --- | --- |
| `NETNL_NINES_SIGNING_KEY` | `~/.config/nines-unlock/test-ed25519.key` (TEST key; the real one is `ed25519.key`, only at go-live) |
| `NETNL_NINES_DEVICE_SALT` | `~/.config/nines-unlock/test-device-salt` |
| `NETNL_NINES_STRIPE_WEBHOOK_SECRET` | `NETNL_NINES_STRIPE_WEBHOOK_SECRET=` in `~/.config/stripe/nines-test.env` |
| `NETNL_NINES_STRIPE_API_KEY` | `STRIPE_SK_TEST=` in `~/.config/stripe/bazibo-test.env` (test mode only) |

Steps (they need a kubeconfig for `netnl`, homelab #128; `<admin-host>` is wherever it lives):

1. On agent-lxc, write the patch and send it without printing a value:

   ```sh
   python3 - <<'PY' | ssh <admin-host> 'kubectl -n netnl patch secret netnl-bridge --type merge --patch-file /dev/stdin'
   import base64, json, os
   h = os.path.expanduser
   def env(path, name):
       for line in open(h(path)):
           if line.startswith(name + "="):
               return line.split("=", 1)[1].strip()
       raise SystemExit(f"{name} missing in {path}")
   vals = {
       "NETNL_NINES_SIGNING_KEY": open(h("~/.config/nines-unlock/test-ed25519.key")).read().strip(),
       "NETNL_NINES_DEVICE_SALT": open(h("~/.config/nines-unlock/test-device-salt")).read().strip(),
       "NETNL_NINES_STRIPE_WEBHOOK_SECRET": env("~/.config/stripe/nines-test.env", "NETNL_NINES_STRIPE_WEBHOOK_SECRET"),
       "NETNL_NINES_STRIPE_API_KEY": env("~/.config/stripe/bazibo-test.env", "STRIPE_SK_TEST"),
   }
   print(json.dumps({"data": {k: base64.b64encode(v.encode()).decode() for k, v in vals.items()}}))
   PY
   ```

2. Merge this pull request (the image with Nines and the ConfigMap above); Argo CD rolls
   `netnl` and `netnl-admin`. If the pull request was merged before step 1, restart instead:
   `kubectl -n netnl rollout restart deploy/netnl deploy/netnl-admin`.

3. Check (no kubeconfig needed): `curl -s -o /dev/null -w '%{http_code}\n' -X POST https://api.westerweel.work/nines/activate -H 'Origin: https://worldofnines.com' -d '{}'`
   prints `400` (Nines on; `501` means off: `kubectl -n netnl logs deploy/netnl | grep nines-config-error`
   names the variable). `~/.local/bin/nines-mint preview-check` prints a `NINES1.` code; revoke it with
   `~/.local/bin/nines-mint --revoke <code_id>`.

Roll back, two cases:

- **Only Nines is wrong** (Bazibo answers as before): remove the four keys (a merge patch with
  `null`, so it also works when a key is already gone) and restart both pods that read the Secret.
  Nines is off, Bazibo untouched. The game keeps every unlock (offline first).

  ```sh
  kubectl -n netnl patch secret netnl-bridge --type merge -p '{"data":{"NETNL_NINES_SIGNING_KEY":null,"NETNL_NINES_DEVICE_SALT":null,"NETNL_NINES_STRIPE_WEBHOOK_SECRET":null,"NETNL_NINES_STRIPE_API_KEY":null}}'
  kubectl -n netnl rollout restart deploy/netnl deploy/netnl-admin
  ```

- **Bazibo or the facade regresses on the new image**: back to `sha-eb17a75` at once, without
  waiting for CI. Pause Argo CD's automated sync, set the old image on both Deployments, then
  revert this pull request's commit on `main` (that also takes the CronJobs, the ConfigMap and
  the admin env back) and turn automated sync on again.

  ```sh
  kubectl -n argocd patch application netnl --type merge -p '{"spec":{"syncPolicy":{"automated":null}}}'
  OLD=ghcr.io/mwest2020/internetnl-cli:sha-eb17a75@sha256:b5f3d603df02cc43c8342fcef988e27001ed367ac8d04fbf8ae9d211e5ec7be0
  kubectl -n netnl set image deploy/netnl facade=$OLD
  kubectl -n netnl set image deploy/netnl-admin admin=$OLD
  # after the revert is on main:
  kubectl -n argocd patch application netnl --type merge -p '{"spec":{"syncPolicy":{"automated":{"prune":true,"selfHeal":true}}}}'
  ```

  The database stays usable by `sha-eb17a75`: `sha-087f79a` only adds tables (`nines_issuance`,
  `nines_device`, `nines_revoked`, `nines_watch`, all `IF NOT EXISTS`) and changes none of Bazibo's.

## Before it works

1. Set `NETNL_UPSTREAM_ENDPOINT` in `configmap.yaml` to the instance's tailnet
   address; keep `NETNL_ALLOW_HTTP=1` only if that hop is plain http.
2. Create the `netnl-upstream` Secret (above).
3. Confirm Tailscale Funnel is enabled for the tailnet (ACL `funnel` node
   attribute for the operator tag, HTTPS/MagicDNS on). `funnel.yaml` requests
   the public endpoint; the operator provisions `https://netnl.<tailnet>.ts.net`.
4. Bump the image in `deployment.yaml`, `admin.yaml`, `prune-cronjob.yaml`,
   `measure-cronjob.yaml` and `bazibo-watch-cronjob.yaml` when a new
   `sha-<short>` is published by the internetnl-cli image workflow. The image
   is pinned by digest (`sha-<short>@sha256:...`); resolve the new digest with
   `docker buildx imagetools inspect ghcr.io/mwest2020/internetnl-cli:sha-<short>`.

## Issue a tenant credential

```sh
kubectl -n netnl exec deploy/netnl -- netnl-admin user add <name>
```

The generated password is printed once. Acceptance check: point the
`internetnl` CLI at `https://netnl.<tailnet>.ts.net` with that credential —
it must work unchanged (only `INTERNETNL_*` differ).

## Mint a Bazibo code without a kubeconfig: `netnl-admin`

`admin.yaml` runs internetnl-cli's `netnl-admin-serve` as its own pod, on
the tailnet only (own Ingress without funnel, NetworkPolicy for its own
tailnet proxy, not selected by Service `netnl`). Why: the only admin
kubeconfig lived on jumpy (Mark, 14 Dec 2026), so minting a code by hand
stopped when that laptop did.

```sh
T=~/.config/bazibo-unlock/admin-mint.token   # agent-lxc, 0600
curl -sS -X POST https://netnl-admin.<tailnet>.ts.net/bazibo/admin/mint \
  -H "Authorization: Bearer $(cat $T)" -d '{"ref":"<label, no names>"}'
curl -sS -X POST https://netnl-admin.<tailnet>.ts.net/bazibo/admin/revoke \
  -H "Authorization: Bearer $(cat $T)" -d '{"code_id":"<20 hex>"}'
```

On agent-lxc the wrapper `~/.local/bin/bazibo-mint [ref]` prints
`code_id <hex>` and the code, like `netnl-admin bazibo mint`. The pod
holds only the token's SHA-256 (`NETNL_BAZIBO_ADMIN_TOKEN_SHA256` in
`admin.yaml`); caps 20 codes an hour and 60 a day, the same `ref` returns
the same code. Rotate: `openssl rand -hex 32 | tr -d '\n'` into the token
file, `tr -d '\n' < $T | sha256sum` into `admin.yaml` (hash without the
newline: the client strips it), merge. Kill switch: empty the hash, or
`replicas: 0`. Details: internetnl-cli `docs/how-to/supporter-webhook.md`,
"Mint without a kubeconfig".

## Retention

`netnl-prune` (CronJob, every 10 min) clears expired requests, stale
`reserving` rows and old audit rows. Cadence bounds the reserving grace.

## Bazibo watch

`netnl-bazibo-watch` (CronJob, every 5 min) runs `netnl-admin bazibo watch`:
one mail to `NETNL_BAZIBO_ALERT_TO` (mark@westerweel.work) per transaction
that qualified for a Bazibo code and has none delivered after 15 minutes
("Bazibo-code niet verstuurd voor transactie <txn> — controleer"). Fix with
the hand issue in the mail; it never sends a second code for the same
transaction. See internetnl-cli `docs/how-to/supporter-webhook.md`.
