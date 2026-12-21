---
title: Lantri preview
sidebar_position: 8
---

# Lantri preview

Lantri (working name) is the read-only audit-preparation tool from
[MWest2020/theauditflow](https://github.com/MWest2020/theauditflow). The preview at
**https://lantri.westerweel.work** shows landscape, triage and audit preparation on
**sample data only**: made-up documents of a fictional company and fixed example answers,
with a banner that says so. It makes no model calls and reads no real documents.

## Path

`lantri.westerweel.work` → Cloudflare tunnel `lantri` → `lantri-tunnel` (cloudflared, two
replicas) → `lantri-auth:4180` (oauth2-proxy, Keycloak realm `westerweel`, client `lantri`) →
`lantri-api:8000`. The API trusts the proxy's `X-Forwarded-Email` header and also checks it
against `ALLOWED_USERS`; the NetworkPolicy `lantri-api` lets only the proxy pods in.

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
curl -sI https://lantri.westerweel.work/ | head -3        # 302 to iam.westerweel.work
curl -s https://lantri.westerweel.work/healthz             # {"status":"ok"}
kubectl -n lantri get pods
```

## Turn it off

Scale `lantri-api` and `lantri-tunnel` to 0 in git, or delete the Application. The tunnel and
its CNAME stay at Cloudflare until removed by API.
