---
title: Beslissingen
sidebar_position: 1
---

# Beslissingen

De afwegingen achter de architectuur. Hieronder de keuzes die direct uit de repo
(Terraform-modules, Ansible-playbooks, comments) blijken.

## 3 control-plane (HA), nooit 2

etcd en corosync willen een **oneven** quorum. Met 3 control-plane-nodes mag er 1
uitvallen (2/3 quorum blijft) en leeft het cluster door. Met 2 nodes is het quorum
juist slechter dan met 1: elke uitval breekt de meerderheid. Daarom 3 CP-VM's, verdeeld
over 3 fysieke Proxmox-hosts (anti-affinity), met een kube-vip VIP (`192.168.178.201`)
als stabiel control-plane-endpoint.

## Template-per-shape i.p.v. post-clone hardware-overrides

De `k8s-cluster`-Terraform-module bevat **bewust geen** `cpu`/`memory`/`disk`/
`operating_system`-blocks. De bpg Proxmox-provider hangt op post-clone hardware-overrides,
dus de shape komt 100% uit de template. Gevolg: één template per VM-vorm, en de VMID's
zijn cluster-breed uniek (per host een eigen reeks: 9001/9002, 9011/9012, 9021/9022).

## kube-vip VIP als endpoint, niet één CP-adres

De kubeconfig en het control-plane-endpoint wijzen naar de kube-vip VIP
`192.168.178.201`, niet naar een individuele control-plane-node. Zo blijft het cluster
bereikbaar als de node achter een vast adres wegvalt. De VIP zit bewust **niet** in
Terraform (`var.vms`) — die wordt door Ansible/kube-vip beheerd.

## local-lvm i.p.v. gedeelde storage

Storage is `local-lvm` per Proxmox-node. Geen Ceph: dat is binnen homelab-scope te veel
overhead. HA wordt op cluster-niveau (etcd-quorum + anti-affinity over hosts) opgelost,
niet op storage-niveau.

## CrowdSec detection-only first, gedeeld logbestand i.p.v. docker.sock

CrowdSec op de proxy is bewust **detection-only** begonnen (fase A.1): de engine parste
Caddy's access-log en genereerde alleen alerts, zonder bouncer. Zo zag je eerst wat een
bouncer zou tegenhouden, vóórdat je het risico op false-positive-blocks op de publieke
surface nam.

De engine leest het access-log via een **gedeelde, read-only host-bind-mount**, niet via
`docker.sock`: een logbestand is auditbaarder en veel minder geprivilegieerd dan
socket-toegang tot de Docker-daemon.

## CrowdSec-bouncer: Caddy-L7-plugin i.p.v. firewall-bouncer

Sinds fase A.2 (live op .50) wordt er **wél geblokkeerd**. Gekozen is de
**Caddy-L7-plugin** (`hslatman/caddy-crowdsec-bouncer`), niet `cs-firewall-bouncer`. De
plugin handelt het blokkeren af in Caddy zelf — een nette 403 per vhost, in dezelfde
request-flow als de TLS-terminatie en logging — zonder iptables-regels op de host te
manipuleren. Dat past op de Caddy-native architectuur en is auditbaarder dan een
firewall-laag die los van de proxy leeft. De bouncer faalt bovendien **open**: valt de
LAPI weg, dan blijft Caddy verkeer doorlaten i.p.v. de publieke proxy mee te slepen.

Nog bewust uitgesteld: deelname aan de **community-blocklist** (CAPI), en de
**client-IP-herkenning** (`trusted_proxies`/XFF) — zonder die laatste ziet CrowdSec achter
de Docker-`userland-proxy` alleen de RFC1918-bridge-gateway. Beide worden opgepakt vóór de
proxy echt scherp publiek gaat.

## Sync-waves i.p.v. apply-volgorde (app-of-apps: ontworpen, niet gebootstrapt)

Het ontwerp is app-of-apps: één Argo CD root-Application (`apps/root-app.yaml`) boven
alle apps. In de praktijk is die root **nooit gebootstrapt** (nagemeten 2026-09-24):
elke Application is eenmalig los ge-applied en synct daarna zelf uit Git. Alsnog
aanzetten kan pas na opruimen, want `apps/infrastructure/` bevat ook Applications die
bewust níét draaien (zie [Runbooks](../runbooks/)).

Volgorde-afhankelijkheden (operator vóór CR, storage vóór consumer) worden expliciet
gemaakt met **sync-waves** in plaats van impliciet met apply-volgorde: de CNPG-operator
(wave 2) moet healthy zijn vóór het `homelab-pg`-Cluster-CR (wave 4), en Wordsworth
(wave 6) komt pas als DB, S3 en de model-services er staan. Operators met CRDs groter
dan de 256KB `last-applied`-annotation (CNPG, Tailscale) syncen met `ServerSideApply`.

## RAG volledig in-cluster ("sovereign") i.p.v. externe AI-API's

De Wordsworth-straat gebruikt bewust géén externe LLM- of embedding-API: Ollama draait de
modellen lokaal (CPU-only, dus traag maar soeverein), OpenSearch is de index en
OpenAnonymiser redigeert PII — alles ClusterIP, niets verlaat het lab. De trade-off is
snelheid: een klein model (`llama3.2:3b`) en minuten-lange cold-starts zijn de prijs voor
documenten die nooit naar een derde partij gaan.

## Tailnet-intern exposen i.p.v. publiek via de Gateway

De Wordsworth-API is bereikbaar via de Tailscale-operator, niet via de publieke
Gateway. Een RAG-API over eigen documenten heeft geen publieke surface nodig;
tailnet-membership ís de authenticatie. De OAuth-credentials van de operator leven in
een out-of-band Secret — nooit in Git.

Voor de browser-based **Wordsworth Console** (GitHub Pages) kwam er naast de oorspronkelijke
http-LoadBalancer (`loadBalancerClass: tailscale`) een
**tailnet-private HTTPS-Ingress** bij (MagicDNS-cert): een https-pagina mag geen
http-API aanroepen (mixed content). Bewust **zonder** `tailscale.com/funnel`-annotatie
— dit is soevereine PII-infra en blijft binnen de tailnet; CORS staat alleen open voor
de Console-origin. Tailnet-membership blijft de buitenste schil; daarbinnen is
caller-auth (API-keys) opt-in aangezet als tweede laag.

**Eén ingang in plaats van twee** (2026-11-01, wordsworth#192): toen de HTTPS-Ingress
redundant draaide op een `ProxyGroup` over twee nodes, stapten de CLI en de installer
over op dezelfde https-hostname en verviel de http-`:8000`-LoadBalancer. Dat betekent
één endpoint om te beveiligen en te monitoren, en de CLI krijgt dezelfde
TLS en dezelfde redundantie als de Console.

## Reversibel pseudonimiseren met eigen key store (OpenBao) i.p.v. onomkeerbaar redigeren

Fase B van de Wordsworth-straat vervangt PII niet langer onomkeerbaar: per ingest worden
data-keys aangemaakt die **OpenBao-Transit-wrapped** in de database liggen. De KEK zelf
verlaat OpenBao nooit; Wordsworth krijgt alleen een scoped token dat onder die ene KEK
mag wrappen/unwrappen — geen root-rechten. Redactie blijft de standaard, maar herleiding
is mogelijk voor wie daar recht op heeft — zonder externe KMS, passend bij de
soevereiniteits-keuze hierboven.

De kroonjuwelen (unseal-key + root-token) ontstaan alleen in de terminal van de operator
— nooit in Git, het cluster of een agent-context. Lab-compromis: de unseal-key staat wél
als Secret in etcd, zodat een `postStart`-hook na pod-restarts automatisch unsealt en de
straat zichzelf heelt. Productie moet echte auto-unseal gebruiken (Transit vanaf een
tweede instance, of een HSM/KMS) en nooit een statische unseal-key mounten.

## OpenAnonymiser: chunking + horizontaal schalen i.p.v. één grote pod

GLiNER's attention groeit kwadratisch met de documentlengte: hele documenten in één call
joegen de pod door zijn geheugen heen (OOM-loops). De oplossing is tweeledig: de
**client chunkt** (kleine calls begrenzen het geheugen per call) en de service schaalt
**horizontaal** — 3 replica's, één per worker, zodat de chunks van één document over de
cluster-CPU's uitwaaieren. Daardoor konden de memory-limits juist omlaag en past de
service naast OpenSearch, Ollama en Postgres op de 16Gi-workers.

Bijvangst van 1-CPU-workers: de health-endpoint blokkeert tijdens inference, dus
readiness/liveness zijn **TCP-probes** — een drukke pod blijft in de endpoints en wordt
niet gekilld; een écht hangend proces accepteert ook geen connecties meer.

## Hoge beschikbaarheid: replicatie in de applicatie, niet in storage

De Wordsworth-straat gaat stap voor stap van één pod naar meerdere nodes (de
wordsworth-change *hoge-beschikbaarheid*). Het uitgangspunt: **niets delen**. Elke
instance heeft een eigen local-path-volume op de eigen worker, en de applicatie
zorgt voor de redundantie — past bij de keuze voor `local-lvm` zonder Ceph hierboven.

- **OpenSearch: drie nodes, niet twee.** Met twee houdt de overlevende na één uitval
  geen meerderheid om een cluster-manager te kiezen, en neemt hij geen writes meer
  aan. Met drie repliceert OpenSearch de shards over de nodes; een node waarvan de
  worker weg is, blijft Pending terwijl de andere twee serveren.
- **De oude index bleef een week als rollback.** De embeddings bestaan alleen in de
  index, dus de single-node bleef na de omschakeling staan en is pas op 2026-10-03
  verwijderd, toen niets hem een week nodig had gehad. Het
  kopiëren is geverifieerd: evenveel documenten, elke `_source` identiek, vectoren
  inbegrepen. BM25 rankt wel iets anders: de oude index telde verwijderde documenten
  nog mee in zijn statistieken, de nieuwe rankt over het corpus zoals het is.
- **Ollama: twee instances, elk met eigen modellen.** Ollama heeft geen andere staat
  dan de modelbestanden, dus er valt niets te delen.
- **Modellen op digest gepind, per pod gecontroleerd.** Vroeger pullde een
  PostSync-Job via de Service op een zwevende tag. Met twee instances kunnen er dan
  twee versies van `bge-m3` naast elkaar staan en belanden hun vectoren door elkaar in
  één index. kNN vergelijkt dan getallen van twee verschillende modellen, en niemand
  merkt het. Nu start een pod met een ander model gewoon niet; een model wisselen is
  bewust een pin wijzigen én het corpus opnieuw embedden.
- **API en oauth2-proxy: twee replica's, harde anti-affinity.** Twee replica's op één
  node zijn de redundantie van één node met twee keer zoveel pods. De proxy kan veilig
  twee replica's hebben: sessies zijn cookies, getekend met één gedeeld geheim.

## Ollama: limieten meten, en vragen in de rij

Op 2026-09-26 werden beide Ollama-pods OOM-gekilld door twee gelijktijdige `/ask`-calls.
Dat was geen pech: met beide modellen geladen is het anonieme geheugen 5321 MiB, méér
dan de toenmalige limit van 5Gi (5120 MiB). Twee keuzes volgden, beide op meting
(2026-09-28, via Wordsworths eigen `/ask`-pad):

- **Limit 7Gi.** De piek onder de zwaarste belasting (twee vragen plus embeddings) was
  6800 MiB; een deel daarvan is file cache van het inlezen van de modellen, en dus
  terug te winnen. 7Gi is de limit waaronder dat slechtste geval is gemeten.
- **Eén request per model tegelijk** (`OLLAMA_NUM_PARALLEL=1`). Twee parallelle
  generaties duurden elk ~650 s. In de rij is de eerste na ~235 s klaar en de tweede
  na ~640 s — het eerste antwoord komt bijna drie keer zo snel, het tweede wordt er
  niet trager van. Het is per model, dus een embedding wacht nooit achter een
  generatie. Bijvangst: een lagere geheugenpiek (6013 MiB in plaats van 6600).

Gevolg voor de keten: een wachtende vraag duurt langer dan de standaard-timeout van
600 s, dus staat `WORDSWORTH_LLM_TIMEOUT` op 900 s.

## Hybride zoeken: de gefuseerde rangorde houden

Hybride zoeken fuseert BM25 en kNN, maar sorteerde het resultaat daarna opnieuw op
cosine over het **hele document**. Lange documenten werden daardoor vrijwel nooit
gevonden. Sinds 2026-10-04 blijft de gefuseerde rangorde staan
(`WORDSWORTH_HYBRID_FINAL_RANK=rrf`).

| Recall@8 (Woo-collectie) | kort | middel | lang |
|---|---|---|---|
| cosine over het hele document | 0,692 | 0,103 | 0,000 |
| gefuseerde rangorde | 0,731 | 0,345 | 0,400 |

De keuze zit achter een instelling en is eerst met de oude waarde als standaard
uitgerold, zodat het gedrag pas veranderde met een zichtbare config-commit. Sinds
2026-10-05 is de gefuseerde rangorde ook de standaard in de code; de instelling blijft
expliciet in de ConfigMap staan. Het is een
**tussenstap**: de eigenlijke oplossing is werken met passages in plaats van hele
documenten. `/ask` doet dat sinds 2026-12-27.

## `/ask` leest passages, geen hele documenten

`/ask` gaf het model de vijf best gevonden documenten in hun geheel. Die passen niet in
het venster van 4096 tokens van `llama3.2:3b`, en Ollama laat dan **zonder foutmelding**
het begin van de prompt vallen: het goede document kon gevonden zijn zonder dat het model
het zag (wordsworth#653).

| Aanpak | Goede document bereikt het model (offline schatting) |
|---|---|
| 5 hele documenten | 13 % |
| beste 5 passages uit de eerste 20 treffers | 78 % |

- **Passend maken in plaats van laten afkappen.** `/ask` stemt de prompt af op het venster
  en stuurt die waarde mee (`WORDSWORTH_LLM_NUM_CTX=4096`). Dat is wat Ollama al
  gebruikte, dus het model hoeft niet opnieuw te laden.
- **Eerst controleren, dan omzetten.** Alle 409 geïndexeerde documenten hadden
  passagevectoren voordat de instelling aanging. Terug is één regel weghalen.

## Lantri maskeert met een eigen instance, en stopt als die ontbreekt

Lantri kan namen vervangen door placeholders voordat tekst naar een model gaat
(theauditflow ADR 0014). Drie keuzes:

- **Eigen OpenAnonymiser, niet die van Wordsworth.** Zelfde image, aparte instance in de
  eigen namespace; de herkenner wordt niet gedeeld met een andere app.
- **Geen egress.** De modellen zitten in het image, dus de herkenner hoeft nergens heen. De
  NetworkPolicy laat alleen Lantri's worker en API binnen.
- **Fail-closed.** Staat maskeren aan en is de herkenner onbereikbaar, dan stopt de scan
  vóór de eerste modelaanroep, in plaats van ongemaskeerd door te gaan.

## Netwerklogboek i.p.v. een metrics-stack

Aanleiding (2026-09-28): vijf keer in vijf dagen vielen alle Cloudflare-tunnels
tegelijk om, en de switch van het cluster hangt aan een wifi-extender. Zonder metrics
was achteraf niet te zien of de uplink wegviel, of welke node er op dat moment data
doorheen duwde.

Gekozen is het kleinste dat die vraag beantwoordt: een shell-lus per node en één op
agent-lxc, die regels wegschrijven. Het cluster heeft geen Prometheus, en voor deze ene
diagnosevraag is die ook niet neergezet.

- **Twee meetpunten.** Van buiten het cluster (agent-lxc) zie je óf en wáár de
  verbinding wegvalt; op de nodes zie je wie het verkeer maakt.
- **Een image dat al op elke node staat** (`curlimages/curl`): uitrollen hoeft niets
  over de verdachte verbinding te downloaden.
- **Regels worden van het cluster weggehaald**, elke 10 minuten: podlogs verdwijnen
  bij een herstart, juist het moment waar het om gaat. Altijd de laatste 3 uur,
  ontdubbeld — met alleen "sinds de vorige ronde" bleef een gat na een internetstoring
  voorgoed leeg.

## PostgreSQL via CNPG-operator i.p.v. handmatige StatefulSet

CloudNativePG beheert `homelab-pg`: 3 instances met anti-affinity over de workers
(`preferred`, niet `required` — bij node-uitval liever herstarten op een andere node dan
eeuwig Pending), digest-gepinde PG17-image, en app-credentials die de **operator zelf
genereert** — geen handmatig secret, geen plaintext in Git. Failover en switchover zijn
operator-logica in plaats van runbook-stappen.

## SeaweedFS i.p.v. MinIO achter de S3-seam

MinIO's open-source-editie is dood: binaries gestopt in oktober 2025, repo gearchiveerd
op 2026-04-25 — geen security-updates meer. Omdat alle consumers via een **generieke
S3-seam** praten (endpoint + credentials in env, path-style), was de vervanger een
endpoint-flip, geen herbouw. Gekozen is **SeaweedFS** (`weed server -s3`): al CI-bewezen
in de wordsworth-testsuite, en een statische Go-binary zonder de glibc-x86-64-v2-eis
die MinIO had. De migratie liep in drie gearchiveerde OpenSpec-changes (2026-08-27):

1. **wordsworth** — rclone-sync van de bucket, 414 objecten checksum-gelijk, daarna
   endpoint-flip in de ConfigMap.
2. **cluster-MinIO eruit** — de enige andere bucket (`nextcloud`) bleek leeg
   (nextcloud-platform is nooit ge-applied), dus niets hield MinIO nog in leven.
3. **buzz-relay** — dezelfde swap in de compose-stack op de VM (21 objecten, 0 diff).

Ceph RGW blijft het lange-termijndoel; de S3-seam maakt die latere swap identiek aan
deze. De oude situatie staat in het [Archief](../archief/).

### Eén volume per groei, niet zeven

SeaweedFS maakt bij elke groei van een collectie standaard **zeven** volumes tegelijk
aan (`[master.volume_growth] copy_1` in `master.toml`). Dat past bij
een cluster van volumeservers, niet bij één all-in-one pod met **14 slots**:

| Collectie | Slots |
|---|---|
| `wordsworth` (de documenten) | 7 |
| metadata-log van de filer (`/topics`, de naamloze collectie) | 7 |
| vrij | 0 |

Een volgende groei van `wordsworth` had zeven vrije slots tegelijk nodig gehad — die
waren er niet. Sinds 2026-10-07 staat `WEED_MASTER_VOLUME_GROWTH_COPY_1=1`: een
collectie groeit met één volume (maximaal 1 GiB, `-master.volumeSizeLimitMB=1024`) per
keer en gebruikt alleen de slots die ze echt vult.

Dit ging over de all-in-one pod. In de HA-vorm hieronder groeien gerepliceerde volumes met
**twee** tegelijk (`WEED_MASTER_VOLUME_GROWTH_COPY_2=2`) en heeft elke volumeserver 20 slots.

### Van één pod naar drie nodes (2026-11-08)

De documenten stonden al op twee nodes, maar de metadata (welke S3-key is welk bestand)
stond op één. Viel node-01 uit, dan waren de kopieën er nog en kon S3 ze niet vinden.

- **Metadata in Postgres.** `homelab-pg` draait al met drie instances, dus de filers
  worden stateless. De prijs: S3 hangt nu af van de database.
- **Drie masters, drie volumeservers.** Drie masters houden een meerderheid na één uitval.
  Met drie volumeservers vindt een nieuw volume ook dan nog twee plekken.
- **Vrije slots tellen mee.** De eerste poging (31 oktober) is teruggedraaid: met node-01
  weg waren er geen twee servers met een vrij slot en faalden de writes.

Verslag: [SeaweedFS HA-migratie](../runbooks/seaweedfs-ha-migration.md).

## netnl: facade in-cluster, batch-instance op de VPS

De Internet.nl-batch-instance vereist een **vast publiek IPv4+IPv6** — dat kan een
ge-NAT homelab niet leveren, dus de instance draait op een VPS (tailnet-only
afgeschermd). De **facade** (tenant-auth, retention, provenance) draait wél in-cluster:
daar is de GitOps-machinerie, en de VPS houdt maar één taak. Drie afgeleide keuzes:

- **Twee publieke ingangen, dezelfde facade.** De Tailscale Funnel was er eerst
  (nul extra infra: geen Caddy-edge, geen port-forward); de **Cloudflare Tunnel** kwam
  erbij voor de merknaam `api.westerweel.work`. Beide outbound-only — de router blijft
  dicht.
- **Egress via CoreDNS-rewrite, niet via hostAliases.** De instance-nginx doet strikte
  SNI, dus de facade móet de echte hostnaam gebruiken. Een gepind ClusterIP +
  `hostAliases` brak omdat de tailscale-operator de egress-Service naar `ExternalName`
  muteert; een CoreDNS-rewrite volgt de Service-naam en overleeft dat. De Argo CD-app
  heeft `ignoreDifferences` op de Service-spec zodat selfHeal en de operator niet om
  de spec vechten.
- **Upstream-credential out-of-band** (Secret `netnl-upstream`), zelfde patroon als
  wordsworth; OpenBao-injectie is de latere hardening-stap.

## Twee connectors op één Cloudflare Tunnel

Eén cloudflared-pod is een single point of failure met een zichtbaar gevolg: valt het
proces weg, dan antwoordt het Cloudflare-edge met **HTTP 530** tot de pod terug is. En
cloudflared valt weg — het stopt bij een falende SRV-lookup en bij "no more connections
active", in beide gevallen zónder retry. Drie herstarts in zestien uur waren drie
storingsvensters op `api.westerweel.work`.

De duurzame fix is niet het proces stabieler maken maar de storing onzichtbaar: Cloudflare
staat **meerdere connectors op één tunnel-ID** toe, dus neemt de tweede replica het
verkeer over terwijl de eerste herstart. Anti-affinity is bewust `preferred` en niet
`required` — op drie kleine nodes moet een replica nog ergens terechtkunnen als er eentje
in onderhoud is.

## cloudflared over TCP: UDP mijden

De tweede replica verborg de storingen, maar de herstarts gingen door. Beide
overgebleven foutbeelden bleken **UDP**: de DNS-lookup naar de publieke fallback-resolver
liep in een timeout, en de QUIC-verbinding naar het edge viel om (waarna cloudflared
afsluit). Eén gemeenschappelijke oorzaak in het UDP-pad naar buiten is waarschijnlijker
dan twee losse toevalligheden.

Daarom mijdt de tunnel UDP op beide fronten: `use-vc` dwingt DNS over TCP en
`--protocol http2` vervangt QUIC. De prijs is iets meer latency; de winst is een pad dat
dit cluster betrouwbaar draagt. Een tweede resolver en `attempts: 3` komen erbovenop,
omdat cloudflared de opstart-lookup maar één keer doet en bij falen stopt.

## Geplande meting op het cluster i.p.v. GitHub Actions

De dagelijkse showcase-meting stond als GitHub Actions-schedule. Gedeelde runners voeren
zo'n schedule vertraagd uit en slaan hem soms over — runs die om 05:17 hoorden te vallen
landden op 09:06 en 09:41, en één dag draaide hij helemaal niet. Voor een meting die de
showcase-data levert is dat het verschil tussen een dataset en een gatenkaas. Een CronJob
op eigen cluster vuurt wél op tijd; het cluster draait toch al.

Drie keuzes eromheen:

- **Meten via het publieke endpoint**, niet via de in-cluster Service of de database.
  De meting loopt daarmee dezelfde weg als een echte tenant — inclusief tunnel, facade
  en tenant-auth — en is dus ook een dagelijkse end-to-end-check van die keten.
- **Meten en publiceren in gescheiden containers.** De initContainer draait de
  ongewijzigde CLI uit hetzelfde image als de facade; alleen de publish-container heeft
  git+ssh en de schrijfsleutel. Zo komt de deploy key nooit in de meet-container.
- **Deploy key, geen PAT.** Een deploy key geeft schrijfrechten op precies één repo; een
  PAT zou voor álle repo's van het account gelden. Dezelfde afweging als overal: de
  smalste credential die het werk nog doet.

De gemeten set is bewust vast en eigendom van de operator — meet alleen hosts die je
zelf beheert.

## Images pinnen op digest, deploys als Git-commits

Een tag is geen pin. `latest` verschuift zichtbaar, maar een commit-SHA-tag
(`sha-<commit>`) kan óók verschuiven: niets houdt tegen dat die tag opnieuw naar andere
bytes wordt gepubliceerd. Daarom zijn de Wordsworth-images (api én init-job) gepind op
**digest** (`ghcr.io/mwest2020/wordsworth@sha256:…`); de netnl-images combineren tag en
digest (`:sha-<commit>@sha256:…`), waarbij de digest bindt.

Bij Wordsworth, dat persoonsgegevens verwerkt, is "welke code heeft dit document gezien"
een auditvraag en geen nieuwsgierigheid. Het besluit staat als ADR-0006 in de
wordsworth-repo; een CI-check (`scripts/pin_check.py`) maakt een tag in de manifests rood.

Elke deploy blijft een zichtbare Git-commit die de bijbehorende `sha-<commit>` noemt —
reproduceerbaar, bisect-baar en terug te rollen met een revert.

## Grant-uitgifte als eigen, smallere kring

Een reveal-grant is de sleutel tot klare PII. "Iedereen met een API-key" is daarvoor een
te grote kring, dus bepaalt `WORDSWORTH_GRANT_ISSUER_LABELS` welke caller-labels grants
mogen uitgeven of intrekken (nu `console`, `cli` en de beheerder, op geverifieerd
e-mailadres). Bewust **fail-closed**: leeg
betekent niemand, anders dan bij de corpus-read-scope. Aanleiding
was een security-review waarin `POST /grants` geen eigen autorisatie had.

## Docs extern gehost, niet in-cluster

Deze kennisbank (Docusaurus, statische build) wordt **buiten** het cluster gehost, zodat
ze leesbaar blijft als het cluster zelf onbereikbaar is — juist tijdens een incident
wanneer je de runbooks nodig hebt.

## `cluster-config/` valt buiten de drift-gate (2026-09-23)

De docs-gate laat een PR falen die code-paden raakt zonder dat er iets onder
`docusaurus/docs/` meebeweegt. `cluster-config/` stond daarbij, en dat werkte
averechts: verreweg de meeste wijzigingen daar zijn **image-pins** — één digest,
in twee manifesten, met niets te documenteren. Op 2026-09-22 alleen al drie
stuks, elk met het label `docs-drift-ok` erop.

De gate is met opzet puur padgebaseerd, zonder inhoudsanalyse. Hij kán een
digest dus niet van een gedragswijziging onderscheiden. Het label op vrijwel elke
uitrol zetten maakt van een uitzondering een gewoonte, en een label dat routine
is, is geen signaal meer.

**Wat dit kost, hardop:** een écht nieuw manifest of een gewijzigde configmap in
`cluster-config/` vraagt nu geen docs-wijziging meer. Dat is de ruil. Het
alternatief was slechter — zie de docs-gates-how-to in de handbook: een gate die
je niet eerlijk kunt halen, leert mensen hem te omzeilen, en daarna doet hij ook
niets meer waar hij wél klopt.

`ansible/`, `terraform/`, `apps/`, `kubernetes/`, `docker/`, `claude-lxc-iac/`
en `scripts/` blijven staan. Daar is een wijziging bijna altijd gedrag, en bij
`scripts/` hangt er een afsluitscript in dat de hele homelab omlaag brengt.
