---
title: Nextcloud (Lantri demo source)
sidebar_position: 15
---

# Nextcloud (Lantri demo source)

A small Nextcloud in the cluster whose **only** content is the synthetic document set of the
fictional company "Noordwal Demo B.V." It is the real Nextcloud source Lantri reads
([Lantri preview](lantri.md)). Never put real documents in it (Mark, 22 Dec 2026).

## Path

- **Lantri** (cluster-internal): `http://nextcloud.nextcloud.svc.cluster.local:8080`, WebDAV as
  user `lantri-reader` with an app password. The NetworkPolicy `nextcloud-app` lets in only the
  login proxy and Lantri's API pods (`app=lantri, component=api`); `lantri-api` has the matching
  egress rule.
- **Mark** (browser): `https://nextcloud.westerweel.work` → Cloudflare tunnel `nextcloud` →
  `nextcloud-tunnel` (cloudflared, two replicas) → `nextcloud-auth:4180` (oauth2-proxy, Keycloak
  realm `westerweel`, client `nextcloud`, straight to Google like Lantri) → Nextcloud.

Nextcloud itself has no route from outside and no egress to the internet (DNS and Postgres only),
so the app store, update checks and connectivity checks are off in `helm-values.yaml`.

## Login (Mark)

1. Open `https://nextcloud.westerweel.work`. Keycloak sends you to Google (same as Lantri; without
   Google, sign in at the Keycloak account page first, see the [Keycloak runbook](keycloak.md)).
2. Nextcloud then shows its own login. User `admin`, password from OpenBao
   `kv/homelab/nextcloud-admin` (field `password`), on jumpy:

```bash
R=$(kubectl -n openbao get secret openbao-keys -o jsonpath='{.data.root_token}' | base64 -d)
printf '%s\n' "$R" | kubectl -n openbao exec -i openbao-0 -- sh -c \
  'read -r T; BAO_TOKEN=$T BAO_ADDR=http://127.0.0.1:8200 bao kv get -field=password kv/homelab/nextcloud-admin'
```

Two logins on purpose: the Keycloak door keeps Nextcloud's login page off the internet, and
Nextcloud's own accounts stay the only way to its files (desktop and mobile sync clients do not
work through the door; this instance does not need them).

## Manifests

- Argo CD Application `apps/infrastructure/nextcloud.yaml`: the official chart
  (`https://nextcloud.github.io/helm/`, `nextcloud` 9.4.7 = Nextcloud 35.0.4) with
  `cluster-config/infra/nextcloud/helm-values.yaml`, plus `cluster-config/infra/nextcloud/`
  (login proxy, tunnel, NetworkPolicies). Applied once by hand:

```sh
kubectl apply -f https://raw.githubusercontent.com/MWest2020/homelab/main/apps/infrastructure/nextcloud.yaml
```

- Database: role `nextcloud` (`cnpg-database/cluster.yaml`, managed role) and Database CR
  `cnpg-database/database-nextcloud.yaml` on `homelab-pg`; covered by the cluster backup.
- Keycloak client `nextcloud` in `keycloak/realm-westerweel.json`, secret filled in by the
  realm sync from `nextcloud-oidc`.
- Storage: one 5 Gi `local-path` PVC (code, config and data). Single replica, `Recreate`; the pod
  is bound to the node that holds the volume.
- Resources: 100m/384Mi requested, 1 CPU / 1 Gi limit; the proxy and tunnel are small.

## Secrets (out of band)

Generated on jumpy, never printed, values in OpenBao; list in
`cluster-config/infra/nextcloud/README.md`:

| Secret | Namespace | OpenBao |
|---|---|---|
| `nextcloud-admin` | nextcloud | `kv/homelab/nextcloud-admin` (username, password, url) |
| `nextcloud-db` | nextcloud + cnpg-database | `kv/homelab/nextcloud-db` |
| `nextcloud-oidc` | nextcloud + keycloak | `kv/homelab/nextcloud-oidc` |
| `nextcloud-tunnel` | nextcloud | none: fetch again from the Cloudflare API (tunnel `nextcloud`) |
| `lantri-nextcloud` | lantri | `kv/lantri/nextcloud` (url, username, app_password, folder) |
| (login password of `lantri-reader`) | none | `kv/homelab/nextcloud-lantri-reader` |

The Keycloak pod and the realm-sync Job mount `keycloak/nextcloud-oidc`; create it before a
Keycloak sync, or Keycloak does not start.

## The demo content and Lantri's account

Set up once after the first install (22 Dec 2026), from jumpy:

- Folder `Noordwal demo` in the `admin` account, holding the files from theauditflow
  `eval/demo/documents/files/nextcloud/` (DOCX, PDF, XLSX, MD, TXT, PNG; built by
  `scripts/build_demo_set.py` there). Copied into the data directory and indexed with
  `occ files:scan admin`.
- User `lantri-reader`: no groups, quota 0 B, no skeleton files. The folder is shared with it as a
  user share with permission `1` (read only: no update, create, delete or reshare).
- An app password created **as** `lantri-reader` (`/ocs/v2.php/core/getapppassword` with its own
  login), stored in `kv/lantri/nextcloud` and Secret `lantri/lantri-nextcloud` (keys
  `NEXTCLOUD_URL`, `NEXTCLOUD_USERNAME`, `NEXTCLOUD_APP_PASSWORD`, `NEXTCLOUD_ROOT`, the names
  theauditflow's config reads).

Refresh the documents after theauditflow changes its set: copy the new files over the old ones in
`/var/www/html/data/admin/files/Noordwal demo/` (owner `www-data`), then
`occ files:scan --path="admin/files/Noordwal demo"`. occ, from jumpy:

```bash
occ() { kubectl -n nextcloud exec -i deploy/nextcloud -c nextcloud -- runuser -u www-data -- php occ "$@"; }
occ status
occ share:list --owner admin   # the share to lantri-reader, permissions 1
```

## Checks

```sh
curl -sI https://nextcloud.westerweel.work/ | head -3     # 302 to iam.westerweel.work
kubectl -n nextcloud get pods                              # nextcloud, nextcloud-auth, 2x tunnel
kubectl -n nextcloud exec deploy/nextcloud -c nextcloud -- curl -s -H 'Host: nextcloud' localhost/status.php
```

Read-only check as `lantri-reader` (through a port-forward to the Service; `PROPFIND` and `GET`
answer 207 and 200, `PUT`, `DELETE` and `MKCOL` inside the share answer 403):

```bash
kubectl -n nextcloud port-forward svc/nextcloud 18080:8080 &
U=http://localhost:18080/remote.php/dav/files/lantri-reader/Noordwal%20demo
curl -s -o /dev/null -w '%{http_code}\n' -u "lantri-reader:$APP" -X PROPFIND -H 'Depth: 1' "$U/"
curl -s -o /dev/null -w '%{http_code}\n' -u "lantri-reader:$APP" -X PUT --data x "$U/probe.txt"
```

theauditflow's own check: `NEXTCLOUD_URL=http://localhost:18080 … uv run theauditflow preflight`
(its config accepts http only for localhost).

### Result on 22 Dec 2026

As `lantri-reader` with its app password, on `Noordwal%20demo`: `PROPFIND` 207 (11 files),
`GET` 200 (hashes equal to theauditflow's files), `PUT` new and overwrite 403, `DELETE` 403,
`MKCOL` 403, `MOVE` and `COPY` 403, `PUT` in its own home 507 (quota 0), a wrong password 401.
Another user's files: 404. `lantri-api` reaches `status.php` (200); a pod in namespace `default`
is blocked. `theauditflow preflight --fetch-sample` (theauditflow `e478752`): ok, 11 seen,
11 readable, sample read; exit 0.

## Known behaviour

- **The share's root reports `SGDN`, the files `SG`.** On a received share's mount point,
  Nextcloud gives the recipient D (leave the share) and N (rename it in its own view). Neither
  changes the owner's documents, but theauditflow's `check()` counts D and N as write and prints
  "account could write; this client cannot". Making the root report `SG` needs either a wrapper
  folder (share a parent, set the root one level deeper) or theauditflow ignoring D/N on a share
  mount point.
- **`PROPPATCH` of `oc:favorite` answers 200.** Favourites are per user and do not touch the
  file.
- **The in-cluster URL is http.** theauditflow accepts http for localhost only, so Lantri cannot
  use `NEXTCLOUD_URL=http://nextcloud.nextcloud.svc.cluster.local:8080` until its config allows
  that (or the Service gets TLS that its client trusts). The Secret `lantri/lantri-nextcloud` is
  ready but not mounted in `lantri-api`.
- **`occ setupchecks` hangs**: some checks try the internet, which the NetworkPolicy blocks. Use
  `occ status` instead.

## Turn it off

Scale `nextcloud`, `nextcloud-auth` and `nextcloud-tunnel` to 0 in git, or delete the
Application (the PVC goes with it; the documents can be uploaded again from theauditflow). The
database stays on `homelab-pg` until the Database CR and role are removed. The tunnel and its
CNAME stay at Cloudflare until removed by API; the Keycloak client stays until removed by hand.
