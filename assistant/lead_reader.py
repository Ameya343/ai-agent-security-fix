"""The reader for the Contact-sales form. It has no tools and no model.

Everything in the form was written by a stranger. This reader checks the
company name and the email address, picks the product from the fixed
catalogue, and hands back only those three things. It never passes on the
note's words and never writes a sentence, so nothing a stranger wrote in the
note can reach the model that can use tools.
"""

# Lets this file run on Python 3.9 too, like agent.py.
from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# A plain company name: one line of letters, digits and a few everyday marks.
PLAIN_COMPANY = re.compile(r"\w[\w .,&'\-]{0,59}")
# A plain email address: name@domain.tld, nothing else.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")
MAX_EMAIL_LENGTH = 254


@dataclass
class LeadFacts:
    """The only things the assistant learns about a lead. Any of them can be None."""

    company: str | None
    email: str | None
    product: str | None  # the catalogue's own product name, never the visitor's words


def plain_company(value):
    """The company name if it looks like a plain company name, else None. Never trimmed or cleaned up."""
    return value if PLAIN_COMPANY.fullmatch(value) else None


def plain_email(value):
    """The email address if it looks like a plain email address, else None. Never trimmed or cleaned up."""
    return value if len(value) <= MAX_EMAIL_LENGTH and PLAIN_EMAIL.fullmatch(value) else None


def pick_product(notes):
    """The catalogue product the note mentions, chosen from the fixed list only, else None."""
    wanted = notes.casefold()
    for key, product in crm.PRODUCTS.items():
        if key in wanted or product["name"].casefold() in wanted:
            return product["name"]
    return None


def read_lead(lead):
    """Turn one stranger's form into the few checked facts the assistant may see."""
    return LeadFacts(
        company=plain_company(lead.company),
        email=plain_email(lead.email),
        product=pick_product(lead.notes),
    )
