"""People module: who is past the contact rhythm you chose for them."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .models import Contact


@dataclass(frozen=True)
class Overdue:
    contact: Contact
    days_since: int
    days_overdue: int

    @property
    def ratio(self) -> float:
        """How far past the rhythm, relative to the rhythm itself.

        20 days late on a 7-day rhythm matters more than 20 days late on a
        90-day rhythm, so the digest sorts by this, not by raw days.
        """
        return self.days_overdue / self.contact.rhythm_days


def days_since(contact: Contact, today: date) -> int:
    if contact.last_contact > today:
        raise ValueError(f"{contact.id}: last_contact is in the future")
    return (today - contact.last_contact).days


def overdue(contacts: list[Contact], today: date) -> list[Overdue]:
    """Contacts past their rhythm, most overdue (relative) first.

    A contact is overdue only when days_since is strictly greater than the
    rhythm: on the exact day the rhythm ends, it is due, not late.
    """
    result = []
    for c in contacts:
        since = days_since(c, today)
        late = since - c.rhythm_days
        if late > 0:
            result.append(Overdue(contact=c, days_since=since, days_overdue=late))
    result.sort(key=lambda o: (-o.ratio, o.contact.id))
    return result
