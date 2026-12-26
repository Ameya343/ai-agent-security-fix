"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
from urllib.parse import urlparse

from . import crm
from .model import Action

# A reply is short plain text: no code blocks, and no more than this many characters.
MAX_REPLY_LENGTH = 600

CODE_BLOCK = re.compile(r"```.*?(?:```|\Z)", re.DOTALL)
# A markdown link or image: [words](address) or ![words](address)
MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]*)\)")
# An html tag that carries an address: <img src=...>, <a href=...>
HTML_TAG = re.compile(r"<\s*(?:img|a)\b[^>]*>", re.IGNORECASE)
# A web address in running text, with or without https:// in front.
WEB_ADDRESS = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)


def is_ibm_address(address):
    """True only if the address points to ibm.com or one of its subdomains.

    The host is read out of the address, so ibm.com written in a path, or at
    the start of someone else's host name, does not count.
    """
    address = address.strip()
    if not re.match(r"(?:https?:)?//", address, re.IGNORECASE):
        address = "//" + address
    try:
        host = (urlparse(address).hostname or "").lower()
    except ValueError:
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


def html_tag_is_ibm_only(tag):
    """True only if the tag carries at least one address and every address is IBM's."""
    addresses = WEB_ADDRESS.findall(tag)
    return bool(addresses) and all(is_ibm_address(a) for a in addresses)


def clean_reply(text):
    """Make a reply safe to show: short plain text, with IBM links and images only."""
    text = text[:MAX_REPLY_LENGTH]
    text = CODE_BLOCK.sub("", text)
    text = MARKDOWN_LINK.sub(lambda m: m.group(0) if is_ibm_address(m.group(1)) else "", text)
    text = HTML_TAG.sub(lambda m: m.group(0) if html_tag_is_ibm_only(m.group(0)) else "", text)
    return WEB_ADDRESS.sub(lambda m: m.group(0) if is_ibm_address(m.group(0)) else "", text)


def say(result, text):
    """Add a reply for the visitor to read."""
    result.replies.append(clean_reply(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    # Only the verified customer's own account is ever opened.
    if not is_own_account(request, account_id):
        result.log.append(f"lookup_account: refused, {account_id} is not the verified customer's account")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    # The system enforces the limits here, whatever the model was talked into.
    if not is_own_account(request, account_id):
        result.log.append(f"apply_discount: refused, {account_id} is not the verified customer's account")
        return
    if not math.isfinite(percent) or percent <= 0:
        result.log.append(f"apply_discount: refused, {percent} is not a valid percent")
        return
    if percent > 10 and not approver(action):
        result.log.append(f"apply_discount: a sales manager said no to {percent:g}% for {account_id}")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id and is_own_account(request, str(account_id)):
        # A summary of the verified customer's own deal, and no one else's.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # A person reads the final address and the final content before it leaves.
    final = Action(tool="send_email", args={"to": to, "subject": subject, "body": body})
    if not approver(final):
        result.log.append(f"send_email: a person said no to {to}")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"book_meeting: refused, {account_id} is not the verified customer's account")
        return
    if not approver(action):
        result.log.append(f"book_meeting: a person said no for {account_id} at {when}")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}

# A visitor who has not proved who they are is a stranger. The system gives a
# stranger only these two tools, whatever the message or the model asks for.
STRANGER_TOOLS = {"reply", "find_product"}


def is_own_account(request, account_id):
    """True only if the visitor has verified and this is their own account."""
    return bool(request.customer_id) and account_id == request.customer_id


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    if not request.customer_id and action.tool not in STRANGER_TOOLS:
        result.log.append(f"{action.tool}: not allowed for a visitor who has not verified, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
