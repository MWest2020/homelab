---
title: Lantri preview
sidebar_position: 8
---

# Lantri preview

Lantri (working name) is the read-only audit-preparation tool from
[MWest2020/theauditflow](https://github.com/MWest2020/theauditflow). The preview at
**https://lantri.westerweel.work** shows landscape, triage and audit preparation on
**synthetic data only**: made-up documents of a fictional company, with a banner that says so.
Since theauditflow `e2b25fa` (now `c7ccfff`) the scan pipeline runs here: **Start scan** on the dashboard
queues a scan; `lantri-worker` reads the sources, extracts, checks every quote, applies the
rules and stores the result in PostgreSQL; the dashboard then shows that scan. **No model is
called in the cluster**: `LLM_PROVIDER=fake` replays the hand-written answers for the model's
part. Model runs happen on the operator's machine (theauditflow `docs/reference/eval-*.md`).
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
Drive half bundled in the image as a folder source (`/app/eval/demo/documents/files/drive`)
until a Google service account exists. NetworkPolicies: API and worker reach DNS and CNPG
`homelab-pg`; the worker (and the API) reach Nextcloud; nothing reaches the internet.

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

## New build

theauditflow publishes `ghcr.io/mwest2020/theauditflow:sha-<commit>` (private). Put the
`tag@sha256:` reference in `cluster-config/infra/lantri/api.yaml` and merge; Argo CD rolls it out.

## Secrets (out of band)

Listed in `cluster-config/infra/lantri/README.md`: `lantri-tunnel`, `lantri-oidc` (also in
namespace `keycloak`), `lantri-drive` (optional, see below), `ghcr-pull`.

## Google Drive

The demo's Drive half is bundled in the image as a folder until a Google service account exists.
Everything else is ready: the pods mount the optional Secret `lantri-drive` at
`/var/run/lantri-drive/`, and a prepared pull request flips the source. What is left:

1. **Google Cloud (Mark, with the session)**, project `westerweel-sso`:
   - Enable the *Google Drive API*.
   - Create a service account `lantri-drive` (no roles), then a JSON key for it; save the file on
     jumpy as `~/lantri-drive.json`.
   - In Google Drive, create a folder `Lantri demo`, share it with the service account's address
     (`lantri-drive@westerweel-sso.iam.gserviceaccount.com`) as **Viewer**, and upload the seven
     files of theauditflow `eval/demo/documents/files/drive/` (names unchanged; do not convert to
     Google formats). The folder id is the last part of the folder's URL.
2. **OpenBao**, on jumpy (nothing printed; replace `FOLDER_ID`):

```bash
R=$(kubectl -n openbao get secret openbao-keys -o jsonpath='{.data.root_token}' | base64 -d)
B="kubectl -n openbao exec -i openbao-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN=$R bao"
$B kv put kv/lantri/drive service_account_json=- folder_id=FOLDER_ID < ~/lantri-drive.json
shred -u ~/lantri-drive.json
```

3. **Sync the Secret** into namespace `lantri`:

```bash
kubectl -n lantri create secret generic lantri-drive \
  --from-literal=service-account.json="$($B kv get -field=service_account_json kv/lantri/drive </dev/null)" \
  --from-literal=folder_id="$($B kv get -field=folder_id kv/lantri/drive </dev/null)" \
  --dry-run=client -o yaml | kubectl apply -f -
```

4. **Flip the source**: merge the prepared pull request *lantri: read the Drive half from Google
   Drive* (draft until the Secret exists). It sets `DRIVE_SERVICE_ACCOUNT_FILE`, takes
   `DRIVE_FOLDER_ID` from the Secret, turns the bundled folder off, and lets the worker reach
   public HTTPS (Drive and Google's token endpoint). The pods restart with it.
5. **Check**: every expected file of both halves, nothing else, then a scan from the dashboard.

```bash
kubectl -n lantri exec deploy/lantri-worker -- python -m theauditflow.cli preflight --expect
```

Back to the bundled folder: revert that pull request. The Secret may stay.

## Checks

```sh
kubectl -n lantri logs deploy/lantri-worker | tail       # "worker: ... provider=fake sources=[...]"
kubectl -n lantri exec deploy/lantri-worker -- python -m theauditflow.cli preflight --expect  # sources ok, files as expected
kubectl -n lantri logs deploy/lantri-api | grep -c ' 401 '   # sign-in refusals (expired or foreign tokens)
curl -sI https://lantri.westerweel.work/ | head -3        # 302 to iam.westerweel.work
curl -s -o /dev/null -w '%{redirect_url}\n' https://lantri.westerweel.work/oauth2/start | grep -o 'kc_idp_hint=google' 
curl -s https://lantri.westerweel.work/healthz             # {"status":"ok"}
kubectl -n lantri get pods
```

## Turn it off

Scale `lantri-api`, `lantri-worker` and `lantri-tunnel` to 0 in git, or delete the Application.
Back to fixed sample answers without the pipeline: `DATA_MODE: "sample"` in `api.yaml` (the
database keeps decisions either way). The tunnel and
its CNAME stay at Cloudflare until removed by API.
