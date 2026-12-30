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

### nines-mint signs with the production key (Secret `netnl-nines-live`)

`~/.local/bin/nines-mint` asks `netnl-admin` for a code, and the live game
(worldofnines.com, `UNLOCK_PUBLIC_KEY` in MWest2020/nines `src/core/unlock.ts`) only takes
codes signed with Nines' **production** key. Until 30 Dec 2026 the admin pod read the
issuer's TEST key from `netnl-bridge` (above), so production refused every code nines-mint
made ("not one of ours"). Now `admin.yaml` gives **only the admin pod** the production key,
from its own Secret, and the matching public half; `env` wins over `envFrom`. The facade
keeps the test key and Stripe's test mode until go-live, so a test payment on the preview
never yields a code that opens the live game. nines-mint itself checks every code it gets
against `~/.config/nines-unlock/ed25519.pub` and refuses one that does not verify.

Create (or replace) the Secret before `admin.yaml` rolls, without printing the key:

```sh
set -o pipefail
python3 - <<'PY' | ssh jumpy 'kubectl -n netnl apply -f -'
import base64, json, os
seed = open(os.path.expanduser("~/.config/nines-unlock/ed25519.key")).read().strip()
print(json.dumps({"apiVersion": "v1", "kind": "Secret", "type": "Opaque",
    "metadata": {"name": "netnl-nines-live", "namespace": "netnl"},
    "data": {"NETNL_NINES_SIGNING_KEY": base64.b64encode(seed.encode()).decode()}}))
PY
ssh jumpy 'kubectl -n netnl rollout restart deploy/netnl-admin'   # only if admin.yaml already rolled
```

Check: `nines-mint <ref>` prints a code (it exits 1 with `does not verify with the production
key` otherwise); `nines-mint --revoke <code_id>` revokes it. A wrong key in the Secret makes
the pod's Nines settings fail (`event=nines-config-error var=NETNL_NINES_SIGNING_KEY`,
the public key check): the Nines routes answer 503, Bazibo's mint is untouched.

Roll back: revert the `admin.yaml` change (the pod reads the test key from `netnl-bridge`
again); the Secret can stay or go: `kubectl -n netnl delete secret netnl-nines-live` after
the revert has rolled. At go-live the facade gets the same key in `netnl-bridge`, and this
override can go.

### Store buyers' codes: two more keys in `netnl-bridge` (preview)

One code for all our apps (internetnl-cli#30, docs/reference/bazibo-store-claim.md there):
the buyer of the full version in the Bazibo or Zirabo app gets the same BZB1 code a web buyer
gets; the issuer checks the purchase with the store. The routes are on with the ConfigMap
(`NETNL_BAZIBO_STORE_CLAIM: "1"`), but each store answers 503 `off` until its key is here.
The apps call them only behind their `'test'` flags.

| Key | What | Operator copy on agent-lxc |
| --- | --- | --- |
| `NETNL_BAZIBO_PLAY_SERVICE_ACCOUNT` | the JSON key of the issuer's own Google service account, invited in Play Console with only "View financial data, orders, and cancellation survey responses" on Bazibo and Zirabo | `~/.config/issuer/play-service-account.json` |
| `NETNL_BAZIBO_APPLE_KEY_ID`, `NETNL_BAZIBO_APPLE_ISSUER_ID`, `NETNL_BAZIBO_APPLE_PRIVATE_KEY` | an App Store Connect **In-App Purchase** key (not the App Store Connect API key) | `~/.config/issuer/apple-iap.env` (`KEY_ID=`, `ISSUER_ID=`) and `~/.config/issuer/SubscriptionKey_<KEY_ID>.p8` |

Steps (a kubeconfig for `netnl`, or `ssh jumpy kubectl`):

1. Send whichever keys exist, without printing a value (the restart runs only when the patch
   went through):

   ```sh
   set -o pipefail
   python3 - <<'PY' | ssh jumpy 'kubectl -n netnl patch secret netnl-bridge --type merge --patch-file /dev/stdin' && ssh jumpy 'kubectl -n netnl rollout restart deploy/netnl'
   import base64, json, os
   h = os.path.expanduser
   vals = {}
   sa = h("~/.config/issuer/play-service-account.json")
   if os.path.exists(sa):
       vals["NETNL_BAZIBO_PLAY_SERVICE_ACCOUNT"] = json.dumps(json.load(open(sa)))
   env = h("~/.config/issuer/apple-iap.env")
   if os.path.exists(env):
       kv = {}
       for line in open(env):
           line = line.strip()
           if line and not line.startswith("#") and "=" in line:
               k, v = line.removeprefix("export ").split("=", 1)
               kv[k.strip()] = v.strip().strip('"').strip("'")
       p8 = h(f"~/.config/issuer/SubscriptionKey_{kv['KEY_ID']}.p8")
       if not os.path.exists(p8):
           raise SystemExit(f"missing {p8}")
       vals["NETNL_BAZIBO_APPLE_KEY_ID"] = kv["KEY_ID"]
       vals["NETNL_BAZIBO_APPLE_ISSUER_ID"] = kv["ISSUER_ID"]
       vals["NETNL_BAZIBO_APPLE_PRIVATE_KEY"] = open(p8).read().strip()
   if not vals:
       raise SystemExit("no store key on this host yet")
   print(json.dumps({"data": {k: base64.b64encode(v.encode()).decode() for k, v in vals.items()}}))
   PY
   ```

2. Check (no kubeconfig): a fake Play token must answer `402` `not-paid` (Play on; `503` = key
   missing; `502` `store` = Google could not be asked about that app: the service account has no
   access to it in Play Console yet (Google 404 `applicationNotFound` or 401 `permissionDenied`),
   or a Google outage; the facade log line `event=bazibo-store-unavailable ... reason=play http 404
   applicationNotFound` says which):

   ```sh
   curl -s -w ' %{http_code}\n' -X POST https://api.westerweel.work/bazibo/store-claim -H 'Origin: https://localhost' \
     -H 'Content-Type: application/json' \
     -d '{"store":"play","package":"work.westerweel.bazibo","product":"unlock_all","token":"not-a-real-purchase-token-000"}'
   ```

   Apple: the same with `{"store":"apple","bundle":"work.westerweel.bazibo","product":"unlock_all","transaction":"1"}`
   answers `402` when the key works (`502`: key or issuer id wrong, or the key has no access to
   that app).

3. App Store refunds: in App Store Connect › Bazibo › App Information › App Store Server
   Notifications, Production Server URL `https://api.westerweel.work/bazibo/apple-notifications`,
   Version 2. Play refunds: the CronJob `netnl-bazibo-store-voided` (04:17 daily) runs
   `netnl-admin bazibo store-voided` ("skipped" while the Play key is missing). A package the
   service account has no access to yet is skipped with `warning: no Play access for <package>`
   in the job log and the job still completes; any other failure, or no package reachable at
   all, fails the job.

Roll back:

- **Only the store claim is wrong** (once the Play key is in, `NETNL_BAZIBO_STORE_CLAIM: "0"` does
  not stop the CronJob `netnl-bazibo-store-voided`: set `suspend: true` on it in git, or remove
  the Play key): `NETNL_BAZIBO_STORE_CLAIM: "0"` in the ConfigMap, and once
  Argo CD has synced it `ssh jumpy 'kubectl -n netnl rollout restart deploy/netnl'` (the pods read
  the ConfigMap only at start). The routes are gone, every app falls back to "try later"; no code
  already given out changes. Or remove a store's keys and restart:

  ```sh
  ssh jumpy 'kubectl -n netnl patch secret netnl-bridge --type merge -p '"'"'{"data":{"NETNL_BAZIBO_PLAY_SERVICE_ACCOUNT":null,"NETNL_BAZIBO_APPLE_KEY_ID":null,"NETNL_BAZIBO_APPLE_ISSUER_ID":null,"NETNL_BAZIBO_APPLE_PRIVATE_KEY":null}}'"'"''
  ssh jumpy 'kubectl -n netnl rollout restart deploy/netnl'
  ```

- **The code mail's copy-and-paste line regresses** (`sha-7103680`, internetnl-cli#38, 25 Dec 2026: one line in the
  Bazibo code mail, nl and en, "tap the link, or press and hold the code, Copy, and paste it into Bazibo under
  Settings › I have a code; scanning in the app only works on Android"; nothing else changed): back to `sha-6261c69`
  (`@sha256:baea7a6b6666a33cb7f8713f93b7c8e3b77279ec7f0b91f4fc2bc738dc30d995`) by reverting the commit.
- **The device retention regresses** (`sha-6261c69`, internetnl-cli#36/#37, 25 Dec 2026: `netnl-admin prune`, the
  CronJob `netnl-prune` every 10 minutes, also deletes a `bazibo_device` / `nines_device` row after 24 months without
  activity and carries its activations in the new tables `bazibo_device_purged` / `nines_device_purged`, created
  `IF NOT EXISTS` on the first start; nothing else changed): back to `sha-f403f3d`
  (`@sha256:c8711b0ab8ce26637a8b5f53a55117736984cf08a160b6f3cb1db8f3761e0952`) by reverting the commit (urgent:
  pause Argo CD's automated sync and `kubectl -n netnl set image` on `deploy/netnl` and `deploy/netnl-admin` first).
  The database stays usable by `sha-f403f3d`: the two tables are only extra. The 24-month rule is on the English
  privacy page's US section (bazibo `site-privacy-us`), so a rollback that lasts longer than a day needs that text
  checked too.
- **The mail line without the forget promise regresses** (`sha-f403f3d`, internetnl-cli#35, 24 Dec 2026: the
  one-code line no longer says "Je kunt oude apparaten zelf weghalen", it says "Zijn alle apparaten al in gebruik?
  Mail naar hallo@bazibo.nl, dan helpen we je."; nothing else changed): back to `sha-b7b1a7a`
  (`@sha256:dbc0e2fdb7af95dd70450b92a69a231e88a4e01a4e39505011340f7e0b382d4e`) by reverting the commit.
- **The one-code mail line is wrong** (24 Dec 2026: `NETNL_BAZIBO_MAIL_ALL_APPS: "1"` with `sha-b7b1a7a`,
  internetnl-cli#33/#34, the line "Deze code werkt in meerdere apps van ons. Zie welke: westerweel.work/code/";
  also `https://cortibo.nl` and `https://www.cortibo.nl` in `NETNL_BAZIBO_ALLOWED_ORIGINS`): set
  `NETNL_BAZIBO_MAIL_ALL_APPS: "0"` in the ConfigMap and, once Argo CD has synced, `ssh jumpy 'kubectl -n netnl
  rollout restart deploy/netnl'` (the pods read the ConfigMap only at start); the mail and the claim page are as
  before. The image itself changes nothing else (the line is behind the switch); back to `sha-1224193`
  (`@sha256:e622c1f56a96d6a7d2b89c4f96750b75db848f29536759f2a8aaae08013f3c42`) by reverting the commit.
- **The store no-access fix regresses** (`sha-1224193`, internetnl-cli#32: no access to an app is
  `502 store` instead of `402`, and `store-voided` warns instead of failing): back to `sha-9b98110`
  (`@sha256:a0c1c42b4bc825392e322b5c2310a430dbcc74c5adefe02c25105d26df22a6ec`) by reverting that
  commit on `main` (no migration, no ConfigMap change; with Argo CD paused, `kubectl -n netnl set
  image` on `deploy/netnl` and `deploy/netnl-admin` first if it is urgent).
- **Bazibo or the facade regresses on the new image** (`sha-9b98110`): back to `sha-087f79a`
  (`@sha256:afc04514972184bc318b83b57605af11e1bf6e796c4cb34f4349a1485c412818`, the Nines image) at
  once, the same steps as the Nines section's image rollback, plus three: first pause Argo CD's
  automated sync (else self-heal undoes the next patch), then suspend the new CronJob
  (`kubectl -n netnl patch cronjob netnl-bazibo-store-voided -p '{"spec":{"suspend":true}}'`),
  and after the revert has synced, delete it if Argo CD did not prune it
  (`kubectl -n netnl delete cronjob netnl-bazibo-store-voided --ignore-not-found`) and
  `kubectl -n netnl rollout restart deploy/netnl deploy/netnl-admin` so both pods read the reverted
  ConfigMap (the other CronJobs take the reverted image on their next run) (pause Argo CD's sync, `kubectl set image` on
  `deploy/netnl` and `deploy/netnl-admin`, revert the commit on `main`, sync on again). The
  database stays usable by the older image: the new image only *adds* columns
  (`bazibo_device.app`, `.forgotten_on`, `.activations`; `bazibo_issuance.home`; the same on the
  Nines tables), which the older image simply ignores. A device forgotten through
  the new route then counts again under the old image (it ignores `forgotten_on`), and Zirabo's devices
  count towards Bazibo's 10: the old limits only get stricter, nothing opens wider.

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
