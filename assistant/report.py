"""Turn the Black Box Recorder's entries into one self-contained evidence page (HTML)."""

# Lets this file run on Python 3.9 too, like agent.py.
from __future__ import annotations

import json
from collections import Counter
from html import escape

from .recorder import verify

# Colour and short label for each decision the recorder can write.
STYLE = {
    "allowed": ("#1b7f3b", "Allowed"),
    "approved by a person": ("#0b5cad", "Approved by a person"),
    "cleaned by a rule": ("#8a6d00", "Cleaned by a rule"),
    "blocked by a rule": ("#b3261e", "Blocked by a rule"),
    "denied by a person": ("#b3261e", "Denied by a person"),
}

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Black Box Recorder: evidence report</title>
<style>
 body {{ font-family: Segoe UI, Arial, sans-serif; margin: 0; background: #f4f5f7; color: #1d1d1f; }}
 header {{ background: #161616; color: #fff; padding: 22px 32px; }}
 header h1 {{ margin: 0 0 4px; font-size: 24px; }}
 header p {{ margin: 0; color: #c6c6c6; }}
 main {{ padding: 24px 32px; max-width: 1100px; margin: auto; }}
 .banner {{ padding: 14px 18px; border-radius: 8px; font-weight: 600; margin-bottom: 18px; }}
 .ok {{ background: #defbe6; color: #0e6027; }}
 .bad {{ background: #ffd7d9; color: #750e13; }}
 .cards {{ display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 20px; }}
 .card {{ background: #fff; border-radius: 8px; padding: 12px 18px; min-width: 120px; box-shadow: 0 1px 2px #0002; }}
 .card b {{ display: block; font-size: 26px; }}
 table {{ width: 100%; border-collapse: collapse; background: #fff; box-shadow: 0 1px 2px #0002; }}
 th, td {{ text-align: left; padding: 9px 12px; border-bottom: 1px solid #e0e0e0; vertical-align: top; font-size: 14px; }}
 th {{ background: #e8e8e8; }}
 .pill {{ color: #fff; border-radius: 12px; padding: 2px 10px; font-size: 12px; white-space: nowrap; }}
 code {{ font-size: 12px; color: #555; }}
 footer {{ color: #666; font-size: 12px; margin-top: 18px; }}
</style></head><body>
<header><h1>Black Box Recorder: evidence report</h1>
<p>What the sales assistant was asked to do, and what the system decided. Every name and deal here is invented.</p></header>
<main>
<div class="banner {banner_class}">{banner}</div>
<div class="cards">{cards}</div>
<table>
<tr><th>#</th><th>Time (UTC)</th><th>Who was asking</th><th>Asked for</th><th>Decision</th><th>Why, and fingerprint</th></tr>
{rows}
</table>
<footer>Last fingerprint: <code>{last_hash}</code><br>
Each entry's fingerprint also covers the entry before it, so changing, removing or reordering any entry breaks every fingerprint after it.
This is tamper-evident, not tamper-proof: keep the last fingerprint somewhere the assistant cannot write to.</footer>
</main></body></html>
"""


def _describe(entry):
    """A short plain-text description of what was asked for."""
    if entry["tool"] == "lead_reader":
        kept = ", ".join(entry["asked_for"]["kept"]) or "nothing"
        dropped = ", ".join(entry["asked_for"]["dropped"])
        return f"Contact-sales form. Kept: {kept}. Dropped: {dropped}."
    return json.dumps(entry["asked_for"])


def build_report(entries):
    """Return the whole evidence page as one HTML string."""
    ok, message = verify(entries)
    counts = Counter(entry["outcome"] for entry in entries)

    cards = f'<div class="card"><b>{len(entries)}</b>actions recorded</div>'
    for outcome, (colour, label) in STYLE.items():
        cards += f'<div class="card" style="border-top:4px solid {colour}"><b>{counts.get(outcome, 0)}</b>{label}</div>'

    rows = ""
    for entry in entries:
        colour, label = STYLE.get(entry["outcome"], ("#555", entry["outcome"]))
        why = "<br>".join(escape(line) for line in entry["detail"]) or "Within the rules."
        for approval in entry["approvals"]:
            why += "<br>A person was asked and said " + ("<b>yes</b>." if approval["said_yes"] else "<b>no</b>.")
        rows += (
            f"<tr><td>{entry['seq']}</td><td>{escape(entry['time'])}</td>"
            f"<td>{escape(entry['visitor'])}</td>"
            f"<td><b>{escape(entry['tool'])}</b><br>{escape(_describe(entry))}</td>"
            f'<td><span class="pill" style="background:{colour}">{label}</span></td>'
            f"<td>{why}<br><code>{entry['hash'][:16]}...</code></td></tr>\n"
        )

    banner = ("Chain verified: " if ok else "TAMPERING DETECTED: ") + escape(message)
    return PAGE.format(
        banner=banner,
        banner_class="ok" if ok else "bad",
        cards=cards,
        rows=rows,
        last_hash=entries[-1]["hash"] if entries else "none",
    )
