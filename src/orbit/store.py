"""SQLite log of digests and decisions. The outbox is what you approved."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

from .models import Item

SCHEMA = """
CREATE TABLE IF NOT EXISTS digests (
    id TEXT PRIMARY KEY,
    today TEXT NOT NULL,
    created_at TEXT NOT NULL,
    items TEXT NOT NULL,
    review_url TEXT,
    status TEXT NOT NULL DEFAULT 'open'
);
CREATE TABLE IF NOT EXISTS decisions (
    item_id TEXT NOT NULL,
    digest_id TEXT NOT NULL REFERENCES digests(id),
    contact_name TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('approved', 'skipped')),
    edited INTEGER NOT NULL,
    final_text TEXT,
    decided_at TEXT NOT NULL,
    PRIMARY KEY (item_id, digest_id)
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def save_digest(self, today: date, items: list[Item]) -> str:
        digest_id = f"{today.isoformat()}-{uuid.uuid4().hex[:6]}"
        # Only the newest digest can be reviewed; older open ones are retired.
        self.db.execute("UPDATE digests SET status = 'superseded' WHERE status = 'open'")
        self.db.execute(
            "INSERT INTO digests (id, today, created_at, items) VALUES (?, ?, ?, ?)",
            (digest_id, today.isoformat(), _now(), json.dumps([i.to_dict() for i in items])),
        )
        self.db.commit()
        return digest_id

    def get_digest(self, digest_id: str) -> dict | None:
        row = self.db.execute("SELECT * FROM digests WHERE id = ?", (digest_id,)).fetchone()
        if row is None:
            return None
        d = dict(row)
        d["items"] = json.loads(d["items"])
        return d

    def latest_open(self) -> dict | None:
        row = self.db.execute(
            "SELECT id FROM digests WHERE status = 'open' ORDER BY created_at DESC, rowid DESC LIMIT 1"
        ).fetchone()
        return self.get_digest(row["id"]) if row else None

    def set_review_url(self, digest_id: str, url: str) -> None:
        self.db.execute("UPDATE digests SET review_url = ? WHERE id = ?", (url, digest_id))
        self.db.commit()

    def save_decisions(self, digest_id: str, decisions: list[dict]) -> None:
        with self.db:
            for d in decisions:
                self.db.execute(
                    "INSERT OR REPLACE INTO decisions VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        d["item_id"],
                        digest_id,
                        d["contact_name"],
                        d["decision"],
                        int(d["edited"]),
                        d["final_text"],
                        _now(),
                    ),
                )
            self.db.execute("UPDATE digests SET status = 'decided' WHERE id = ?", (digest_id,))

    def open_reviews(self) -> list[dict]:
        rows = self.db.execute(
            "SELECT id, today, review_url FROM digests WHERE status = 'open' AND review_url IS NOT NULL "
            "ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def outbox(self) -> list[dict]:
        rows = self.db.execute(
            "SELECT * FROM decisions WHERE decision = 'approved' ORDER BY decided_at DESC, item_id"
        ).fetchall()
        return [dict(r) for r in rows]

    def stats(self) -> dict:
        row = self.db.execute(
            "SELECT COUNT(*) AS total, "
            "SUM(decision = 'approved') AS approved, "
            "SUM(decision = 'approved' AND edited = 1) AS edited, "
            "SUM(decision = 'skipped') AS skipped FROM decisions"
        ).fetchone()
        return {k: int(row[k] or 0) for k in ("total", "approved", "edited", "skipped")}
