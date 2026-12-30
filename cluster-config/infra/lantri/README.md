# lantri

Preview of Lantri (working name), the read-only audit-preparation tool from
MWest2020/theauditflow. **Synthetic data only**: made-up documents of a fictional
company. The scan pipeline runs here (API, worker, PostgreSQL). Since 30 Dec 2026 the
model part calls the Anthropic API (`LLM_PROVIDER=anthropic`, synthetic data only), under a
monthly cap (`LLM_MONTHLY_BUDGET_USD`); an ingest-only scan calls no model.
Runbook: `docusaurus/docs/runbooks/lantri.md`.

- Pieces: `lantri-api` (with init container `migrate`), `lantri-worker` (one
  replica, Recreate), database `lantri` on CNPG `homelab-pg`, owned by the migration role `lantri_migrate`; the app
  role `lantri` has row access only
  (`../cnpg-database`). Sources: the in-cluster Nextcloud (`../nextcloud`, Secret
  `lantri-nextcloud`) and the Drive half of the synthetic set bundled in the image.

- Masking before the model: `lantri-recogniser` (`recogniser.yaml`) is Lantri's own OpenAnonymiser
  Light instance (the image wordsworth runs, not wordsworth's instance), reachable only from the
  worker and the API, with no egress. A workspace owner switches masking on in the app; with it on, a
  scan that cannot reach the recogniser stops before any model call (`masking_unavailable`).
- Public: https://lantri.westerweel.work, behind Keycloak (client `lantri`) via
  `lantri-auth` (oauth2-proxy, PKCE; Keycloak requires PKCE S256 for the client), which passes the ID token to the API. The
  API verifies that token itself (AUTH_MODE=oidc), allows only the addresses in
  `ALLOWED_USERS` and enforces roles per workspace; `DEMO_WORKSPACE_OWNERS` are
  owners of the demo workspace (`api.yaml`).
- Out-of-band Secrets (never in git):
  - `lantri-db` (key `DATABASE_URL`), built from Secret `cnpg-database/lantri-db`
    (basic-auth, the CNPG managed role's password); values in OpenBao `kv/lantri/db`.
  - `lantri-migrate-db` (key `MIGRATION_DATABASE_URL`, role `lantri_migrate`), built from
    Secret `cnpg-database/lantri-migrate-db` (basic-auth); values in OpenBao
    `kv/lantri/migrate`. Mounted in the `migrate` init container only.
  - `lantri-nextcloud` (keys `NEXTCLOUD_URL`, `NEXTCLOUD_USERNAME`,
    `NEXTCLOUD_APP_PASSWORD`, `NEXTCLOUD_ROOT`); OpenBao `kv/lantri/nextcloud`.
  - `lantri-tunnel` (key `TUNNEL_TOKEN`, no trailing newline): Cloudflare API
    `GET accounts/<id>/cfd_tunnel/<tunnel-id>/token`, tunnel `lantri`.
  - `lantri-oidc` (keys `client_secret`, `cookie_secret`), plus a copy of the
    same Secret in namespace `keycloak` (the realm sync reads `client_secret`).
    Regenerate both copies together; nothing else depends on them.
  - `lantri-drive` (key `service-account.json`: the Google service-account key
    for the Drive source), from OpenBao `kv/lantri/drive`; optional, mounted at
    `/var/run/lantri-drive`. Runbook: `docusaurus/docs/runbooks/lantri.md`,
    "Google Drive".
  - `lantri-masking` (key `MASKING_SECRET`, 48 characters): the instance secret each workspace's
    placeholder key is derived from (masking before the model, theauditflow ADR 0014); OpenBao
    `kv/lantri/masking` (`masking_secret`). Optional in the manifests: without it nobody can switch
    masking on. Changing it changes every placeholder, so the next masked scan asks every request again.
  - `lantri-anthropic` (key `ANTHROPIC_API_KEY`), from OpenBao `kv/lantri/anthropic`
    (`api_key`); mounted in the worker only (the API and `migrate` need no key). Required:
    without it the worker does not start. Runbook: "Model calls and the monthly credit".
  - `ghcr-pull`, copied from namespace `agents` (the package is private); see
    `convergence/README.md` for the command.
- The Argo CD Application was applied once by hand (no root app runs).
