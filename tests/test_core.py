from datetime import date

import pytest

from orbit import digest, drafts
from orbit.models import Contact, Holiday, parse_month_day
from orbit.occasions import next_occurrence, upcoming
from orbit.people import overdue

TODAY = date(2026, 11, 30)


def contact(id="c1", rhythm=14, since=0, birthday=None, relation="friend", language="it", note="", name=None):
    return Contact(
        id=id,
        name=name or f"Test {id}",
        relation=relation,
        language=language,
        rhythm_days=rhythm,
        last_contact=date.fromordinal(TODAY.toordinal() - since),
        birthday=birthday,
        note=note,
    )


# --- models -------------------------------------------------------------

def test_month_day_accepts_feb_29_and_rejects_nonsense():
    assert parse_month_day("02-29") == (2, 29)
    for bad in ["02-30", "13-01", "1201", "", "aa-bb"]:
        with pytest.raises(ValueError):
            parse_month_day(bad)


def test_contact_validation():
    with pytest.raises(ValueError):
        contact(rhythm=0)
    with pytest.raises(ValueError):
        contact(relation="boss")
    with pytest.raises(ValueError):
        contact(language="fr")


# --- people -------------------------------------------------------------

def test_on_the_last_day_of_the_rhythm_is_not_overdue():
    assert overdue([contact(rhythm=14, since=14)], TODAY) == []
    [o] = overdue([contact(rhythm=14, since=15)], TODAY)
    assert o.days_overdue == 1


def test_overdue_is_sorted_by_relative_lateness_not_raw_days():
    weekly = contact("weekly", rhythm=7, since=21)      # 14 days late, 2x the rhythm
    quarterly = contact("quarterly", rhythm=90, since=120)  # 30 days late, 0.33x
    result = overdue([quarterly, weekly], TODAY)
    assert [o.contact.id for o in result] == ["weekly", "quarterly"]


def test_last_contact_in_the_future_is_an_error():
    future = Contact("x", "X Y", "friend", "it", 7, date(2026, 12, 5))
    with pytest.raises(ValueError):
        overdue([future], TODAY)


# --- occasions ----------------------------------------------------------

def test_next_occurrence_today_counts():
    assert next_occurrence("11-30", TODAY) == TODAY


def test_next_occurrence_wraps_to_next_year():
    assert next_occurrence("01-05", TODAY) == date(2027, 1, 5)


@pytest.mark.parametrize(
    "today, expected",
    [
        (date(2027, 2, 1), date(2027, 2, 28)),  # non-leap year: Feb 28
        (date(2028, 2, 1), date(2028, 2, 29)),  # leap year: Feb 29
        (date(2027, 3, 1), date(2028, 2, 29)),  # passed: next year, which is leap
    ],
)
def test_feb_29_birthdays(today, expected):
    assert next_occurrence("02-29", today) == expected


def test_upcoming_respects_the_horizon_edges():
    inside = contact("in", birthday="12-14")    # exactly 14 days ahead
    outside = contact("out", birthday="12-15")  # 15 days ahead
    found = upcoming([inside, outside], [], TODAY, horizon_days=14)
    assert [o.contact.id for o in found] == ["in"]
    assert found[0].days_until == 14


def test_holidays_only_for_the_chosen_relations():
    xmas = Holiday("xmas", "12-25", {"it": "buon Natale", "en": "merry Christmas"}, ("family",))
    fam = contact("fam", relation="family")
    net = contact("net", relation="network")
    found = upcoming([fam, net], [xmas], date(2026, 12, 20), horizon_days=7)
    assert [(o.kind, o.contact.id) for o in found] == [("holiday", "fam")]


# --- drafts -------------------------------------------------------------

def test_drafts_use_the_contact_language_and_note():
    it = drafts.render("overdue", "it", "Giulia", note="Com'è andato l'esame")
    en = drafts.render("birthday", "en", "Tom")
    assert it.startswith("Ciao Giulia!") and "com'è andato l'esame?" in it
    assert en.startswith("Happy birthday, Tom!")


def test_drafts_never_exceed_the_length_limit():
    text = drafts.render("overdue", "en", "Ann", note="x" * 400)
    assert len(text) <= drafts.MAX_LENGTH
    assert "x" not in text  # the note is dropped, not cut in half


def test_holiday_draft_ignores_the_personal_note():
    text = drafts.render("holiday", "it", "Anna", note="come va il lavoro", holiday="buon Natale")
    assert text == "Buon Natale Anna! Un abbraccio a te e ai tuoi."


def test_unknown_template_is_an_error():
    with pytest.raises(ValueError):
        drafts.render("anniversary", "it", "Anna")


# --- digest -------------------------------------------------------------

def test_birthday_replaces_the_overdue_reminder_for_the_same_person():
    c = contact("c1", rhythm=7, since=30, birthday="12-02")
    items = digest.build([c], [], TODAY)
    assert [i.kind for i in items] == ["birthday"]


def test_digest_puts_occasions_first_and_caps_length():
    people = [contact(f"o{i}", rhythm=7, since=20 + i) for i in range(12)]
    bday = contact("b", birthday="12-10")
    items = digest.build(people + [bday], [], TODAY, max_items=8)
    assert len(items) == 8
    assert items[0].contact_id == "b"


def test_empty_week_gives_an_empty_digest():
    assert digest.build([contact(rhythm=30, since=1)], [], TODAY) == []


def test_form_round_trip_approve_edit_skip():
    items = [i.to_dict() for i in digest.build(
        [contact("a", birthday="12-01", name="Ada Rossi"),
         contact("b", birthday="12-02", name="Bea Verdi"),
         contact("c", birthday="12-03", name="Cid Neri")],
        [], TODAY,
    )]
    fields = digest.form_fields(items)
    assert len(fields) == 6
    assert fields[1]["defaultValue"] == items[0]["draft"]

    labels = [f["fieldLabel"] for f in fields]
    response = {
        labels[0]: digest.APPROVE, labels[1]: items[0]["draft"],  # approve as drafted
        labels[2]: digest.APPROVE, labels[3]: "  Auguri Bea!  ",  # approve with an edit
        labels[4]: digest.SKIP, labels[5]: "ignored",             # skip
    }
    d = digest.parse_decisions(items, response)
    assert [x["decision"] for x in d] == ["approved", "approved", "skipped"]
    assert d[0]["final_text"] == items[0]["draft"] and not d[0]["edited"]
    assert d[1]["final_text"] == "Auguri Bea!" and d[1]["edited"]
    assert d[2]["final_text"] is None


def test_emptied_box_keeps_the_draft():
    items = [i.to_dict() for i in digest.build([contact("a", birthday="12-01")], [], TODAY)]
    labels = [f["fieldLabel"] for f in digest.form_fields(items)]
    [d] = digest.parse_decisions(items, {labels[0]: digest.APPROVE, labels[1]: "   "})
    assert d["final_text"] == items[0]["draft"] and not d["edited"]


def test_missing_answer_counts_as_skipped():
    items = [i.to_dict() for i in digest.build([contact("a", birthday="12-01")], [], TODAY)]
    [d] = digest.parse_decisions(items, {})
    assert d["decision"] == "skipped"
