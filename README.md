# orbit

**It drafts the follow-ups I would otherwise forget, like birthdays and friends I haven't called in months. I decide. Nothing is ever sent on its own.**

![work in progress](https://img.shields.io/badge/status-work%20in%20progress-orange) [![ci](https://github.com/elenasorrentino10/orbit/actions/workflows/ci.yml/badge.svg)](https://github.com/elenasorrentino10/orbit/actions/workflows/ci.yml) ![n8n](https://img.shields.io/badge/n8n-self--hosted-EA4B71) ![Python](https://img.shields.io/badge/Python-3.12-blue) ![data](https://img.shields.io/badge/data-synthetic-purple)

![The weekly review form: one Approve/Skip choice and one editable draft per person](docs/img/review-form.png)

> Every person in this repo is made up. The demo runs on synthetic contacts with a fixed date (30 Nov 2026), so you see the same week I did.

## How it works

```mermaid
flowchart LR
  S[n8n: every Monday 08:00] --> D[orbit-core: what is due?]
  D --> L[n8n: save review link]
  L -->|optional| C[Discord: summary + link]
  L --> F[n8n form: approve, edit or skip]
  F --> P[orbit-core: log decisions]
  P --> O[Outbox: you send by hand]
```

1. **Rules decide what is due** (Python, tested):
   - a contact is late when the days since you last talked go past the rhythm *you* chose for them;
   - birthdays and holidays coming up in the next 14 days (Feb 29 falls on Feb 28 in non-leap years);
   - one message per person: if a birthday is coming, the "we haven't talked" reminder is dropped;
   - at most 8 items, so the review takes minutes.
2. **Templates draft the words**, in the contact's language (Italian or English), using only the note you wrote about them. v0.1 uses no LLM, so drafts stay predictable and free.
3. **n8n handles time and connections.** Two workflows ship as JSON templates in [`workflows/`](workflows/):

   | Workflow | What it does |
   |---|---|
   | `01-weekly-digest.json` | Monday 08:00: asks orbit-core for the digest, saves the review link, posts to Discord if a webhook is set |
   | `02-review-form.json` | A two-page n8n form. Page 2 is built from orbit-core: Approve/Skip plus an editable message for each person |

4. **You decide.** Anything you don't approve is skipped, including an unanswered question. Approved messages land in the outbox at `http://localhost:8000`, and you copy and send them yourself.

| The weekly digest in n8n | The review form in n8n |
|---|---|
| ![weekly digest workflow, all nodes green after a run](docs/img/n8n-weekly-digest.png) | ![review form workflow](docs/img/n8n-review-form.png) |

![Outbox: three approved messages, one edited before approval](docs/img/outbox.png)

## No-code and code

The project is meant for people who don't program too. [`docs/no-code-guide.md`](docs/no-code-guide.md) walks through importing the templates, changing the schedule and adding Discord, step by step.

Logic that can be quietly wrong lives in Python with tests. Timing and connections stay in n8n, where you can see them and change them. [`docs/no-code-vs-code.md`](docs/no-code-vs-code.md) explains where I drew the line and why.

## Run it

**With Docker** (n8n + orbit-core):

```bash
git clone https://github.com/elenasorrentino10/orbit && cd orbit
cp .env.example .env          # optional: add a Discord webhook
make up                       # docker compose up + imports the two workflows
```

Open `http://localhost:5678`, create the local owner account, publish **orbit · review form**, then run **orbit · weekly digest** and open `http://localhost:5678/form/orbit-review`.

**Without Docker** (what I used to take the screenshots, from Git Bash on Windows):

```bash
pip install -e ".[dev]"
ORBIT_TODAY=2026-11-30 uvicorn orbit.api:create_app --factory --port 8000
# in another terminal (Node 24):
npx n8n@2.48.8 import:workflow --separate --input=workflows
N8N_BLOCK_ENV_ACCESS_IN_NODE=false npx n8n@2.48.8 start
```

**Tests:** `make test` (29 tests on rules, dates, drafts, form round-trip and the API).

## Limits

- **Synthetic data only.** No contact sync. Contacts live in `data/demo/contacts.json`.
- **Nothing tracks what you sent.** Approving a message doesn't update "last contact", so you edit the date yourself for now.
- **Template drafts.** They are polite but generic. LLM drafts come in v0.2.
- **Fixed-date holidays only.** Easter and other movable feasts are not handled.
- **Local use.** The review form has no login. Do not expose port 5678 to the internet without adding authentication.
- **Discord: tested against a local mock** that records the webhook call, not a real Discord server.
- **CI checks** the tests, that the stack starts, that n8n imports both templates and can reach orbit-core. Clicking through the form was tested by hand, which is where the screenshots come from.
- **The form labels are in English.** Drafts are in Italian or English.

## Roadmap

- [x] **v0.1** People and Occasions: weekly digest, n8n approval form, optional Discord, tests, CI
- [ ] **v0.2** Career and Content modules, LLM drafts with checks on facts and length, a read-only agent (e.g. Hermes, self-hosted) that proposes but never writes
- [ ] **v0.3** Money and Agenda modules
- [ ] **v1.0** No-code guide tested with someone non-technical

## License

Code and workflow templates: [MIT](LICENSE).

The templates run on **n8n**, which is not MIT. n8n is distributed under the [Sustainable Use License](https://github.com/n8n-io/n8n/blob/master/LICENSE.md). You may self-host it for free for personal and internal business use. You may not resell n8n as a hosted service. Check the license before using n8n commercially.
