from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from orbit.api import create_app
from orbit.demo import generate

DATA = Path(__file__).resolve().parents[1] / "data" / "demo"


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(data_dir=DATA, db_path=str(tmp_path / "t.sqlite")))


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_full_cycle_digest_review_decide_outbox(client):
    d = client.post("/digests", params={"today": "2026-11-30"}).json()
    assert d["count"] == len(d["items"]) > 0
    assert len(d["form_fields"]) == 2 * d["count"]
    digest_id = d["digest_id"]

    latest = client.get("/digests/latest").json()
    assert latest["digest_id"] == digest_id and latest["form_fields"] == d["form_fields"]

    url = "http://localhost:5678/form/orbit-review"
    review = client.post(f"/digests/{digest_id}/review", json={"review_url": url}).json()
    assert review["message"].endswith(url) and "drafts waiting" in review["message"]
    assert len(review["message"]) <= 2000
    assert client.get("/outbox").json()["reviews"][0]["review_url"] == url

    labels = [f["fieldLabel"] for f in d["form_fields"]]
    response = {labels[0]: "Approve", labels[2]: "Approve", labels[3]: "My own words"}
    r = client.post(f"/digests/{digest_id}/decisions", json={"response": response}).json()
    assert r["approved"] == 2 and r["skipped"] == d["count"] - 2

    box = client.get("/outbox").json()
    assert box["reviews"] == []  # decided digests leave the review list
    assert client.get("/digests/latest").status_code == 404
    assert box["stats"] == {"total": d["count"], "approved": 2, "edited": 1, "skipped": d["count"] - 2}
    assert "My own words" in client.get("/").text


def test_a_digest_cannot_be_decided_twice(client):
    digest_id = client.post("/digests", params={"today": "2026-11-30"}).json()["digest_id"]
    assert client.post(f"/digests/{digest_id}/decisions", json={"response": {}}).status_code == 200
    assert client.post(f"/digests/{digest_id}/decisions", json={"response": {}}).status_code == 409


def test_unknown_digest_is_404(client):
    assert client.post("/digests/nope/decisions", json={"response": {}}).status_code == 404


def test_outbox_page_escapes_html(client):
    d = client.post("/digests", params={"today": "2026-11-30"}).json()
    labels = [f["fieldLabel"] for f in d["form_fields"]]
    client.post(
        f"/digests/{d['digest_id']}/decisions",
        json={"response": {labels[0]: "Approve", labels[1]: "<script>alert(1)</script>"}},
    )
    page = client.get("/").text
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page


def test_committed_demo_data_matches_the_generator():
    import json
    from datetime import date

    committed = json.loads((DATA / "contacts.json").read_text(encoding="utf-8"))
    assert committed == generate(date(2026, 11, 30))


def test_a_new_digest_retires_the_old_one(client):
    old = client.post("/digests", params={"today": "2026-11-30"}).json()["digest_id"]
    new = client.post("/digests", params={"today": "2026-11-30"}).json()["digest_id"]
    assert client.get("/digests/latest").json()["digest_id"] == new
    assert client.post(f"/digests/{old}/decisions", json={"response": {}}).status_code == 409
