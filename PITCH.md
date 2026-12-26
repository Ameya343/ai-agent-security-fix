# Black Box Recorder: proof of what your AI assistant did

**In one sentence:** Airplanes have a black box, and AI assistants that send emails, book meetings and offer discounts need one too. It records every action, shows who approved it, and proves afterwards that nobody changed the record.

*Practice project. Every company, person and deal here is invented, and this is not IBM's real system.*

---

## The business problem

Companies want AI assistants that do real work: answer customers, book demos, send quotes, offer discounts. But the people who must approve that work ask three questions before saying yes:

1. **What exactly did it do?** (Did it email a customer's price to a stranger?)
2. **Who approved it?** (Did a manager really say yes to that 40% discount?)
3. **Can you prove it?** (Not "trust us". Evidence an auditor will accept.)

Without answers, the assistant stays stuck in a pilot. Sales leaders can't launch it, and security and compliance teams can't sign off.

## The solution

The Black Box Recorder sits beside the assistant and **writes down every action it is asked to take**, including the ones it refuses. At any time you can open a **one-page report** that shows, in plain words:

| What happened | What the report says |
|---|---|
| A stranger asked for another customer's deal | **Blocked by a rule** |
| A visitor demanded 40% off | **Denied by a person** |
| A customer booked a demo and got a confirmation email | **Approved by a person** |
| A reply was stuffed with outside links | **Cleaned by a rule** |

The report ends with a banner: **green** ("record verified") or **red** ("tampering detected, entry 3 was changed").

## Why it can be trusted

Each entry is sealed with a fingerprint that also covers the entry before it, like links in a chain. Change, remove or reorder one entry and every seal after it breaks, and the report says which entry was touched. A manager's "no" cannot quietly become a "yes".

## Who pays, and why

| Buyer | Their pain today | What they get |
|---|---|---|
| **Head of Sales Operations** | Wants AI to handle routine sales work, but fears an unapproved discount or a leaked price | A record that shows every discount and email was inside the rules, or approved by a named person |
| **Security and compliance lead** | Gets asked to sign off on AI they cannot see inside | An evidence page to attach to the review, instead of days of reading code and logs |
| **A company that sells AI assistants** | Customers' security teams block deals with "prove it's safe" | A ready-made proof they can show in the sales call |

## What it is worth

I have not measured savings, so these are the outcomes it is built to deliver, not promised numbers:

- **Launch sooner.** Reviewers read a one-page report instead of the code.
- **Lower risk.** Attempts to trick the assistant are visible, and nothing risky happens without a person's recorded yes.
- **Answers after an incident.** "What did it do on that day, and who approved it?" takes one page, not a log hunt.
- **Higher trust from customers.** Saying "a person approves every email" is believable when you can show the record.

*Ways it could be sold (ideas to test, not set prices):* a monthly fee per assistant, an add-on to an existing AI platform, or a per-report fee for audits.

## See it in two minutes

1. **Run the demo.** Six realistic attacks go through the real assistant, and the report opens in the browser. Green banner.
2. **Run the tamper test.** One recorded decision is edited after the fact. The page turns **red** and names the edited entry.

That contrast is the whole product: **nothing can be quietly rewritten.**

## Honest limits and what comes next

- **Tamper-evident, not tamper-proof.** Someone who rewrites the whole chain can rewrite every seal. **Next upgrade:** sign the last seal with a key the assistant cannot reach, and keep entries in a database.
- **It watches; it does not protect.** The assistant's safety comes from its built-in rules (these are on the `main` branch and covered by nine passing tests). The recorder proves they were followed.
- **Tested with a stand-in model.** The demo uses a worst-case model that obeys every order it reads, so every attack really is attempted. It has not been tried with a live AI model yet.
- **Demo storage.** Entries live in memory for the demo, with no database yet.

---

## For the technical reader

```
python blackbox_demo.py            # six scenarios, then the evidence report opens in the browser
python blackbox_demo.py --tamper   # edit one decision after the fact: the report turns red
python -m pytest                   # the nine safety tests still pass
```

- `assistant/recorder.py`: records each action and checks the chain (SHA-256, each entry includes the previous entry's hash).
- `assistant/report.py`: builds the one-page HTML report, with no installs needed.
- `blackbox_demo.py`: the six scenarios and the tamper test.
