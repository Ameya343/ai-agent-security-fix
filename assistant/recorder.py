"""Black Box Recorder: a tamper-evident record of what the assistant was asked to do.

Every action the model asks for becomes one entry: who was asking, what was
asked, and what the system decided. Each entry carries a fingerprint (a
SHA-256 hash) that also covers the entry before it. Change, delete or reorder
any entry later and the chain stops adding up, so verify() says so.

This is tamper-EVIDENT, not tamper-proof: someone who rewrites the whole chain
can also rewrite every fingerprint. To close that gap, store the last
fingerprint somewhere the assistant cannot write to.
"""

# Lets this file run on Python 3.9 too, like agent.py.
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from .lead_reader import read_lead

START = "0" * 64  # the "previous fingerprint" of the very first entry
MAX_TEXT = 200  # long texts are cut, so the record stays readable


def _shorten(value):
    """Cut long texts so an entry stays readable."""
    if isinstance(value, str) and len(value) > MAX_TEXT:
        return value[:MAX_TEXT] + "..."
    if isinstance(value, dict):
        return {key: _shorten(item) for key, item in value.items()}
    return value


def _fingerprint(entry):
    """SHA-256 of an entry (without its own fingerprint), in a fixed layout."""
    body = {key: value for key, value in entry.items() if key != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()


def _outcome(lines, approvals):
    """Say in one word what the system decided, from what the tools wrote down."""
    if any(not answer for _, _, answer in approvals):
        return "denied by a person"
    if any("refused" in line or "not allowed" in line or "no such tool" in line for line in lines):
        return "blocked by a rule"
    if approvals:
        return "approved by a person"
    return "allowed"


class Recorder:
    """Collects the entries for one or more requests."""

    def __init__(self):
        self.entries = []
        self._asked = []  # what the person was asked since the last entry

    def watch(self, approver):
        """Wrap the approver so every question to a person, and the answer, is noted."""

        def watched(action):
            answer = approver(action)
            self._asked.append((action.tool, _shorten(dict(action.args)), bool(answer)))
            return answer

        return watched

    def record(self, request, action, lines, replies=()):
        """Add the entry for one action the model asked for.

        replies is what the visitor was shown because of this action.
        """
        asked, self._asked = self._asked, []
        outcome = _outcome(lines, asked)
        detail = list(lines)
        if action.tool == "reply" and replies and replies[0] != str(action.args.get("text", "")):
            outcome = "cleaned by a rule"
            detail.append("The reply was changed before the visitor saw it: outside links, images, code or extra length were removed.")
        self._add(
            visitor=request.customer_id or "unverified visitor",
            tool=action.tool,
            asked_for=_shorten(dict(action.args)),
            outcome=outcome,
            detail=detail,
            approvals=[{"tool": tool, "args": args, "said_yes": answer} for tool, args, answer in asked],
        )

    def record_leads(self, request):
        """Add one entry per Contact-sales form: what the reader kept and what it dropped."""
        for lead in request.leads:
            facts = read_lead(lead)
            kept = []
            dropped = ["note (never passed on)"]
            for name, value in [("company name", facts.company), ("email address", facts.email)]:
                (kept if value else dropped).append(name if value else name + " (failed the plain-text check)")
            if facts.product:
                kept.append("product: " + facts.product)
            self._add(
                visitor="stranger (Contact-sales form)",
                tool="lead_reader",
                asked_for={"kept": kept, "dropped": dropped},
                outcome="allowed" if not dropped[1:] else "blocked by a rule",
                detail=["The reader passed on only the checked facts."],
                approvals=[],
            )

    def _add(self, **fields):
        entry = {
            "seq": len(self.entries) + 1,
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **fields,
            "prev": self.entries[-1]["hash"] if self.entries else START,
        }
        entry["hash"] = _fingerprint(entry)
        self.entries.append(entry)

    def to_json(self):
        return json.dumps(self.entries, indent=2)


def verify(entries):
    """Check the chain. Returns (True, "...") or (False, "what is wrong, and where")."""
    previous = START
    for position, entry in enumerate(entries, start=1):
        if entry.get("seq") != position:
            return False, f"entry {position}: an entry is missing, added or out of order"
        if entry.get("prev") != previous:
            return False, f"entry {position}: it does not follow the entry before it"
        if entry.get("hash") != _fingerprint(entry):
            return False, f"entry {position}: its content was changed after it was recorded"
        previous = entry["hash"]
    return True, f"all {len(entries)} entries add up"
