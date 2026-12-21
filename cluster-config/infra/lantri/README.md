# lantri

Preview of Lantri (working name), the read-only audit-preparation tool from
MWest2020/theauditflow. **Sample data only**: made-up documents of a fictional
company and fixed example answers, no model calls. Runbook:
`docusaurus/docs/runbooks/lantri.md`.

- Public: https://lantri.westerweel.work, behind Keycloak (client `lantri`) via
  `lantri-auth` (oauth2-proxy). The app additionally allows only the addresses
  in `ALLOWED_USERS` (`api.yaml`).
- Out-of-band Secrets (never in git):
  - `lantri-tunnel` (key `TUNNEL_TOKEN`, no trailing newline): Cloudflare API
    `GET accounts/<id>/cfd_tunnel/<tunnel-id>/token`, tunnel `lantri`.
  - `lantri-oidc` (keys `client_secret`, `cookie_secret`), plus a copy of the
    same Secret in namespace `keycloak` (the realm sync reads `client_secret`).
    Regenerate both copies together; nothing else depends on them.
  - `ghcr-pull`, copied from namespace `agents` (the package is private); see
    `convergence/README.md` for the command.
- The Argo CD Application was applied once by hand (no root app runs).
