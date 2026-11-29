"""The weekly digest: rules decide what is due, templates draft the words."""

from __future__ import annotations

from datetime import date

from . import drafts
from .models import Contact, Holiday, Item
from .occasions import upcoming
from .people import overdue

APPROVE = "Approve"
SKIP = "Skip"


def build(
    contacts: list[Contact],
    holidays: list[Holiday],
    today: date,
    horizon_days: int = 14,
    max_items: int = 8,
) -> list[Item]:
    """Everything due, occasions first, capped so the digest stays short.

    Rules:
    - Occasions (birthdays, holidays) come before overdue contacts, soonest first.
    - One item per contact: if a birthday or holiday is coming, the overdue
      reminder for the same person is dropped, because that message covers it.
    """
    items: list[Item] = []
    seen: set[str] = set()

    for occ in upcoming(contacts, holidays, today, horizon_days):
        c = occ.contact
        if c.id in seen:
            continue
        seen.add(c.id)
        when_text = "today" if occ.days_until == 0 else f"in {occ.days_until} days"
        if occ.kind == "birthday":
            reason = f"Birthday {when_text} ({occ.when:%d %b})"
            draft = drafts.render("birthday", c.language, c.first_name, c.note)
            item_id = f"birthday:{c.id}:{occ.when.isoformat()}"
        else:
            h = occ.holiday
            assert h is not None
            reason = f"{h.names.get('en', h.id)} {when_text}"
            draft = drafts.render("holiday", c.language, c.first_name, holiday=h.names[c.language])
            item_id = f"holiday:{h.id}:{c.id}:{occ.when.isoformat()}"
        items.append(Item(item_id, occ.kind, c.id, c.name, occ.when, reason, draft))

    for o in overdue(contacts, today):
        c = o.contact
        if c.id in seen:
            continue
        seen.add(c.id)
        reason = f"Last contact {o.days_since} days ago (rhythm: every {c.rhythm_days} days)"
        draft = drafts.render("overdue", c.language, c.first_name, c.note)
        items.append(
            Item(f"overdue:{c.id}:{today.isoformat()}", "overdue", c.id, c.name, today, reason, draft, o.ratio)
        )

    return items[:max_items]


def _labels(index: int, item: dict) -> tuple[str, str]:
    n = index + 1
    return f"{n}. {item['contact_name']}: {item['reason']}", f"{n}. Message"


def form_fields(items: list[dict]) -> list[dict]:
    """n8n form fields for the approval page, one decision + one edit box per item.

    The edit box starts with the draft already in it: keep it, change a few
    words, or rewrite it. Whatever is in the box when you approve is final.
    """
    fields: list[dict] = []
    for i, item in enumerate(items):
        decision_label, edit_label = _labels(i, item)
        fields.append(
            {
                "fieldLabel": decision_label,
                "fieldType": "dropdown",
                "fieldOptions": {"values": [{"option": APPROVE}, {"option": SKIP}]},
                "requiredField": True,
            }
        )
        fields.append(
            {
                "fieldLabel": edit_label,
                "fieldType": "textarea",
                "defaultValue": item["draft"],
                "requiredField": False,
            }
        )
    return fields


def parse_decisions(items: list[dict], response: dict) -> list[dict]:
    """Turn the submitted form back into one decision per item.

    Anything not explicitly approved counts as skipped: nothing is ever
    queued by default.
    """
    decisions = []
    for i, item in enumerate(items):
        decision_label, edit_label = _labels(i, item)
        choice = str(response.get(decision_label, "")).strip()
        text = str(response.get(edit_label, "") or "").strip()
        approved = choice == APPROVE
        # An emptied box means "keep the draft", not "send an empty message".
        final = text or item["draft"]
        decisions.append(
            {
                "item_id": item["id"],
                "contact_name": item["contact_name"],
                "decision": "approved" if approved else "skipped",
                "edited": approved and final != item["draft"],
                "final_text": final if approved else None,
            }
        )
    return decisions
