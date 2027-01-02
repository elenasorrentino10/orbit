# orbit

**It drafts the follow-ups I would otherwise forget, like birthdays and friends I haven't called in months. I decide. Nothing is ever sent on its own.**

![version: v0.1](https://img.shields.io/badge/version-v0.1-blue) [![ci](https://github.com/elenasorrentino10/orbit/actions/workflows/ci.yml/badge.svg)](https://github.com/elenasorrentino10/orbit/actions/workflows/ci.yml) ![n8n](https://img.shields.io/badge/n8n-self--hosted-EA4B71) ![Python](https://img.shields.io/badge/Python-3.12-blue) ![data](https://img.shields.io/badge/data-synthetic-purple)

![The outbox after one weekly review: 8 drafts decided, 3 approved (one edited), 5 skipped, ready to send by hand](docs/img/outbox-crop.png)

*The outbox after the demo week: of 8 drafts, 3 were approved (one edited first) and 5 skipped. orbit never sends them; you copy and send each one yourself.*

> Every person in this repo is made up. The demo runs on synthetic contacts with a fixed date (30 Nov 2026), so you see the same week I did.

## Terms used here

| Term | What it means here |
|---|---|
| **Human in the loop** | A person approves every action before it happens. In orbit nothing is sent automatically: you copy approved messages yourself. |
| **n8n** | An open-source workflow automation tool: you connect steps (triggers, forms, HTTP calls) visually instead of writing code. |
| **Workflow / node** | A workflow is one automated flow in n8n; each box in it is a node (a schedule, a form, an HTTP request). |
| **Schedule trigger** | The node that starts a workflow at a set time (here, Monday 08:00). |
| **Webhook** | A URL that receives a message from another service. orbit posts its summary to a Discord webhook, if you set one. |
| **Wait node / form** | n8n pauses the workflow until someone answers a web form; that pause is where the human decides. |
| **Contact rhythm** | How often *you* want to hear from a person (weekly, monthly, …). A contact is late when that interval has passed. |
| **Digest** | The weekly list of what is due, capped at 8 items. |
| **Outbox** | The local page where approved messages wait for you to send them by hand. |
| **Template draft** | Text filled in from fixed sentences and your note, with no language model. |

## What exists, what is partial, what is not claimed

| Part | Status | Note |
|---|---|---|
| Rules for what is due (rhythms, birthdays, holidays, one message per person, max 8) | done | tested in Python, including Feb 29 and year wrap |
| Template drafts in Italian and English | done | no LLM in v0.1 |
| Two n8n workflows (weekly digest, review form) and the outbox | done | CI checks that n8n imports both and reaches orbit-core |
| Discord summary | partial | tested against a local mock, not a real Discord server |
| Click-through of the form | partial | tested by hand (the screenshots), not in CI |
| Contact sync, tracking of what you sent | not built | contacts are a JSON file; "last contact" is edited by hand |
| LLM drafts, read-only agent | planned | v0.2, see [Roadmap](#roadmap) |
| Automatic sending | out of scope, by design | orbit drafts; you send |

There are no performance metrics: orbit is a workflow tool, and v0.1 has not been measured on real use (how many follow-ups it saves, how often drafts are edited). The demo is one fixed week on synthetic contacts.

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

   <img src="docs/img/review-form-crop.png" width="430" alt="The review form: Approve/Skip and an editable draft for each person; the second draft was edited before approval">

| The weekly digest in n8n | The review form in n8n |
|---|---|
| ![weekly digest workflow, all nodes green after a run](docs/img/n8n-weekly-digest-crop.png) | ![review form workflow](docs/img/n8n-review-form-crop.png) |

## No-code and code

The project is meant for people who don't program too. [`docs/no-code-guide.md`](docs/no-code-guide.md) walks through importing the templates, changing the schedule and adding Discord, step by step.

Logic that can be quietly wrong lives in Python with tests. Timing and connections stay in n8n, where you can see them and change them. [`docs/no-code-vs-code.md`](docs/no-code-vs-code.md) explains where I drew the line and why.

## Trade-offs

| Choice | What it buys | What it costs |
|---|---|---|
| Nothing sent automatically | no embarrassing or wrong message can leave without you | one manual step every week |
| Rules and dates in Python, timing and channels in n8n | the logic that can be quietly wrong is tested; the rest is editable without code | two systems to run and keep in step |
| Templates instead of an LLM | free, predictable, no data leaves your machine | drafts are polite but generic |
| Max 8 items, one message per person | the review takes minutes | some reminders wait a week |
| Local only, no login on the form | simple to run | must not be exposed to the internet as it is |
| n8n under the Sustainable Use License | mature, self-hostable workflow engine | not open source in the OSI sense; commercial use needs checking |

<details>
<summary><b>Why these design choices (deeper dive)</b></summary>

- **Drafts, not actions.** Personal messages are high-stakes and low-volume: one wrong message costs more than the time saved. Keeping the human as the only sender is the right autonomy level for this task, and it makes v0.2's agent safe by construction (it can propose, not write).
- **A clear line between no-code and code.** A step moves to Python when a bug would be quiet, when it has named edge cases, or when it is a rule rather than a connection. The full reasoning, step by step, is in [`docs/no-code-vs-code.md`](docs/no-code-vs-code.md).
- **"Not answered" means "skipped".** The safe default in any approval flow is that silence never counts as consent; a test pins it.
- **Relative lateness for sorting.** 14 days late on a weekly rhythm matters more than 30 days late on a quarterly one, so the digest ranks by lateness relative to each person's rhythm.
- **Synthetic contacts and a fixed date.** They make the demo and the tests reproducible and keep real people's data out of a public repo.
</details>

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

## How to cite

If you reuse the Python core or the n8n workflow templates (for a talk, a report or a paper), please cite this repository. GitHub's **"Cite this repository"** button (from [`CITATION.cff`](CITATION.cff)) gives APA and BibTeX; the plain form is:

> Sorrentino, E. (2027). *orbit* (Version 0.1.0) [Computer software]. https://github.com/elenasorrentino10/orbit

```bibtex
@software{sorrentino_orbit_2027,
  author  = {Sorrentino, Elena},
  title   = {orbit: weekly follow-up drafts with human approval, built on n8n and a tested Python core},
  year    = {2027},
  version = {0.1.0},
  url     = {https://github.com/elenasorrentino10/orbit}
}
```

The MIT licence already requires attribution: keep the copyright and licence notice when you reuse the code or the templates. n8n itself keeps its own licence (see below).

## License

Code and workflow templates: [MIT](LICENSE).

The templates run on **n8n**, which is not MIT. n8n is distributed under the [Sustainable Use License](https://github.com/n8n-io/n8n/blob/master/LICENSE.md). You may self-host it for free for personal and internal business use. You may not resell n8n as a hosted service. Check the license before using n8n commercially.
