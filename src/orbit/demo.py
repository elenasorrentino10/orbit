"""Generate the synthetic demo data. Every person here is made up.

    python -m orbit.demo --today 2026-11-30 --out data/demo
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import date, timedelta
from pathlib import Path

FIRST = [
    "Giulia", "Marco", "Sara", "Luca", "Chiara", "Davide", "Elisa", "Matteo",
    "Anna", "Paolo", "Marta", "Andrea", "Noah", "Emma", "Lena", "Tom",
    "Irene", "Pietro", "Sofia", "Hugo", "Clara", "Nico", "Alice", "Jonas",
]
LAST = [
    "Ferri", "Galli", "Conti", "Moretti", "Riva", "Bassi", "Fontana", "Greco",
    "Marini", "Lombardi", "Testa", "Serra", "Keller", "Brown", "Weber", "Martin",
]
NOTES = {
    "it": [
        "com'è andato il trasloco a Torino",
        "hai poi finito la mezza maratona",
        "come va il nuovo lavoro",
        "com'è andato l'esame",
        "",
        "",
    ],
    "en": [
        "how did the conference talk go",
        "did you settle into the new flat",
        "how is the new job going",
        "",
        "",
    ],
}
RHYTHM = {"family": [7, 14], "friend": [14, 21, 30], "network": [60, 90]}

HOLIDAYS = [
    {"id": "christmas", "date": "12-25", "names": {"it": "buon Natale", "en": "merry Christmas"},
     "for_relations": ["family", "friend"]},
    {"id": "new_year", "date": "01-01", "names": {"it": "buon anno", "en": "happy new year"},
     "for_relations": ["family"]},
    {"id": "ferragosto", "date": "08-15", "names": {"it": "buon Ferragosto", "en": "happy Ferragosto"},
     "for_relations": ["family"]},
]


def generate(today: date, n: int = 24, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    names = [f"{f} {rng.choice(LAST)}" for f in rng.sample(FIRST, n)]
    contacts = []
    for i, name in enumerate(names, start=1):
        relation = rng.choices(["family", "friend", "network"], weights=[2, 5, 3])[0]
        language = "en" if rng.random() < 0.25 else "it"
        rhythm = rng.choice(RHYTHM[relation])
        # Most people are on time; some are late by up to twice their rhythm.
        since = rng.randint(1, rhythm) if rng.random() < 0.6 else rng.randint(rhythm + 1, rhythm * 3)
        birthday = None
        if rng.random() < 0.8:
            b = date(2024, 1, 1) + timedelta(days=rng.randint(0, 365))
            birthday = f"{b:%m-%d}"
        contacts.append(
            {
                "id": f"c{i:02d}",
                "name": name,
                "relation": relation,
                "language": language,
                "rhythm_days": rhythm,
                "last_contact": (today - timedelta(days=since)).isoformat(),
                "birthday": birthday,
                "note": rng.choice(NOTES[language]),
            }
        )
    # Two fixed edge cases, so the demo always shows them.
    contacts[0]["birthday"] = f"{today + timedelta(days=3):%m-%d}"
    contacts[1]["birthday"] = "02-29"
    return contacts


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--today", type=date.fromisoformat, default=date.today())
    p.add_argument("--out", type=Path, default=Path("data/demo"))
    p.add_argument("--seed", type=int, default=7)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    contacts = generate(args.today, seed=args.seed)
    (args.out / "contacts.json").write_text(json.dumps(contacts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.out / "holidays.json").write_text(json.dumps(HOLIDAYS, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(contacts)} synthetic contacts to {args.out} (today = {args.today})")


if __name__ == "__main__":
    main()
