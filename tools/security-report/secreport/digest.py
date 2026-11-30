"""A short Dutch TLDR of the weekly report for Mark's daily digest.

The coding session mails a digest from ~/.local/state/experiments/digest-notes.md
(memory `feedback-mail-open-points`); the weekly run appends 3-5 lines there:
findings and gaps counted, the top gaps in plain words, and what changed since
the previous report. This tool still never mails anything itself.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .config import DIGEST_NOTES, STATE

# Gaps about our own log coverage are housekeeping, not exposure: they go last.
_HOUSEKEEPING = ("de log bevat", "dagen in de cache", "Niet getest:")


def _key(what: str) -> str:
    return re.sub(r"\d+", "#", what)   # "4 van 7 dagen" and "5 van 7 dagen" are the same gap


def _short(what: str, n: int = 70) -> str:
    what = re.sub(r"\s*\([^)]*\)", "", what)   # drop the detail in brackets
    return what if len(what) <= n else what[: n - 1].rstrip() + "…"


def previous(stamp: str, state: Path = STATE) -> tuple[str, dict] | None:
    """The newest report before `stamp` (file names are ISO dates)."""
    older = sorted(f for f in state.glob("????-??-??.json") if f.stem < stamp)
    for f in reversed(older):
        try:
            return f.stem, json.loads(f.read_text())
        except (OSError, ValueError):
            continue
    return None


def tldr(rep: dict, stamp: str, prev: tuple[str, dict] | None) -> list[str]:
    find, gaps, acc = rep["findings"], rep["gaps"], rep.get("accepted_gaps") or []
    lines = [f"- {stamp} Security-report {rep['meta']['week']}: {len(find)} bevindingen, {len(gaps)} open gaten"
             f"{f' ({len(acc)} geaccepteerd)' if acc else ''}. Rapport: {STATE / (stamp + '.html')}"]
    if find:
        lines.append("  - Bevindingen: " + "; ".join(f"{f['severity']} {_short(f['title'], 50)} ({f['site']})"
                                                     for f in find[:3]))
    top = sorted(gaps, key=lambda g: any(h in g["what"] for h in _HOUSEKEEPING))[:3]
    if top:
        lines.append("  - Belangrijkste gaten: " + "; ".join(_short(g["what"]) for g in top))
    if prev is None:
        lines.append("  - Geen eerder rapport om mee te vergelijken.")
    else:
        pstamp, prep = prev
        before = {_key(g["what"]) for g in (prep.get("gaps") or []) + (prep.get("accepted_gaps") or [])}
        now_open = {_key(g["what"]): g for g in gaps}
        now_all = set(now_open) | {_key(g["what"]) for g in acc}
        closed = before - now_all
        new = [g for k, g in now_open.items() if k not in before]
        pf = len(prep.get("findings") or [])
        line = (f"  - Sinds {pstamp}: bevindingen {pf} → {len(find)}, {len(closed)} gaten dicht, {len(new)} nieuw")
        if new:
            line += ": " + "; ".join(_short(g["what"], 50) for g in new[:2]) + ("; …" if len(new) > 2 else "")
        lines.append(line + ".")
    return lines


def append(rep: dict, stamp: str, notes: Path = DIGEST_NOTES, state: Path = STATE) -> str:
    """Append the TLDR once per report date; a second run that day leaves it."""
    marker = f"- {stamp} Security-report "
    text = notes.read_text() if notes.exists() else ""
    if marker in text:
        return "already there"
    notes.parent.mkdir(parents=True, exist_ok=True)
    block = "\n".join(tldr(rep, stamp, previous(stamp, state))) + "\n"
    with notes.open("a") as f:
        if text and not text.endswith("\n"):
            f.write("\n")
        f.write(block)
    return "appended"
