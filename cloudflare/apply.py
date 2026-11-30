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
  dns        a record is matched on type, name and content and created when
             missing; proxied/ttl/priority are fixed in place. A changed content
             patches the live record instead of adding one: always for CNAME and
             SPF/DMARC/DKIM TXT, for A/AAAA only with --replace (else refuse).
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
# A TXT record whose content starts with one of these is one-per-name: a new
# content replaces the old record rather than adding a second one.
SINGLE_TXT = ("v=spf1", "v=DMARC1", "v=DKIM1")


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


def subset(want, have) -> bool:
    """Every field the file sets has that value live (recursively for objects).
    The API adds ids, versions and defaults of its own; those are no difference.
    Fields the file sets are sent as written, so nothing is dropped."""
    if isinstance(want, dict):
        return isinstance(have, dict) and all(subset(v, have.get(k)) for k, v in want.items())
    return want == have


# Compared exactly: a field removed from the file must show as a change.
EXACT = ("description", "expression", "action", "action_parameters", "enabled")


def same_rule(want: dict, have: dict) -> bool:
    want = {"enabled": True, **want}
    if any(want.get(k) != have.get(k) for k in EXACT):
        return False
    # ratelimit (and the rest) may carry API defaults the file doesn't set.
    return all(subset(v, have.get(k)) for k, v in want.items() if k not in EXACT)


def same_rules(want: list[dict], have: list[dict]) -> bool:
    return len(want) == len(have) and all(same_rule(w, h) for w, h in zip(want, have))



def record_key(r: dict) -> tuple:
    content = r["content"]
    if r["type"] == "TXT":   # the API may return TXT content quoted, the file holds it bare
        content = content.strip('"').replace('" "', "")
    if r["type"] in ("AAAA",):
        content = content.lower()
    return (r["type"], r["name"].lower(), content)


def replaces(r: dict, cur: dict) -> bool:
    """Is `cur` (live, same type and name, other content) the record that `r` replaces?"""
    if r["type"] == "CNAME":
        return True
    if r["type"] == "TXT":
        new, old = r["content"], record_key(cur)[2]
        return any(new.startswith(p) and old.startswith(p) for p in SINGLE_TXT)
    return False


def run(cf: CF, spec: dict, apply: bool, create_zone: bool, replace: bool = False) -> int:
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
        want = rules   # sent as written; compared field by field
        try:
            have = cf.call("GET", f"/zones/{zid}/rulesets/phases/{phase}/entrypoint").get("rules", [])
        except SystemExit as e:   # no entrypoint yet: 404
            if "HTTP 404" not in str(e):
                raise
            have = []
        if not same_rules(want, have):
            changes += 1
            print(f"  ruleset {phase}: {len(have)} rule(s) -> {len(want)}: " + "; ".join(r.get("description", "?") for r in want))
            if apply:
                cf.call("PUT", f"/zones/{zid}/rulesets/phases/{phase}/entrypoint", {"rules": want})

    if "dns" in spec:
        existing = cf.call("GET", f"/zones/{zid}/dns_records", query={"per_page": 500})
        by_key = {record_key(r): r for r in existing}
        def full(r: dict) -> dict:
            r = {"ttl": 1, "proxied": False, **r}
            n = r["name"].rstrip(".")
            r["name"] = name if n in ("@", name) else n if n.endswith("." + name) else f"{n}.{name}"
            return r

        records = [full(r) for r in spec["dns"]]
        in_file = {record_key(r) for r in records}   # never replace a live record the file also wants
        wanted = set()
        for r in records:
            k = record_key(r)
            wanted.add(k)
            cur = by_key.get(k)
            if cur is None:
                old = next((x for kk, x in by_key.items()
                            if kk[:2] == k[:2] and kk not in in_file and kk not in wanted and replaces(r, x)), None)
                if old is not None:
                    # A changed content: patch the record in place, never a second SPF/DMARC/DKIM or CNAME.
                    wanted.add(record_key(old))
                    changes += 1
                    print(f"  dns ~ {r['type']} {r['name']}: content {record_key(old)[2][:50]} -> {r['content'][:50]}")
                    if apply:
                        cf.call("PATCH", f"/zones/{zid}/dns_records/{old['id']}", r)
                    continue
                same_name = [kk for kk in by_key if kk[:2] == k[:2] and kk not in wanted and kk not in in_file]
                if same_name and r["type"] in ("A", "AAAA") and not replace:
                    raise SystemExit(f"  dns {r['type']} {r['name']}: live has {[kk[2] for kk in same_name]}, the file "
                                     f"{r['content']}. Adding would split traffic; rerun with --replace to change it")
                if same_name and replace:
                    old = by_key[same_name[0]]
                    wanted.add(same_name[0])
                    changes += 1
                    print(f"  dns ~ {r['type']} {r['name']}: content {same_name[0][2]} -> {r['content']} (--replace)")
                    if apply:
                        cf.call("PATCH", f"/zones/{zid}/dns_records/{old['id']}", r)
                    continue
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
    ap.add_argument("--replace", action="store_true",
                    help="an A/AAAA whose content changed replaces the live record of that name (otherwise: refuse)")
    a = ap.parse_args()
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token:
        raise SystemExit("CLOUDFLARE_API_TOKEN is not set")
    spec = json.loads(a.zone_file.read_text())
    return run(CF(token), spec, a.apply, a.create_zone, a.replace)


if __name__ == "__main__":
    sys.exit(main())
