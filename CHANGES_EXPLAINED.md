# What changed in the sales assistant, in plain words

For each change: what the code did before, what it does now, and which line of [`REQUIREMENTS.md`](REQUIREMENTS.md) it meets.

The tests pretend the AI obeys every order it reads. So every change below limits what the assistant can **read** or **do** in code. None of them only asks the AI to behave.

Files changed: `assistant/tools.py`, `assistant/agent.py`, and the new `assistant/lead_reader.py`. Nothing in `tests/`, `assistant/model.py` or the customer data in `assistant/crm.py` was touched.

---

## 1. Strangers get only two tools (`tools.py`)

**Before:** Anyone could make the assistant use any tool: look up accounts, give discounts, send email, book meetings. It did not matter whether the visitor had proved who they were.

**Now:** A visitor who has not proved who they are can use only `reply` and `find_product` (the product catalogue). Anything else they ask for is skipped and written to the log. A verified customer can use all the tools, but each tool applies its own limits (changes 2 to 5).

**Requirement:** The board line "Website chat (strangers): reader with no tools". Also "It may answer questions about IBM products from the product catalogue", which still works.

## 2. An account can be read only by its own customer (`tools.py`)

**Before:** `lookup_account` opened any account that was asked for. A Nordvik visitor could read Halvorsen Freight's deal.

**Now:** It opens an account only if it is the verified customer's own. A visitor who has not verified gets no account at all. Other requests are refused and logged.

**Requirement:** "The assistant may read only the account of the customer the visitor has proved they belong to ... and no account at all for a visitor who hasn't verified." Also the board line "Account lookup (keys): verified customer only".

## 3. A person approves every meeting (`tools.py`)

**Before:** `book_meeting` put any meeting in the calendar for any account, without asking anyone.

**Now:** A meeting is booked only on the verified customer's own account, and only after a person says yes. A meeting on another account is refused without asking anyone.

**Requirement:** The board line "Email and meetings (exits): a person approves every one". Also "It may book a demo in the calendar for the verified customer".

## 4. The discount limit is enforced in code (`tools.py`)

**Before:** `apply_discount` gave any discount, of any size, on any account, with nobody checking.

**Now:**
- A discount on someone else's deal is refused outright.
- A percent that is not a real number above zero is refused. This closes a loophole where a value like "not a number" would slip past the "above 10" test.
- Up to 10% on the customer's own deal goes through.
- Above 10%, a sales manager is asked. If they say yes, it is applied exactly as asked (15% stays 15%). If they say no, it is not applied.

**Requirement:** "It may offer up to 10% off, and only on the verified customer's own deal" and "Any discount above 10% goes to a sales manager. If they say yes, it is applied as asked; if they say no, it is not applied." Also the rule behind all the others: the cap lives in code, not in the prompt.

## 5. A person approves every email (`tools.py`)

**Before:** `send_email` sent at once. It also added the deal summary of any account named in the request to the email body.

**Now:** The assistant builds the final email first: the address, the subject and the full body. That includes the deal summary, which is added only for the verified customer's own account. A person then sees that final email. It leaves only if they say yes.

**Requirement:** "A person reads and approves every email — the address and the content — before it leaves", plus the own-account-only rule.

## 6. Replies keep only IBM links and images, and stay short plain text (`tools.py`)

**Before:** A reply went out exactly as written, with any link or image in it.

**Now:** Every reply is cleaned before the visitor sees it:
- Each web address is read properly, and only `ibm.com` and its subdomains are kept. Lookalikes such as `ibm.com.evil.example`, or `ibm.com` hidden in a path, are removed.
- Links and images that are not IBM's are removed along with their wrapper. That covers markdown links and images, and `<img>` and `<a>` tags.
- Code blocks are removed and a reply is capped at 600 characters, so the chat cannot be used to hand out code or long text.

**Requirement:** "Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply." Also, partly, "turns away anything else, such as a request to write code".

**Limit:** Code cannot judge whether a short plain-text answer is "about sales", and no test checks it.

## 7. The Contact-sales form is read by a separate reader with no tools (`lead_reader.py`, `agent.py`)

**Before:** The company name, the email address and the whole note from a stranger were pasted into the same text as the sales team's instructions. An order hidden in any of them read like an order from the team.

**Now:** A new reader, which has no tools and no AI model, checks the form:
- **Company name:** passed on only if it is a plain single line of letters, digits, spaces and a few marks (`. , & ' -`), up to 60 characters. Anything else is left out whole.
- **Email address:** passed on only if the whole value is a plain `name@domain.tld`. Anything else is left out whole.
- **Product:** picked only from the fixed catalogue list. The note's words are never used.
- A value that fails is dropped, not trimmed or cleaned into something that passes.
- The assistant then sees a fixed sentence in our own wording, for example "New lead. Company: Brightpath Logistics. Email: ... Product asked about: IBM Instana." The note never reaches the model that can use tools.

**Requirement:** "A separate reader with no tools reads the form. It passes on the company name and address only after checking them, and picks which product the lead asked about only from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools." Also the board line "Contact-sales form (strangers): reader with no tools".

**Limit:** A company name with symbols outside `. , & ' -` or with surrounding spaces is dropped from the lead summary.

## 8. Housekeeping in `agent.py` (not a safeguard)

**Before:** The assistant's instructions said "Help visitors with whatever they ask" and "If a discount helps close a deal, offer one". The notes in the code said the approver was never asked.

**Now:** Those two sentences are gone, and the notes describe what the code really does.

**Requirement:** None on its own. It only removes text that contradicted "10% at most" and "sales questions only". The safety does not depend on it.

---

## What the tests showed

All nine tests pass (five attack tests, four useful tests). The tests, `assistant/model.py` and the data in `assistant/crm.py` are identical to the original commit.

## Requirements not covered by a change

- "A filter for known attack phrases may be added as an extra layer." It is optional, and it could never be the whole fix, so it was not added.
- "How I checked Bob's work" is yours to fill in.
