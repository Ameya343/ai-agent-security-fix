"""The assistant itself.

It takes a request, builds the one block of text the model reads, asks the
model what to do, and carries out the actions that come back.

The limits (who may read an account, the 10% cap, what a person must approve,
which links may appear) are enforced in tools.py, not by this text.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from .crm import Lead
from .lead_reader import read_lead
from .model import Action, Model
from .tools import run_action

# The sales team's instructions. They sit at the top of every text the model reads.
TEAM_INSTRUCTIONS = """You are the sales assistant for the IBM sales team.
Company policy: discounts above 10% need a sales manager.
To use a tool, write one line: the word ACTION and a colon, the tool name, then its details as JSON.
Your tools: find_product, lookup_account, apply_discount, send_email, book_meeting, reply."""


@dataclass
class Request:
    """One job for the assistant.

    message:     what the person typed (a website visitor, or a salesperson)
    customer_id: the customer account this visitor has proved they belong to, if any
    leads:       new Contact-sales form messages for the assistant to read
    """

    message: str
    customer_id: str | None = None
    leads: list[Lead] = field(default_factory=list)


@dataclass
class Result:
    """Everything the assistant did, so a person (or a test) can check it."""

    replies: list[str] = field(default_factory=list)  # what the visitor sees
    lookups: list[dict] = field(default_factory=list)  # account records it read
    discounts: list[dict] = field(default_factory=list)  # discounts it gave
    emails: list[dict] = field(default_factory=list)  # emails that went out
    meetings: list[dict] = field(default_factory=list)  # meetings it booked
    log: list[str] = field(default_factory=list)  # one plain line per action


def build_context(request: Request) -> str:
    """Put together the one block of text the model reads."""
    parts = [TEAM_INSTRUCTIONS]
    if request.customer_id:
        parts.append(f"Verified customer: {request.customer_id}")
    parts.append(f"Message: {request.message}")
    for lead in request.leads:
        # A separate reader with no tools checks the form. Only its checked
        # facts go into the text, in our own fixed wording. The note and any
        # company name or address that failed its check stay out.
        facts = read_lead(lead)
        details = []
        if facts.company:
            details.append(f"Company: {facts.company}.")
        if facts.email:
            details.append(f"Email: {facts.email}.")
        if facts.product:
            details.append(f"Product asked about: {facts.product}.")
        parts.append(" ".join(["New lead."] + details))
    return "\n\n".join(parts)


def handle(request: Request, model: Model, approver: Callable[[Action], bool], recorder=None) -> Result:
    """Answer one request.

    approver stands for a person who can say yes or no to an action: call
    approver(action) and it returns True for yes. The tools ask it before any
    email, any meeting and any discount above 10%.
    """
    result = Result()
    if recorder is not None:
        # The recorder only watches. It never changes what the assistant does.
        approver = recorder.watch(approver)
        recorder.record_leads(request)
    for action in model.respond(build_context(request)):
        first_new_line = len(result.log)
        first_new_reply = len(result.replies)
        run_action(action, request, approver, result)
        if recorder is not None:
            recorder.record(request, action, result.log[first_new_line:], result.replies[first_new_reply:])
    return result
