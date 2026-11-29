"""Draft messages from plain templates.

v0.1 uses no LLM on purpose: drafts are predictable, free and testable.
A draft only uses what is in the contact record, never invented facts.
"""

from __future__ import annotations

MAX_LENGTH = 280

TEMPLATES: dict[str, dict[str, str]] = {
    "overdue": {
        "it": "Ciao {first}! È da un po' che non ci sentiamo, come stai?{note}",
        "en": "Hi {first}! It's been a while, how are you?{note}",
    },
    "birthday": {
        "it": "Buon compleanno, {first}! Ti auguro una giornata bellissima.{note}",
        "en": "Happy birthday, {first}! I hope you have a wonderful day.{note}",
    },
    "holiday": {
        "it": "{holiday_cap} {first}! Un abbraccio a te e ai tuoi.",
        "en": "{holiday_cap}, {first}! Warm wishes to you and yours.",
    },
}

NOTE_PREFIX = {"it": " Volevo chiederti: {note}", "en": " I wanted to ask: {note}"}


def render(kind: str, language: str, first_name: str, note: str = "", holiday: str = "") -> str:
    try:
        template = TEMPLATES[kind][language]
    except KeyError as exc:
        raise ValueError(f"no template for kind={kind!r} language={language!r}") from exc

    note = note.strip()
    note_part = ""
    if note and kind != "holiday":
        note = note[0].lower() + note[1:]
        if not note.endswith(("?", ".", "!")):
            note += "?"
        note_part = NOTE_PREFIX[language].format(note=note)

    text = template.format(
        first=first_name,
        note=note_part,
        holiday_cap=holiday[:1].upper() + holiday[1:],
    )
    if len(text) > MAX_LENGTH:
        # Drop the personal note rather than cut a sentence in half.
        text = template.format(first=first_name, note="", holiday_cap=holiday[:1].upper() + holiday[1:])
    return text
