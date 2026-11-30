#!/usr/bin/env python3
"""Cloudflare zone config as code: zone settings, rulesets and DNS records.

    cloudflare/apply.py zones/westerweel.work.json            # plan only
    cloudflare/apply.py zones/westerweel.work.json --apply    # make it so
    cloudflare/apply.py zones/bazibo.nl.json --apply --create-zone

Token: CLOUDFLARE_API_TOKEN (zone settings, rulesets and DNS edit on the zone),
CLOUDFLARE_ACCOUNT_ID for --create-zone. Both from an env file outside git
(runbook cloudflare-edge); this script never prints them.

What it manages, per zone file:
  settings   PATCH /settings/<id> when the value differs.
  rulesets   per phase, the zone entrypoint holds exactly the rules in the
             file (PUT replaces the entrypoint, so a rule added in the
             dashboard in such a phase is removed on the next --apply).
  dns        each record is created when no record with that type, name and
             content exists, and updated when proxied/ttl/priority differ.
             Records in the zone but not in the file are listed, never deleted.
Python stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.cloudflare.com/client/v4"
RULE_KEYS = ("description", "expression", "action", "action_parameters", "ratelimit", "enabled")


class CF:
    def __init__(self, token: str):
        self.token = token

    def call(self, method: str, path: str, body: dict | None = None, query: dict | None = None):
        url = API + path + ("?" + urllib.parse.urlencode(query) if query else "")
        req = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {self.token}",
                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)["result"]
        except urllib.error.HTTPError as e:
            try:
                errs = json.load(e).get("errors")
            except ValueError:
                errs = e.reason
            raise SystemExit(f"{method} {path}: HTTP {e.code} {errs}") from None


def norm_rule(r: dict) -> dict:
    out = {k: r[k] for k in RULE_KEYS if k in r}
    out.setdefault("enabled", True)
    if "ratelimit" in out:   # the API echoes defaults we don't set
        out["ratelimit"] = {k: v for k, v in out["ratelimit"].items() if k in
                            ("characteristics", "period", "requests_per_period", "mitigation_timeout")}
    return out


def record_key(r: dict) -> tuple:
    content = r["content"]
    if r["type"] == "TXT":   # the API may return TXT content quoted, the file holds it bare
        content = content.strip('"').replace('" "', "")
    if r["type"] in ("AAAA",):
        content = content.lower()
    return (r["type"], r["name"].lower(), content)


def run(cf: CF, spec: dict, apply: bool, create_zone: bool) -> int:
    name = spec["zone"]
    zones = cf.call("GET", "/zones", query={"name": name})
    if not zones:
        if not create_zone:
            print(f"zone {name}: does not exist (use --create-zone)")
            return 1
        acct = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
        if not acct:
            raise SystemExit("CLOUDFLARE_ACCOUNT_ID is not set")
        print(f"zone {name}: create")
        if not apply:
            return 0
        zone = cf.call("POST", "/zones", {"name": name, "account": {"id": acct}, "type": "full"})
    else:
        zone = zones[0]
    zid = zone["id"]
    print(f"zone {name}: {zone['status']}, nameservers {', '.join(zone.get('name_servers', []))}")
    changes = 0

    for sid, want in spec.get("settings", {}).items():
        have = cf.call("GET", f"/zones/{zid}/settings/{sid}")["value"]
        if have != want:
            changes += 1
            print(f"  setting {sid}: {json.dumps(have)} -> {json.dumps(want)}")
            if apply:
                cf.call("PATCH", f"/zones/{zid}/settings/{sid}", {"value": want})

    for phase, rules in spec.get("rulesets", {}).items():
        want = [norm_rule(r) for r in rules]
        try:
            have = [norm_rule(r) for r in cf.call("GET", f"/zones/{zid}/rulesets/phases/{phase}/entrypoint").get("rules", [])]
        except SystemExit as e:   # no entrypoint yet: 404
            if "HTTP 404" not in str(e):
                raise
            have = []
        if have != want:
            changes += 1
            print(f"  ruleset {phase}: {len(have)} rule(s) -> {len(want)}: " + "; ".join(r.get("description", "?") for r in want))
            if apply:
                cf.call("PUT", f"/zones/{zid}/rulesets/phases/{phase}/entrypoint", {"rules": want})

    if "dns" in spec:
        existing = cf.call("GET", f"/zones/{zid}/dns_records", query={"per_page": 500})
        by_key = {record_key(r): r for r in existing}
        wanted = set()
        for r in spec["dns"]:
            r = {"ttl": 1, "proxied": False, **r}
            if r["name"] == "@":
                r["name"] = name
            elif not r["name"].endswith(name):
                r["name"] = f"{r['name']}.{name}"
            k = record_key(r)
            wanted.add(k)
            cur = by_key.get(k)
            if cur is None:
                changes += 1
                print(f"  dns + {r['type']} {r['name']} {r['content'][:60]} proxied={r['proxied']}")
                if apply:
                    cf.call("POST", f"/zones/{zid}/dns_records", r)
                continue
            diff = {f: r[f] for f in ("proxied", "ttl", "priority") if f in r and cur.get(f) != r[f]}
            if diff:
                changes += 1
                print(f"  dns ~ {r['type']} {r['name']}: {diff}")
                if apply:
                    cf.call("PATCH", f"/zones/{zid}/dns_records/{cur['id']}", diff)
        for k, r in by_key.items():
            if k not in wanted:
                print(f"  dns ? {r['type']} {r['name']} {r['content'][:60]}: in the zone, not in the file (left alone)")

    print(f"  {changes} change(s) {'applied' if apply else 'planned (plan only; --apply to make them)'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("zone_file", type=Path)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--create-zone", action="store_true")
    a = ap.parse_args()
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token:
        raise SystemExit("CLOUDFLARE_API_TOKEN is not set")
    spec = json.loads(a.zone_file.read_text())
    return run(CF(token), spec, a.apply, a.create_zone)


if __name__ == "__main__":
    sys.exit(main())
