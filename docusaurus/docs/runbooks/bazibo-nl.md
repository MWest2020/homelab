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
| DNS | **Cloudflare** since the night of 2026-12-04 (`jamie.ns.cloudflare.com`, `lennox.ns.cloudflare.com`), [below](#cloudflare-in-front-active-since-2026-12-04) | as code: `cloudflare/zones/bazibo.nl.json` + `cloudflare/apply.py`. Yourhosting's Premium DNS zone is left as it was, for a rollback |
| Edge | Cloudflare proxies `bazibo.nl` and `www` (SSL Full (strict), HSTS, security headers, no edge cache); mail, FTP and the other names are DNS-only | the site itself still comes from Plesk |
| Hosting | Yourhosting Plesk "Basic (Web + Mail)", server `web-1066.yourhosting.nl` (92.63.174.175) | panel `https://web-1066.yourhosting.nl:8443/` |
| Site files | Plesk Git repo `bazibo.git` → `/bazibo-repo` | document root `bazibo-repo/web`, so only `web/` is reachable |
| Deploy | GitHub webhook (push) on `MWest2020/bazibo` → Plesk pulls `main` and publishes automatically | hook id 709372838; deliveries visible with `gh api repos/MWest2020/bazibo/hooks/709372838/deliveries` |
| TLS | visitors see Cloudflare's edge certificate; behind it, Let's Encrypt via Plesk **SSL It!**: `bazibo.nl`, `www.bazibo.nl`, `mail.bazibo.nl` (Full (strict) needs it valid) | renews itself 30 days before expiry (first one valid to 2027-02-07) |
| Redirects | HTTP → HTTPS (301), `www` → `bazibo.nl` (301, "Voorkeursdomein") | Plesk hosting settings |
| Mail | MX `primary/fallback.yourfilter.nl` → Plesk; **hallo@bazibo.nl** is a mailbox (1 GB, since 2026-11-28) that also forwards to mark@westerweel.work, with alias **hello@bazibo.nl** (Plesk: Mail → hallo@bazibo.nl → E-mailaliassen, added 2026-11-09). The mailbox keeps a copy of every forwarded mail, so empty it now and then via webmail; 1 GB is plenty for years of DMARC reports and bounces | tested 2026-11-09 |
| DKIM / DMARC | signing on in Plesk (selector `default`); `_dmarc`, `_domainkey` and `default._domainkey` published | `default._domainkey` seen in DNS on 2026-11-27 (below) |
| Code mails (netnl) | the code is shown on the claim page right after payment (since 2026-12-01, [below](#the-code-on-screen-after-payment-claim-page-since-2026-12-01)), and the netnl facade mails Bazibo unlock codes via Soverin as `Bazibo <mark@westerweel.work>`, Reply-To `hallo@bazibo.nl` (since 2026-12-01; Yourhosting's relay is on Spamhaus) | [below](#bazibo-code-mail-from-netnl) |
| Second copy of the site | GitHub Pages `https://mwest2020.github.io/bazibo/` (CI in the repo) | independent of Yourhosting |

The provider's placeholder page is kept in `httpdocs/_yourhosting-default/` (no longer served).

## Credentials (OpenBao KV, values never in git)

| Path | What |
|---|---|
| `kv/westerweel/bazibo-ftp` | hosting system user: FTP(S) **and** the Plesk login |
| `kv/westerweel/bazibo-mail` | the `hallo@bazibo.nl` mailbox (fields `address`, `password`); copied into dmarc-watch's env file for IMAP, no longer used for sending |
| `kv/westerweel/soverin` | Mark's Soverin mailbox (IMAP), where the forwarded mail lands; read-only use |
| `kv/westerweel/yourhosting` | *Mijn Yourhosting* (registrar, name servers, DNSSEC; the Premium DNS zone is no longer used since 2026-12-04): username, customer number, password |

Read one from jumpy the same way as in [key-backups](key-backups.md), e.g.
`bao kv get -field=username kv/westerweel/bazibo-ftp`. *Mijn Yourhosting* is at
https://account.yourhosting.nl/ → Domeinnamen → bazibo.nl.

**A DNS change** (a record added, SPF or DKIM edited) goes into
`cloudflare/zones/bazibo.nl.json` in a PR, then live with
`python3 cloudflare/apply.py cloudflare/zones/bazibo.nl.json` (plan) and `--apply`;
token and procedure in [cloudflare-edge](cloudflare-edge.md). Not in *Mijn Yourhosting*:
that zone is no longer asked.

## Mail authentication records

Published 2026-11-09 at Yourhosting (TTL 3600) and copied into the Cloudflare zone; check
with `dig TXT <name>.bazibo.nl` (since 2026-12-04 the answer comes from Cloudflare):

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
255-character strings. In the Cloudflare zone the stray spaces are already removed. If the
key differs, replace the `default._domainkey` value in `cloudflare/zones/bazibo.nl.json` with
the Plesk value (no quotes, no spaces) and apply.

SPF: at Yourhosting it was `v=spf1 include:_spf.yourfilter.nl mx a ~all`. In the Cloudflare
zone `a` is replaced by the Plesk server's own `ip4:`/`ip6:` addresses, because the proxied
apex now resolves to Cloudflare and `a` would no longer cover mail sent from Plesk. Move DMARC
to `p=quarantine` after about three weeks of clean aggregate reports (they arrive at
hallo@bazibo.nl, so in Mark's mailbox); edit the `_dmarc` record in the zone file.

## Bazibo code mail from netnl

The netnl facade (homelab `cluster-config/infra/netnl`, code in `MWest2020/internetnl-cli`,
OpenSpec `add-bazibo-mail-identity`) mails the unlock code to the buyer. Mark, 27 Nov 2026:
those mails must come from **hallo@bazibo.nl**. Only the code mail uses this identity. The
netnl supporter-key mail, the operator notification and the watch alert stay on the bridge's
`NETNL_SMTP_*` (Soverin, mark@westerweel.work).

### Now: Soverin as `Bazibo <mark@westerweel.work>` (since 2026-12-01)

- No `NETNL_BAZIBO_SMTP_*` in the Secret `netnl-bridge`, so the code mail goes through the
  bridge relay `NETNL_SMTP_*`: `smtp.soverin.net:587` (STARTTLS), login and envelope
  sender `mark@westerweel.work`. `From: Bazibo <mark@westerweel.work>` (the display name
  is internetnl-cli's default, `NETNL_BAZIBO_SMTP_FROM_NAME` overrides it),
  `Reply-To: hallo@bazibo.nl` (`NETNL_BAZIBO_MAIL_REPLY_TO` in the ConfigMap), so buyers
  still reply to Bazibo. SPF, DKIM and DMARC pass for westerweel.work.
- Switched on 2026-12-01 with `scripts/switch-bazibo-smtp.sh --rollback` (Mark: "ja, stuur
  via soverin en doe het structureel"). Checked from the pod: the relay resolves to the
  bridge's, From name `Bazibo`, Reply-To `hallo@bazibo.nl`. Test code (ref
  `test-relay-20261201`) mailed to Mark and revoked.
- The Yourhosting mailbox credentials stay in OpenBao `kv/westerweel/bazibo-mail`. The
  DMARC report check (`dmarc-watch`, dotfiles; its own env file, filled from this entry)
  reads hallo@bazibo.nl over IMAP. They are
  just no longer used for sending.
- Bounces of a code mail now go to the envelope sender, `mark@westerweel.work`, not to
  hallo@bazibo.nl. See "Bounces" below.

### Why not Yourhosting's relay (incident 2026-12-01)

From 2026-11-28 to 2026-12-01 the code mail went out as `hallo@bazibo.nl` via
`mail.yourhosting.nl:465` (details in the git history of this page). That relay is shared, and its
outbound IP `185.223.33.29` landed on a Spamhaus blocklist. On 2026-12-01 Outlook/Hotmail/Live
rejected two buyers' codes (`550 5.7.1`, 12:52 and 13:10). The bounces went to
hallo@bazibo.nl. `netnl-bazibo-watch` did not notice: it only checks that the relay **accepted**
the mail, and it had. Both codes were resent by hand via Soverin, and the same day the code mail
moved to Soverin for good. We cannot get a shared relay's IP off a blocklist ourselves, so going
back to Yourhosting is not a fix. Sending as hallo@bazibo.nl again goes through Soverin instead
(see "Later: hallo@bazibo.nl via Soverin").

`scripts/switch-bazibo-smtp.sh` (towards Yourhosting) now refuses without `--force`, so this
cannot be undone by accident.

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

The code mail's relay lives only in the Secret `netnl-bridge` (never in git). Two scripts,
from agent-lxc in the root of the homelab repo:

```sh
scripts/switch-bazibo-smtp.sh --rollback   # code mail via Soverin (the state since 2026-12-01)
scripts/switch-bazibo-smtp.sh --force      # back to Yourhosting's relay: only after a deliberate decision (Spamhaus, above)
```

- `--rollback` deletes `NETNL_BAZIBO_SMTP_*` from the Secret in one merge patch and
  restarts the Deployment (Recreate: a few seconds without the facade).
- Without `--rollback`, the script writes `NETNL_BAZIBO_SMTP_HOST/PORT/MODE/USERNAME/PASSWORD/FROM`
  for mail.yourhosting.nl in one merge patch, with the password from OpenBao on jumpy over
  stdin. It refuses without `--force` (Spamhaus), and even with it without a successful
  `scripts/check-bazibo-smtp.sh --login` in the last 24 h.
- `check-bazibo-smtp.sh` makes exactly one IPv4 connection from inside the netnl pod, with
  one `AUTH PLAIN` under `--login`, and refuses to run again for the same host within
  6 hours. **Never loop it**: Yourhosting's firewalls block us for repeated connections.

Check which relay the running pod uses (names only, never values):

```sh
ssh jumpy 'kubectl -n netnl exec deploy/netnl -- sh -c "env | cut -d= -f1 | grep -E ^NETNL_BAZIBO_ | sort"'
```

Via Soverin this lists no `NETNL_BAZIBO_SMTP_HOST`, only `NETNL_BAZIBO_MAIL_REPLY_TO` and the
other Bazibo keys.

Verify with one hand-issued code. It is mailed to Mark and never shown:

```sh
ssh jumpy 'kubectl -n netnl exec deploy/netnl -- netnl-admin bazibo mint --mail mark@westerweel.work --ref test-relay-<yyyymmdd-hhmm>'
```

The ref is the idempotency key: a repeated ref mails nothing, so use a new one per test.
The mail lands in Mark's Soverin mailbox. View the source. Via Soverin it should show
`From: Bazibo <mark@westerweel.work>`, `Reply-To: hallo@bazibo.nl`, and SPF and DKIM pass
for westerweel.work. The test code is a real code. Revoke it afterwards:
`ssh jumpy 'kubectl -n netnl exec deploy/netnl -- netnl-admin bazibo revoke <code_id>'`, where
the code id is printed by `mint` (check with `netnl-admin bazibo show <code_id>`).

### Minting without jumpy (since 2026-12-14)

The commands above need `kubectl`, and the only admin kubeconfig lived on jumpy. A plain
mint and a revoke also work from agent-lxc over the tailnet, through the `netnl-admin` pod
(`cluster-config/infra/netnl/admin.yaml`, its README section "Mint a Bazibo code without a
kubeconfig"): `~/.local/bin/bazibo-mint [ref]` prints `code_id <hex>` and the code. It does
not mail; mail the code yourself, or use `mint --mail --ref` once a kubeconfig is back.

### The code on screen after payment (claim page, since 2026-12-01)

Mark, 1 Dec 2026, after a code mail bounced on a full Gmail inbox (`452 4.2.2 over quota`,
which no relay can get past): "die moet 100% een code krijgen". **Codes are also shown after
payment**, so the mail is no longer the only way a buyer gets one.

- The live Payment Link (`plink_1UgOXDE8wmN9kKdgjdTnOUFc`) redirects after checkout to
  `https://api.westerweel.work/bazibo/claim?session_id={CHECKOUT_SESSION_ID}`. The page asks
  Stripe whether that session is a paid purchase of our link and price, and shows the code:
  an "Ontgrendel Bazibo / Unlock Bazibo" button, the QR, the code as text and "we also mailed
  it to you", in Dutch and English. Unknown, foreign or unpaid sessions get a page without a
  code.
- Page and mail always carry the **same** code: both key on the Checkout Session id. A hand
  resend (`--ref <session>-resend1`, below) is what the page shows from then on, unless it is
  revoked.
- Page and mail (NL/EN, text and HTML) say **where the code works**: in every browser of the
  family and in the Android app from version 1.17, not in the iPhone and iPad app (since
  netnl `sha-ef393ca`, 2026-12-03, internetnl-cli #24). A buyer who reports that the code
  "does not work" on an iPhone or iPad gets that answer, not a new code.
- It needs `NETNL_STRIPE_API_KEY` in the Secret `netnl-bridge` (Checkout Sessions read) and
  `NETNL_STRIPE_PRICE_ID` in the ConfigMap. Details: internetnl-cli
  `docs/how-to/supporter-webhook.md`, "The claim page".
- A buyer whose mail bounced, or who closed the tab, can be sent their claim link:
  `https://api.westerweel.work/bazibo/claim?session_id=<cs_live_…>` (session id from the
  Stripe Dashboard, Payments → the payment → Checkout Session, or from the bounce's
  `bazibo_issuance` row). Do not put a code in a mail by hand: the link shows it.
- The link works for every past purchase. It is a bearer link: whoever has it sees the code,
  for as long as Stripe knows the session. Send it only to the address on the Stripe payment,
  or to someone you have checked is the buyer. The device limit (10) still applies. A refund
  does not hide the code: revoke its code id (`netnl-admin bazibo revoke <code_id>`).

### Activation from the apps, and deletion requests (since 2026-12-10)

| Change | netnl image | internetnl-cli |
|---|---|---|
| `/bazibo/activate` accepts the app origins `https://localhost` (Android) and `capacitor://localhost` (iOS), so an activation from the apps counts towards a code like one from the browser | `sha-f50c164` | #25 |
| `netnl-admin bazibo forget-devices`: for a buyer's deletion request, forgets the devices recorded for their code (exact scope in #26) | `sha-e8f95f1` | #26 |
| Page and mail say the code works in several of our apps, with a link to `westerweel.work/code/` (`NETNL_BAZIBO_MAIL_ALL_APPS: "1"`, since 2026-12-24); `cortibo.nl` may count a code too | `sha-b7b1a7a` | #33, #34 |
| That line no longer promises that buyers can remove old devices themselves; it says to mail hallo@bazibo.nl | `sha-f403f3d` | #35 |
| `netnl-prune` deletes a device row after 24 months without activity; its activations are carried in a separate table (since 2026-12-25) | `sha-6261c69` | #36, #37 |
| The mail explains how to copy and paste the code on the device itself | `sha-7103680` | #38 |

- The 24 months are also in the site's English privacy text (US section). Rolling that image
  back for more than a day means checking that text too.
- Rollback per image, with digests: `cluster-config/infra/netnl/README.md`.
- Arguments and output of `forget-devices`: `netnl-admin bazibo forget-devices --help` in the
  pod (`ssh jumpy 'kubectl -n netnl exec deploy/netnl -- …'`), or internetnl-cli #26.
- The "where the code works" text on the claim page and in the mail (above) dates from
  2026-12-03. Accepting the iOS origin on the server does not change that text by itself;
  check the current page before answering an iPhone or iPad buyer.

Check it (one request, no code in the output):

```sh
curl -s -o /dev/null -w '%{http_code} %header{cache-control}\n' \
  'https://api.westerweel.work/bazibo/claim?session_id=cs_live_doesnotexist'   # 404 no-store
```

Point the link at the page again (only if someone changed it in the Dashboard), from
internetnl-cli with the live key: `STRIPE_API_KEY=… uv run netnl-stripe-setup
--claim-redirect-only plink_1UgOXDE8wmN9kKdgjdTnOUFc`. It touches only that link.

### Bounces

A relay that accepts a mail does not mean the mail was delivered. Since 2026-12-01 a bounce
no longer means the buyer has no code: they saw it on the claim page right after paying
(above), and their claim link still shows it. `netnl-bazibo-watch`
only sees what the relay said, so a rejection by the recipient's server (a bounce, DSN)
needs its own watcher.

**bounce-watch** (dotfiles `bin/bounce-watch.py`, systemd user timer `bounce-watch.timer` on
agent-lxc, every 30 minutes) reads DSNs in two mailboxes:

| Mailbox | Why | Access |
|---|---|---|
| **hallo@bazibo.nl** (Yourhosting IMAP, `~/.config/dmarc-watch/env`) | bounces of mail sent as hallo@bazibo.nl (the Yourhosting period, and again after "Later" below) | handled bounces move to the folder `Bounces` |
| **mark@westerweel.work** (Soverin IMAP, `~/.config/bounce-watch/soverin.env`, 0600, from OpenBao `kv/westerweel/soverin`) | bounces of code mails sent via Soverin since 2026-12-01: the envelope sender is mark@westerweel.work | **read-only** (Mark 2026-12-01, issue #112): EXAMINE and `BODY.PEEK` only, never a flag, move or delete; handled UIDs are kept in `~/.local/state/bounce-watch/state.json` |

- For each bounced code mail: a `LET OP` line in `~/.local/state/experiments/digest-notes.md`
  (so it is in Mark's daily digest; `[via Soverin]` for the second mailbox) and one Ratatoskr
  ping to Mark. The recipient is masked (`l*****@live.nl`) and the code never appears: only the
  DSN and the original's headers are read.
- In Mark's mailbox only a DSN whose original is positively a code mail counts: Subject
  "Bazibo-code" **and** From name `Bazibo` or Reply-To `hallo@bazibo.nl` (the issuer sets no
  X- header). Any other mail of his produces no output. Soverin's own bounces come from
  `bounce@my.soverin.net` with Subject `Bounced: Je Bazibo-code / Your Bazibo code`.
- Limits in Mark's mailbox: only `INBOX` is read (a DSN filed under Junk, or removed from the
  server by a mail client within 30 minutes, is not seen), and a DSN without the original's
  headers stays silent there. Recognition depends on the code mail's subject, which is
  `_BAZIBO_SUBJECT` in internetnl-cli `src/netnl/mail.py`; change both together.
- It **never resends**. Mark approves a resend; then one new code goes out by hand via the
  normal path (`netnl-admin bazibo mint --mail <buyer> --ref <txn>-resend1`, which now goes via
  Soverin), and the old code id is revoked. For a Stripe purchase the claim link (above) is the
  first answer: it needs no new code and no working mailbox.
- In hallo@bazibo.nl a bounce that is not a code mail gets only a digest line, and a DSN
  without the original is pinged as "origineel onbekend".
- Check it: `systemctl --user list-timers bounce-watch.timer`,
  `journalctl --user -u bounce-watch -n 20`, or `bounce-watch.py --dry-run` (read-only on both).
  A failed connect or login writes one digest line: hallo@ then pauses 6 hours (a Yourhosting
  ban would also stop dmarc-watch), Soverin 1 hour. Without `soverin.env` the Soverin part is
  skipped.

Still the structural fix: **send as hallo@bazibo.nl via Soverin** ("Later" below). Then bounces
land in hallo@bazibo.nl again and the reading of Mark's mailbox can be switched off (delete
`~/.config/bounce-watch/soverin.env`). A separate envelope sender (From mark@westerweel.work,
envelope hallo@bazibo.nl) is no shortcut: Soverin refuses a From outside the account (seen
2026-11-27) and most likely the same envelope sender, and SPF for bazibo.nl would fail from
Soverin's IPs until "Later" step 2 exists.

### Later: hallo@bazibo.nl via Soverin (not done)

To send the code mail as `hallo@bazibo.nl` again without Yourhosting's relay, Soverin has
to be allowed to send for bazibo.nl. bazibo.nl's DNS is on Cloudflare since 2026-12-04
(below), so steps 2 and 3 are edits to the zone file:

1. Add bazibo.nl as a domain in Mark's Soverin account (Soverin asks for a verification
   TXT record). Soverin only allows a From of a domain it knows.
2. SPF: `include:soverin.net` in the bazibo.nl SPF record, next to the Yourhosting entries
   (`cloudflare/zones/bazibo.nl.json`). Stay under 10 DNS lookups.
3. DKIM: publish the DKIM record(s) Soverin gives for bazibo.nl. Soverin uses its own
   selector names, so this sits next to Plesk's `default._domainkey`, not instead of it.
4. Put `NETNL_BAZIBO_SMTP_FROM=hallo@bazibo.nl` in the Secret `netnl-bridge`, without any
   other `NETNL_BAZIBO_SMTP_*` key. internetnl-cli then keeps the bridge relay (Soverin) and
   uses that address as From **and** envelope sender. Restart the Deployment. Test with one
   code to Mark: `From: Bazibo <hallo@bazibo.nl>`, SPF/DKIM/DMARC pass for bazibo.nl.
   Back: delete that one key and restart.
5. Bounces then go to hallo@bazibo.nl, where bounce-watch reads them ("Bounces" above).
6. DMARC reports will then show Soverin's sending IPs: add them to `SEED_IPS` in dmarc-watch
   (dotfiles), or it warns about an unknown IP once per IP.

The DNS move it waited for is done (2026-12-04). Still open: step 1, adding bazibo.nl in
Mark's Soverin account; until then the code mail stays `Bazibo <mark@westerweel.work>`.

## Cloudflare in front (active since 2026-12-04)

Mark, 30 Nov 2026: if Plesk keeps blocking, move bazibo.nl's DNS to Cloudflare too, but
only after worldofnines.com works there (it did, checked 2026-12-03). The name servers were
switched in the night of 2026-12-04, **with the proxy on**. Hosting, mail and the Plesk
deploy stay at Yourhosting; Cloudflare holds the DNS and proxies the site.

Checked 2026-12-05:

| Check | Result |
|---|---|
| `dig NS bazibo.nl +short` | `jamie.ns.cloudflare.com`, `lennox.ns.cloudflare.com` |
| `dig DS bazibo.nl @ns1.dns.nl +norec` | no DS (DNSSEC off, see "Still open") |
| `dig A bazibo.nl +short` | Cloudflare addresses, not 92.63.174.175 |
| `curl -sI https://bazibo.nl/` | `200`, `server: cloudflare` |

The zone is `cloudflare/zones/bazibo.nl.json` in this repo, applied with
`cloudflare/apply.py` (runbook [cloudflare-edge](cloudflare-edge.md)).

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

### Risk: the Plesk firewall sees Cloudflare as every visitor

With the site proxied, the shared Plesk server sees Cloudflare's addresses as the client.
A firewall that bans by IP (the one that banned our scanner on 2026-11-25, see above) can
then ban a Cloudflare address, and the site goes down for everyone routed through it
(Cloudflare then shows a `52x` error page). Whether the
server trusts Cloudflare's ranges and reads `CF-Connecting-IP` is a question for Yourhosting
support. Quick relief without a name server change: set `bazibo.nl` and `www` to
`"proxied": false` in the zone file and `--apply`; the site is then served straight from
Plesk again, without Cloudflare's headers and HSTS.

### Still open

- **DNSSEC.** Turned off at Yourhosting before the switch (a DS for Yourhosting's key, still
  at the .nl registry, would make bazibo.nl SERVFAIL for validating resolvers: the problem
  worldofnines.com had). Next: turn on DNSSEC for the zone in Cloudflare, then add the DS
  record it gives in *Mijn Yourhosting*. Check with `dig DS bazibo.nl @ns1.dns.nl +norec`.
- **Security report.** `CF_FRONTED_ZONES` in `tools/security-report/secreport/config.py`
  still lists only `westerweel.work` (see [security-report](security-report.md)).

### Roll back the DNS move

Set the name servers in *Mijn Yourhosting* back to Yourhosting's Premium DNS
(`ns50.premiumdns-yourhosting.net` and the two siblings). Their zone was left as it was on
2026-12-04, so it still holds every record, but not changes made in the Cloudflare zone
since. Turn DNSSEC off in Cloudflare and remove its DS first, or the switch back SERVFAILs.

## Checks

```sh
curl -sI https://bazibo.nl/ | grep -iE '^HTTP|^server'        # 200, server: cloudflare
curl -sI http://www.bazibo.nl/ | grep -i location             # https://bazibo.nl/ (via one or two 301s)
dig NS bazibo.nl +short                                       # jamie/lennox.ns.cloudflare.com
curl -s https://bazibo.nl/.git/config -o /dev/null -w '%{http_code}\n'   # 403/404, never 200
# origin certificate (Let's Encrypt, bazibo.nl/www/mail): mail.bazibo.nl is DNS-only, so this
# reaches Plesk itself. -6 because web-1066 drops our home IPv4 (see above)
echo | openssl s_client -6 -connect mail.bazibo.nl:443 -servername bazibo.nl 2>/dev/null \
  | openssl x509 -noout -enddate -ext subjectAltName
```

One request per check, never a loop: the Plesk firewall (above) still applies to anything
that reaches the server directly.

## Roll back

- **Site:** in Plesk set the document root back to `httpdocs` (Hosting settings) and/or set
  the Git repo's deploy mode to *Handmatig*. The GitHub Pages copy keeps working regardless.
- **A bad deploy:** revert the commit on `main`; the webhook publishes the revert.
- **Mail:** delete or edit the forwarder under Mail › E-mailadressen.
- **TLS:** SSL It! › *Toewijzing certificaat opheffen*; re-issue with *Certificaat opnieuw uitgeven*.
- **DNS / Cloudflare:** see [Roll back the DNS move](#roll-back-the-dns-move).
