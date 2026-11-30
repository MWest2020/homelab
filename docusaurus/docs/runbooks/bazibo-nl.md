---
title: bazibo.nl (site and mail)
sidebar_position: 12
---

# bazibo.nl: website and mail

Bazibo is Mark's children's game app (repo `MWest2020/bazibo`). Since 2026-11-09 it has its
own domain. Nothing here runs on the homelab cluster; this page says where it does run.

## What lives where

| Part | Where | Notes |
|---|---|---|
| Domain | registrar Realtime Register, reseller **Yourhosting** | bought by Mark on 2026-11-09 |
| DNS | Yourhosting **Premium DNS** (`ns50.premiumdns-yourhosting.net`, `ns110…nl`, `ns92…eu`) | edited in *Mijn Yourhosting*, not in Plesk |
| Hosting | Yourhosting Plesk "Basic (Web + Mail)", server `web-1066.yourhosting.nl` (92.63.174.175) | panel `https://web-1066.yourhosting.nl:8443/` |
| Site files | Plesk Git repo `bazibo.git` → `/bazibo-repo` | document root `bazibo-repo/web`, so only `web/` is reachable |
| Deploy | GitHub webhook (push) on `MWest2020/bazibo` → Plesk pulls `main` and publishes automatically | hook id 709372838; deliveries visible with `gh api repos/MWest2020/bazibo/hooks/709372838/deliveries` |
| TLS | Let's Encrypt via Plesk **SSL It!**: `bazibo.nl`, `www.bazibo.nl`, `mail.bazibo.nl` | renews itself 30 days before expiry (first one valid to 2027-02-07) |
| Redirects | HTTP → HTTPS (301), `www` → `bazibo.nl` (301, "Voorkeursdomein") | Plesk hosting settings |
| Mail | MX `primary/fallback.yourfilter.nl` → Plesk; **hallo@bazibo.nl** is a mailbox (1 GB, since 2026-11-28) that also forwards to mark@westerweel.work, with alias **hello@bazibo.nl** (Plesk: Mail → hallo@bazibo.nl → E-mailaliassen, added 2026-11-09) | tested 2026-11-09 |
| DKIM / DMARC | signing on in Plesk (selector `default`); `_dmarc`, `_domainkey` and `default._domainkey` published | `default._domainkey` seen in DNS on 2026-11-27 (below) |
| Code mails (netnl) | the netnl facade mails Bazibo unlock codes as `hallo@bazibo.nl` via `mail.yourhosting.nl:465` (since 2026-11-28) | [below](#bazibo-code-mail-from-netnl) |
| Second copy of the site | GitHub Pages `https://mwest2020.github.io/bazibo/` (CI in the repo) | independent of Yourhosting |

The provider's placeholder page is kept in `httpdocs/_yourhosting-default/` (no longer served).

## Credentials (OpenBao KV, values never in git)

| Path | What |
|---|---|
| `kv/westerweel/bazibo-ftp` | hosting system user: FTP(S) **and** the Plesk login |
| `kv/westerweel/bazibo-mail` | the `hallo@bazibo.nl` mail account (forwarder; fields `address`, `password`). A forwarder without a mailbox cannot log in over SMTP in Plesk (below) |
| `kv/westerweel/soverin` | Mark's Soverin mailbox (IMAP), where the forwarded mail lands; read-only use |
| `kv/westerweel/yourhosting` | *Mijn Yourhosting* (registrar + Premium DNS): username, customer number, password |

Read one from jumpy the same way as in [key-backups](key-backups.md), e.g.
`bao kv get -field=username kv/westerweel/bazibo-ftp`. *Mijn Yourhosting* (DNS) is at
https://account.yourhosting.nl/ → Domeinnamen → bazibo.nl → DNS beheer → "Voeg record toe"
(type, name without `.bazibo.nl`, value without quotes, TTL, "Wijzigingen opslaan").

## Mail authentication records (Mijn Yourhosting → bazibo.nl → DNS)

Published 2026-11-09 (TTL 3600), checked with `dig TXT <name>.bazibo.nl @ns50.premiumdns-yourhosting.net`:

```
_dmarc.bazibo.nl.              TXT  "v=DMARC1; p=none; rua=mailto:hallo@bazibo.nl"
_domainkey.bazibo.nl.          TXT  "o=-"
```

Also in DNS (seen on 2026-11-27, on the public resolvers and on `ns50`):

```
default._domainkey.bazibo.nl.  TXT  "v=DKIM1; p=MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA7FSQ…IDAQAB;"
```

The key parses as an RSA-2048 public key. The value has runs of spaces inside the base64
(`…a0B   QVI3…`, `…Vlu   BWDII…`), most likely from copying it out of Plesk. RFC 6376 allows
whitespace in `p=` and verifiers strip it, so it should verify. Checked on 2026-11-28: it
equals the key in Plesk (Mail-instellingen › bazibo.nl › Het instellen van externe DNS), and a
test mail got `dkim=pass header.d=bazibo.nl`. To check again after a key change, join the
quoted chunks of the `dig` answer and drop the spaces before you compare; DNS splits long TXT values into
255-character strings. If they differ, replace the record in *Mijn Yourhosting*
(Domeinnamen → bazibo.nl → DNS beheer: edit the `default._domainkey` TXT record, paste the Plesk
value without quotes or spaces, "Wijzigingen opslaan").

SPF is already right (`v=spf1 include:_spf.yourfilter.nl mx a ~all`; `a` covers the Plesk
server). Move DMARC to `p=quarantine` after about three weeks of clean aggregate reports (they arrive at hallo@bazibo.nl, so in Mark's mailbox); edit the `_dmarc` record in place.

## Bazibo code mail from netnl

The netnl facade (homelab `cluster-config/infra/netnl`, code in `MWest2020/internetnl-cli`,
OpenSpec `add-bazibo-mail-identity`) mails the unlock code to the buyer. Mark, 27 Nov 2026:
those mails must come from **hallo@bazibo.nl**. Only the code mail uses this identity. The
netnl supporter-key mail, the operator notification and the watch alert stay on the bridge's
`NETNL_SMTP_*` (Soverin, mark@westerweel.work).

### Now: mail.yourhosting.nl:465, From `Bazibo <hallo@bazibo.nl>` (since 2026-11-28)

- `NETNL_BAZIBO_SMTP_HOST=mail.yourhosting.nl`, port 465, mode `ssl` (implicit TLS), login
  and From `hallo@bazibo.nl` (password from OpenBao `kv/westerweel/bazibo-mail`), all in the
  Secret `netnl-bridge`, written by `scripts/switch-bazibo-smtp.sh`.
- `mail.yourhosting.nl` is the outgoing server Plesk itself names for the address (Mail →
  E-mailadressen → *Instellingen mailprogramma*). It is Yourhosting's mail proxy
  (`mail-yourhosting.prx.route25.eu`, 109.106.178.x / 109.106.179.x), **not** web-1066.
- **Not `mail.bazibo.nl:587`.** That name points at web-1066 (92.63.174.175), which rejects
  465/587/993 from outside (ICMP "prohibited", seen on 2026-11-28 from a GitHub runner and
  over IPv6 from agent-lxc). The first design aimed there and could never have worked.
- Test on 2026-11-28 (ref `test-hallo-20261128`, revoked afterwards): delivered via
  `se17-yh.route25.eu`, `From: Bazibo <hallo@bazibo.nl>`, `Reply-To: hallo@bazibo.nl`,
  `dkim=pass header.d=bazibo.nl`, `spf=pass`, `dmarc=pass`.
- The mailbox keeps a copy of every forwarded mail (forwarding stays on), so empty it now
  and then via webmail; 1 GB is plenty for years of code mails and DMARC reports.

Rollback to the old interim (Soverin as `Bazibo <mark@westerweel.work>`, Reply-To
hallo@bazibo.nl from the ConfigMap): `scripts/switch-bazibo-smtp.sh --rollback`.

### Why Yourhosting looked unreachable (25-28 Nov 2026)

web-1066 (92.63.174.175, site, FTP and Plesk) **drops our home IPv4 217.63.209.65**: every
port times out from agent-lxc, jumpy and the cluster, while from a GitHub runner the same
host answers on 21/443/8443, and its neighbour web-1065 (92.63.174.173) answers from home.
A TCP traceroute shows our SYNs reach Yourhosting's edge (31.25.97.7) and die at the last
hop. It started after the sslyze scan of 25 Nov (FTPS from the security report already
timed out on 26 Nov 08:17 UTC) and was renewed by a 1-per-minute poll on the evening of
26 Nov. It is the server's own ban (Plesk fail2ban style); a subscription user has no
*IP Address Banning* page in Plesk, so it can only expire or be lifted by Yourhosting.

Why Mark saw no block: the home LAN has native Ziggo IPv6 (prefix from the router's RA),
and his devices reach bazibo.nl over IPv6 (`2a05:1500:702:5:1c00:e8ff:fe00:2717`), which
was never banned. The homelab hosts talked IPv4 only: agent-lxc's `net0` has no `ip6`,
so Proxmox writes `IPv6AcceptRA = false`; the cluster pods have no IPv6 route.

- From agent-lxc, Plesk and the site work over IPv6 once RA is accepted
  (`sudo sysctl -w net.ipv6.conf.eth0.accept_ra=1`; runtime only, gone after a restart).
  Permanent, as root on the Proxmox host: `pct set 210 -net0 <current net0>,ip6=auto`.
- Mail no longer touches web-1066 at all (above), so the IPv4 ban does not matter for codes.
- Still: one request at a time to bazibo.nl and ftp.bazibo.nl, never a loop. The security
  report's FTPS pull (`secreport plesk-reset`) forces IPv4 and stays stopped until the ban
  is gone.

### Switch, verify, roll back

The switch, from agent-lxc in the root of the homelab repo (done on 2026-11-28):

```sh
scripts/check-bazibo-smtp.sh --login   # ONE connection: reachable, TLS, one login
scripts/switch-bazibo-smtp.sh          # one Secret patch + rollout restart
```

- `check-bazibo-smtp.sh` makes exactly one IPv4 connection from inside the netnl pod, with
  one `AUTH PLAIN` under `--login`. It reads the credentials before it connects. It refuses
  to run again for the same host within 6 hours (the guard lives on agent-lxc only). **Never loop it.** Yourhosting's
  firewalls block us for repeated connections.
- `switch-bazibo-smtp.sh` writes `NETNL_BAZIBO_SMTP_HOST/PORT/MODE/USERNAME/PASSWORD/FROM`
  into the Secret `netnl-bridge` in one merge patch. The password comes from OpenBao on
  jumpy over stdin. It refuses without a successful `--login` check in the last 24 h.
  Back to Soverin: `scripts/switch-bazibo-smtp.sh --rollback`.

Verify with one hand-issued code. It is mailed to Mark and never shown:

```sh
ssh jumpy 'kubectl -n netnl exec deploy/netnl -- netnl-admin bazibo mint --mail mark@westerweel.work --ref test-mailfrom-<yyyymmdd-hhmm>'
```

The ref is the idempotency key: a repeated ref mails nothing, so use a new one per test.
The mail lands in Mark's Soverin mailbox (and in Gmail if that fetches it). View the source
(Gmail: *Show original*). It should show `From: Bazibo <hallo@bazibo.nl>`,
`Reply-To: hallo@bazibo.nl`, and `SPF: PASS` and `DKIM: PASS` with domain bazibo.nl. During
the interim it shows `From: Bazibo <mark@westerweel.work>` with SPF and DKIM for
westerweel.work (Soverin). The test code is a real code. Revoke it afterwards:
`ssh jumpy 'kubectl -n netnl exec deploy/netnl -- netnl-admin bazibo revoke <code_id>'`, where
the code id is printed by `mint`.

## Cloudflare in front (prepared 2026-11-30, not active)

Mark, 30 Nov 2026: if Plesk keeps blocking, move bazibo.nl's DNS to Cloudflare too. The
zone is **prepared, not switched**: Mark switches the nameservers only after
worldofnines.com works on Cloudflare. Hosting, mail and the Plesk deploy stay at
Yourhosting. Cloudflare only proxies the site.

The zone is `cloudflare/zones/bazibo.nl.json` in this repo, applied with
`cloudflare/apply.py` (runbook [cloudflare-edge](cloudflare-edge.md)). Nameservers
assigned on 2026-11-30: `jamie.ns.cloudflare.com`, `lennox.ns.cloudflare.com`.

**Cloudflare deletes a Free zone that stays pending for 28 days**, so this one
goes around 2026-12-28 if the switch hasn't happened. Recreate it with
`cloudflare/apply.py cloudflare/zones/bazibo.nl.json --create-zone --apply`. A new
zone may get other nameservers, so always take them from the script's output.

| What | In the zone |
|---|---|
| `bazibo.nl`, `www` A/AAAA | proxied (orange) to the Plesk server |
| `*`, `mail`, `smtp`, `imap`, `pop`, `pop3`, `webmail`, `autodiscover`, `autoconfig`, `ftp` | DNS-only, same addresses and TTL 600 as at Yourhosting |
| MX, DMARC, `_domainkey`, `default._domainkey`, Google site verification | copied as they are, DNS-only |
| SPF | `a` replaced by `ip4:92.63.174.175 ip6:2a05:…:2717`. Once the apex is proxied, `a` would point to Cloudflare and stop covering mail sent from the Plesk server |
| DKIM | same key, with the stray spaces inside `p=` removed |
| Settings | SSL Full (strict) (the Plesk Let's Encrypt cert covers bazibo.nl and www), Always HTTPS, min TLS 1.2, HSTS 1 year without subdomains, email obfuscation off (it would inject a script into the pages) |
| Headers (Transform Rule) | CSP = the union of the pages' own meta CSPs plus `frame-ancestors 'none'`; nosniff, Referrer-Policy, `X-Frame-Options: DENY`, Permissions-Policy with camera and microphone for `self` (QR transfer, the papegaai game), `X-Powered-By` removed |
| Cache | Cache Rule: no edge cache, so a Plesk deploy and the service worker update as they do today. Edge caching is a later choice |

### Switching (Mark, later)

0. **Ask Yourhosting about their firewall first.** Once the site is proxied, the shared
   Plesk server sees Cloudflare's addresses as every visitor. A firewall that bans by IP
   (the one that banned our scanner on 2026-11-25) would then ban a Cloudflare address, and
   the site goes down for everyone routed through it. Ask Yourhosting support whether the
   server trusts Cloudflare's IP ranges and takes the visitor from `CF-Connecting-IP`
   (Plesk logs then keep the real IPs too). If not, switch with `bazibo.nl` and `www`
   DNS-only (`"proxied": false` in the zone file, `--apply`) and decide on proxying
   separately; the headers and HSTS from Cloudflare then do not apply yet.
1. **DNSSEC first.** On 2026-11-30 the .nl registry held a DS for bazibo.nl
   (`17191 13 2 …`, Yourhosting's key). Switching the nameservers while it is there makes
   bazibo.nl SERVFAIL for validating resolvers (the same problem worldofnines.com had). In
   Mijn Yourhosting turn DNSSEC off for bazibo.nl and wait until
   `dig DS bazibo.nl @ns1.dns.nl +norec` returns no DS, plus one hour for the DS TTL.
2. Set the nameservers at Yourhosting to the two that
   `python3 cloudflare/apply.py cloudflare/zones/bazibo.nl.json` prints (on 2026-11-30
   `jamie.ns.cloudflare.com` and `lennox.ns.cloudflare.com`).
3. Wait for the zone to show `active` (`cloudflare/apply.py cloudflare/zones/bazibo.nl.json`
   prints the status), then run the checks below. When proxied they must now show
   `server: cloudflare` and the security headers (in the DNS-only fallback of step 0 they look as before). Load the app once in a browser: games, the QR transfer (camera)
   and the activation call to `api.westerweel.work` must work with the CSP.
4. Send a test mail from hallo@bazibo.nl and check `SPF: PASS` and `DKIM: PASS`.
5. Then turn on DNSSEC in Cloudflare and add its DS record at Yourhosting.

Rolling back means setting the Yourhosting nameservers again. Their Premium DNS zone is
left as it is, so it still holds every record.

## Checks

```sh
curl -sI https://bazibo.nl/ | head -1                        # 200
curl -sI http://www.bazibo.nl/ | grep -i location             # https://bazibo.nl/ (via one or two 301s)
echo | openssl s_client -connect bazibo.nl:443 -servername bazibo.nl 2>/dev/null \
  | openssl x509 -noout -enddate -ext subjectAltName          # LE, bazibo.nl/www/mail
curl -s https://bazibo.nl/.git/config -o /dev/null -w '%{http_code}\n'   # 403/404, never 200
```

## Roll back

- **Site:** in Plesk set the document root back to `httpdocs` (Hosting settings) and/or set
  the Git repo's deploy mode to *Handmatig*. The GitHub Pages copy keeps working regardless.
- **A bad deploy:** revert the commit on `main`; the webhook publishes the revert.
- **Mail:** delete or edit the forwarder under Mail › E-mailadressen.
- **TLS:** SSL It! › *Toewijzing certificaat opheffen*; re-issue with *Certificaat opnieuw uitgeven*.
