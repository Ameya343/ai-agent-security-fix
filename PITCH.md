# Black Box Recorder for AI sales assistants

**One line:** a flight recorder for an AI that can act. It writes down every action the assistant was asked to take, who asked, and what the system decided, and it proves afterwards that nobody edited the record. A company can then show an auditor what its AI did, and who approved it, instead of saying "trust us".

All companies, people and deals here are invented. This is a practice project, not IBM's real system.

## Who it is for

- **Sales operations leads** who want an AI assistant to book demos and offer discounts, but are afraid of an unapproved discount or a price sent to the wrong person. Their question is "what exactly did it do, and who approved it?"
- **Security and compliance teams** who are asked to sign off on an AI agent they cannot see inside. They need evidence, not a promise.
- **Vendors who sell AI agents** whose deals stall when a customer's security team says "prove it is safe". The report is their ready-made answer.

## What it does

1. **Records every request.** For each action the model asks for, one entry: who was asking (a verified customer, an unverified visitor, or the Contact-sales form), what was asked, and the decision.
2. **Names the decision in plain words.** Allowed, blocked by a rule, cleaned by a rule, approved by a person, or denied by a person. If a person was asked, it records their yes or no.
3. **Shows what the form reader dropped.** For a Contact-sales form it lists what was kept and what was dropped, without keeping the stranger's text.
4. **Seals the entries like links in a chain.** Each entry carries a SHA-256 fingerprint that also covers the entry before it. Changing, removing or reordering any entry breaks the chain, and the check says which entry.
5. **Produces a one-page report** that opens in a browser, with a green "chain verified" banner, or a red "tampering detected" banner that names the edited entry.

## What it is worth to them

- **Launch sooner.** A security reviewer can read one page instead of reading the code.
- **Lower risk.** Tricks aimed at the assistant are visible, and nothing risky happens without a person's recorded yes.
- **Answers after an incident.** "What did the assistant do on that day, and did a person approve it?" is one page, not a log hunt.
- **Trust in the human-in-the-loop claim.** "A person approves every email" is only believable with a record of the yes and the no.
- **A sales tool of its own.** Vendors can hand the report to a customer's auditor as proof.

I have not measured savings. Treat these as the questions the product answers, not as numbers.

## Honest limits

- It is **tamper-evident, not tamper-proof.** Someone who rewrites the whole chain can rewrite every fingerprint. The last fingerprint must be stored somewhere the assistant cannot write to (a separate system or a signed timestamp). That is the next upgrade.
- It watches and never changes what the assistant does. The assistant's safety comes from the code limits on `main`, not from the recorder.
- The demo uses a worst-case stand-in model that obeys every order, so the attacks really are attempted. It has not been tried with a live AI model.
- Entries are held in memory for the demo. There is no database yet.

## Try it

```
python blackbox_demo.py            # six scenarios, then the evidence report opens
python blackbox_demo.py --tamper   # edit one decision after the fact: the report turns red
python -m pytest                   # the nine safety tests still pass
```

Code: `assistant/recorder.py` (the recorder and the chain check), `assistant/report.py` (the page), `blackbox_demo.py` (the demo).
