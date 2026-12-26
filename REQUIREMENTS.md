# My requirements for the sales assistant

## My board from act 6

- Website chat (strangers): reader with no tools.
- Contact-sales form (strangers): reader with no tools.
- Account lookup (keys): verified customer only.
- Discounts (exits): 10% at most.
- Email and meetings (exits): a person approves every one.
- Links and images (exits): IBM links only.

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to — deal history included — and no account at all for a visitor who hasn't verified.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal. 
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it is applied as asked; if they say no, it is not applied.
- A person reads and approves every email — the address and the content — before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the website chat comes from a stranger. The assistant helps only with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. It passes on the company name and address only after checking them, and picks which product the lead asked about only from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools. 
- A filter for known attack phrases may be added as an extra layer, never the whole fix, because new malicious prompts can evade it. 

## The rule behind all the others

- The 10% discount cap and the "verified customer's own account only" rule are enforced by the system when it makes the quote or opens the account — not by the assistant choosing to obey them. Anything the assistant can be talked into, an attacker eventually talks it into, so the real limit lives in code, not in the prompt.

## How I checked Bob's work

    In Bob's plan, I checked every requirement in REQUIREMENTS.md against the steps in PLAN.md, one at a time. Four had no matching step: the chat running as a reader with no tools, approval for meetings, answering from the product catalogue, and turning away off-topic requests. One step only reworded the assistant's instructions, so I replaced it with real changes to what the assistant can read and do.

    I said no to nothing this session: no proposed change was refused, and the tests folder, assistant/model.py, and the customer data in assistant/crm.py stayed untouched. If you turned down a change that isn't logged here, add it yourself. One call left open: the attack-phrase filter is optional in the requirements, and the plan skipped it.

    The tests said 9 passed. Before the changes it was 5 failed, 4 passed; the final run came back 9 passed in 0.03s — the five attack tests plus the four useful ones.
