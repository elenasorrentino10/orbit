"""orbit-core: the small HTTP service that n8n calls.

n8n handles timing and connections. This service holds the logic that
deserves tests: what is due, the drafts, and the decision log.
"""

from __future__ import annotations

import html
import json
import os
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from . import digest
from .models import Contact, Holiday
from .store import Store


def _today() -> date:
    fixed = os.environ.get("ORBIT_TODAY", "").strip()
    return date.fromisoformat(fixed) if fixed else date.today()


def load_data(data_dir: Path) -> tuple[list[Contact], list[Holiday]]:
    contacts = [Contact.from_dict(d) for d in json.loads((data_dir / "contacts.json").read_text(encoding="utf-8"))]
    holidays = [Holiday.from_dict(d) for d in json.loads((data_dir / "holidays.json").read_text(encoding="utf-8"))]
    return contacts, holidays


class ReviewIn(BaseModel):
    review_url: str


class DecisionsIn(BaseModel):
    response: dict


def create_app(data_dir: Path | None = None, db_path: str | None = None) -> FastAPI:
    data_dir = data_dir or Path(os.environ.get("ORBIT_DATA_DIR", "data/demo"))
    store = Store(db_path or os.environ.get("ORBIT_DB", "var/orbit.sqlite"))
    app = FastAPI(title="orbit-core", version="0.1.0")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/digests")
    def create_digest(today: date | None = None, horizon_days: int = 14, max_items: int = 8) -> dict:
        """Build this week's digest, store it, and return items plus n8n form fields."""
        today = today or _today()
        contacts, holidays = load_data(data_dir)
        items = digest.build(contacts, holidays, today, horizon_days, max_items)
        digest_id = store.save_digest(today, items)
        return _payload(digest_id, today.isoformat(), [i.to_dict() for i in items])

    @app.get("/digests/latest")
    def latest_digest() -> dict:
        """The most recent digest still waiting for a decision (used by the review form)."""
        d = store.latest_open()
        if d is None:
            raise HTTPException(404, "no digest is waiting for review")
        return _payload(d["id"], d["today"], d["items"])

    @app.post("/digests/{digest_id}/review")
    def set_review(digest_id: str, body: ReviewIn) -> dict:
        d = _get(digest_id)
        store.set_review_url(digest_id, body.review_url)
        summary = _summary(date.fromisoformat(d["today"]), d["items"])
        message = summary if not d["items"] else summary + "\n\nReview them here: " + body.review_url
        # Discord rejects messages over 2000 characters.
        return {"digest_id": digest_id, "review_url": body.review_url, "message": message[:2000]}

    @app.post("/digests/{digest_id}/decisions")
    def decide(digest_id: str, body: DecisionsIn) -> dict:
        d = _get(digest_id)
        if d["status"] != "open":
            raise HTTPException(409, "this digest was already decided")
        decisions = digest.parse_decisions(d["items"], body.response)
        store.save_decisions(digest_id, decisions)
        approved = sum(x["decision"] == "approved" for x in decisions)
        return {"digest_id": digest_id, "approved": approved, "skipped": len(decisions) - approved}

    @app.get("/outbox")
    def outbox() -> dict:
        return {"reviews": store.open_reviews(), "approved": store.outbox(), "stats": store.stats()}

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return _render_home(store.open_reviews(), store.outbox(), store.stats())

    def _get(digest_id: str) -> dict:
        d = store.get_digest(digest_id)
        if d is None:
            raise HTTPException(404, "digest not found")
        return d

    return app


def _payload(digest_id: str, today: str, items: list[dict]) -> dict:
    return {
        "digest_id": digest_id,
        "today": today,
        "count": len(items),
        "items": items,
        "form_fields": digest.form_fields(items),
        "summary": _summary(date.fromisoformat(today), items),
    }


def _summary(today: date, items: list[dict]) -> str:
    if not items:
        return f"orbit, week of {today:%d %b}: nothing due. Enjoy the week."
    lines = [f"orbit, week of {today:%d %b}: {len(items)} drafts waiting for you."]
    lines += [f"- {i['contact_name']}: {i['reason']}" for i in items]
    return "\n".join(lines)


def _render_home(reviews: list[dict], approved: list[dict], stats: dict) -> str:
    e = html.escape
    review_html = "".join(
        f'<li><a href="{e(r["review_url"])}">Review the digest of {e(r["today"])}</a></li>' for r in reviews
    ) or "<li>No digest waiting for review.</li>"
    rows = "".join(
        f"<tr><td>{e(a['contact_name'])}</td><td>{e(a['final_text'] or '')}</td>"
        f"<td>{'edited' if a['edited'] else 'as drafted'}</td></tr>"
        for a in approved
    ) or '<tr><td colspan="3">Nothing approved yet.</td></tr>'
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>orbit outbox</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#1f2328;background:#fff}}
h1{{font-size:1.4rem}} h2{{font-size:1.05rem;margin-top:2rem}}
table{{border-collapse:collapse;width:100%}} td,th{{border-bottom:1px solid #d0d7de;padding:.5rem;text-align:left;vertical-align:top}}
td:last-child{{white-space:nowrap}}
.note{{color:#59636e;font-size:.9rem}} .stats span{{margin-right:1.2rem}}
</style></head><body>
<h1>orbit outbox</h1>
<p class="note">Synthetic demo data. Nothing here is sent automatically: copy each message and send it yourself.</p>
<div class="stats"><span>Decided: {stats['total']}</span><span>Approved: {stats['approved']}</span>
<span>Edited before approval: {stats['edited']}</span><span>Skipped: {stats['skipped']}</span></div>
<h2>Waiting for your review</h2><ul>{review_html}</ul>
<h2>Approved, ready to send by hand</h2>
<table><tr><th>To</th><th>Message</th><th>Status</th></tr>{rows}</table>
</body></html>"""

