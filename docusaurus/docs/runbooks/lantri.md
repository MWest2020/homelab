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
Decisions are kept in the database and survive restarts.

## Path

`lantri.westerweel.work` → Cloudflare tunnel `lantri` → `lantri-tunnel` (cloudflared, two
replicas) → `lantri-auth:4180` (oauth2-proxy, Keycloak realm `westerweel`, client `lantri`) →
`lantri-api:8000`. The API trusts the proxy's `X-Forwarded-Email` header and also checks it
against `ALLOWED_USERS`; the NetworkPolicy `lantri-api` lets only the proxy pods in.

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

## Login

The proxy sends `kc_idp_hint=google` to Keycloak, so the login goes straight to Google (no
Keycloak password form); a Google account is accepted only if it is linked to, or has the
same verified e-mail as, an existing realm user. See *Google login (SSO)* in the Keycloak
runbook. oauth2-proxy overwrites `--login-url` with the discovered one, so `auth.yaml` turns
discovery off and lists the endpoints itself.

Without a Google account: sign in at `https://iam.westerweel.work/realms/westerweel/account/`
first (password + TOTP), then open Lantri; Keycloak's session cookie skips the Google redirect.
Wordsworth and Wanderer go straight to Google too; see *Without a Google account* in the
Keycloak runbook.

Until the Google identity provider exists (Secret `keycloak/keycloak-google`), or when it is
disabled, Keycloak ignores the hint and shows its password + TOTP form, as before. To force the
password form while Google is on, remove the `--login-url`/`--skip-oidc-discovery` lines and
the endpoint lines from `auth.yaml`.

Manifests: `cluster-config/infra/lantri/`. Argo CD Application: `apps/infrastructure/lantri.yaml`,
applied once by hand:

```sh
kubectl apply -f https://raw.githubusercontent.com/MWest2020/homelab/main/apps/infrastructure/lantri.yaml
```

## New build

theauditflow publishes `ghcr.io/mwest2020/theauditflow:sha-<commit>` (private). Put the
`tag@sha256:` reference in `cluster-config/infra/lantri/api.yaml` and merge; Argo CD rolls it out.

## Secrets (out of band)

Listed in `cluster-config/infra/lantri/README.md`: `lantri-tunnel`, `lantri-oidc` (also in
namespace `keycloak`), `ghcr-pull`.

## Checks

```sh
kubectl -n lantri logs deploy/lantri-worker | tail       # "worker: ... provider=fake sources=[...]"
kubectl -n lantri exec deploy/lantri-worker -- python -m theauditflow.cli preflight   # both sources ok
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
