"""Occasions module: birthdays and holidays coming up soon."""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, timedelta

from .models import Contact, Holiday, parse_month_day


def next_occurrence(month_day: str, today: date) -> date:
    """Next date (today included) on which a yearly "MM-DD" falls.

    Feb 29 is celebrated on Feb 28 in non-leap years.
    """
    month, day = parse_month_day(month_day)
    for year in (today.year, today.year + 1):
        d = day
        if (month, day) == (2, 29) and not calendar.isleap(year):
            d = 28
        candidate = date(year, month, d)
        if candidate >= today:
            return candidate
    raise AssertionError("unreachable: next year always matches")


@dataclass(frozen=True)
class Occasion:
    kind: str  # "birthday" | "holiday"
    contact: Contact
    when: date
    days_until: int
    holiday: Holiday | None = None


def upcoming(
    contacts: list[Contact],
    holidays: list[Holiday],
    today: date,
    horizon_days: int = 14,
) -> list[Occasion]:
    """Birthdays and holidays within [today, today + horizon_days], soonest first."""
    if horizon_days < 0:
        raise ValueError("horizon_days must be zero or more")
    end = today + timedelta(days=horizon_days)
    found: list[Occasion] = []

    for c in contacts:
        if c.birthday:
            when = next_occurrence(c.birthday, today)
            if when <= end:
                found.append(Occasion("birthday", c, when, (when - today).days))

    for h in holidays:
        when = next_occurrence(h.date, today)
        if when > end:
            continue
        for c in contacts:
            if c.relation in h.for_relations:
                found.append(Occasion("holiday", c, when, (when - today).days, holiday=h))

    found.sort(key=lambda o: (o.when, o.kind, o.contact.id))
    return found
