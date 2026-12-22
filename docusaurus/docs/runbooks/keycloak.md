---
title: Keycloak
sidebar_position: 3
---

# Keycloak

Keycloak is the identity provider (realm `westerweel`), Argo CD app `keycloak`
(sync-wave 5), manifests in `cluster-config/infra/keycloak/`. The database is
the shared CNPG cluster: role `keycloak` under `managed.roles`, database as a
declarative `Database` CR.

## Access

- **Public:** `https://iam.westerweel.work` through the Cloudflare tunnel
  `keycloak`, then the filtering proxy **keycloak-edge**, then Keycloak. Only
  what an OIDC login in realm `westerweel` needs gets through; everything else
  is a 404 from the proxy (see *Edge proxy* below).
- **Admin console and master realm:** tailnet only,
  `https://keycloak.<tailnet>.ts.net/admin`, through a **Tailscale Ingress**
  with a MagicDNS certificate that goes straight to Keycloak (Service
  `keycloak-server`). Not a LoadBalancer Service on http:8080: a browser tries
  https first and hangs. Wanderer uses the same construction.

## Edge proxy (keycloak-edge)

Since 2026-11-26 (homelab#84). The tunnel's path rules in the Cloudflare
dashboard (`^/realms/`, `^/resources/`, `^/js/`) are **not** a boundary:
Cloudflare, cloudflared and Keycloak each read an encoded path differently,
and the admin API was reachable through them. The rules are still there,
but the boundary is now an nginx in the cluster, in git:
`edge-proxy.yaml` (Deployment, Services, NetworkPolicy) and `edge-proxy.conf`
(the rules).

**Wiring, without a dashboard change.** The tunnel's origin (remote config)
is `http://keycloak.keycloak.svc.cluster.local:8080`. The Service `keycloak`
selects the proxy pods (`component: edge`); Keycloak itself is behind
`keycloak-server`. The NetworkPolicy `keycloak-server-ingress` admits only the
proxy, the Tailscale proxy of `keycloak-ts` and the realm-sync Job, so even a
changed tunnel origin can't skip the proxy. In-cluster callers of
`keycloak:8080` (Wordsworth's JWKS fetch) go through the proxy too.

**What the proxy lets through**, both checks must pass:

1. The raw path (as sent) is canonical: no dot segments, no empty segments,
   no `;` or `\`, and percent-encoding only for bytes that can't change the
   path's structure. Encoded dots, slashes, backslashes, semicolons, `%25`
   (double encoding), control bytes and non-ASCII bytes are refused, as are
   malformed escapes.
2. The normalised path (decoded once, dot segments resolved) is on the
   allow-list:
   - realm `westerweel` only: its discovery document; the OIDC endpoints
     `auth`, `token`, `certs`, `userinfo`, `logout` (plus the logout
     confirmation, the login-status iframe and the third-party-cookie check);
     the login pages (`login-actions/*`); the account console
     (`account/...`), which is the user's own self-service; and the Google
     login: `broker/google/login`, `broker/google/endpoint` (Google's
     callback) and `broker/after-first-broker-login`;
   - theme files for `login`, `account` and `common` under
     `/resources/<version>/` (not the admin theme), the message bundles of
     realm `westerweel` only, and `/js/`.

Everything else gets 404: `/`, `/admin`, the admin REST API, every other
realm including `master`, and inside `westerweel` the endpoints nobody uses
publicly (client registration, introspection, device flow, CIBA, PAR,
any other identity provider or broker endpoint, SAML). The request goes to Keycloak unchanged, so what the proxy
approved is what Keycloak routes. Requests nginx itself rejects as malformed
(400) also come back as 404; oversized bodies, URIs or headers get nginx's own
4xx.

The proxy also sets `X-Forwarded-For` from `Cf-Connecting-Ip` (set by
Cloudflare, not by the client), so the IP in Keycloak events can no longer be
chosen by the client, and it drops client-sent `X-Forwarded-Host`, `-Port`
and `-Prefix`.

**Cutover and keep-alive.** Cilium picks a Service backend when a socket
connects, so cloudflared's keep-alive connections opened before a backend
change keep their old target. That's why `keycloak-tunnel` carries a
pod-template annotation and sync wave 1: on the switch, the tunnel restarts
after the Service changed. After any change to the `keycloak` Service by
hand, run `kubectl -n keycloak rollout restart deploy/keycloak-tunnel` before
the checks below.

**Another realm or endpoint in real use?** Add it to the `$kc_path_ok` map in
`edge-proxy.conf` (anchored, case-sensitive) and say in the PR which client
needs it. The config has a hash-suffixed ConfigMap, so the pods roll on merge.

**Checks** (outside, after a change):

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://iam.westerweel.work/admin/            # 404
curl -s -o /dev/null -w '%{http_code}\n' https://iam.westerweel.work/realms/master/.well-known/openid-configuration   # 404
curl -s -o /dev/null -w '%{http_code}\n' https://iam.westerweel.work/realms/westerweel/.well-known/openid-configuration  # 200
curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' https://wordsworth.westerweel.work/   # 302 to oauth2 → Keycloak login
```

The weekly security report (`tools/security-report`, layer 2) repeats this
with the encoded-path variants (`kc-tunnel-path-filter`,
`kc-master-realm-public`).

## Realm in git

Everything that differs from a fresh Keycloak 26.4 realm is in git
(checked against an export of the running realm on 2026-12-21: the only
differences were Keycloak defaults). Anything not in these files is a
Keycloak default.

| What | Where |
|---|---|
| Realm settings, clients `wanderer`, `wordsworth`, `lantri`, realm roles `beheer`/`lezer`, TOTP as default required action | `realm-westerweel.json` |
| First-broker-login flow `google-first-login` | `realm-extra/realm-sync.sh` (step 4) |
| Browser flow `browser-google` (copy of `browser`, IdP redirector defaults to `google`), bound to client `wanderer` | `realm-extra/realm-sync.sh` (step 6) |
| Identity provider `google` | `realm-extra/idp-google.json`, applied by `realm-sync.sh` (step 5) |
| How it is applied | `realm-sync-job.yaml` (PostSync Job, runs `realm-sync.sh`) |

How it is applied: `--import-realm` creates the realm if it does not exist;
the PostSync `keycloak-realm-sync` Job then runs `realm-extra/realm-sync.sh`
on every Argo CD sync: realm update, `partialImport` with
`ifResourceExists=OVERWRITE` for clients and roles, the TOTP required action,
the Google flow, and the Google IdP. Users are deliberately not in the files.
Client-secret placeholders must be `${VAR}`; `$(env:VAR)` stays literal.

**Nothing is ever deleted.** `partialImport` and the realm update add and
overwrite; they never remove. A client, role or IdP you delete from git stays
in Keycloak. Remove it by hand on the cluster (tailnet admin console, or):

```bash
kubectl -n keycloak exec -it deploy/keycloak -- bash -c '
  K=/opt/keycloak/bin/kcadm.sh; C=/tmp/kc.cfg
  $K config credentials --config $C --server http://localhost:8080 --realm master \
    --user "$KC_BOOTSTRAP_ADMIN_USERNAME" --password "$KC_BOOTSTRAP_ADMIN_PASSWORD"
  $K get clients -r westerweel --config $C -q clientId=<client> --fields id   # then:
  # $K delete clients/<id> -r westerweel --config $C
  rm -f $C'
```

**Roles are recreated on every sync.** `OVERWRITE` deletes and recreates
`beheer` and `lezer`, so a role given to a user in the console is gone after
the next sync, and so is any composite (that is why `defaultRoles` is no longer
in the file: it only held until the first sync). Today no user has either role
and no app checks them. Before an app relies on them, the role import needs
`SKIP` instead of `OVERWRITE`.

**Drift check** (secrets come back masked as `**********`):

```bash
kubectl -n keycloak exec -i deploy/keycloak -- bash -c '
  K=/opt/keycloak/bin/kcadm.sh; C=/tmp/kc.cfg
  $K config credentials --config $C --server http://localhost:8080 --realm master \
    --user "$KC_BOOTSTRAP_ADMIN_USERNAME" --password "$KC_BOOTSTRAP_ADMIN_PASSWORD" >/dev/null
  $K create realms/westerweel/partial-export --config $C -q exportClients=true -q exportGroupsAndRoles=true -o
  rm -f $C' > realm-live.json
```

Compare the clients, realm keys, `authenticationFlows` and
`identityProviders` with the files above.

**Test the script outside the cluster.** `realm-sync.sh` takes `KC_URL`,
`REALM_DIR`, `SYNC_DIR` and `TMPDIR`, so it runs against a local
`kc.sh start-dev` (Keycloak 26 needs Java 21) with dummy secrets.

Secrets are out of band, never in git: `keycloak-db` (in `cnpg-database` and
`keycloak`), `keycloak-admin`, `keycloak-tunnel`, one per client
(`wanderer-oidc` in `wanderer`, mounted as a file; `wordsworth-oidc` and
`lantri-oidc` also in `keycloak`), and `keycloak-google` (below).

## Google login (SSO)

Identity provider `google` in realm `westerweel`, since homelab PR "keycloak:
realm fully in git, Google login for Lantri".

- **Only existing users.** First login through Google runs the flow
  `google-first-login`: *Detect existing broker user* and *Automatically set
  existing user*, both required. A Google account whose e-mail matches an
  existing user (`mark`, `markwesterweel@gmail.com`) is linked to it without a
  password prompt. Any other Google account gets "User ... does not exist" and
  no account is created. After the first link Keycloak finds the user by the
  link (Google's subject), not by e-mail.
- **Verified e-mail only.** The IdP's essential-claim filter requires
  `email_verified=true` in Google's ID token; otherwise the login is refused.
- **No TOTP for Google logins.** The flow has no OTP step, and nothing else
  asks for one after a brokered login (the user has no pending required
  action). Password logins still go through the browser flow: password, then
  the TOTP code.
- **mark@westerweel.work stays password + TOTP.** Its mail is at Soverin
  (`MX mx.soverin.net`, `SPF include:soverin.net`), so there is no Google or
  Microsoft account behind it to broker to. Passkeys (WebAuthn passwordless)
  would be the way to drop the password there; the required actions
  `webauthn-register-passwordless` are enabled but no flow uses them. A
  proposal, not built.
- **Every app goes straight to Google** (since 2026-12-22): the login never
  shows Keycloak's form, it lands on Google's account chooser.

  | App | How | Keycloak form instead (no Google account) |
  |---|---|---|
  | Lantri | `lantri-auth` (oauth2-proxy) sends `kc_idp_hint=google`, fixed in `--login-url` | sign in at the account page first (below) |
  | Wordsworth | `wordsworth-auth` (oauth2-proxy, alpha config `oauth2-proxy-alpha.yaml`) sends `kc_idp_hint=google` by default | `https://wordsworth.westerweel.work/oauth2/start?kc_idp_hint=` |
  | Wanderer | its own OIDC client can't add parameters, so Keycloak does it: client `wanderer` has browser-flow override `browser-google` (realm-sync step 6) | sign in at the account page first (below) |

  Same user, same token: a Google login links to the existing realm user, and
  the ID token is built from that user and the client's scopes, not from how
  they logged in. `email_verified` comes from the user record (`true` for
  `mark`), and `syncMode: IMPORT` means Google never overwrites it or the
  e-mail after the first link. Only `acr` can differ. Wordsworth checks
  `email` and `email_verified` (the verified address is its caller label and
  decides corpus read), and reads `groups` for its group-to-role mapping.

**Groups and the e-mail address (since 2026-12-22).**

- Client `wordsworth` has a Group Membership mapper (`groups`, short names,
  "full group path" off) in ID token, access token and userinfo. Other clients
  have none.
- Groups are created by realm-sync step 8 (`KC_GROUPS=` in `realm-sync.sh`), never
  deleted, never given members: membership is user data and is set by hand
  (`kcadm.sh update users/<id>/groups/<group-id> -r westerweel -n`).
  `wordsworth-beheer` exists; `mark` is a member. In Wordsworth a group opens
  nothing until it is mapped to a role on `/console/roles`, and a group never
  opens a reveal.
- Only an admin can change a user's e-mail (realm-sync step 7,
  `realm-extra/user-profile.json`). Wordsworth trusts the verified address as
  the caller; with `verifyEmail` off, a user who could set his own address
  could set one that is on Wordsworth's read list.
- Check a token without a password: admin console, client `wordsworth`, Client
  scopes, Evaluate, user `mark`, "Generated ID token"; or
  `kcadm.sh get clients/<id>/evaluate-scopes/generate-example-id-token -r westerweel -q userId=<id> -q scope=openid`.

**Without a Google account** (or with one that isn't linked): a realm user
with a password and TOTP gets in like this.

- **Wordsworth:** open
  `https://wordsworth.westerweel.work/oauth2/start?kc_idp_hint=` (the empty
  value is the only override `wordsworth-auth` accepts). Keycloak shows its form:
  username or e-mail, password, then the 6-digit code from the authenticator
  app (a new user sets that up on first login). Then you are in Wordsworth.
  The security report's test user logs in this way every week.
- **Wanderer and Lantri:** first sign in at
  `https://iam.westerweel.work/realms/westerweel/account/` (same form:
  password, then the code). Then open `https://wanderer.westerweel.work/ui/`
  or `https://lantri.westerweel.work/`: Keycloak's session cookie comes before
  the Google redirect in the flow, so you go straight in. The session lasts
  30 minutes idle, 10 hours at most; after that, sign in at the account page
  again. (Signing in through the Wordsworth link above sets the same session.)
- Keycloak's form also keeps its "Google" button, so a Google user who lands
  there can still choose Google.

**The Secret is the switch.** `keycloak-google` in namespace `keycloak`, keys
`client_id` and `client_secret`, is mounted `optional` into the sync Job. No
Secret: the Job skips the IdP (or disables it if it exists) and logs that;
with the Secret: the IdP is created or updated with a PUT (not `partialImport`,
whose `OVERWRITE` would delete the IdP and with it every linked account).

The values live in OpenBao `kv/homelab/keycloak-google` (fields `client_id`,
`client_secret`). There is no secrets operator; put them in the cluster from
jumpy (nothing printed), then let Argo CD run the sync hook:

```bash
R=$(kubectl -n openbao get secret openbao-keys -o jsonpath='{.data.root_token}' | base64 -d)
B="kubectl -n openbao exec -i openbao-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN=$R bao"
kubectl -n keycloak create secret generic keycloak-google \
  --from-literal=client_id="$($B kv get -field=client_id kv/homelab/keycloak-google </dev/null)" \
  --from-literal=client_secret="$($B kv get -field=client_secret kv/homelab/keycloak-google </dev/null)" \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl -n argocd patch applications.argoproj.io keycloak --type merge \
  -p '{"operation":{"initiatedBy":{"username":"mark"},"sync":{"syncStrategy":{"hook":{}}}}}'
```

The Google Cloud side (project `westerweel-sso`, OAuth client of type *Web
application*): authorized redirect URI
`https://iam.westerweel.work/realms/westerweel/broker/google/endpoint`.
A consent screen in *Testing* status makes Google refresh tokens expire after
7 days; Keycloak does not keep Google's tokens (`storeToken=false`), so that
only matters for who may log in: in *Testing* only the listed test users can.

**Turn it off**: delete the Secret and sync (the IdP is disabled; links are
kept), or disable `google` in the admin console. All three apps then show the
password form again (the hint and the redirector's default are ignored for a
disabled IdP). To send only Wanderer back to the form, take it out of
`GF_CLIENTS` in `realm-sync.sh` **and** clear its override by hand (the sync
never removes one): admin console, client `wanderer`, *Advanced*,
*Authentication flow overrides*, Browser Flow empty.

**Checks**:

```bash
kubectl -n keycloak logs job/keycloak-realm-sync | tail -3     # "Google-IdP aangemaakt/bijgewerkt"
curl -s -o /dev/null -w '%{http_code}\n' https://iam.westerweel.work/realms/westerweel/broker/google/endpoint   # 502 once the IdP exists (Keycloak: callback without state); 404 before
curl -s -o /dev/null -w '%{http_code}\n' https://iam.westerweel.work/realms/westerweel/broker/other/endpoint    # 404 (edge)
# straight to Google: each ends at accounts.google.com
for u in https://wordsworth.westerweel.work/ https://wanderer.westerweel.work/ui/login https://lantri.westerweel.work/; do
  curl -s -L -o /dev/null -w '%{url_effective}\n' --max-redirs 6 -c /tmp/kc-chk "$u" | cut -d? -f1
done
# the Wordsworth fallback: Keycloak's form (prints 'name="password"')
curl -s -L -c /tmp/kc-chk 'https://wordsworth.westerweel.work/oauth2/start?kc_idp_hint=' | grep -o 'name="password"' | head -1
kubectl -n keycloak logs job/keycloak-realm-sync | grep browser-google   # "client wanderer: browser-flow browser-google ..."
```

## Gotchas

- **Service selector.** The tunnel's cloudflared pods (and the edge proxy)
  also carry `app: keycloak`. A Service selecting only on that sends traffic
  to the wrong pods and connections drop. Always select on `component` as
  well: `edge` for `keycloak`, `server` for `keycloak-server`.
- **Admin through `keycloak:8080` fails.** That name is the edge proxy now
  and answers 404 for `/admin` and `master`. In-cluster admin tooling
  (`kcadm.sh` in the realm-sync Job) uses `http://keycloak-server:8080`, and
  a new pod that needs it must carry a label the NetworkPolicy admits.
- **A Deployment selector is immutable.** Adding that label requires
  `kubectl delete deploy` and letting Argo CD recreate it.
- **A trailing newline in a secret.** `kubectl create secret --from-file` with
  a file ending in `\n` puts the newline *in* the value. The bootstrap admin
  was unusable through HTTP login because of it. Write password files without
  a newline (`printf '%s'`, or `print(..., end='')`). When in doubt, `kcadm.sh`
  inside the pod uses the env value literally and does work.
- **Access tokens live five minutes.** An oauth2-proxy that passes the token
  on (`--pass-authorization-header`, as `wordsworth-auth` does) hands the app
  an expired token five minutes after login unless it refreshes. Set
  `--cookie-refresh` well inside that lifespan; Wordsworth uses `4m`
  (2026-10-24: without it every session fell back to the API-key login page).
