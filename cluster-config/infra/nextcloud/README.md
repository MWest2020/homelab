# nextcloud

A small Nextcloud whose only content is the synthetic document set of the fictional company
"Noordwal Demo B.V." (MWest2020/theauditflow, `eval/demo/documents/files/nextcloud`). It is the
real Nextcloud source for Lantri (`../lantri`). Never put real documents in it. Runbook:
`docusaurus/docs/runbooks/nextcloud.md`.

- Chart: official `nextcloud` from https://nextcloud.github.io/helm/, version pinned in
  `apps/infrastructure/nextcloud.yaml`, values in `helm-values.yaml`.
- Database: role and database `nextcloud` on CNPG `homelab-pg` (`../cnpg-database`).
- Lantri: Service `nextcloud.nextcloud.svc.cluster.local:8080`, WebDAV as `lantri-reader`.
- Mark: https://nextcloud.westerweel.work → tunnel → `nextcloud-auth` (oauth2-proxy, Keycloak
  client `nextcloud`) → Nextcloud's own login.
- Out-of-band Secrets (never in git; values in OpenBao):
  - `nextcloud-admin` (keys `nextcloud-username`, `nextcloud-password`): `kv/homelab/nextcloud-admin`.
  - `nextcloud-db` (basic-auth), plus the same Secret in namespace `cnpg-database`:
    `kv/homelab/nextcloud-db`.
  - `nextcloud-oidc` (keys `client_secret`, `cookie_secret`), plus a copy in namespace `keycloak`:
    `kv/homelab/nextcloud-oidc`.
  - `nextcloud-tunnel` (key `TUNNEL_TOKEN`): Cloudflare API
    `GET accounts/<id>/cfd_tunnel/<tunnel-id>/token`, tunnel `nextcloud`.
- Lantri's credentials (app password of `lantri-reader`): OpenBao `kv/lantri/nextcloud` and Secret
  `lantri/lantri-nextcloud`.
- The Argo CD Application was applied once by hand (no root app runs).
