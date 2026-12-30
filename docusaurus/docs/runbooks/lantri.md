---
title: Lantri preview
sidebar_position: 8
---

# Lantri preview

Lantri (working name) is the read-only audit-preparation tool from
[MWest2020/theauditflow](https://github.com/MWest2020/theauditflow). The preview at
**https://lantri.westerweel.work** shows landscape, triage and audit preparation on
**synthetic data only**: made-up documents of a fictional company, with a banner that says so.
Since theauditflow `e2b25fa` the scan pipeline runs here: **Start scan** on the dashboard
queues a scan; `lantri-worker` reads the sources, extracts, checks every quote, applies the
rules and stores the result in PostgreSQL; the dashboard then shows that scan. Since 30 December
2026 the model part calls the **Anthropic API** (`LLM_PROVIDER=anthropic`, theauditflow #25), on the
synthetic set only, paid from the monthly API credit under a monthly cap (see *Model calls and the
monthly credit* below). **Ingest only** on the dashboard reads, finds copies, versions and unreadable
files, previews masking and estimates the model step without any model call; **Start the model step**
then runs the model on what was read, with the masking choice.
Decisions are kept in the database and survive restarts. Since theauditflow `ca7a643` there are
users, workspaces and roles: the API reads the user from the verified Keycloak ID token, and each
workspace has owners, consultants, auditors and viewers (see *Login and roles* below).

## Path

`lantri.westerweel.work` → Cloudflare tunnel `lantri` → `lantri-tunnel` (cloudflared, two
replicas) → `lantri-auth:4180` (oauth2-proxy, Keycloak realm `westerweel`, client `lantri`) →
`lantri-api:8000`. The proxy passes the ID token as `Authorization: Bearer`; the API verifies it
against the realm's keys (fetched in-cluster from `keycloak:8080`, the edge proxy) and checks the
address against `ALLOWED_USERS`. No header names a user any more. The NetworkPolicy `lantri-api`
still lets only the proxy pods in.

Document sources: the in-cluster [Nextcloud](nextcloud.md) with the Nextcloud half of the
synthetic set (plain http over the pod network, `NEXTCLOUD_ALLOW_CLUSTER_HTTP=true`), and the
Drive half in Google Drive, folder *Noordwal demo* shared read-only with the service account
`lantri-drive` (since 23 December 2026, see *Google Drive* below). NetworkPolicies: API and worker
reach DNS, CNPG `homelab-pg`, Nextcloud and the name recogniser (see *Masking* below); only the worker reaches
the internet, on 443 to public addresses, for Drive (`lantri-worker-drive`).

The product site (theauditflow `site/`, Dutch and English) is served by the API at
**https://lantri.westerweel.work/site/** and `/site/en/`, behind the same login as the app. It is
not public: making it public waits for Mark's explicit yes, and no DNS or Cloudflare record points
at it.

## Database

Role and database `lantri` on CNPG `homelab-pg` (`cnpg-database/cluster.yaml`,
`database-lantri.yaml`). The init container `migrate` creates the tables. Secrets: `lantri-db`
in both namespaces (see the README in `cluster-config/infra/lantri/`), values in OpenBao
`kv/lantri/db`. Rotate: new password in `cnpg-database/lantri-db` (CNPG applies it), new
`DATABASE_URL` in `lantri/lantri-db`, restart `lantri-api` and `lantri-worker`.

Two roles since 22 Dec 2026: `lantri_migrate` owns the schema (and the database) and is used by
the init container `migrate` only (Secret `lantri/lantri-migrate-db`, key `MIGRATION_DATABASE_URL`;
`cnpg-database/lantri-migrate-db`; OpenBao `kv/lantri/migrate`). The app role `lantri` gets
select, insert, update and delete, nothing more: it cannot disable or un-force row-level
security, drop a policy or a trigger. Check:

```bash
P=$(kubectl -n cnpg-database get cluster homelab-pg -o jsonpath='{.status.currentPrimary}')
kubectl -n cnpg-database exec "$P" -c postgres -- psql -d lantri -Atc \
  "select distinct pg_get_userbyid(relowner) from pg_class c join pg_namespace n on n.oid = c.relnamespace where n.nspname = 'public'"
```

Expected: `lantri_migrate` only. Rotate the migration password like `lantri-db`, then restart
`lantri-api` (the init container runs at start).

## Login and roles

The proxy sends `kc_idp_hint=google` to Keycloak, so the login goes straight to Google (no
Keycloak password form); a Google account is accepted only if it is linked to, or has the
same verified e-mail as, an existing realm user. See *Google login (SSO)* in the Keycloak
runbook. oauth2-proxy overwrites `--login-url` with the discovered one, so `auth.yaml` turns
discovery off and lists the endpoints itself. The proxy uses PKCE and refreshes its session every
four minutes (Keycloak's ID token lives five, and the API refuses an expired one). Keycloak
requires PKCE for client `lantri` (`pkce.code.challenge.method: S256` in the realm file), so a code
flow without a challenge is refused at Keycloak as well. If sign-in breaks with
`Missing parameter: code_challenge_method`, the proxy lost `--code-challenge-method=S256`; rollback is
reverting the realm attribute (the next realm sync removes the requirement only when the attribute is
set to an empty string, so revert to `"pkce.code.challenge.method": ""`).

Without a Google account: sign in at `https://iam.westerweel.work/realms/westerweel/account/`
first (password + TOTP), then open Lantri; Keycloak's session cookie skips the Google redirect.
Wordsworth and Wanderer go straight to Google too; see *Without a Google account* in the
Keycloak runbook.

Until the Google identity provider exists (Secret `keycloak/keycloak-google`), or when it is
disabled, Keycloak ignores the hint and shows its password + TOTP form, as before. To force the
password form while Google is on, remove the `--login-url`/`--skip-oidc-discovery` lines and
the endpoint lines from `auth.yaml`.

**Who is who.** `ALLOWED_USERS` (`api.yaml`) is the list of addresses that may sign in at all.
`DEMO_WORKSPACE_OWNERS` (same file, now `mark@westerweel.work` and `markwesterweel@gmail.com`) are
owners of the demo workspace *Noordwal Demo B.V.*: Mark signs in with either address and lands there
as **owner**. An owner opens **Members** in the header to add someone by e-mail with a role:

| Role | May |
|---|---|
| owner | everything in the workspace: decide, scan, export, members and roles, audit log |
| consultant | decide, change actions, choose primaries, start scans, export |
| auditor | read, export, audit log, **confirm or dispute** decisions; never decides |
| viewer | read and export |

Someone new must be in `ALLOWED_USERS` too (a Keycloak realm user, or a Google account with that
address) before they can sign in; the membership links at their first sign-in. Anyone signed in may
create a workspace from the header (they become its owner); on this synthetic-data instance it gets
the same demo sources. **Audit log** (owner, auditor) lists who did what; refused attempts are in it
too.

## Masking before the model

Since 26 December 2026 (#177, #178; theauditflow ADR 0014) a workspace can replace names with
placeholders before any text goes to a model. It is **off by default**; the workspace owner
switches it on in the app.

| Piece | What |
|---|---|
| `lantri-recogniser` (`recogniser.yaml`) | OpenAnonymiser Light, the image Wordsworth runs but Lantri's **own instance**: one replica, CPU only, models baked into the image |
| NetworkPolicy `lantri-recogniser` | only the worker (scans) and the API (the masking page's test field) get in; no egress at all |
| Secret `lantri-masking` (key `MASKING_SECRET`) | the secret each workspace's placeholder key is derived from; OpenBao `kv/lantri/masking` (`masking_secret`) |
| `MASKING_NER_URL`, `MASKING_NER_TIMEOUT_S` (240) | in ConfigMap `lantri-config` |

- **Fails closed.** With masking on, a scan that cannot reach the recogniser stops before any model
  call, with `masking_unavailable`.
- **The Secret is optional in the manifests.** Without it the pods start, but nobody can switch
  masking on.
- **Do not rotate `MASKING_SECRET` casually.** A new value changes every placeholder, so the next
  masked scan asks every request again.
- **Slow start is normal.** Loading the models takes 1 to 3 minutes. After that the probes are TCP,
  because a forward pass blocks the health route. Scans cache the result per text, so only changed
  text is read again.

```bash
kubectl -n lantri get pods -l component=recogniser          # 1/1 Running
kubectl -n lantri logs deploy/lantri-recogniser --tail=20
kubectl -n lantri get secret lantri-masking                 # missing: masking cannot be switched on
```

## Model calls and the monthly credit

| Piece | What |
|---|---|
| `LLM_PROVIDER: "anthropic"` (ConfigMap) | The Messages API; refuses to start unless `DATA_CLASS=synthetic` |
| Secret `lantri-anthropic` (key `ANTHROPIC_API_KEY`) | Worker only; OpenBao `kv/lantri/anthropic` (`api_key`). The API and `migrate` need no key |
| `LLM_MONTHLY_BUDGET_USD: "180"` | Billed calls per calendar month (UTC) at list price. At or above it a full scan or model step is refused (`monthly_budget`) and a running scan ends `partial: monthly_budget`. Ingest-only scans always run |
| `LLM_MONTHLY_CREDIT_USD: "200"` | What the report line compares with |
| NetworkPolicy `lantri-worker-drive` | 443 to public addresses: Drive and the API |

Each billed call is priced at list price (`models/prices.yaml` in the image) and kept per call, per
scan and per month (table `model_spend`). The month's use, for the digest:

```bash
kubectl -n lantri exec deploy/lantri-worker -- python -m theauditflow.cli spend --scans
# Lantri used USD 0.42 of the USD 200 monthly credit in 2026-12 (cap USD 180; 1 scan, 104 calls, ...)
```

A demo scan from the command line (the running worker picks it up; nothing to stop afterwards):

```bash
kubectl -n lantri exec deploy/lantri-worker -- python -m theauditflow.cli scan --ingest
kubectl -n lantri exec deploy/lantri-worker -- python -m theauditflow.cli scan --model-step <scan id> --masking on
```

An evaluation on the synthetic set, paid from the credit, only on the operator's word (since theauditflow
`8b5fa39`; each run asks the model again, whichever worker runs its jobs; numbers per run in the dump's
`metrics-<n>.json`; about USD 0.3 per run with the economy profile):

```bash
kubectl -n lantri exec deploy/lantri-worker -- python -m theauditflow.cli eval --runs 5 --masking on \
  --out /tmp/eval-on.md --dump /tmp/runs-on
```

Rotate the key: put the new key in OpenBao, recreate the Secret, restart the worker (nothing printed):

```bash
R=$(kubectl -n openbao get secret openbao-keys -o jsonpath='{.data.root_token}' | base64 -d)
B="kubectl -n openbao exec -i openbao-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN=$R bao"
$B kv put kv/lantri/anthropic api_key=- < ~/anthropic.key && shred -u ~/anthropic.key
kubectl -n lantri create secret generic lantri-anthropic \
  --from-literal=ANTHROPIC_API_KEY="$($B kv get -field=api_key kv/lantri/anthropic </dev/null)" \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl -n lantri rollout restart deploy/lantri-worker
```

**Back to no model**: `LLM_PROVIDER: "fake"` in `api.yaml` and merge; the Secret may stay. The
provider console is the truth for the credit; the ledger is list price and errs high.

## New build

theauditflow publishes `ghcr.io/mwest2020/theauditflow:sha-<commit>` (private). Put the
`tag@sha256:` reference in `cluster-config/infra/lantri/api.yaml`, in all three places (`migrate`,
`api`, `worker`), and merge; Argo CD rolls it out.

## Secrets (out of band)

Listed in `cluster-config/infra/lantri/README.md`: `lantri-db`, `lantri-migrate-db`,
`lantri-nextcloud`, `lantri-tunnel`, `lantri-oidc` (also in namespace `keycloak`), `lantri-drive`
(see below), `lantri-masking` (optional, see above), `lantri-anthropic` (worker, see above), `ghcr-pull`.

## Google Drive

Live since 23 December 2026 (#154). The service account `lantri-drive@westerweel-sso.iam.gserviceaccount.com`
(project `westerweel-sso`, Drive API on, no roles) has **Viewer** on the Drive folder *Noordwal
demo* with the seven files of theauditflow `eval/demo/documents/files/drive/`. Its key and the
folder id are in OpenBao `kv/lantri/drive` (`service_account_json`, `folder_id`) and synced by hand
into Secret `lantri/lantri-drive` (keys `service-account.json`, `folder_id`). The ConfigMap sets
`DRIVE_SERVICE_ACCOUNT_FILE` and `FOLDER_SOURCE_ENABLED=false`; migrate, api and worker take
`DRIVE_FOLDER_ID` from the Secret, so without it the pods do not start.

Check (both halves, every expected file, nothing else):

```bash
kubectl -n lantri exec deploy/lantri-worker -- python -m theauditflow.cli preflight --expect
# nextcloud ... ok; account cannot write · seen 11 · expected files (nextcloud): all 11 present, nothing else
# drive ...     ok; account cannot write · seen 7  · expected files (drive): all 7 present, nothing else
```

First scan after the flip (23 December 2026, fake provider): Nextcloud 11 seen, 9 read, 1 unreadable
(scan without text), 1 skipped (unsupported type); Drive 7 seen, 6 read, 1 skipped (identical copy
of the Nextcloud back-up procedure). The same counts as `eval/demo/expected.yaml`.

**Rotate the key**: make a new JSON key for the service account, then on jumpy (nothing printed):

```bash
R=$(kubectl -n openbao get secret openbao-keys -o jsonpath='{.data.root_token}' | base64 -d)
B="kubectl -n openbao exec -i openbao-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN=$R bao"
$B kv patch kv/lantri/drive service_account_json=- < ~/lantri-drive.json && shred -u ~/lantri-drive.json
kubectl -n lantri create secret generic lantri-drive \
  --from-literal=service-account.json="$($B kv get -field=service_account_json kv/lantri/drive </dev/null)" \
  --from-literal=folder_id="$($B kv get -field=folder_id kv/lantri/drive </dev/null)" \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl -n lantri rollout restart deploy/lantri-worker deploy/lantri-api
```

Then delete the old key in Google Cloud. **Back to the bundled folder**: revert #154 (the Secret may
stay).

## Checks

```sh
kubectl -n lantri logs deploy/lantri-worker | tail       # "worker: ... provider=anthropic sources=[...]"
kubectl -n lantri exec deploy/lantri-worker -- python -m theauditflow.cli preflight --expect  # sources ok, files as expected
kubectl -n lantri logs deploy/lantri-api | grep -c ' 401 '   # sign-in refusals (expired or foreign tokens)
curl -sI https://lantri.westerweel.work/ | head -3        # 302 to iam.westerweel.work
curl -s -o /dev/null -w '%{redirect_url}\n' https://lantri.westerweel.work/oauth2/start | grep -o 'kc_idp_hint=google' 
curl -s https://lantri.westerweel.work/healthz             # {"status":"ok"}
kubectl -n lantri get pods
```

## Turn it off

Scale `lantri-api`, `lantri-worker`, `lantri-recogniser` and `lantri-tunnel` to 0 in git, or delete the Application.
Back to fixed sample answers without the pipeline: `DATA_MODE: "sample"` in `api.yaml` (the
database keeps decisions either way). The tunnel and
its CNAME stay at Cloudflare until removed by API.
