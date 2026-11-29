"""Plain data types shared by every module. No I/O here."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

RELATIONS = ("friend", "family", "network")
LANGUAGES = ("it", "en")


@dataclass(frozen=True)
class Contact:
    id: str
    name: str
    relation: str
    language: str
    rhythm_days: int
    last_contact: date
    birthday: str | None = None  # "MM-DD", no birth year on purpose
    note: str = ""

    def __post_init__(self) -> None:
        if self.relation not in RELATIONS:
            raise ValueError(f"{self.id}: unknown relation {self.relation!r}")
        if self.language not in LANGUAGES:
            raise ValueError(f"{self.id}: unknown language {self.language!r}")
        if self.rhythm_days < 1:
            raise ValueError(f"{self.id}: rhythm_days must be at least 1")
        if self.birthday is not None:
            parse_month_day(self.birthday)

    @property
    def first_name(self) -> str:
        return self.name.split()[0]

    @classmethod
    def from_dict(cls, d: dict) -> "Contact":
        return cls(
            id=d["id"],
            name=d["name"],
            relation=d["relation"],
            language=d["language"],
            rhythm_days=int(d["rhythm_days"]),
            last_contact=date.fromisoformat(d["last_contact"]),
            birthday=d.get("birthday"),
            note=d.get("note", ""),
        )


@dataclass(frozen=True)
class Holiday:
    id: str
    date: str  # "MM-DD"
    names: dict[str, str]  # language -> display name
    for_relations: tuple[str, ...] = ("family",)

    def __post_init__(self) -> None:
        parse_month_day(self.date)

    @classmethod
    def from_dict(cls, d: dict) -> "Holiday":
        return cls(
            id=d["id"],
            date=d["date"],
            names=dict(d["names"]),
            for_relations=tuple(d.get("for_relations", ["family"])),
        )


@dataclass(frozen=True)
class Item:
    """One thing that is due this week, with a draft waiting for a human."""

    id: str
    kind: str  # "overdue" | "birthday" | "holiday"
    contact_id: str
    contact_name: str
    when: date
    reason: str
    draft: str
    priority: float = 0.0
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "kind": self.kind,
            "contact_id": self.contact_id,
            "contact_name": self.contact_name,
            "when": self.when.isoformat(),
            "reason": self.reason,
            "draft": self.draft,
        }


def parse_month_day(value: str) -> tuple[int, int]:
    """Parse "MM-DD" and reject impossible dates. 02-29 is allowed."""
    try:
        month_s, day_s = value.split("-")
        month, day = int(month_s), int(day_s)
        date(2024, month, day)  # 2024 is a leap year, so 02-29 passes
    except (ValueError, AttributeError) as exc:
        raise ValueError(f"not a valid MM-DD date: {value!r}") from exc
    return month, day
