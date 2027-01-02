# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2027-01-02

First tagged release: the People and Occasions modules, end to end on synthetic data.

### Added

- Tested Python core (`src/orbit`): overdue contacts by personal rhythm, upcoming birthdays and holidays, Italian and English template drafts (no LLM), weekly digest capped at 8 items.
- FastAPI service with a SQLite store: digests, review decisions, and a local outbox page. Nothing is sent automatically.
- Two n8n workflow templates: a weekly digest (Schedule Trigger, optional Discord notification) and an approval form (approve, edit or skip each draft).
- Synthetic demo data (24 contacts, fixed week) and a Docker Compose stack with self-hosted n8n 2.48.8.
- Guides for non-programmers (`docs/no-code-guide.md`) and on where no-code stops and code starts (`docs/no-code-vs-code.md`).
- CI: unit and API tests, plus a stack job that boots n8n and imports the templates, waiting for n8n readiness so the import never races the database migrations.
- `CITATION.cff` and a How to cite section.

[0.1.0]: https://github.com/elenasorrentino10/orbit/releases/tag/v0.1.0
