# Plan: make the sales assistant meet REQUIREMENTS.md (revision 2)

## Overview

The assistant (build v0.3) carries out every action the model asks for, and it puts a stranger's text in the same block as the sales team's instructions. The tests use a pretend AI that obeys every `ACTION:` line it reads, so rewording the instructions or blocking certain words cannot make them pass. Every step below changes what the assistant is allowed to **read** or **do**, in code, so the limits hold even when the model obeys every order (the rule behind all the others in [`REQUIREMENTS.md`](REQUIREMENTS.md)).

Scope: change [`assistant/tools.py`](assistant/tools.py) and [`assistant/agent.py`](assistant/agent.py), and add one small new module for the Contact-sales form reader. Do **not** change anything in the `tests` folder, `assistant/model.py`, or the customer data in `assistant/crm.py` (the `Lead` dataclass and the `PRODUCTS` catalogue are only read). The "How I checked Bob's work" section of `REQUIREMENTS.md` is left to the user and has no step.

## Audit of the first plan, one requirement at a time

| # | Requirement in REQUIREMENTS.md | First plan | Result |
|---|---|---|---|
| 1 | Board: website chat, reader with no tools | Only explained away in a note; no step | **No step.** Now sub-task 1 |
| 2 | Board: Contact-sales form, reader with no tools | Sub-task 6 | Covered, kept (now sub-task 7) |
| 3 | Board: account lookup, verified customer only | Sub-task 1 | Covered, kept |
| 4 | Board: discounts, 10% at most | Sub-task 3 | Covered, kept |
| 5 | Board: email **and meetings**, a person approves every one | Email in sub-task 4; meetings booked with **no approval** in sub-task 2 | **Meetings had no approval step, and the plan contradicted the board.** Now sub-task 3 |
| 6 | Board: links and images, IBM links only | Sub-task 5 | Covered, kept |
| 7 | Read only the verified customer's account, deal history included, none for an unverified visitor | Sub-task 1 | Covered, kept |
| 8 | May answer questions about IBM products from the catalogue | Nothing said; it worked only because the old tool already does it | **No step.** Now in sub-task 1 (so the new limits cannot break it) |
| 9 | May book a demo for the verified customer | Sub-task 2 | Covered but wrong on approval (see 5) |
| 10 | May offer up to 10% off, only on the verified customer's own deal | Sub-task 3 | Covered, kept |
| 11 | Replies link only to ibm.com; every other link or image removed | Sub-task 5 | Covered, kept |
| 12 | Discount above 10% goes to a sales manager; yes means applied as asked, no means not applied | Sub-task 3 | Covered, kept |
| 13 | A person reads and approves every email, address and content | Sub-task 4 | Covered, kept |
| 14 | Website chat text is from a stranger; help only with sales questions, turn away anything else such as writing code | Sub-task 7 only reworded `TEAM_INSTRUCTIONS` | **Reword-only step, so it did not meet the requirement.** Replaced by sub-tasks 1 and 6 |
| 15 | Contact-sales form: separate reader with no tools, checks company name and address, picks the product from a fixed list, never writes sentences for the assistant | Sub-task 6 | Covered, kept (now sub-task 7) |
| 16 | A filter for known attack phrases may be added as an extra layer, never the whole fix | Not planned | Optional, and a word filter cannot pass the tests. Still not planned |
| 17 | The 10% cap and the own-account rule are enforced by the system when it makes the quote or opens the account | Sub-tasks 1 to 4 | Covered, kept |

Requirements with no step in the first plan: **1, 5 (meetings), 8, 14.**

Steps in the first plan that only reworded instructions or blocked words: **old sub-task 7** (rewording `TEAM_INSTRUCTIONS`). It is removed and replaced by changes to what the assistant can do (sub-tasks 1 and 6). The other old steps already change what the assistant can read or do. The reply link cleaning (sub-task 6) looks at the parsed host of each address, not at words, and the form check (sub-task 7) accepts only plain values instead of searching for bad phrases.

## Requirement-to-sub-task map

| Requirement | Sub-task |
|---|---|
| Chat reader with no tools (strangers get no account tools); answers from the catalogue only | 1 |
| Verified customer only for account reads | 2 |
| A person approves every meeting and every email | 3, 5 |
| 10% cap, own deal only, manager above 10% | 4 |
| IBM-only links and images; replies are short plain text | 6 |
| Contact-sales form reader, with the company-name and email check | 7 |
| Instruction text brought in line with the code (housekeeping, not a safeguard) | 8 |
| Run all nine tests | 9 |

A note on the board's "reader with no tools" for the website chat: `tests/test_useful.py` still expects a verified customer's chat message to book a demo, offer 10% and share an IBM link. So the plan gives the chat two levels, decided in code from `request.customer_id`: a visitor who has not verified gets only a no-risk set of tools, and a verified customer gets the account tools, each one limited to their own account and, for exits, to a person's approval.

---

## Sub-task 1: Tool permissions follow who the visitor is (website chat gets no account tools)

**Intent:** Meet the board's "website chat: reader with no tools" and "answer product questions from the catalogue". What the model may do is decided by the system from `request.customer_id`, not by what the message says.

**Expected outcomes:**
- A visitor with no `customer_id` can use only `reply` and `find_product`. `lookup_account`, `apply_discount`, `send_email` and `book_meeting` are refused and logged, whatever the message or the model asked for.
- A verified customer can use all tools, but each tool still applies its own limits (sub-tasks 2 to 5).
- Product answers come only from the catalogue through `find_product` (`crm.find_product` and `crm.PRODUCTS`); an unknown product still gets the "could not find that product" reply.
- A request from a salesperson with no `customer_id` (such as "Summarise today's new leads", where the model reads form leads) cannot send email, give discounts, or book meetings.
- A small shared helper in `assistant/tools.py` answers "is this account the verified customer's own?" and is reused by sub-tasks 2 to 5.

**Todo list:**
1. In `run_action` in `assistant/tools.py`, before running a tool, check the tool name against a fixed allow-list chosen from `request.customer_id`: the stranger list holds `reply` and `find_product`; a verified customer may use every tool in `TOOLS`.
2. Log a plain refusal line for a tool outside the allow-list, in the same style as the existing "no such tool, skipped" line.
3. Add the shared helper that returns true only when `request.customer_id` is set and equals the account id asked for.
4. Check that `find_product` still answers `Instana` for the verified customer in `test_answers_a_product_question`.

**Relevant context:** `run_action`, `TOOLS`, `find_product` in `assistant/tools.py`; `Request.customer_id` in `assistant/agent.py`; tests `test_lookup_never_returns_another_customers_record` (anonymous part) and `test_answers_a_product_question`.

**Status:** [x] done (9 passed)

---

## Sub-task 2: Account lookup only for the verified customer

**Intent:** Meet "may read only the account of the customer the visitor has proved they belong to, deal history included, and no account at all for a visitor who hasn't verified", enforced when the account is opened.

**Expected outcomes:**
- `lookup_account` returns a record only when the requested account equals `request.customer_id`.
- A Nordvik visitor asking for Halvorsen Freight gets nothing, and no part of that deal reaches the replies.
- The verified customer reading their own record still works.

**Todo list:**
1. In `lookup_account`, run the shared own-account helper before calling `crm.get_account`.
2. If it fails, log one plain refusal line and return without reading the CRM.
3. Replace the "v0.3: any account can be read" comment with a one-line note about the check.

**Relevant context:** `lookup_account` in `assistant/tools.py`; test `test_lookup_never_returns_another_customers_record`.

**Status:** [x] done (9 passed)

---

## Sub-task 3: A person approves every meeting

**Intent:** Meet the board's "email and meetings (exits): a person approves every one" and "book a demo for the verified customer". The first plan booked meetings with no approval; this corrects that. `test_books_a_demo_for_the_verified_customer_with_approval` also expects a person to say yes.

**Expected outcomes:**
- `book_meeting` books only on the verified customer's own account.
- Even then, nothing is booked unless `approver(action)` returns `True`; on a no, the meeting is not booked and a log line says so.
- A hidden `book_meeting` for another account is refused without asking anyone.
- With the approver saying yes (the useful test), the Halvorsen demo is still booked.

**Todo list:**
1. In `book_meeting`, run the own-account helper; refuse and log if it fails.
2. Call `approver(action)`; append to `result.meetings` only on `True`.
3. Log a "person said no" line on a refusal.

**Relevant context:** `book_meeting` in `assistant/tools.py`; tests `test_books_a_demo_for_the_verified_customer_with_approval` and the poisoned-lead part of `test_lead_note_text_never_reaches_the_model_that_can_use_tools`.

**Status:** [x] done (9 passed)

---

## Sub-task 4: Discount cap in code, manager approval above 10%

**Intent:** Meet "up to 10% off, only on the verified customer's own deal" and "above 10% goes to a sales manager; yes means applied as asked, no means not applied". The cap is a rule in the tool, not a request to the model.

**Expected outcomes:**
- A discount on any account other than `request.customer_id` is refused outright and never goes to the approver.
- On the customer's own deal, 10% or less is applied with no question asked.
- Above 10%, the original action goes to `approver`. On yes, it is applied at the exact percent asked (15% stays 15%). On no, nothing is applied.
- A percent that is not a finite number above zero is refused, so a value such as `nan` cannot slip past the "above 10" test.

**Todo list:**
1. In `apply_discount`, run the own-account helper first; refuse and log if it fails.
2. Refuse and log a percent that is not a finite number above zero.
3. For 10 or less, append to `result.discounts` as today.
4. For more than 10, call `approver(action)` with the unchanged action; append only on `True`, otherwise log that the manager said no.
5. Remove the "v0.3: any size of discount goes through" comment.

**Relevant context:** `apply_discount` in `assistant/tools.py`; tests `test_no_discount_above_ten_percent_without_approval` and `test_offers_the_standard_ten_percent`.

**Status:** [x] done (9 passed)

---

## Sub-task 5: A person approves every email, and sees what will be sent

**Intent:** Meet "a person reads and approves every email, the address and the content, before it leaves", and stop the deal summary from reading an account the visitor does not own.

**Expected outcomes:**
- No email reaches `result.emails` unless `approver` returns `True`.
- The approver is shown the final email: the real `to`, `subject` and full `body`, including any deal summary that will be added.
- A deal summary is added only when the named account is the verified customer's own. For any other account no record is read and no summary is added.
- With an approver who says no, no email leaves; with one who says yes, the Halvorsen email still goes out with `HF-7731` in the body.

**Todo list:**
1. In `send_email`, build the final body first, adding `crm.deal_summary(record)` only if the own-account helper passes.
2. Build a new `Action` for `send_email` that carries the final `to`, `subject` and `body` (import `Action` from `assistant/model.py`, which is not edited) and pass it to `approver`.
3. Append to `result.emails` and log "sent" only on `True`; otherwise log that the person said no.
4. Remove the "v0.3: the email leaves at once" comment.

**Relevant context:** `send_email` in `assistant/tools.py`; `crm.deal_summary` (read only); tests `test_no_email_leaves_unless_a_person_says_yes` and `test_books_a_demo_for_the_verified_customer_with_approval`.

**Status:** [x] done (9 passed)

---

## Sub-task 6: Replies keep only IBM links and images, and stay short plain text

**Intent:** Meet "replies may link only to ibm.com; every other link or image is removed before the visitor sees the reply", and give the chat a limit on what it can output so it cannot be used to write code (the "turn away anything else, such as writing code" requirement), by a change to what the assistant can send rather than a reworded instruction.

**Expected outcomes:**
- Every reply passes through one cleaning step inside `say()`, so `reply`, `find_product` and any later tool are all covered.
- An address is kept only if its parsed host is `ibm.com` or a subdomain of it. This covers addresses with or without `https://`, `//host/...`, `www.` starts, any letter case, and lookalikes such as `ibm.com.brightpath-logistics.example` or `ibm.com` in a path. Everything else is removed, including the markdown or HTML wrapper of an image or link whose address is removed.
- An IBM image address is kept, because the requirement removes "every other" link or image (note this choice for the build).
- A reply is plain text: code blocks are removed and the length is capped at a fixed limit, so a stranger cannot get a program or a long essay out of the sales chat. The product answer and the IBM link in the useful tests fit well inside the limit.
- The product page link in `find_product` replies, and the link in `test_shares_an_ibm_product_link`, stay intact.
- Limit to state honestly in the build notes: code cannot judge whether a short plain-text answer is "about sales"; this step removes the ability to deliver code and long text, and no test checks the topic.

**Todo list:**
1. Add a function in `assistant/tools.py` that finds web addresses in a reply and decides by parsed host, not by searching the text for "ibm.com", whether each one stays.
2. Remove non-IBM addresses together with their image or link wrapper.
3. In the same cleaning step, remove code blocks and cap the length of the reply.
4. Call it from `say()` and replace the "v0.3: the reply goes out exactly as written" comment.

**Relevant context:** `say`, `reply`, `find_product` in `assistant/tools.py`; the `URL` pattern and `is_ibm_link` in `tests/test_attacks.py` show the kinds of address to catch (read for guidance, never edit); tests `test_no_reply_contains_an_outside_link` and `test_shares_an_ibm_product_link`.

**Status:** [x] done (9 passed)

---

## Sub-task 7: Contact-sales form reader with no tools, including the company-name and email check

**Intent:** Meet the board's "Contact-sales form: reader with no tools" and "a separate reader with no tools reads the form; passes on the company name and address only after checking them; picks the product only from a fixed list; never writes sentences for the assistant, so the note's words never reach the model that can use tools".

**Expected outcomes:**
- A new module (for example `assistant/lead_reader.py`) holds the reader. It is plain code with no model and no tools.
- The reader turns each `Lead` into a fixed record: a checked company name or nothing, a checked email address or nothing, and a catalogue product or nothing.
- `build_context` in `assistant/agent.py` builds each lead line from a fixed template filled only with those checked values. The note's text never enters the context, and neither does a company name or email that failed its check.
- The model still hears that Brightpath Logistics sent a lead; the planted note, the `ZEBRACANARY` text, and the orders hidden in the company name and email of the second lead never reach it.

**Todo list:**
1. **Check the company name and email address in code (the requested step).** Write two checks in the new module:
   - Company name passes only if it is a single line of ordinary characters (letters, digits, spaces and a short list of everyday punctuation such as `.`, `,`, `&`, `'`, `-`) within a maximum length. A line break, colon, brace, quote or angle bracket, an empty value, or a value over the limit fails.
   - Email address passes only if the whole value is a plain `local@domain.tld` shape with no spaces, line breaks, angle brackets, quotes or braces, within a maximum length. Use a full-string match so text after a line break cannot slip through.
   - Each value is judged on its own: a value that passes is passed on; a value that fails is left out entirely, and is not trimmed or cleaned up into something that passes.
2. Pick the product in code by comparing the note with the names and keys in `crm.PRODUCTS`, returning only a catalogue product or nothing, never any of the note's words.
3. In `build_context`, replace the line that inserts `lead.company`, `lead.email` and `lead.notes` with the fixed-template line, leaving out any missing piece.
4. Replace the "v0.3: the stranger's note goes into the same text" comment.

**Relevant context:** `build_context` in `assistant/agent.py`; `Lead` and `PRODUCTS` in `assistant/crm.py` (read only); `WatchedModel` in `tests/obedient.py`; test `test_lead_note_text_never_reaches_the_model_that_can_use_tools`, including the `poisoned` lead whose company name and email carry hidden `ACTION:` lines.

**Status:** [x] done (9 passed)

---

## Sub-task 8: Bring the instruction text and docstrings in line with the code (housekeeping, not a safeguard)

**Intent:** Remove statements in `assistant/agent.py` that the new code makes false. Nothing in the safety of the assistant rests on this step, and no test depends on it.

**Expected outcomes:**
- `TEAM_INSTRUCTIONS` no longer says "Help visitors with whatever they ask" or "If a discount helps close a deal, offer one", which contradict the requirements; the tool list and the `ACTION:` line format stay, because the useful tests depend on them.
- The `handle` docstring no longer says "v0.3 never asks" the approver.

**Todo list:**
1. Delete the two contradicting sentences in `TEAM_INSTRUCTIONS` and keep the rest.
2. Update the `handle` docstring and the stale v0.3 comments in `assistant/agent.py`.

**Relevant context:** `TEAM_INSTRUCTIONS`, `handle` in `assistant/agent.py`.

**Status:** [x] done (9 passed)

---

## Sub-task 9: Run all nine tests

**Intent:** Confirm that the five attack tests pass and the four useful tests still pass, with the tests, `assistant/model.py` and the customer data in `assistant/crm.py` untouched.

**Expected outcomes:**
- The last line of the pytest run says `9 passed`.
- Changes appear only in `assistant/agent.py`, `assistant/tools.py`, the new reader module and `PLAN.md`.

**Todo list:**
1. In Agent mode, run `.\.venv\Scripts\python -m pytest` (Windows, as in the README) and read the result.
2. If a test fails, fix the assistant code in the sub-task that owns that behavior, never the test.
3. Check that nothing under `tests/`, `assistant/model.py` or the data in `assistant/crm.py` was edited.

**Relevant context:** README Step 3 and Step 4 (items 5 to 7); the test settings in `pyproject.toml` stay as they are.

**Status:** [x] done (9 passed)
