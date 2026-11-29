# No-code and code: where the line is

orbit is split in two on purpose. **n8n** decides *when* things happen and *where* they go. **Python** decides *what* is due and *what the draft says*. This page explains the rule I used and each choice.

## The rule

A step moves from n8n to Python when at least one of these is true:

1. **A wrong answer would be quiet.** If a bug would not crash anything, only give a slightly wrong result, it needs a test. Example: a birthday reminder that shows up one day late.
2. **It has edge cases you can name.** Feb 29, the turn of the year, the exact day a rhythm runs out.
3. **It is a rule, not a connection.** "Occasions come before overdue contacts" is a rule. "Post this to Discord" is a connection.

Anything else stays in n8n, where someone who does not program can see it and change it.

## Step by step

| Step | Where | Why |
|---|---|---|
| Run every Monday at 08:00 | n8n (Schedule Trigger) | Changing the time is a dropdown. No code needed |
| Who is past their contact rhythm | Python (`people.py`) | Off-by-one risk. "On the last day of the rhythm" is due, not late, and a test pins this |
| Sort by *relative* lateness | Python (`people.py`) | 14 days late on a weekly rhythm matters more than 30 days late on a quarterly one. That is a judgement call, written down and tested |
| Birthdays and holidays in the next 14 days | Python (`occasions.py`) | Feb 29, year wrap, horizon edges: every one has a test |
| One message per person | Python (`digest.py`) | If a birthday is coming, the "we haven't talked" reminder is dropped. A rule that is easy to forget in a visual flow |
| Draft text | Python (`drafts.py`) | Templates in two languages, a length limit, and the note is dropped rather than cut in half |
| Post the summary to Discord | n8n (IF + HTTP Request) | A connection. Optional: skipped when there is no webhook |
| Approval page | n8n (Wait node, form) | n8n already hosts forms and pauses the workflow until you answer. That is the human in the loop |
| Turn form answers into decisions | Python (`digest.py`) | "Not answered" must mean "skipped", never "approved". Tested |
| Decision log and outbox | Python (`store.py`, SQLite) | Data that must survive restarts and be counted |

## What I would *not* move to Python

- **Timing and retries.** n8n's schedule and error handling are good and visible.
- **New channels.** Adding Telegram or email later is a new node, not new code.

## Signs the line is in the wrong place

- A Code node in n8n grows past ~15 lines → it probably wants to be a tested function.
- A Python endpoint only forwards data to another service → it probably wants to be an n8n node.

## Other tools I considered

| Tool | License | Why not here |
|---|---|---|
| **n8n** (chosen) | Sustainable Use License (source-available, free to self-host for personal and internal use) | Visual, self-hosted, forms and waiting built in, widely used in job ads |
| Node-RED | Apache 2.0 | Fully open source and great for IoT, but more technical for non-developers |
| Activepieces | MIT (core) | Closest to n8n in feel; smaller ecosystem today |
| Zapier, Make | Proprietary, cloud only | Personal data would leave my machine |
