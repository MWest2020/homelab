#!/bin/bash
# Realm westerweel uit git toepassen. Draait in de PostSync-Job
# keycloak-realm-sync (realm-sync-job.yaml) met alleen kcadm.sh, bash en sed
# (het Keycloak-image heeft geen jq). Elke stap is idempotent: twee keer
# draaien geeft hetzelfde realm.
#
# Wat dit NIET doet: verwijderen. partialImport en `update realms/...`
# voegen toe en overschrijven, maar een client, rol of IdP die uit git
# verdwijnt blijft in Keycloak staan. Weghalen gaat met de hand (runbook
# keycloak.md, "Realm in git").
#
# Omgeving: KC_ADMIN_USER, KC_ADMIN_PASSWORD, de *_CLIENT_SECRET-variabelen
# en optioneel GOOGLE_CLIENT_ID + GOOGLE_CLIENT_SECRET (Secret keycloak-google,
# optional in de Job). KC_URL, REALM_DIR en SYNC_DIR alleen voor een test
# buiten het cluster.
set -euo pipefail
K=/opt/keycloak/bin/kcadm.sh
[ -x "$K" ] || K=kcadm.sh
KC_URL=${KC_URL:-http://keycloak-server:8080}
REALM_DIR=${REALM_DIR:-/realm}
SYNC_DIR=${SYNC_DIR:-/sync}
TMP=${TMPDIR:-/tmp}
R=westerweel

for i in $(seq 1 30); do
  if $K config credentials --server "$KC_URL" --realm master \
       --user "$KC_ADMIN_USER" --password "$KC_ADMIN_PASSWORD" >/dev/null 2>&1; then
    break
  fi
  echo "keycloak nog niet bereikbaar ($i/30)"; sleep 10
done
$K config credentials --server "$KC_URL" --realm master \
  --user "$KC_ADMIN_USER" --password "$KC_ADMIN_PASSWORD" >/dev/null

sed -e "s|\${WANDERER_CLIENT_SECRET}|$WANDERER_CLIENT_SECRET|g" \
    -e "s|\${WORDSWORTH_CLIENT_SECRET}|$WORDSWORTH_CLIENT_SECRET|g" \
    -e "s|\${LANTRI_CLIENT_SECRET}|$LANTRI_CLIENT_SECRET|g" \
    "$REALM_DIR/realm-westerweel.json" > "$TMP/realm.json"

# 1. Realm-instellingen (wachtwoordbeleid, brute-force, sessies,
#    beveiligingskoppen). De update-aanroep leest hetzelfde bestand;
#    Keycloak negeert daarbij de geneste clients/rollen/groepen.
$K update realms/$R -f "$TMP/realm.json"

# 2. Clients en rollen: die doet een partial import, want de realm-update
#    raakt ze niet. OVERWRITE = het bestand wint. Verwijdert niets.
$K create partialImport -r $R -s ifResourceExists=OVERWRITE -o -f "$TMP/realm.json" >/dev/null

# 3. Tweefactor verplicht voor wachtwoordlogins. De required action is een
#    eigen deelresource en komt niet mee met de realm-update of de partial
#    import; hij staat wél in realm-westerweel.json zodat het bestand blijft
#    zeggen wat er hoort te gelden. defaultAction=true: elke NIEUWE
#    gebruiker moet het instellen. Een Google-login maakt geen gebruikers
#    (stap 4), dus raakt dit niet.
$K update authentication/required-actions/CONFIGURE_TOTP -r $R \
  -s enabled=true -s defaultAction=true

# 4. First-broker-login-flow voor Google: koppel ALLEEN aan een bestaande
#    gebruiker met hetzelfde e-mailadres, zonder wachtwoord te vragen. Geen
#    "User creation or linking", dus een onbekend Google-account krijgt een
#    foutmelding en geen account. Geen OTP-stap: Google heeft zelf 2FA. De
#    browser-flow (wachtwoord + OTP) blijft ongemoeid.
#    Flows zitten niet in partialImport of de realm-update, vandaar REST.
F=google-first-login
WANT="idp-detect-existing-broker-user idp-auto-link"
$K get authentication/flows -r $R --fields alias --format csv --noquotes > "$TMP/flows.txt"
if ! grep -qx "$F" "$TMP/flows.txt"; then
  $K create authentication/flows -r $R -s alias=$F -s providerId=basic-flow \
    -s topLevel=true -s builtIn=false \
    -s 'description=Google: alleen koppelen aan een bestaande gebruiker (git: realm-sync.sh)'
fi
# Convergeren: precies de twee stappen, in die volgorde, allebei REQUIRED.
# Wijkt de flow af (handwerk in de console), dan wordt hij leeggemaakt en
# opnieuw opgebouwd; hij blijft bestaan, dus de koppeling met de IdP ook.
flow_state() {
  $K get authentication/flows/$F/executions -r $R \
    --fields providerId,requirement --format csv --noquotes | tr '\n' ' '
}
expected="idp-detect-existing-broker-user,REQUIRED idp-auto-link,REQUIRED "
if [ "$(flow_state)" != "$expected" ]; then
  for id in $($K get authentication/flows/$F/executions -r $R --fields id --format csv --noquotes); do
    $K delete authentication/executions/$id -r $R
  done
  for p in $WANT; do
    $K create authentication/flows/$F/executions/execution -r $R -s provider=$p
  done
  $K get authentication/flows/$F/executions -r $R --fields id,priority --format csv --noquotes \
    | while IFS=, read -r id prio; do
        $K update authentication/flows/$F/executions -r $R \
          -b "{\"id\":\"$id\",\"requirement\":\"REQUIRED\",\"priority\":$prio}"
      done
  [ "$(flow_state)" = "$expected" ] || { echo "flow $F niet goed: $(flow_state)" >&2; exit 1; }
  echo "flow $F opgebouwd"
fi

# 5. Google als identity provider, alleen als het Secret keycloak-google
#    bestaat (optional in de Job). Bestaat het niet, dan wordt een eerder
#    aangemaakte IdP uitgezet en verder niets: het Secret is de schakelaar.
#    Bijwerken met PUT, niet via partialImport: OVERWRITE daar verwijdert de
#    IdP en maakt hem opnieuw, en dan verdwijnen de gekoppelde accounts.
if [ -n "${GOOGLE_CLIENT_ID:-}" ] && [ -n "${GOOGLE_CLIENT_SECRET:-}" ]; then
  sed -e "s|\${GOOGLE_CLIENT_ID}|$GOOGLE_CLIENT_ID|g" \
      -e "s|\${GOOGLE_CLIENT_SECRET}|$GOOGLE_CLIENT_SECRET|g" \
      "$SYNC_DIR/idp-google.json" > "$TMP/idp-google.json"
  if $K get identity-provider/instances/google -r $R >/dev/null 2>&1; then
    $K update identity-provider/instances/google -r $R -f "$TMP/idp-google.json"
    echo "Google-IdP bijgewerkt"
  else
    $K create identity-provider/instances -r $R -f "$TMP/idp-google.json"
    echo "Google-IdP aangemaakt"
  fi
  rm -f "$TMP/idp-google.json"
elif $K get identity-provider/instances/google -r $R >/dev/null 2>&1; then
  $K update identity-provider/instances/google -r $R -s enabled=false
  echo "Google-IdP uitgezet: Secret keycloak-google ontbreekt"
else
  echo "Google-IdP overgeslagen: Secret keycloak-google bestaat nog niet (runbook keycloak.md)"
fi
rm -f "$TMP/realm.json" "$TMP/flows.txt"
echo "realm $R bijgewerkt uit git"
