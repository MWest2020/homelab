import json

from secreport import analyze, digest


def _rep(gaps, findings=(), accepted=()):
    return {"meta": {"week": "2026-W49"}, "findings": list(findings), "gaps": list(gaps),
            "accepted_gaps": list(accepted)}


def test_accepted_gaps_leave_the_list():
    gaps = [{"what": "wordsworth: cookie-vlaggen KC_AUTH_SESSION_HASH: mist HttpOnly", "where": "x"},
            {"what": "iam: cookie-vlaggen KC_AUTH_SESSION_HASH: mist HttpOnly, SameSite", "where": "x"},
            {"what": "wordsworth: cookie-vlaggen OTHER: mist HttpOnly", "where": "x"},
            {"what": "TLS 1.2 accepteert 4 zwakkere suites op iam", "where": "Cloudflare edge-instellingen (SSL/TLS)"},
            {"what": "TLS 1.2 accepteert 2 zwakkere suites op bazibo.nl", "where": "bazibo.nl"}]
    open_, acc = analyze.split_accepted(gaps, json.loads(analyze.ACCEPTED_GAPS.read_text()))
    assert [g["what"] for g in acc] == [gaps[0]["what"], gaps[3]["what"]]
    assert all(g["reason"] for g in acc)
    assert gaps[1] in open_   # a cookie that also lost SameSite is no longer covered
    assert gaps[2] in open_ and gaps[4] in open_   # another cookie, and weak TLS off Cloudflare, stay open


def test_each_cookie_is_its_own_gap():
    l1 = {"headers": [{"site": "wordsworth", "url": "u", "missing": [], "cookies": ["A: mist HttpOnly", "B: mist Secure"]}]}
    whats = [g["what"] for g in analyze.gaps(l1, [], {}, {"status": "ok"})]
    assert "wordsworth: cookie-vlaggen A: mist HttpOnly" in whats and "wordsworth: cookie-vlaggen B: mist Secure" in whats


def test_tldr_compares_with_last_week(tmp_path):
    prev = _rep([{"what": "iam: ontbrekende headers Permissions-Policy", "where": ""},
                 {"what": "convergence: maar 2 van 7 dagen in de cache", "where": ""}])
    (tmp_path / "2026-11-29.json").write_text(json.dumps(prev))
    cur = _rep([{"what": "convergence: maar 6 van 7 dagen in de cache", "where": ""},
                {"what": "netnl-api: ontbrekende headers CSP", "where": ""}],
               accepted=[{"what": "TLS 1.2 accepteert 4 zwakkere suites", "where": "", "reason": "r"}])
    notes = tmp_path / "notes.md"
    notes.write_text("- 2026-12-05 other note")   # no trailing newline
    assert digest.append(cur, "2026-12-06", notes, tmp_path) == "appended"
    lines = notes.read_text().splitlines()
    assert lines[0] == "- 2026-12-05 other note"
    assert lines[1].startswith("- 2026-12-06 Security-report 2026-W49: 0 bevindingen, 2 open gaten (1 geaccepteerd)")
    assert lines[2].startswith("  - Belangrijkste gaten: netnl-api")   # exposure before log coverage
    assert "1 gaten dicht, 1 nieuw: netnl-api" in lines[3]           # "2 van 7" and "6 van 7" are the same gap
    assert 3 <= len(lines) - 1 <= 5
    assert digest.append(cur, "2026-12-06", notes, tmp_path) == "already there"
    assert len(notes.read_text().splitlines()) == len(lines)


def test_tldr_first_report(tmp_path):
    lines = digest.tldr(_rep([], findings=[{"severity": "high", "title": "t", "site": "s"}]), "2026-12-06", None)
    assert "1 bevindingen" in lines[0] and lines[1].startswith("  - Bevindingen: high t (s)")
    assert lines[-1] == "  - Geen eerder rapport om mee te vergelijken."


def test_weak_tls_split_by_cloudflare_end():
    suites = ["TLS_ECDHE_RSA_WITH_AES_128_CBC_SHA"]
    l1 = {"tls": [{"host": "api.westerweel.work", "weak_tls12_ciphers": suites},
                  {"host": "bazibo.nl", "weak_tls12_ciphers": suites}]}
    tls = [g for g in analyze.gaps(l1, [], {}, {"status": "ok"}) if g["what"].startswith("TLS 1.2")]
    open_, acc = analyze.split_accepted(tls)
    assert [g["what"].split(" op ")[1] for g in acc] == ["api.westerweel.work"]
    assert [g["what"].split(" op ")[1] for g in open_] == ["bazibo.nl"]


def test_partial_run_writes_no_digest(monkeypatch):
    from secreport import cli
    seen = {}
    monkeypatch.setattr(cli, "report", lambda skip, days, notes=True: seen.update(notes=notes) or 0)
    cli.main(["report", "--skip", "zap"])
    assert seen["notes"] is False
    cli.main(["report"])
    assert seen["notes"] is True


def test_entry_without_text_matches_nothing():
    g = [{"what": "a", "where": "w"}]
    assert analyze.split_accepted(g, [{"where": "w", "reason": "r"}]) == (g, [])
