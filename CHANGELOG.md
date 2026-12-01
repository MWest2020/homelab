# Changelog

## 2026-12-01 (3) — bounce-watch leest ook mark@westerweel.work (alleen lezen)

### Wat & waarom
- Codemails via Soverin bouncen naar mark@westerweel.work. Mark gaf toestemming om die
  mailbox te lezen (#112); bounce-watch (dotfiles #4) leest er alleen DSN's van codemails,
  zonder iets te markeren, verplaatsen of verwijderen. Runbook `bazibo-nl` "Bounces" en de
  roadmap bijgewerkt.

## 2026-12-01 (2) — Bazibo: bounce-watch voor codemails

### Wat & waarom
- Runbook `bazibo-nl`, "Bounces": de nieuwe bounce-watch (dotfiles, elk half uur op
  agent-lxc) leest DSN's in hallo@bazibo.nl en meldt een niet-afgeleverde codemail in de
  digest en met één ping, zonder code en zonder automatisch opnieuw te versturen.
- Het gat van de Soverin-route (bounces naar mark@westerweel.work) staat erin, met drie
  oplossingen; de structurele is "hallo@bazibo.nl via Soverin" bij de DNS-verhuizing.

## 2026-12-01 — Bazibo-codemail weer via Soverin (Yourhosting-relay op Spamhaus)

### Wat & waarom
- De relay van Yourhosting (`mail.yourhosting.nl`, uitgaand IP `185.223.33.29`) stond op
  Spamhaus; Outlook/Hotmail weigerde op 1 dec de codes van twee kopers (550 5.7.1). Mark:
  "ja, stuur via soverin en doe het structureel".
- `NETNL_BAZIBO_SMTP_*` uit het Secret `netnl-bridge` gehaald (`scripts/switch-bazibo-smtp.sh
  --rollback`); de codemail gaat via Soverin als `Bazibo <mark@westerweel.work>`, Reply-To
  blijft `hallo@bazibo.nl` (ConfigMap). Test-code naar Mark gemaild en ingetrokken.
- `switch-bazibo-smtp.sh` weigert terug naar Yourhosting zonder `--force`. Runbook
  `bazibo-nl`: huidige route, het incident, bounces, en de latere stap "hallo@bazibo.nl via
  Soverin" (SPF/DKIM bij de Cloudflare-DNS-verhuizing). De mailbox-credentials blijven in
  OpenBao (dmarc-watch leest hallo@bazibo.nl).

## 2026-11-27 (4) — netnl naar sha-72778f5: mail logt in met precies één AUTH

### Wat & waarom
- Image naar `internetnl-cli:sha-72778f5@sha256:92101eff…` (internetnl-cli #18): de
  mailverzender stuurt per mail één AUTH (PLAIN na STARTTLS, LOGIN alleen als PLAIN
  ontbreekt) in plaats van `smtplib.login()`, dat na elke mislukking het volgende
  mechanisme probeert (CRAM-MD5 eerst). Voorkomt mislukte logins per mail bij Plesk
  (mail.bazibo.nl) en daarmee een fail2ban-blokkade bij Yourhosting. Geldt voor de
  Soverin-relay en de Bazibo-relay. Deployment en de drie CronJobs.

## 2026-11-27 (3) — netnl naar sha-11da910: Bazibo via "support created"

### Wat & waarom
- Image naar `internetnl-cli:sha-11da910@sha256:ddc15ba4…` (internetnl-cli #14): een
  Extra-aankoop die als "support created" binnenkomt (`support_type: "Extra"` of
  `extras[]`) levert een Bazibo-code als de Extra (603413) erin staat, en nooit een
  netnl-key. Vormregel in de log (`event=bmc-shape`, zonder persoonsgegevens) en
  `netnl-admin bazibo mint --mail … --ref <transactie-id>` voor handmatig uitgeven.
  De API-poller zit erin maar staat uit (geen token, geen CronJob).
- Feature blijft slapend: `NETNL_BAZIBO_EXTRA_ID` staat nog niet in de ConfigMap.

## 2026-11-27 (2) — netnl naar sha-ff06f75: Bazibo-links met #unlock=

### Wat & waarom
- Image naar `internetnl-cli:sha-ff06f75@sha256:3562fca9…` (internetnl-cli #13): de
  links in de Bazibo-mail gebruiken het fragment (`https://bazibo.nl/#unlock=<code>`),
  zodat de code nooit in een webserverlog belandt. Feature blijft slapend.

## 2026-11-27 — netnl naar sha-847ac83: Bazibo-ontgrendelcodes (slapend)

### Wat & waarom
- Image naar `internetnl-cli:sha-847ac83@sha256:58ff07ae…` (internetnl-cli #10,
  openspec `add-bazibo-unlock`): de BMC-webhook kan een €1 Extra omzetten in een
  ondertekende Bazibo-code per mail, en `POST /bazibo/activate` telt apparaten per
  code (10 ok, 409 daarboven, ingetrokken bij 100).
- Staat **slapend**: signing key en device-salt staan out-of-band in de Secret
  `netnl-bridge`; `NETNL_BAZIBO_EXTRA_ID` ontbreekt nog in de ConfigMap, dus
  `/bazibo/activate` antwoordt 503 `off`. Aanzetten = die ene regel (zie het
  commentaar in `configmap.yaml`).
- `NETNL_BAZIBO_PUBLIC_KEY` in de ConfigMap: de pod start niet met een verkeerde key.
- `netnl-prune` krijgt ook `netnl-bridge` (optional): zodra het Extra-id in de
  ConfigMap staat zou `netnl-admin prune` anders weigeren te starten.

## 2026-11-05 — key backups: document_keys en OpenBao

### Wat & waarom
- Twee CronJobs: `wordsworth-keys-backup` (dump van `document_keys`) en
  `openbao-snapshot` (raft-snapshot met een token dat alleen snapshots mag lezen).
  Beide naar de SeaweedFS-bucket `wordsworth-key-backups` (replicatie 001), 30
  dagen bewaard. Dit is de deploy-voorwaarde van wordsworth `originals-ingest-switch`.
- Restore-test `scripts/key-backups/restore-test.sh`: op 2026-11-05 groen
  (sha256 ok, kolommen gelijk, KEK `wordsworth` v1 in de snapshot, unwrap MATCH).
  Runbook: `docusaurus/docs/runbooks/key-backups.md`.

## 2026-09-21 — wanderer naar v0.5.0 (vloot, x/n, regeluitleg)

### Wat & waarom
- Image naar `wanderer-exapp@sha256:f87bc893…` (core-v0.5.0). Domeinen zijn nu bij
  te houden als vloot per organisatie, het vlootscherm scoort `x/n` met de
  onbeantwoorde vragen apart, en de regelpagina legt een regel uit — inclusief de
  grenzen waarop hij beslist en één concrete handeling per falend oordeel.

## 2026-09-20 (6) — wanderer naar v0.4.0 (antwoord-eerst UI)

### Wat & waarom
- Image naar `wanderer-exapp@sha256:9f7448e3…` (core-v0.4.0). `/ui/` is nu een
  invoerveld plus recent beantwoorde domeinen; een scan geeft één Nederlandse zin
  (ja/nee/onbekend) die zegt wat het oordeel bepaalde, de pagina vult zich terwijl
  de scan loopt, en de onderbouwing staat één klik verder.
- Scannen mag voor ingelogde gebruikers; zonder authenticatie weigert die route en
  zegt de opstartregel dat. De instantie zit achter Keycloak, dus dat is gedekt.

## 2026-09-20 (5) — docs: de nodes hebben 1 vCPU, niet 4

### Wat & waarom
- Nagemeten: alle zes cluster-VM's rapporteren `capacity.cpu = 1`. De templates niet:
  die staan alle zes op 4 cores (via de Proxmox-API gecontroleerd). De oorzaak zat in
  `terraform/k8s-cluster/main.tf`: het `cpu`-blok stond er alleen voor `type = "host"`,
  maar de bpg-provider beheert zo'n blok in zijn geheel en vult voor `cores` zijn eigen
  default 1 in — die overschrijft wat uit de template kwam. `cores = 4` staat er nu bij.
- Runbook toegevoegd (`docs/how-to/32-node-cores-ophogen.md`): per VM draineren,
  `terraform apply -target` (die doet de stop/start), terugzetten — één tegelijk,
  workers eerst, control planes daarna, met een controle ertussen.
- Daarin staat ook welke lokale volumes per node stilliggen tijdens die herstart
  (`local-path` verhuist niet), zodat je weet wat een paar minuten weg is. Postgres
  draait met drie instances gespreid en doet een failover.
- Niets hoeft opnieuw geïnstalleerd te worden; geen manifest verandert.

## 2026-09-20 (4) — fix: CPU-verzoeken teruggebracht, want de habitat-workers pasten niet meer

### Wat & waarom
- Twee habitat-runs strandden zonder één regel uitvoer. Niet de build, maar de
  planner: `0/6 nodes are available: 3 Insufficient cpu`. De werknodes hebben
  **1 CPU** elk; een worker-Job vraagt 250m, en er was nog 69–190m vrij.
- De toevoegingen van vandaag (Keycloak 100m, de realm-sync-job 50m, wanderer 50m,
  oauth2-proxy 20m, vier tunnel-pods à 10m) vroegen samen ruim 200m terwijl ze
  nagenoeg niets doen: een cloudflared-connector en een inlogproxy staan te wachten.
  Verzoeken teruggebracht naar 40m / 20m / 25m / 10m / 5m. Limieten ongemoeid, dus
  een piek mag nog steeds.
- Dit is een pleister op een echte grens: drie werknodes van één core is krap voor
  een cluster dat OpenSearch, Ollama, OpenAnonymiser, Postgres én bouw-Jobs draait.
  Meer vCPU per node is Proxmox-werk en dus mensenwerk.

## 2026-09-20 (3) — fix: tailnet-UI's in de browser + realm in git

### Wat & waarom
- **Realm en client stonden niet in git.** De manifests wel, maar `westerweel` en de
  client `wanderer` waren met `kcadm` aangemaakt en leefden alleen in de database.
  Nu: `cluster-config/infra/keycloak/realm-westerweel.json` + `--import-realm`. Het
  clientgeheim staat als `${WANDERER_CLIENT_SECRET}` in het bestand en komt uit
  hetzelfde Secret dat Wanderer mount — de plaatshouder `$(env:…)` werkt NIET, die
  bleef letterlijk staan. Bewezen door het realm te verwijderen en de pod te
  herstarten: het realm kwam terug uit het bestand en het geheim was gelijk aan de env.
  Gebruikers staan bewust niet in het bestand: mensen zijn geen configuratie.
- **Twee echte fouten in de tailnet-ingang:**
  1. De Service `keycloak` selecteerde op `app: keycloak`, en de cloudflared-pods van
     de tunnel dragen datzelfde label. Twee derde van het verkeer kwam bij de tunnel
     uit in plaats van bij Keycloak — vandaar de wegvallende verbindingen. Nu selecteert
     hij ook op `component: server`. (Wanderer had dit al goed.)
  2. De tailnet-ingang was een LoadBalancer-Service op **http** poort 8080. Met curl
     werkt dat, in een browser niet: die probeert https en loopt vast. Beide apps
     hebben nu een Tailscale-**Ingress** met MagicDNS-certificaat.
- **Nagemeten:** `https://wanderer.tail8f7877.ts.net/healthz` 200 en `/ui/` 302 naar de
  login; `https://keycloak.tail8f7877.ts.net/admin/master/console/` 200 met geldig
  certificaat. Publiek: de volledige inlogketen met curl — `/ui/` → Keycloak-formulier
  → inloggen → terug op het Wanderer-dashboard met sessiecookie.
- NB: een Deployment-selector is onveranderlijk; de Keycloak-Deployment moest daarvoor
  één keer verwijderd en opnieuw aangemaakt worden.

## 2026-09-20 (2) — feat: Keycloak als identiteitsprovider (iam.westerweel.work)

### Wat & waarom
- Per app een htpasswd bijhouden werkt niet (Mark: "dit werkt irritant"). Wanderer
  heeft OIDC-login al ingebouwd; wat ontbrak was een provider. Nieuwe app `keycloak`
  (`cluster-config/infra/keycloak/`, ArgoCD sync-wave 5, vóór de apps die hem gebruiken).
- Database op de bestaande `homelab-pg`-cluster (Mark: "mag dezelfde cnpg"): een
  beheerde rol `keycloak` in `cluster.yaml` plus een declaratieve `Database`-CR.
- Publiek alleen wat nodig is om in te loggen: de tunnel laat `^/realms/`,
  `^/resources/` en `^/js/` door en verder niets. De beheerconsole (`/admin`) is
  tailnet-only (`keycloak.<tailnet>.ts.net:8080`) — een beheerconsole aan het open
  internet is precies de afhankelijkheid die Wanderer bij anderen aanwijst.
- Out-of-band secrets (nooit in git): `keycloak-db` (in cnpg-database én keycloak),
  `keycloak-admin`, `keycloak-tunnel`, `wanderer-oidc`.
- Realm `westerweel` met gebruiker `mark` en client `wanderer`
  (redirect `https://wanderer.westerweel.work/ui/oauth/callback`).
- Wanderer logt nu in via Keycloak (`config.yaml` → `oidc`-blok); de htpasswd is weg.
- Scanschema erbij (`schedules.yaml`): vier publieke doelen, elk wekelijks, passief.

## 2026-09-20 — wanderer naar v0.3.0 (accountability-dimensie)

### Wat & waarom
- `cluster-config/infra/wanderer/deployment.yaml`: image naar
  `wanderer-exapp@sha256:ffed0109…` (core-v0.3.0). Daarmee draait de publieke
  instantie de accountability-dimensie: zeven regels, Nederlandse antwoordlijst,
  reden-codes die "n.v.t." onderscheiden van "onbekend".

## 2026-09-19 — feat: Wanderer publiek op wanderer.westerweel.work

### Wat & waarom
- Nieuwe app `wanderer` (`cluster-config/infra/wanderer/`, `apps/infrastructure/wanderer.yaml`):
  Wanderer v0.2.0 (`wanderer-exapp@sha256:f1011d9c…`, de kale `wanderer serve`), SQLite op
  een PVC van 1Gi, database begint leeg (Mark). UI alleen-lezen achter htpasswd; het
  scanformulier staat uit.
- Publiek via Cloudflare Tunnel `wanderer` (`df0a8031…`, remotely-managed, aangemaakt via de
  API zoals wordsworth). De ingress-regel laat **alleen** `^/ui(/.*)?$` door, de rest krijgt
  404: de REST-API heeft geen authenticatie en mag nooit via de tunnel bereikbaar zijn.
  Tailnet-intern: `wanderer.<tailnet>.ts.net:8080` (volledige server incl. API).
- Redirect-regel bij Cloudflare (zone-ruleset `http_request_dynamic_redirect`, de eerste
  in die fase): `wanderer.westerweel.work/` → `/ui/` (302). Anders loopt wie de kale naam
  intypt dood op een 404.
- Nagemeten van buitenaf zonder sleutel: `/ui/` 401, `/healthz` `/scans` `POST /scans` 404,
  `/` 302 → `/ui/`; met wachtwoord `/ui/` 200 (dashboard).
- GeoIP: DB-IP Lite (CC BY 4.0) via een initContainer bij elke podstart; valt terug op de
  vorige maand. Lokaal nagemeten dat de databases passen: rijksoverheid.nl → apex in NL
  (Prolocation), mail NL (SSC-ICT Haaglanden), DNS BG/GB/NL, Akamai als US-hyperscaler.
- Out-of-band secrets (nooit in git): `wanderer-htpasswd` (key `htpasswd`) en
  `wanderer-tunnel` (key `TUNNEL_TOKEN`).

## 2026-09-17 (4) — feat: zoeken en onthullen in de console

### Wat & waarom
- `/console/search` over de bestaande index: score plus een fragment uit de **opgeslagen
  gepseudonimiseerde tekst**. Een fragment uit een brondocument ziet er hetzelfde uit en
  bewijst het tegenovergestelde. Een kapotte index meldt de fout in plaats van een lege
  lijst — "niets gevonden" en "de index ligt eruit" zijn voor een lezer niet te
  onderscheiden.
- Onthulpaneel per grant met schakelaars per PII-type, en het auditspoor eronder.
  Onthullen loopt over het bestaande `POST /documents/{id}/reveal` met het cookie van de
  bezoeker: dezelfde `authorize()`, dezelfde recipient-binding, hetzelfde auditrecord.
  Geen regel autorisatiecode in de console.
- Grants van iemand anders worden juist wél getoond: het scherm biedt ze aan, de deur
  weigert ze, en dat is de demonstratie dat de sleutels rolgebonden zijn.

### Nagemeten op de echte instantie
- Zoeken: `beslistermijn` → 7 treffers met scores (35.69 / 31.87 / 26.67) en fragmenten
  waarin de tokens zichtbaar zijn. Alle acht voorgestelde termen raken doel.
- Onthullen tegen de **échte OpenBao-sleutels**: grant op `console` voor PERSON+LOCATION,
  alleen LOCATION aangevinkt → `revealed_types: ['LOCATION']`, nul LOCATION-tokens over,
  zes andere tokens blijven staan. Het auditspoor toont de onthulling met beller en grant.

### Defect gevonden door te kijken na de uitrol
Het paneel toonde zeven grants, waarvan zes ingetrokken testgrants uit augustus die de
enige werkende onder zich begroeven. Nu staan alleen actieve in de lijst en komt het
aantal ingetrokkene als getal in de kop ("1 actief · 6 ingetrokken") — want "intrekbaar"
is de helft van de claim en een scherm dat er geen spoor van laat zien, laat die helft
stil vallen.

### Let op
Er staat nu één actieve demo-grant (recipient `console`, PERSON+LOCATION, één document),
uitgegeven om de knop te kunnen indrukken. Intrekken kan met één aanroep.

### Bestanden
- `cluster-config/infra/wordsworth/init-job.yaml`, `api.yaml` — sha's naar 7a70e60 en 3fa76ff.

## 2026-09-17 (3) — feat: console met het ontwerp van de publieke demo

### Wat & waarom
- De console zag eruit als een testpagina terwijl er al een ontwerp bestond voor precies
  dat gesprek (`MWest2020/wordsworth-demo`). Palet, families en componenten overgenomen,
  niet nagemaakt — twee uiterlijken voor één verhaal laat het werkende ding er minder af
  uitzien dan de illustratie ervan.
- **Lettertypen zelf gehost** uit `/console/static`: negen latijnse faces, 224 KB, met hun
  OFL-1.1-licenties ernaast. De demo haalt ze bij Google; dit is het scherm waar mensen in
  de netwerkinspector kijken, en dan weerlegt Google Fonts het soevereiniteitsverhaal ter
  plekke.
- De statische map is auth-vrij als **subtree** — de inlogpagina is dat ook, en een
  inlogscherm zonder zijn letters is een kapotte deur. `/console/staticky` blijft 401.

### Nagemeten over wordsworth.westerweel.work
- Loginpagina 200, `fonts.css` 200 **zonder sleutel**, het eerste woff2 waar die CSS naar
  wijst 200 met magic bytes `wOF2`.
- Ingelogd: console 200, geen `fonts.googleapis` in de uitvoer, 1282 type-pills op de lijst.

### Bestanden
- `cluster-config/infra/wordsworth/init-job.yaml`, `api.yaml` — sha naar 9a3050c.

## 2026-09-17 (2) — feat: publieke demo-console via Cloudflare Tunnel

### Wat & waarom
- `https://wordsworth.westerweel.work` → tunnel `wordsworth` (87fa0277…) → Service
  `wordsworth-api:8000`. Naast de Tailscale-ingress, niet in plaats daarvan.
- Reden om publiek te gaan (Mark): de Woo-corpora hierin zijn al gepubliceerde
  informatie en dit is de demo-opstelling; wie met gevoelige data werkt installeert
  wordsworth zelf. De api-key-auth blijft staan, dus anoniem openen kan niet.
- Instellingen overgenomen van netnl's tunnel, niet opnieuw bedacht: twee replica's,
  `--protocol http2`, DNS over TCP, ndots 2. Die kwamen daar uit echte storingen.
- Tunnel, ingress-regel en CNAME aangemaakt via de Cloudflare-API met het token uit
  `~/.config/cloudflare/pages.env` (README noemde dat "alleen Pages" — dat klopt niet
  meer, het token kan ook zones, DNS en tunnels). Run-token alleen in het out-of-band
  Secret `wordsworth-tunnel`, nooit in git.

### Nagemeten
- 12 van 12 requests 200 op `/console/login` via het publieke A-record.
- Browser op `/`, `/console` en een onbekend pad → 303 naar de inlogpagina;
  api-client op `/console` → 401 JSON.
- Hele stroom: verkeerde sleutel 401, goede sleutel 303 → console 200 met 200
  documenten, documentpagina 200 met 485 gemarkeerde tokens, combinatiepagina 200.

### Valkuil die tijd kostte
Vanaf agent-lxc leek de tunnel flakey: 2 van 20 requests gelukt. Oorzaak lag aan deze
kant — de lokale resolver gaf voor deze verse naam alleen AAAA terug en de LXC heeft
geen IPv6-route. Via `1.1.1.1` kwamen de A-records wél. Meet zo'n "flakiness" dus
eerst met `curl -v`: "Network is unreachable" is een ander verhaal dan een timeout.

### Bestanden
- `cluster-config/infra/wordsworth/tunnel.yaml` (nieuw), `kustomization.yaml`.

## 2026-09-17 — deploy: wordsworth naar c3e6b8b (reveal-binding, pseudoniemen per document, console)

### Wat & waarom
- Het draaiende image was van 15 september en miste vier gemergede changes. Uitgerold in
  **drie stappen**, want de volgorde is hier niet vrij:
  1. **init-job** apart gebumpt → `document_pseudonyms` en `declared_combinations` aangelegd.
  2. **Backfill** als eenmalige pod op het nieuwe image: 49.408 pseudoniemen over 751
     documenten geregistreerd, herkomst `backfilled`.
  3. **api** gebumpt.
  Andersom was `reveal` fail-closed geweest op alle 770 bestaande teksten — veilig, maar
  een storing die niemand had hoeven hebben.
- De backfill draaide eerst `--dry-run` (zelfde getal) voordat hij echt liep.

### Nagemeten in het cluster
- `/console` zonder sleutel 401, met foute sleutel 401, loginpagina 200, met sleutel 200
  en 200 documenten in de lijst.
- Reveal-binding: alle vier de actieve grants geven **niets** aan caller `cli` en hun
  volledige typeset aan hun eigen recipient.
- Pseudoniemen per document: de 135 tokens van document A delen er **nul** met document B.

### Let op
- De vier actieve grants staan op `pilot-verify`, `smoke` en `online-accept`. Geen daarvan
  is een callerlabel (`cli`, `console`, `test`), dus geen van die vier kan nog iets
  onthullen. Het zijn demo-grants van augustus, van vóór de binding. Ze staan er nog en
  doen niets — intrekken of opnieuw uitgeven is een keuze, geen noodzaak.

### Bestanden
- `cluster-config/infra/wordsworth/init-job.yaml`, `api.yaml` — sha gebumpt.

## 2026-09-04 — feat: graceful-shutdown tweefasig en parallel (UPS-voorbereiding)

### Wat & waarom
- `graceful-shutdown.sh` deed de vier Proxmox-hosts **serieel**: per host tot ~4,5 minuut
  (120 s `qm shutdown` + 30×5 s pollen), dus worst case ~18 minuten. Dat haalt een UPS bij
  vollast niet. Nu **parallel**: de totaaltijd is die van de langzaamste host, ~1-4 minuten.
- Nieuw **tweefasig**, wegens quorum: eerst alle gasten op álle hosts omlaag (cluster nog
  quorate), pas daarna de hosts halten. In de oude opzet blokkeerde `qm shutdown` op de
  laatste px-node met "cluster not ready - no quorum?" zodra de andere twee al gehalt waren
  — precies wanneer die node zijn eigen VM's nog moest opruimen.
- `HOMELAB_SELF`: draait het script óp een van de hosts (de toekomstige UPS-master), dan
  doet die host fase 1 lokaal zonder ssh naar zichzelf en blijft hij in fase 2 en 3 buiten
  schot. Nodig omdat de master de rest moet kunnen afmaken en zelf in de lucht blijft.
- `--dry-run` en `--phase1-only` om te oefenen en om fase 1 te meten zonder de homelab plat
  te leggen. Een flock voorkomt dubbel draaien (apcupsd vuurt `onbattery` herhaald af).
- Alle limieten env-tunable in plaats van hardcoded. Het lockpad valt terug op `$TMPDIR`
  als `/var/lock` niet schrijfbaar is, zodat een handmatige run als gewone gebruiker werkt.

### Bestanden
- `scripts/graceful-shutdown.sh` — herschreven (parallel, tweefasig, vlaggen, flock).
- `docusaurus/docs/runbooks/index.md` — § Homelab gracefully afsluiten bijgewerkt met de
  fasetabel, de quorum-reden, de vlaggen en de mastermodus.

### Getest
- shellcheck clean, `shfmt -i 2 -ci` clean.
- Dry-run tegen alle vier hosts: ~2 s, alle acht gasten gevonden — VM 109 + CT 210 op
  proxmox-laptop, VM's 110+113 op px-01, 111+114 op px-02, 112+115 op px-03.
- Mastermodus dry-run met `HOMELAB_SELF`: fase 1 lokaal, host overgeslagen in fase 2 en 3.
- **Echte afsluiting uitgevoerd op 2026-09-04 13:43Z** (voor het plaatsen van een UPS), en
  daarmee de fase-1-duur gemeten:

  | Onderdeel | Duur |
  |---|---|
  | fase 1 px-03 / px-02 / px-01 | 9 s / 13 s / 19 s |
  | fase 1 proxmox-laptop (VM 109 + CT 210) | 41 s |
  | **fase 1 totaal** (= langzaamste host) | **41 s** |
  | fase 2 + 3 | 15 s |
  | **totaal** | **56 s** |

  Serieel zou dit ~82 s zijn geweest in het gunstige geval en tot ~18 min in het slechte.
  56 s betekent dat zelfs bij vollast (~235 W, dus 5-8 min runtime op een 700 VA-klasse
  Back-UPS) maar een zesde van de marge nodig is. De apcupsd-trigger kan dus ruim staan
  (`MINUTES 8`) in plaats van bij de eerste dip alles plat te leggen.

### Context
Voorbereiding op een UPS met automatische afsluiting. De UPS-master wordt `proxmox-laptop`
zodra die een werkende accu heeft (`6-87-NJ50S-41D00`, 14,6 V / 2750 mAh / 41 Wh — bevestigd
via `charge_full_design` en `voltage_min_design` op die host); het huidige pack enumereert
wel maar valt daarna van de bus af. Een Raspberry Pi is de terugvaloptie. Een px-node kan
het niet zijn: die verliest quorum terwijl hij zichzelf nog moet opruimen.
## 2026-08-27 — buzz-relay: SeaweedFS i.p.v. MinIO

- Gesanctioneerde afwijking van de vendored compose (block/buzz @4baccd53):
  minio/minio-init → seaweedfs/seaweedfs-init, BUZZ_S3_ENDPOINT → seaweedfs:8333,
  zelfde BUZZ_S3_*-secrets. Data gemigreerd (21 obj, 0 diff), relay healthy,
  minio-volume geback-upt en verwijderd. De cpu-type=host-uitzondering
  (2026-07-06, MinIO glibc) kan bij een volgende VM-herstart terug naar default.
  Zie openspec/changes/archive/2026-08-27-buzz-relay-minio-seaweedfs.

## 2026-08-27 — cluster-MinIO verwijderd (SeaweedFS ervoor in de plaats)

- MinIO OSS is gearchiveerd (2026-04-25); wordsworth gemigreerd naar SeaweedFS
  (414 objecten, checksum-gelijk, e2e-geverifieerd), nextcloud-bucket was leeg
  (nextcloud-platform nooit ge-applied). Application, namespace en PVC weg;
  manifests uit Git. buzz-relay's eigen MinIO (VM, compose) is een aparte
  follow-up. Zie openspec/changes/archive/2026-08-27-remove-cluster-minio.

## 2026-08-22 — feat: buzz-relay VM (boomhuis-communicatielaag, vm 109/.60)

### Wat & waarom
- Nieuwe stack `buzz-relay`: zelf-gehoste block/buzz-relay (Nostr) als
  communicatielaag voor het agent-ecosysteem — spec en fasering leven in
  `MWest2020/boomhuis` (OpenSpec change `add-relay`). Tailnet-only: geen
  publieke DNS/TLS, transport-encryptie via Tailscale; closed relay mode.
- Nieuwe template **9002** `ubuntu-24.04-large` (4c/8GB/50.5GB) via de
  Proxmox-API met de terraform-token (root-SSH op de laptop-hypervisor is
  vanaf jumpy/agent-lxc niet toegestaan; API-route heeft dezelfde perms).
  9001 was al bezet door `k8s-cp-template`.
- Image gepind: `ghcr.io/block/buzz:sha-4baccd5`
  (= digest `sha256:ba442140f37d…`, main van 2026-08-22).

### Bestanden
- `terraform/buzz-relay/{main.tf,variables.tf,versions.tf}` — nginx-lab-stijl,
  clone van 9002, vm 109, .60; auth via provider-native `PROXMOX_VE_API_TOKEN`
  uit `.env` (geen `TF_VAR_`, die staat niet in jumpy's `.env`).
- `docker/buzz-relay/docker-compose.yml` — vendored verbatim van upstream
  `deploy/compose/compose.yml` @ 4baccd53 (relay+postgres17+redis7+minio).
- `docker/buzz-relay/env.example` — gepind image, ws:// zonder publiek domein,
  CHANGE_ME-placeholders; echte `.env` alleen op de host (0600).
- `ansible/playbooks/deploy-buzz-relay.yml` — kopie openwoo-acc-patroon zonder
  certbot/nginx; weigert start zolang `.env` CHANGE_ME bevat.
- `ansible/inventory/buzz-relay-hosts.yml`; `group_vars/hypervisors.yml` +
  `.60/32`-route.

### Uitrol
- Terraform apply vanaf jumpy (state daar), ansible-deploy, `.env` gevuld
  on-host. Route-advertise (`configure-tailscale-routes.yml`) moet vanaf een
  host met root-toegang op de hypervisor (alma) + eenmalige console-approval.

## 2026-07-06 — feat: CPU-type "host" voor K8s-VM's (AVX2)

### Wat & waarom
- K8s-VM's draaien op het qm-default CPU-model (x86-64-v2-AES), dat **geen AVX2**
  doorgeeft. `cpu { type = "host" }` geeft de gast alle vlaggen van de i7-6700T.
  Veilig omdat de drie px-hosts identiek zijn en er geen live-migratie is (local-lvm).
- Bewuste, gedocumenteerde uitzondering op de no-post-clone-overrides-regel
  (feedback_template_per_size): cpu-*type* is een instructieset-vlag, geen
  hardware-shape. Templates krijgen `--cpu host` zodat toekomstige clones 'm al hebben.

### Bestanden
- `terraform/k8s-cluster/main.tf` — `cpu { type = "host" }` in de VM-resource + comment.
- `ansible/playbooks/build-k8s-templates.yml` — `--cpu host` op CP- en worker-template.

### Uitrol (op jumpy, nog te doen)
- `git pull`, dan `terraform plan` in `terraform/k8s-cluster/` — verwacht 6× update in-place.
- Eerst `apply -target='proxmox_virtual_environment_vm.vm["node-01"]'` (bpg-historie).
- Pakt pas na **volledige stop/start** per VM: workers eerst drainen, CP's één voor
  één i.v.m. etcd-quorum. Verifieer met `grep avx2 /proc/cpuinfo` in de gast.

## 2026-06-26 — feat: CloudNativePG-database via GitOps (cnpg-database)

### Wat & waarom
- Nieuwe homelab-capability: een **HA PostgreSQL via CloudNativePG**, volledig declaratief
  via ArgoCD. Staat LOS van nextcloud-base / nextcloud-pg. ESO bewust uit scope (CNPG
  genereert/owned zelf het credential-secret → geen handmatige secret, geen plaintext in Git).
- Aanleiding: op de herbouwde 3-node-cluster ontbrak de keten — ArgoCD managet live 0 apps
  (root-app niet toegepast, GitOps-roadmap stap 7 ⏳), geen StorageClass, geen CNPG-operator.
  Zonder die voorwaarden wordt een Cluster-CR nooit Healthy.

### Bestanden
- `apps/infrastructure/cnpg-operator.yaml` — ArgoCD Application, helm `cloudnative-pg`
  0.28.3 (=appVersion 1.29.1), ns `cnpg-system`, sync-wave 2.
- `apps/infrastructure/cnpg-database.yaml` — ArgoCD Application, sync-wave 4 (ná operator),
  ns `cnpg-database`, `SkipDryRunOnMissingResource` + retry tegen de CRD-race.
- `cluster-config/infra/cnpg-database/{cluster.yaml,kustomization.yaml}` — Cluster `homelab-pg`,
  3 instances, PG17 digest-gepind, 30Gi op `local-path` (interim; doel 100Gi na disk-groei,
  zie aparte change worker-disk-grow), podAntiAffinity op
  `kubernetes.io/hostname` (nodes hebben geen zone-labels → zone-affinity ware no-op), preferred.
- OpenSpec-change: `../openspec/changes/cnpg-database/` (proposal/design/specs/tasks, validate groen).

### Geverifieerd
- Cluster-state read-only via **jumpy**: geen CNPG-CRDs, geen StorageClass, argo 0 apps,
  nodes zonder zone-labels (vandaar hostname-topologie).
- Upstream-pins gecheckt: CNPG-operator v1.29.1 = laatste stable (v1.30.0 nog RC); PG17-image
  digest uit de officiële `ClusterImageCatalog-bookworm`.
- `kubectl kustomize` op cnpg-database bouwt; Application-YAML valide.

### Nog te doen (uitrol)
- Bootstrap vanaf jumpy: `kubectl apply -f apps/root-app.yaml`, daarna ArgoCD self-drive
  (local-path default-SC → operator → cluster). Open punten (namespace-naam, PVC-grootte,
  required-vs-preferred) staan in de openspec design.md.

## 2026-06-23 — CORRECTIE: geen herinstall, cluster was altijd al gezond + HA (15d)

### Wat ik fout had
- De diagnose "nodes opnieuw geïnstalleerd / cluster leeg" was ONJUIST. Read-only
  check toonde een **draaiend HA-cluster, 15 dagen oud**: 6 nodes Ready (3 CP + 3
  worker), k8s v1.36.1, 3× stacked etcd, kube-vip VIP .201, Cilium + Hubble, en een
  platform-stack (argocd, cert-manager, metallb, gateway-system). Geen PV/PVC.
- De "dubbele hostnames" waren een artefact van stale ssh-aliassen (oude 3-node
  mapping) die naar de VIP .201 + verkeerde IP's wezen — de OS-hostnames waren nooit
  kapot. De `gongoeloe`-vs-`ubuntu` en known_hosts-symptomen waren puur config-drift
  aan workstation/jumpy-kant.

### Daadwerkelijk gedaan vandaag (en effect)
- `configure-passwordless-sudo.yml` + `prepare-nodes.yml` draaiden tegen het LIVE
  cluster. Geverifieerd ONSCHADELIJK: kube-packages (kubeadm/kubectl/kubelet) staan
  op `apt-mark hold` → dist-upgrade raakte ze niet; geen reboot-required; geen verse
  pod-restarts (restarts dateren 11–14d). prepare-nodes was effectief idempotent want
  dit cluster is met diezelfde playbooks gebouwd.

### Conclusie
- Geen rebuild nodig/gewenst — het cluster is gezond. Het oorspronkelijke probleem
  (SSH-toegang) is opgelost via de config-fixes; zie entry 2026-06-22.

## 2026-06-22 — fix: SSH-toegang nodes (config-drift, GEEN herinstall — zie correctie 06-23)

### Symptoom
- Vanaf jumpy: `ssh worker-02` → `Received disconnect ... Too many authentication
  failures`. Vanaf alma: stale host keys (`REMOTE HOST IDENTIFICATION HAS CHANGED`)
  en op de `-lan`-aliassen dezelfde "too many auth failures".

### Diagnose (drie gestapelde oorzaken, geen ervan was "SSH stuk")
1. **User-drift.** Configs/inventory logden in als `gongoeloe`, maar cloud-init zet
   by-design de **`ubuntu`**-user (`terraform/k8s-cluster/main.tf` → `user_account
   { username = "ubuntu" }`). `gongoeloe` wordt nergens aangemaakt — oude template
   gebruikte 'm vermoedelijk; huidige niet.
2. **"Too many authentication failures".** Doorgestuurde alma-agent heeft 24 keys.
   Zonder `IdentitiesOnly yes` blaast ssh ze allemaal → server kapt af na
   `MaxAuthTries` (6). Op jumpy ontbrak `IdentitiesOnly` op de node-blocks; op alma
   ontbrak 't op de `-lan`-aliassen (die erfden de gedeelde block niet, want
   first-match-wins matcht op alias-token, niet op resolved IP).
3. **Herinstall-bijwerking.** Nieuwe host keys (known_hosts stale) en tailscale
   /32-routes nog niet geadverteerd → 100.x-IP's timen out; LAN (192.168.178.x) werkt.

### Gewijzigd
- **`ansible/inventory/hosts.yml`** — `ansible_user: gongoeloe` → `ubuntu`.
- Buiten de repo (workstation): `~/.ssh/config` op alma (User → ubuntu; `-lan`-aliassen
  toegevoegd aan de gedeelde block zodat ze `IdentitiesOnly` erven) en op jumpy
  (`IdentitiesOnly yes` + `IdentityFile` per node-block, User → ubuntu; backup
  `~/.ssh/config.bak.20260622`). Stale host keys opgeruimd op beide.

### Geverifieerd
- alma → `{cp-01,worker-01,worker-02}-lan` en jumpy → `{cp-01,worker-01,worker-02}`
  loggen weer in als `ubuntu`. Geen "too many auth failures" meer.
- ⚠️ Hostnames nog niet uniek/geprovisioned: .201+.202 heten beide `cp-01`, .203 =
  `cp-02`. Tailscale-routes (100.x) liggen plat. Volgende stap = ansible-run
  (`configure-tailscale-routes.yml` e.a.) + hostnames zetten.

## 2026-06-14 — CrowdSec Fase B klaargezet: K8s helm-values (nog niet uitgerold)

### Context
- Fase B = CrowdSec op het K8s-cluster. **Klaargezet, niet gedeployed.** Volledig
  plan + beslissingen: `~/Homelab/learning/crowdsec.md`.
- **Logbron beslist:** container-logs via de agent-DaemonSet (gedocumenteerde
  CrowdSec-K8s-modus, future-proof voor een toekomstige Nextcloud). Bewust niet
  Cilium-Envoy-stdout (Cilium levert L7 via gRPC→Hubble) of Hubble (geen native
  consumer).
- Fase A (proxy-VM) draait al en is geënrolld in de CrowdSec Console; CAPI
  signal-sharing staat default aan.

### Added
- **`kubernetes/infrastructure/crowdsec/values.yaml`** — Helm-values, engine +
  chart gepind (chart **0.24.0** → engine **v1.7.8**, geverifieerd via
  `helm show chart`). LAPI als Deployment (PVC's), agent als DaemonSet,
  collections `base-http-scenarios` + `nextcloud` via env. `agent.acquisition`
  **dormant** (`[]`) tot er een web-app landt.
- **`kubernetes/infrastructure/crowdsec/README.md`** — install (helm), verify,
  Console-enroll (`--quick`, geen key in Git), acquisition-aanzetten-later.
  Volgt de cert-manager-conventie (per component map met values + README).

### Why / supply chain
- Chart 0.24.0 (2026-05-12) + engine v1.7.8 (2026-05-11) upstream-geverifieerd,
  ruim buiten de 7-daagse cooldown.
- Geen ArgoCD Application: app-of-apps (GitOps-stap 7) is nog niet ingericht;
  install nu via `helm upgrade --install -f values.yaml` (bootstrap-conventie).

### Deploy (wanneer gewenst)
```
helm repo add crowdsec https://crowdsecurity.github.io/helm-charts
helm repo update crowdsec
helm upgrade --install crowdsec crowdsec/crowdsec -n crowdsec --create-namespace \
  --version 0.24.0 -f kubernetes/infrastructure/crowdsec/values.yaml
```

## 2026-06-22 — CrowdSec Fase A.2: Caddy L7-bouncer (enforcement) op de proxy

### Context
- Vervolg op A.1 (detection-only). De engine genereert al alerts/decisions;
  **A.2 voegt de bouncer toe die die decisions afdwingt** op de proxy-VM (.50).
  Een gebande IP krijgt nu **403** in plaats van te worden doorgelaten.
- **Bouncer-keuze: de Caddy-L7-plugin**, niet `cs-firewall-bouncer`. De plugin
  blokkeert in Caddy zelf (nette 403 per vhost, in de request-flow waar ook de
  TLS-terminatie en logging zitten) zonder iptables-manipulatie op de host — dat
  past op de Caddy-native architectuur en is auditbaarder dan een firewall-laag
  die los van de proxy leeft.

### Added
- **`docker/proxy/Dockerfile`** — custom Caddy-image `homelab/caddy-crowdsec:2.11.4`
  via `xcaddy`, met `github.com/hslatman/caddy-crowdsec-bouncer/http@v0.13.1`.
  Vervangt stock `caddy:2-alpine` (die mist de bouncer-module). **Alles gepind**
  (Caddy 2.11.4 = de draaiende versie; bouncer v0.13.1) — geen floating tags.
- **`crowdsec-lapi` Docker-netwerk** (extern, buiten compose aangemaakt door de
  playbooks) — gedeeld door de crowdsec- en proxy-stack zodat de Caddy-bouncer de
  LAPI op `http://crowdsec:8080` bereikt.
- **Bouncer-registratie** in `deploy-crowdsec-proxy.yml`: genereert eenmalig een
  API-key, bewaart 'm in `/opt/proxy/.env` (single source of truth, buiten git)
  en registreert `caddy-bouncer` op de LAPI (`cscli bouncers add`). Idempotent.

### Changed
- **`ansible/templates/Caddyfile.j2`** — global `order crowdsec first` +
  `crowdsec`-block (api_url/api_key/ticker 15s); het `(secured)`-snippet krijgt de
  `crowdsec`-handler naast de access-log, zodat elke vhost identiek beschermd is.
- **`docker/proxy/docker-compose.yml`** — Caddy bouwt nu de custom image, leest
  `CROWDSEC_API_KEY` uit `/opt/proxy/.env` en hangt aan het `crowdsec-lapi`-net.
- **`docker/crowdsec/docker-compose.yml`** — engine ook aan `crowdsec-lapi`,
  `GID=1000` voor de LAPI-socket. `deploy-crowdsec-proxy.yml` recreatet de engine
  (kort detectiegat van seconden) en wacht op `cscli lapi status` healthy.

### Why / supply chain
- Bouncer v0.13.1 + Caddy 2.11.4 upstream-geverifieerd, ruim buiten de cooldown.
- LAPI-uitval legt Caddy **niet** plat (geen hard-fail op de bouncer) — een
  storing in CrowdSec mag de publieke proxy niet meeslepen.

### Verificatie (end-to-end bewezen, live)
- `cscli decisions add --ip <bron-IP> --duration 2m` → request geeft **403**;
  decision verwijderd → weer **302**. Bouncer pullt elke 15s.
- ⚠️ De bron-IP die Caddy ziet is nu de bridge-gateway `172.20.0.1` (RFC1918).
  **Vóór go-live nog te doen:** `trusted_proxies` + XFF (of `userland-proxy:false`)
  zodat CrowdSec de échte client-IP ziet i.p.v. alles weg te whitelisten. Ook nog
  open: community-blocklist (CAPI) inschakelen. Fase B (K8s ext_authz) volgt later.

### Deploy
```
# 1. Engine recreate + crowdsec-lapi-net + bouncer registreren (zet /opt/proxy/.env)
ansible-playbook -i inventory/proxmox-hosts.yml playbooks/deploy-crowdsec-proxy.yml
# 2. Custom Caddy-image bouwen + proxy omwisselen (~1-2s blip)
ansible-playbook -i inventory/proxmox-hosts.yml playbooks/deploy-proxy.yml
# 3. Verifieer enforcement
ssh 192.168.178.50 'docker exec crowdsec cscli bouncers list'   # caddy-bouncer Valid
```

## 2026-06-13 — CrowdSec Fase A.1: detection-only engine op de Caddy-proxy

### Context
- CrowdSec (collaboratieve fail2ban-opvolger) op de twee publieke surfaces,
  gefaseerd. Fase A = VM-proxy (.50, Caddy). Dit is **A.1: detection-only** —
  de engine parst Caddy-access-logs, er is **géén bouncer**, dus niets wordt
  geblokkeerd. (Bouncer/enforcement volgde in A.2 — zie de entry bovenaan + de
  runbooks/beslissingen-docs.)
- ext_authz voor fase B (K8s) is los geverifieerd: Cilium **v1.19.4** +
  `CiliumEnvoyConfig`-CRD aanwezig, `cilium-envoy` als losse DaemonSet →
  haalbaar. Fase B volgt later.

### Added
- **`docker/crowdsec/docker-compose.yml`** — CrowdSec-engine **v1.7.8**, leest
  `/var/log/caddy/access.log` (ro), collections `caddy` + `nextcloud` +
  `base-http-scenarios`. Bewust **geen docker.sock** (gedeeld logbestand is
  auditbaarder dan socket-toegang).
- **`docker/crowdsec/acquis.yaml`** — acquisition `type: caddy` op het access-log.
- **`ansible/playbooks/deploy-crowdsec-proxy.yml`** — rolt de stack uit op
  `hosts: proxy` (stijl van `deploy-proxy.yml`); maakt `/var/log/caddy` +
  `/opt/crowdsec`. **Post-deploy health-check** (`cscli lapi status`, 12×5s
  retry) faalt de deploy hard als de engine niet gezond opkomt; toont daarna
  `cscli metrics`.

### Changed
- **`ansible/templates/Caddyfile.j2`** — `(accesslog)`-snippet + `import
  accesslog` in elk site-block → JSON-access-log naar `/var/log/caddy/access.log`
  (roll 20MiB×5). **Vereist `deploy-proxy.yml` opnieuw draaien** vóór de
  crowdsec-deploy.
- **`docker/proxy/docker-compose.yml`** — Caddy-service krijgt host-bind-mount
  `/var/log/caddy` (gedeeld met de crowdsec-stack).

### Why / supply chain
- Engine **v1.7.8** (2026-05-11) + chart-pin **0.24.0** (fase B) upstream-
  geverifieerd (`gh release list`), ruim buiten de 7-daagse cooldown.
- Detection-only first: bouncer-keuze (`cs-firewall-bouncer` vs. Caddy-L7-plugin)
  en community-blocklist-deelname zijn bewust uitgesteld tot **A.2**.

### Deploy
```
# 1. Caddy mét access-logging herdeployen (prerequisite)
ansible-playbook -i inventory/proxmox-hosts.yml playbooks/deploy-proxy.yml
# 2. CrowdSec-engine erbij
ansible-playbook -i inventory/proxmox-hosts.yml playbooks/deploy-crowdsec-proxy.yml
# 3. Verifieer (detection-only — alerts, geen blocks)
ssh 192.168.178.50 'docker exec crowdsec cscli metrics'
ssh 192.168.178.50 'docker exec crowdsec cscli alerts list'
```

## 2026-06-11 — Fix: hubble-relay i/o timeout (UFW dropte pod→host:4244)

### Fixed
- **`ansible/playbooks/prepare-nodes.yml`** — UFW liet alleen `192.168.178.0/24` toe. De
  `hubble-peer`-service heeft **host-network** backends (cilium-agents op `:4244`); een pod
  (hubble-relay, `10.200.x`) die via de ClusterIP daarheen ging arriveerde met pod-IP op de
  host-INPUT-chain → UFW dropte 'm → `dial tcp 10.32.0.250:443: i/o timeout`, relay in CrashLoop.
  Regel toegevoegd: `ufw allow from 10.200.0.0/16` (pod-CIDR → host). Live toegepast op alle
  6 nodes (.202-.207) én in de playbook gezet. Relay daarna `1/1 Ready` binnen ~20s.

## 2026-06-07 — proxmox-migration Fase 1+2: 3-node Proxmox-cluster + HA-K8s-bootstrap

### Context
- Fase 1 (USB): 3 baremetal nodes gewipet → **Proxmox VE 8.4**, hostnames px-01/02/03 (.11/.12/.13), `pvecm` → **3-node cluster (quorate, geen QDevice)**. Tailscale per host. Per-host template-reeksen (VMID's zijn cluster-breed uniek): px-01 9000/01/02, px-02 9010/11/12, px-03 9020/21/22.
- Fase 2: terraform rolt **6 VM's** uit (3 CP .202-.204 + 3 worker .205-.207), daarna HA-bootstrap.

### Added
- **`scripts/bootstrap-proxmox-token.sh`** — terraform API-token + rol `TerraformProv` op een cluster (idempotent, secret 1x geprint).
- **`ansible/playbooks/build-k8s-templates.yml`** — bouwt 9000/CP/worker-templates per host (`tmpl_base` host-var; VMID's cluster-breed uniek + local-lvm kan niet cross-node clonen).
- **`ansible/playbooks/bootstrap-ssh-key.yml`** — jumpy-key uitrollen via `--ask-pass` (kip-ei), daarna key-based.
- **`ansible/inventory/group_vars/proxmox_cluster.yml`** + route-advertising voor .201-.207 (kube-vip VIP + VM's) incl. IP-forwarding.
- **kube-vip HA-bootstrap** in `kubeadm-bootstrap.yml`: kube-vip v1.2.0 static pod (VIP .201, ARP, leaderElection) + `kubeadm init --upload-certs` op de eerste CP + control-plane-joins + worker-joins.

### Changed
- **`ansible/files/kubeadm-config.yaml`** → **v1beta4** (K8s 1.36), controlPlaneEndpoint .201, cgroupDriver systemd via KubeletConfiguration.
- **`ansible/inventory/hosts.yml.example`** → 6-VM HA-layout (control_plane 3 + workers 3, user ubuntu).
- **`ansible/inventory/hypervisors.yml`** → `proxmox_cluster`-groep (Tailscale-IP's, `tmpl_base`, IdentitiesOnly=yes).
- **`terraform/k8s-cluster/`** → endpoint px-01, 6 VM's met per-node `template_vm_id`; tfvars.example zonder comment-toggle.

### Why / supply chain
- kube-vip **v1.2.0** (2026-05-28) upstream-geverifieerd, buiten 7-daagse cooldown. bpg blijft `~> 0.106.0`.
- Per-host template-reeksen: VMID's zijn cluster-breed uniek (`reference_proxmox_cluster_vmid`).

### Verify (vanaf jumpy)
```bash
cd ansible
ansible-playbook -i inventory/hosts.yml playbooks/prepare-nodes.yml
ansible-playbook -i inventory/hosts.yml playbooks/kubeadm-install-packages.yml
ansible-playbook -i inventory/hosts.yml playbooks/kubeadm-bootstrap.yml
ssh ubuntu@192.168.178.202 'kubectl get nodes'   # 6 nodes, 3 control-plane
```

## 2026-06-05 — proxmox-migration Fase 0: K8s-pin → 1.36.1 + Terraform `k8s-cluster`-module

### Context
- Greenfield-rebuild van het baremetal K8s-cluster (1.29) naar **VM's op een 3-node Proxmox-cluster** (Optie A: de 3 baremetal nodes vormen het cluster, laptop blijft standalone; oneven quorum, geen QDevice). Doel-topologie: **3 control-plane (HA) + 3 workers** op K8s **1.36.1**, control-plane-endpoint als **VIP .201 (kube-vip)** zodat jumpy's kubeconfig ongewijzigd blijft. Volledig plan: `openspec/changes/proxmox-migration/`.
- Deze entry = **Fase 0** (geen risico): versie-bump + Terraform-module scaffolden, te valideren op de standalone laptop vóór er baremetal wordt gewipet.

### Changed
- **`ansible/group_vars/k8s_cluster.yml`** — `k8s_version` 1.29 → **1.36**. `k8s_apt_repo`/`k8s_apt_repo_key_url` nu **afgeleid van `k8s_version`** (`v{{ k8s_version }}`) → één plek om te bumpen. De v1.36-repo serveert momenteel patch 1.36.1 (latest, 2026-05-12).
- **`ansible/playbooks/kubeadm-install-packages.yml`** — de play-level override-vars (`v1.31`-key + `v1.29`-repo) verwijderd; het playbook erft nu de repo/key uit group_vars. Dit was de bron van de versie-drift (key v1.31 vs repo v1.29).

### Added
- **`terraform/k8s-cluster/`** — nieuwe module (`bpg/proxmox ~> 0.106`), data-driven via `var.vms` (per VM `vm_id`/`node_name`/`ip`/`template_vm_id`/`role`). **Template-per-shape, géén post-clone hardware-overrides** (conform `feedback_template_per_size`: bpg hangt op cpu/memory/disk-overrides na clone — bevestigd op 0.69 én 0.106). Hardware komt uit templates 9001 (CP 4c/8GB/50GB) + 9002 (worker 4c/16GB/50GB), te bouwen met qm. Module = clone + network + cloud-init + agent, anti-affinity via `node_name`. **Veilige lege default** (`vms = {}` → apply doet niets tot opt-in via tfvars). `terraform.tfvars.example`: qm-template-recept + Fase-0 wegwerp-test-VM op de laptop + (commented) Fase-2 6-VM-layout (VMID 110–115, IP .202–.207).

### Why / supply chain
- Versies upstream-geverifieerd: K8s **1.36.1** is de laatste 1.36-patch. bpg/proxmox **0.108.0** (2026-06-01) is **bewust gemeden** — binnen de 7-daagse cooldown; module pint `~> 0.106` (uniform met bestaande modules, buiten cooldown).
- Geen live cluster geraakt: dit zijn alleen IaC-bestanden. Data op de oude baremetal nodes (canary-Nextcloud + minio) is bewust wegwerpbaar (config zit in git/Argo CD).

### Verify (vanaf jumpy, na push + `git pull`)
```bash
cd ansible && ansible-playbook --syntax-check -i inventory/hosts.yml playbooks/kubeadm-install-packages.yml
cd ../terraform/k8s-cluster && terraform fmt -check && terraform init && terraform validate
```

## 2026-06-02 — node-onderhoud: generieke maintenance-role + drain-aware update-playbook

### Context
- `node-02` (.203) MOTD toonde 80 pending updates + *restart required*. Inventarisatie: alleen **jumpy** had onderhoud (`jumpy-maintenance` role: journald-cap + wekelijkse cleanup-timer). De K8s-nodes (cp-01/.201, node-01/.202, node-02/.203) en de Proxmox-VM-fleet (proxy/.50, nextcloud-tenants/.51-.53, portainer/.54) hadden géén journald-cap en géén onderhouds-loop. Package-updates op de nodes liepen alleen via de zware `prepare-nodes.yml` (bootstrap).

### Added
- **`ansible/roles/node-maintenance/`** — generieke, geparametriseerde variant van `jumpy-maintenance` (zónder de jumpy-specifieke go-cache-clean). Capt journald (`50-node-size.conf`, default 200M/500M-keep-free), installeert `node-maintenance.sh` + systemd-service + -timer (default `Sun 04:00`, weekly) die `apt autoremove --purge` + `apt clean` + `journalctl --vacuum-size` + prune van `*.gz`-logs >30d doet, en een login-disk-MOTD (`/etc/profile.d/node-disk.sh`, >70% geel / >85% rood). Tunables in `defaults/main.yml` (`nm_*`).
  - **Security-updates: unattended-upgrades** (industrie-standaard). Installeert `unattended-upgrades`, enables de periodieke timer (`20auto-upgrades`) en pint gedrag (`52node-unattended.conf`): **alleen de `-security`-pocket** (Ubuntu-default origins ongewijzigd, bewust níét verbreed) en **`Automatic-Reboot "false"`**. `apt-mark hold` op kubelet/kubeadm/kubectl wordt gerespecteerd → clusterversie nooit geraakt. Volledige dist-upgrades + reboots blijven `node-update.yml`.
- **`ansible/playbooks/node-maintenance.yml`** — rolt `node-maintenance` uit op `k8s_cluster:proxy:nextcloud:portainer`. jumpy houdt z'n eigen role (bewust niet getarget).
- **`ansible/playbooks/node-update.yml`** — drain-aware package-updates, één node tegelijk (`serial: 1`).
  - Play 1 (`k8s_cluster`): assert dat kubelet/kubeadm/kubectl op `apt-mark hold` staan → `kubectl drain` (via `delegate_to: localhost`) → `apt dist-upgrade` + autoremove → reboot-if-`/var/run/reboot-required` → `uncordon` → `kubectl wait --for=condition=Ready`.
  - Play 2 (`proxy:nextcloud:portainer`): plain `apt dist-upgrade` + reboot-if-required. Docker-containers komen terug via hun restart-policies.

### Why
- Scope-split (industrie-standaard): **security-patches unattended** (continu, geen reboot), maar **volledige upgrades + reboots georkestreerd**. Een kernel/runtime-bump met onbewaakte reboot op een live K8s-node killt workloads → daarom blijft de reboot drain-aware in een aparte playbook. De `apt-mark hold` op de K8s-packages (gezet door `kubeadm-install-packages.yml`) zorgt dat zowel unattended-upgrades als een routine dist-upgrade de clusterversie nooit meenemen; de assert in play 1 faalt-luid als die hold ontbreekt. Cluster-versie-hops blijven `kubeadm-upgrade.yml`.
- `unattended-upgrades` i.p.v. een zelfgebakken `apt upgrade` in bash: battle-tested, auditable, respecteert holds en de Ubuntu-security-origin out-of-the-box. Drain-aware auto-reboot (kured) komt op de roadmap zodra K8s op Proxmox-VMs draait.

### ⚠️ Operationeel — alléén vanaf jumpy draaien
- `node-update.yml` draait `kubectl drain/uncordon` via `delegate_to: localhost`. **alma's kubectl wijst naar productie** → dit playbook MOET vanaf jumpy (homelab-kubeconfig). Nooit vanaf alma.

### Verify after run (vanaf jumpy)
```bash
# syntax-check (geen host-contact)
cd ansible && ansible-playbook --syntax-check -i inventory/hosts.yml playbooks/node-maintenance.yml playbooks/node-update.yml
# dry-run update op één worker
ansible-playbook -i inventory/hosts.yml playbooks/node-update.yml --limit node-02 --check
# na echte run: timer actief + node Ready
ansible -i inventory/hosts.yml node-02 -b -m command -a 'systemctl is-active node-maintenance.timer'
kubectl get nodes
```

### Open / vervolg
- Nog niet gedraaid tegen targets (geschreven op alma; uitrol gebeurt vanaf jumpy na review).
- Mogelijke consolidatie later: `jumpy-maintenance` herbouwen bovenop `node-maintenance` met een `nm_go_cache_clean`-toggle (nu lichte duplicatie, ~40 regels; bewust niet aangeraakt om de werkende jumpy-setup niet te migreren).

## 2026-06-01 — openwoo-acc TLS: HTTP-01 → DNS-01 (Cloudflare), intern-only

### Context / root cause
- `open.acc.westerweel.work` was thuis onbereikbaar. Diagnose: **geen Tailscale-probleem** (route `192.168.178.59/32` ok, ping + SSH werken). De hele `openwoo-acc`-stack op `.59` lag plat sinds 21 mei ~18:04. Oorzaak: het `letsencrypt`-volume is **leeg** (nooit een cert uitgegeven), waardoor `nginx-edge` op het ontbrekende `fullchain.pem` crashte (`[emerg]`, exit 1, crash-loop via `restart: unless-stopped`) en de stack uiteindelijk is `down` gehaald.

### Changed
- **`docker/openwoo-acc/docker-compose.yml`** — certbot-service van `certbot/certbot` (HTTP-01 webroot) → `certbot/dns-cloudflare` (DNS-01). Mount `./cloudflare.ini:ro` i.p.v. de webroot. Runbook-comments herschreven naar de DNS-01-commando's.
- **`ansible/playbooks/deploy-openwoo-acc.yml`** — nieuwe task genereert `/opt/openwoo-acc/cloudflare.ini` (mode 600, `no_log`) uit `CF_DNS_API_TOKEN` in `.env`; "next-step"-debug bijgewerkt naar DNS-01 i.p.v. publieke A-records + port-forward.
- **`docker/openwoo-acc/env.example`** — `CF_DNS_API_TOKEN` gedocumenteerd.
- **`.gitignore`** — `cloudflare.ini` toegevoegd (generated, bevat secret).

### Why
- Scope-keuze: site is **intern-only** (Tailscale + `/etc/hosts`), dus geen publieke DNS of router port-forward gewenst. HTTP-01 vereist publieke poort-80-bereikbaarheid → onbruikbaar. DNS-01 via Cloudflare bewijst zone-controle via TXT-record, sluit aan op het bestaande cluster-patroon (`*.westerweel.work`) en hergebruikt een token met `Zone:DNS:Edit` op `westerweel.work`. Token leeft in `/opt/openwoo-acc/.env` op de node (zelfde bron als de overige secrets), nooit in git.

### Verify after run
```bash
# vanaf .59: cert aanwezig + edge healthy
sudo docker compose -f /opt/openwoo-acc/docker-compose.yml ps
curl -sk -o /dev/null -w "%{http_code}\n" https://open.acc.westerweel.work/   # via /etc/hosts→Tailscale
```

## 2026-05-19 — openwoo-acc tenant (klant-d) — Caddy-bypass

### Added
- **`terraform/openwoo-acc/`** — VM 108 / `klant-d` / 192.168.178.59 / 6GB / 2c / 30GB. Clone van template 9000. Hardware-overrides terug in main.tf — token-perm-issue uit eerdere sessies was de werkelijke bpg-hang-oorzaak, niet de overrides (zie ADR-007 in claude-lxc-iac/docs).
- **`ansible/inventory/openwoo-acc-hosts.yml`** — group `openwoo_acc`, host `klant-d`, met per-host hostnames voor de twee vhosts.
- **`ansible/playbooks/deploy-openwoo-acc.yml`** — Docker installeren + compose stack deployen op `/opt/openwoo-acc/`.
- **`docker/openwoo-acc/`** — `docker-compose.yml` (7 services), `nginx-edge.conf` (publieke TLS + reverse proxy voor twee vhosts), `nginx-nextcloud.conf` (FastCGI naar nextcloud-fpm), `env.example`.
- **`ansible/inventory/group_vars/hypervisors.yml`** — `192.168.178.59/32` toegevoegd aan tailscale_advertise_routes.

### Why
- Klant wil OpenWoo-acc met **eigen NGINX als publieke voordeur** (Caddy bypass), Nextcloud-fpm + Postgres + Valkey-stack, plus de `woo-website-v2`-container ernaast. Domeinen `openwoo.acc.westerweel.work` (NC) en `open.acc.westerweel.work` (woo). Nextcloud op host-port 8080 voor directe interne toegang.
- TLS via Let's Encrypt HTTP-01 (certbot sidecar, profile=tools). Geen Cloudflare-token-sharing met Caddy.

### Open items (pre-go-live)
- Custom Nextcloud apps in `/var/www/html/custom_apps` (post-deploy via `occ app:enable`) — afwachten welke apps van Patrick Savalle.
- Woo-website-v2 env-vars: placeholder `NEXTCLOUD_URL` gezet, andere vereisten verifiëren met Patrick.
- DNS A-records: operator richt zelf in (Cloudflare).
- Router port-forward 80/443 → 192.168.178.59 (operator).
- Eerste certbot-run interactief vóór nginx-edge TLS-vhosts werken — runbook in compose comments.

### Verify after run
```bash
# vanaf jumpy
ssh ubuntu@192.168.178.59 'docker compose -f /opt/openwoo-acc/docker-compose.yml ps'
# verwacht: nginx-edge, nextcloud-nginx, nextcloud-fpm, postgres, valkey, woo-website
curl -sI http://192.168.178.59:8080 | head -1   # nginx-nc 200
curl -sI http://192.168.178.59:8081 | head -1   # woo-website
```

## 2026-05-16 — claude-lxc-iac ingeklapt in homelab als subfolder

### Added
- **`claude-lxc-iac/`** — Terraform + Ansible voor een single-purpose Claude Code dev LXC op Proxmox (VMID 210, IP .58, Ubuntu 24.04, agent user, Tailscale via tag:homelab-router). Was kort als standalone repo opgezet maar dat past niet bij de single-repo workflow van de homelab. Subdir-aanpak vastgelegd in `claude-lxc-iac/docs/decisions.md` (ADR-012).
- 6 Ansible-rollen (`base`, `ssh_hardening`, `tailscale`, `nodejs`, `claude_code`, `github_identity`) + plan/runbook/decisions docs + voorbeeld-configs voor `.env`, tfvars, inventory, group_vars, vault.

### Why
- Operator wil één repo, één push, één pull. Standalone-repo-ceremonie levert niks op bij één tailnet en één operator. Folder-scope blijft helder via `claude-lxc-iac/`-prefix in commits en file-paths.

### Verify after pull (jumpy)
```bash
cd ~/homelab/claude-lxc-iac
ls -la                # plan.md, runbook.md, decisions.md, terraform/, ansible/
```

Daarna pre-flight in `claude-lxc-iac/docs/runbook.md` § 0 (API-token, vault, tailscale auth-key, template download — laatste twee al gedaan op 2026-05-16).

## 2026-05-14 — nginx-proxy-lab toegevoegd (host-nginx + docker stack)

### Added
- **`terraform/nginx-proxy-lab/{main,variables,versions}.tf`** — single-VM module (vm 107, .57), kloont template 9000, geen hardware-overrides per het established pattern.
- **`ansible/inventory/nginx-proxy-lab-hosts.yml`** — inventory met group `nginx_proxy_lab`.
- **`ansible/playbooks/deploy-nginx-proxy-lab.yml`** — installeert native nginx + Docker engine (Docker's official APT-repo) + compose-plugin, deploy't `/opt/proxy-lab/docker-compose.yml`, start de stack, zet nginx default site uit zodat lab vanaf nul begint. Pre-task `wait_for_connection` voor cloud-init-readiness, `dpkg --configure -a` recovery.
- **`docker/proxy-lab/docker-compose.yml`** — twee sample-apps (`traefik/whoami` op 127.0.0.1:8081, `kennethreitz/httpbin` op 127.0.0.1:8082). Loopback-binding zodat host-nginx de enige publieke ingang is.
- **`~/Homelab/learning/nginx-docker-proxy-lab.md`** — lab-doc met provisioning-commands, de "ketting" browser→nginx→container, jouw werk (path- vs hostname-routing), proxy_set_header lessons, en tools-cheatsheet. Spoiler-vrij voor de nginx-config zelf.

### Why
- Tweede hands-on lab als opvolger van `nginx-lab`. Daar leerde je het bare-metal stack (nginx + php-fpm + mariadb + Nextcloud op één host). Hier leer je het patroon dat in echte productie veel vaker voorkomt: **host-nginx als publieke voordeur, applicaties in containers erachter**. Zelfde provisioning-pattern (template-clone via terraform, ansible voor packages + stack), zodat de hele "straat" reproduceerbaar blijft.

## 2026-05-14 — docs: VM-provisioning stack overzicht

### Added
- **`docs/07-vm-provisioning-stack.md`** — end-to-end uitleg van de vijf lagen (Proxmox template, Terraform, cloud-init, Ansible, Caddy), eenmalige setup-stappen (API-token rol, template-aanmaak), de bridging via cloud-init, en een troubleshooting-tabel voor first-run pijn. Bevat o.a. de exacte `TerraformProv`-rol + ACL commando's, want dat was de root cause van de "Still creating"-hang gisteren.

### Why
- Twee debug-sessies (2026-05-13/14) waren bijna volledig spelen-op-de-tast omdat het mentale model van wie-doet-wat tussen Proxmox, Terraform, cloud-init, en Ansible niet ergens centraal stond. CLAUDE.md schetst de pipeline maar niet de operationele inhoud (token-perms, lessons learned). Aparte doc voorkomt dat de volgende verse VM weer hetzelfde leertraject moet aflopen.

## 2026-05-14 — nginx-lab main.tf: alleen per-VM dingen overriden

### Changed
- **`terraform/nginx-lab/main.tf`** — `cpu`, `memory`, `operating_system` blocks verwijderd. Template `9000` levert die waardes al; ze ook in terraform zetten betekent dat bpg na de clone die properties opnieuw via `qmset` moet pushen. Dat is precies waar bpg's post-clone state-machine vastloopt — clones lukken, daarna stilte.

### Why
- Twee sessies lang debuggen (en bpg-upgrade 0.69 → 0.106) toonden hetzelfde patroon: `qmclone` OK, daarna geen `qmset`/`qmstart` operaties. Provider hangt in de centrale state-machine, vermoedelijk door een race tussen freshly-cloned VM-lock en de update-calls. Niet te fixen door provider-tuning omdat 't structureel met onze workflow conflicteert. Workaround die we *wel* in eigen hand hebben: minder werk post-clone door waardes die de template al levert, niet in terraform te zetten.

### Pattern voor sizing
- Andere CPU/memory/disk → aparte template (`9001 = larger`, etc.), niet per-VM tweaks. Hardware-shape blijft in template, per-VM-config (IP, user, key) blijft in IaC. Saait, auditeerbaar.

### Verify after apply
```
TF_LOG=INFO terraform apply
```
Verwacht: clones eindigen, daarna 1 `qmset` per VM voor ipconfig0/ciuser/sshkeys, daarna `qmstart`. Apply finisht in 3-4 min met `Apply complete!`.

## 2026-05-14 — bpg/proxmox provider upgrade 0.69 → 0.106

### Changed
- **`terraform/nginx-lab/versions.tf`** — provider constraint `~> 0.69` → `~> 0.106` (latest stable, 2026-05-06).

### Why
- Tijdens een schone destroy + apply test op 2026-05-14 hing terraform opnieuw 5+ minuten in `Still creating...` ondanks alle eerdere fixes. Proxmox-task-log toonde dat post-clone API-calls (memory, ipconfig0, ciuser, sshkeys) niet werden gepusht — bpg 0.69 had elk van die operaties als losse functie met eigen power-state-handling, wat in oudere versies regelmatig vastliep.
- Bpg #2508 (in 0.7x.x reeks) refactort dat: één centrale state-machine die alle wijzigingen tracked en pas aan het eind het VM-power-state corrigeert. Precies onze pijn.

### Breaking changes audit
Tussen 0.69 en 0.106 staan deze BREAKING items, geen raakt onze code:
- `lxc:` cpu.units default (we draaien VMs, geen containers)
- `vm:` VM datasources refactor (we gebruiken geen datasources)
- `vm:` `template` attribute no longer forces recreation (we zetten geen `template`)
- `vm:` operations needing shutdown fail when `reboot_after_update = false` (we zetten dat niet)
- `vm:` `initialization.dns.server` (singular) removed — we gebruiken `servers` (plural, current API)
- `node:` cpu_count consistency (we gebruiken geen node datasource)
- `proxmox_virtual_environment_download_file` overwrite default (niet in gebruik)
- `proxmox_virtual_environment_firewall_options` validation (niet in gebruik)

### Verify after pull
```bash
cd ~/homelab/terraform/nginx-lab
terraform init -upgrade            # haalt 0.106 binnen, vervangt 0.69
terraform plan                     # mag drift tonen vanwege state-mismatch, geen nieuwe resources
```

### Ook `terraform/nextcloud-vm/`
Beide modules bumped in dezelfde commit voor consistentie — als één module op `0.106` zit en de ander op `0.69` is dat een verborgen voetangel. **Let op bij `terraform plan` op `nextcloud-vm/`:** kans bestaat dat plan-drift toont op de live VMs (klant-a/b/c, proxy, portainer) door schema-veranderingen tussen 0.69 en 0.106. Inspecteer voor je `apply` doet — accepteer state-refresh, weiger ongewenste resource-recreate.

## 2026-05-14 — template als single source of truth voor disk-size

### Changed
- **Proxmox template `9000` op de host gegroeid van 3.5GB → 20.5GB** (`qm resize 9000 scsi0 +17G`). Affecteert alleen toekomstige clones — bestaande klant-a/b/c zijn full-clones en blijven 20GB.
- **`terraform/nginx-lab/main.tf`** — `disk { ... }` block verwijderd. Was een compensatie voor de te kleine template; nu overbodig en zou bij elke apply een nodeloze resize-call triggeren. Disk-grootte komt voortaan uit de template zelf.

### Why
- 3.5GB template was structureel te klein voor elke realistische Ubuntu-workload (apt liep direct vol). Compensatie via terraform werkte maar voegde een resize-API-call toe per clone — onnodig werk plus extra punt waar de bpg-provider kon haperen. Template-resize is een eenmalige actie, daarna heeft elke clone de juiste grootte by-default.

### Cosmetic note
- Template eindigt op 20.5GB ipv 20.0GB omdat `qm resize` alleen kan groeien (+17G op 3.5G = 20.5G). Shrinken zou ext4 corrumperen; recreaten van de template kost 15-20 min. Niet de moeite — clones krijgen wel exact 20GB.

## 2026-05-13 — nginx-lab robuustheid: disk-resize + dpkg-recovery

### Fixed
- **`terraform/nginx-lab/main.tf`** — `disk` block toegevoegd. De `disk = 20` in `variables.tf` was decoratief: er stond geen disk-block in `main.tf` zodat de clone gewoon de template-disk (3.5GB) erfde. Apt liep daardoor vol bij Nextcloud + php-extensions. Nu wordt `scsi0` daadwerkelijk gegrowd naar 20GB; cloud-init's growpart breidt partition + ext4 auto uit.
- **`ansible/playbooks/deploy-nginx-lab.yml`** — pre-task `dpkg --configure -a` toegevoegd vóór de apt-update. Herstelt automatisch interrupted package-state (bv. uit een eerdere mislukte run). Idempotent.

### Why
- Eerste end-to-end run viel om op "No space left on device" tijdens apt install op beide VMs; daarna corrupte dpkg state. Beide werden handmatig gefixt (`qm resize`, `dpkg --configure -a`). Met deze fixes overleeft de pipeline een schone `terraform destroy && terraform apply && ansible-playbook` cyclus zonder handmatige interventie.

### Lessons logged uit de eerste run
- `bpg/proxmox` provider's `still creating` hang treedt op als runtime-state niet matcht met de aangevraagde state (`started=false` terwijl cloud-init de VM toch boot). Gefixt door `started=true` (eerdere commit).
- Tijdens een hang worden niet alle initialization-fields (ipconfig0, ciuser, sshkeys) altijd naar Proxmox doorgeduwd. Met `started=true` zou dat probleem zich niet meer voor moeten doen — maar als fallback weet je nu dat `qm set --ipconfig0` / `--sshkeys` + `qm cloudinit update` + reboot de drift handmatig oplost.
- `disk` in een terraform var moet ook in `main.tf` gebruikt worden. Decoratieve vars zijn een fopper.

## 2026-05-13 — Tailscale advertise-routes onder Ansible

### Added
- **`ansible/inventory/hypervisors.yml`** — nieuwe inventory met group `hypervisors`; host `proxmox-laptop` op 192.168.178.10 (root over de homelab-SSH-key). Bedoeld voor hypervisor-niveau config (Tailscale, host-firewall etc.), niet voor tenant-workloads.
- **`ansible/group_vars/hypervisors.yml`** — single source of truth voor `tailscale_advertise_routes`: alle 7 VM-IPs als /32 (50/proxy, 51-53/klant-a-c, 54/portainer, 55-56/nginx-lab-{clean,broken}).
- **`ansible/playbooks/configure-tailscale-routes.yml`** — runt `tailscale set --advertise-routes=...` op alle hypervisors. Print prefs voor- en na, met reminder dat nieuwe routes nog in de Tailscale admin-console goedgekeurd moeten worden.

### Why
- VMs `.55`/`.56` waren niet bereikbaar vanaf alma omdat de Tailscale-subnet-router op Proxmox die /32s niet adverteerde. Manuele `tailscale set` op de Proxmox-host werkt, maar drift sluipt erin zodra je er meerdere VMs bijzet. Single source of truth in group_vars maakt route-uitbreiding 1 regel + 1 playbook-run. `/24` blijft expliciet verboden (kaapt alma's eigen LAN-routing — zie `project_tailscale_subnet_routing`).

### Verify after run
```bash
ssh jumpy
cd ~/homelab/ansible
ansible-playbook -i inventory/hypervisors.yml playbooks/configure-tailscale-routes.yml --check
ansible-playbook -i inventory/hypervisors.yml playbooks/configure-tailscale-routes.yml
# daarna goedkeuren op https://login.tailscale.com/admin/machines
# vervolgens vanaf alma:
ssh ubuntu@192.168.178.55 hostname     # zou moeten antwoorden
```

## 2026-05-13 — nginx-lab: started=true fix

### Fixed
- **`terraform/nginx-lab/main.tf`** — `started = false` → `started = true`. Cloud-init triggert na clone toch een boot; met `started=false` poolt de bpg/proxmox-provider eindeloos op state-drift (de "still creating" hang van ~12 min observed). Met `started=true` matcht terraform-state de runtime-realiteit en finisht apply direct.

## 2026-05-13 — nginx + Nextcloud debug-lab

### Added
- **`terraform/nginx-lab/{main,variables,versions}.tf`** — twee Ubuntu-VMs op Proxmox (`nginx-lab-clean` id=105 op .55, `nginx-lab-broken` id=106 op .56), elk 4GB/2c/20GB, kloon van template 9000, `started=false`.
- **`ansible/inventory/nginx-lab-hosts.yml`** — group `nginx_lab` met beide hosts en per-host `lab_state` (clean | broken).
- **`ansible/playbooks/deploy-nginx-lab.yml`** — var-driven: gemeenschappelijk install-pad (nginx, php8.3-fpm + extensions, mariadb-server, Nextcloud 30.0.4 tarball naar `/var/www/nextcloud`, chown www-data), daarna `when: lab_state == 'broken'`-block dat MariaDB seedt, `occ maintenance:install` draait, gesaboteerde nginx-vhost + PHP memory-override deployt en data-dir permissies omgooit.
- **`ansible/templates/nginx-lab/nginx-broken.conf.j2`** — realistische Nextcloud-vhost met 2 ingebouwde bugs: `fastcgi_pass` naar php8.1-socket (terwijl 8.3 draait) en `client_max_body_size 1M`.
- **`~/Homelab/learning/nginx-debug-lab.md`** — lab-doc met provisioning-commands, debug-traject zonder spoilers, en tools-cheatsheet.

### Why
- Mark loopt tegen kennis-gaten in nginx + Nextcloud bare-metal aan. Container-stack verbergt te veel. Doel: één VM van scratch zelf configureren, één gesaboteerde VM debuggen — diversiteit van symptomen (nginx ↔ PHP-bridge, request-handling, PHP-runtime, NC-applaag, filesystem-permissies) traint vinden-via-symptoom in plaats van fix-via-recept.

### Verify after apply
```bash
cd ~/Homelab/homelab/terraform/nginx-lab && terraform plan       # expect 2 VMs to add
cd ~/Homelab/homelab/ansible
ansible-playbook -i inventory/nginx-lab-hosts.yml playbooks/deploy-nginx-lab.yml --check
```
Daarna http://192.168.178.55 (clean: nginx default page of 502) versus http://192.168.178.56 (broken: 502 Bad Gateway als eerste symptoom).

## 2026-04-26 — Argo Events onder GitOps

### Added
- **`kubernetes/infrastructure/argo-events/install.yaml`** — gepinde v1.9.10 upstream manifest (CRDs `EventBus`/`EventSource`/`Sensor` + 4 controllers).
- **`kubernetes/infrastructure/argo-events/eventbus-default.yaml`** — `EventBus default` met JetStream (1 replica voor homelab; productie wil 3 voor raft quorum). Sensors zonder expliciete `eventBusName` defaulten hierop.
- **`kubernetes/infrastructure/argo-events/kustomization.yaml`** — overlay namespace `argo-events`.
- **`apps/infrastructure/argo-events.yaml`** — Argo CD Application (sync-wave 5).

### Why
- Vervolgstap na Workflows + Rollouts in de Argo-suite. Doel: event-driven triggers (Slack, GitHub, webhook) richting Argo Workflows of andere K8s-resources. Niet productief gebruik nu — leeromgeving voor Hydra-achtige patterns later (zie `~/Homelab/learning/argo-events-slack-hydra.md`).

### Verify after sync
```
ssh jumpy 'kubectl get pods -n argo-events; kubectl get crd | grep -E "(eventsources|sensors|eventbus)\.argoproj"; kubectl get eventbus -n argo-events'
```
Verwacht: 4 controller-pods Running, 3 CRDs aanwezig, `eventbus default` Active met 1 NATS-pod.

## 2026-04-24 — Argo Rollouts onder GitOps

### Added
- **`kubernetes/infrastructure/argo-rollouts/install.yaml`** — gepinde v1.8.3 upstream manifest (CRDs + controller + RBAC).
- **`kubernetes/infrastructure/argo-rollouts/kustomization.yaml`** — kustomize overlay: namespace `argo-rollouts`.
- **`apps/infrastructure/argo-rollouts.yaml`** — Argo CD Application (sync-wave 5, selfHeal, prune).

### Why
- LFS256 Lab 5.1 vraagt om een handmatige `kubectl apply` van de install.yaml. Zelfde patroon als argo-workflows vermijden we — niet reproduceerbaar, drift-gevoelig. Via app-of-apps pattern blijft de state declaratief.

### Verify after sync
```
ssh jumpy 'kubectl get pods -n argo-rollouts; kubectl get crd | grep argoproj.io'
```
Verwacht: argo-rollouts controller pod Running, CRDs `rollouts.argoproj.io` + 4 andere.

## 2026-04-24 — Argo Workflows executor RBAC

### Added
- **`kubernetes/infrastructure/argo-workflows/executor-rbac.yaml`** — `Role workflow-executor` + `RoleBinding workflow-executor-default` die `create`/`patch` rechten geven op `workflowtaskresults` en `list`/`watch`/`patch` op `workflowartifactgctasks` voor ServiceAccounts `default` en `argo` in namespace `argo`.

### Changed
- **`kubernetes/infrastructure/argo-workflows/kustomization.yaml`** — neemt nu ook `executor-rbac.yaml` als resource mee.

### Why
- Eerste hello-world submit (`argo submit ... examples/hello-world.yaml`) liep door de main-container heen (`hello world` in logs) maar faalde in de wait-sidecar met `workflowtaskresults.argoproj.io is forbidden`. Upstream `install.yaml` bevat bewust geen executor-RBAC — bedoeld als operator-verantwoordelijkheid per namespace. Zonder deze binding kan geen enkele workflow terugrapporteren aan de controller.

### Verify after sync
```
ssh jumpy 'argo submit -n argo --watch https://raw.githubusercontent.com/argoproj/argo-workflows/main/examples/hello-world.yaml'
```
Verwacht: `Status: Succeeded` (zonder `--serviceaccount`-flag).

## 2026-04-24 — jumpy-maintenance Ansible role

### Added
- **`ansible/roles/jumpy-maintenance/`** — eerste Ansible role in de repo. Installeert op jumpy:
  - `/etc/systemd/journald.conf.d/50-jumpy-size.conf` — journald cap op 200M, houdt 500M vrij
  - `/usr/local/sbin/jumpy-maintenance.sh` — idempotent script: apt autoremove/clean, journal vacuum, prune rotated `*.gz` ouder dan 30d, `go clean -cache` voor user `jump`
  - `jumpy-maintenance.service` + `.timer` — weekly run (Sun 04:00, Persistent=true, RandomizedDelaySec=15min)
  - `/etc/profile.d/jumpy-disk.sh` — toont disk-usage bij interactive login; geel bij ≥70%, rood bij ≥85%
- **`ansible/playbooks/jumpy-maintenance.yml`** — deploy-playbook voor de role
- **`ansible/inventory/management-hosts.yml`** — nieuwe inventory voor utility/bastion VMs, begint met `jumpy` (group `management`). Los van `proxmox-hosts.yml` omdat jumpy op VMware draait, niet Proxmox.

### Why
- Op 2026-04-24 liep jumpy disk 100% vol: een GDM/X.Org retry-loop (kernel 6.17 upgrade) produceerde in 7 dagen 2.7 GB syslog + 90 MB wtmp + 83 MB auth.log. Root-cause (GNOME) is opgeruimd (19 GB → 9.9 GB), maar er was geen preventie: geen journald size-cap, geen periodieke apt autoremove, geen disk-signaal bij login. Deze role legt dat vast.

### Deploy
```
cd ansible
ansible-playbook -i inventory/management-hosts.yml playbooks/jumpy-maintenance.yml --ask-become-pass
```
(`--ask-become-pass` nodig omdat user `jump` nog geen passwordless sudo heeft)

## 2026-04-23 — Argo Workflows onder GitOps

### Added
- **`kubernetes/infrastructure/argo-workflows/install.yaml`** — gepinde quickstart manifest van Argo Workflows v3.7.3 (upstream release asset) lokaal in repo voor audit-trail
- **`kubernetes/infrastructure/argo-workflows/kustomization.yaml`** — kustomize overlay: namespace `argo` + JSON-patch op `argo-server` Deployment voor `--auth-mode=server` (UI zonder bearer token, conform tutorial stap 2)
- **`apps/infrastructure/argo-workflows.yaml`** — Argo CD Application (sync-wave 5, selfHeal, prune) die bovenstaand kustomize-pad synct

### Why
- Argo Workflows was handmatig via `kubectl apply -f https://.../install.yaml` geïnstalleerd (zie tutorial LFS256) en de `--auth-mode=server` patch was los uitgevoerd. Niet reproduceerbaar, drift-gevoelig.
- Verschuift beheer naar app-of-apps pattern (`apps/root-app.yaml`) — zelfde patroon als cert-manager/argocd.

### Migratie-stappen
1. `ssh jumpy "kubectl delete -f https://github.com/argoproj/argo-workflows/releases/download/v3.7.3/install.yaml -n argo"` — handmatige install opruimen
2. `git add + commit + push` (na confirm)
3. Argo CD root-app pikt `argo-workflows` Application op → kustomize render → deployt opnieuw in namespace `argo`
4. Verifiëren: `kubectl get pods -n argo` → controller + server Running, `argo-server` args bevatten `--auth-mode=server`
5. UI-toegang blijft via `kubectl -n argo port-forward deployment/argo-server 2746:2746` (geen HTTPRoute in deze change — kan later)

## 2026-04-07 — Portainer VM + proxy cleanup + Terraform refactor

### Added
- **Portainer VM** (104, 192.168.178.54) — separate VM for container management UI
  - `docker/portainer/docker-compose.yml` — Portainer CE 2.27.4
  - `ansible/playbooks/deploy-portainer.yml` — deploys Portainer + enables Docker TCP API on tenant/proxy VMs
  - Added to `proxmox-hosts.yml` inventory
- **Terraform `for_each`** — refactored from single VM to map of all VMs (proxy, klant-a/b/c, portainer) with per-VM cores/memory/disk

### Changed
- **Proxy playbook** — added `register` + `--force-recreate` on config change (same pattern as nextcloud playbook)
- **Proxy playbook** — added `owner`/`group` ubuntu + `become: false` for docker commands
- **Static Caddyfile** — synced with Jinja2 template (added React frontend routes + `tls internal`)
- **CLAUDE.md** — added Portainer VM to layout, directory structure, deployment commands, access patterns

### Note
- Portainer VM (104) needs to be provisioned on Proxmox before Ansible deploy
- Terraform provider bug (bpg/proxmox hangs) still applies — may need manual `qm` provisioning
- Docker TCP API (port 2375) on tenant VMs is unencrypted — acceptable on LAN, not for production

## 2026-04-06 — Nextcloud tenant fixes + Ansible improvements

### Fixed
- **PHP memory_limit** raised to 2G on nextcloud + cron containers — openregister/openconnector apps exhaust default 512MB (single 130MB+ allocations)
- **Cron container** now runs as `user: www-data` instead of root — fixes "Console has to be executed with the user that owns config.php" error
- **First run wizard** disabled on klant-a (`occ app:disable firstrunwizard`) — was rendering a frozen modal blocking the entire UI

### Changed
- **Ansible deploy-nextcloud playbook** now registers config file changes and passes `--force-recreate` to `docker compose up` when docker-compose.yml, nginx.conf, or .env have changed

### Verified
- klant-a Nextcloud login + dashboard works after fixes
- Cron jobs executing as www-data (no more ownership errors)

### Known Issues
- openregister `psr/log` version incompatible with PHP in NC 32 (PSR\Log\AbstractLogger declaration error) — upstream app bug
- openconnector SynchronizationService also hits memory limits — 2G should cover it but monitor
- Terraform VM provisioning still broken (bpg/proxmox provider hangs)
- klant-b and klant-c need verification after deploy
- SSH config on jumpy needed `IdentitiesOnly yes` + `IdentityFile` for tenant VM access (too many keys in agent)

## 2026-04-04 — Proxmox VM deployment + Nextcloud tenant stacks

### Added
- **Ubuntu 24.04 cloud template** (VM 9000) on Proxmox laptop node — base image for all future VMs
- **4 VMs** provisioned via `qm` CLI: proxy (.50), klant-a (.51), klant-b (.52), klant-c (.53)
- **Docker Compose stack** for Nextcloud tenants: Nextcloud 32.0.5-fpm + Nginx + MariaDB 11 + Valkey 8
- **Caddy reverse proxy** deployed on VM 100 with `tls internal` (self-signed certs for LAN)
- **Ansible deployment pipeline**: playbooks for nextcloud + proxy, Jinja2 templates for per-tenant .env and Caddyfile, Ansible Vault for secrets
- **Proxmox inventory** (`ansible/inventory/proxmox-hosts.yml`) with 3 tenant VMs + 1 proxy VM
- **Terraform config** (`terraform/nextcloud-vm/`) for Proxmox VM provisioning — bpg/proxmox provider
- **SessionStart hook** for secret hygiene checks (`.gitignore` coverage + tracked secret detection)

### Fixed
- Nginx config: `rewrite ^ /index.php$request_uri` in catch-all location — prevents 403 on Nextcloud app routes like `/apps/dashboard/`
- `.env` removed from git tracking (`git rm --cached`) — was previously committed with secrets
- Snap purged from jumpy VM — freed 6GB, `apt-mark hold snapd` prevents reinstall

### Changed
- `.gitignore` updated with Terraform state files and `.terraform/` directory
- `CLAUDE.md` updated with Proxmox VM deployment pipeline documentation

### Verified
- Nextcloud login works via `https://klant-a.westerweel.work` (Caddy → Nginx → PHP-FPM)
- Ansible deploys to all 3 tenant VMs in parallel
- Cloud-init template cloning works (~4 seconds per VM)

### Known Issues
- Terraform bpg/proxmox v0.99.0 provider hangs during VM creation (config lock timeout) — VMs created manually via `qm` as workaround
- DNS via `/etc/hosts` on alma — no Cloudflare records yet
- Cloudflare API token in git history — should be rotated
- klant-b and klant-c untested (deployed but login not verified)
- Ansible `become: true` + docker socket: need `become: false` for docker commands, ubuntu user must be in docker group

### Next Steps
- Test klant-b and klant-c login
- Install Conduction apps (opencatalogi, openconnector, openregister)
- Deploy React pages on separate VM(s)
- Real DNS via Cloudflare for external access
- Fix Terraform provider or switch to telmate/proxmox
