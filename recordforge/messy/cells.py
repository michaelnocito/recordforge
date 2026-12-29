"""Cell problems: each takes a clean value and returns a messy one.

A function returns None when it can't change this value, so the engine moves
on to another cell. Randomness only ever comes from the ``rng`` passed in.
"""

import random
import re
from datetime import date
from decimal import Decimal
from typing import Callable

from recordforge.messy.models import Column

CellFn = Callable[[object, Column, random.Random, int], object]

_NAME_ROLES = {"company", "person", "first", "last"}
_TEXT_ROLES = _NAME_ROLES | {"category", "text"}
_GARBLED = {"ä": "Ã¤", "ë": "Ã«", "ñ": "Ã±", "é": "Ã©", "ü": "Ã¼", "ö": "Ã¶", "á": "Ã¡", "í": "Ã­", "ó": "Ã³", "’": "â€™"}
_SUFFIX_FORMS = {
    "LLC": ("L.L.C.", "Llc", ""),
    "Inc.": ("Inc", "Incorporated", "INC", ""),
    "Corp.": ("Corporation", "Corp", ""),
    "Co.": ("Company", "Co", ""),
    "Ltd.": ("Limited", "Ltd", ""),
}


def _missing(value: object, col: Column, rng: random.Random, office: int) -> object:
    return ""


def _placeholders(value: object, col: Column, rng: random.Random, office: int) -> object:
    if col.role == "date":
        return rng.choice(["TBD", "N/A", "1/1/1900", "unknown"])
    return rng.choice(["N/A", "TBD", "-", "unknown", "none", "?"])


def date_text(value: date, style: int) -> str:
    """Write a date in one of the formats people really type."""
    m, d, y = value.month, value.day, value.year
    month = value.strftime("%B")
    return (
        f"{m}/{d}/{y}",
        f"{m:02d}/{d:02d}/{y % 100:02d}",
        f"{month} {d}, {y}",
        f"{d}-{month[:3]}-{y % 100:02d}",
        f"{y}-{m:02d}-{d:02d}",
        f"{d:02d}.{m:02d}.{y}",
        f"{month[:3]} {d} {y}",
        f"{d}/{m}/{y}",  # day first: some of these can be read two ways
    )[style]


def _date_formats(value: object, col: Column, rng: random.Random, office: int) -> object:
    if office:
        return date_text(value, {1: 2, 2: 7}.get(office, 3))
    return date_text(value, rng.randrange(7))


def _vague_dates(value: object, col: Column, rng: random.Random, office: int) -> object:
    quarter = (value.month - 1) // 3 + 1
    month = value.strftime("%B")
    return rng.choice([
        f"Q{quarter} {value.year}", f"end of {month}", f"{month} {value.year}?", f"{value.year}",
    ])


def _value_variants(value: object, col: Column, rng: random.Random, office: int) -> object:
    forms = col.variants.get(str(value), ())
    if not forms:
        return None
    return forms[(office - 1) % len(forms)] if office else rng.choice(forms)


def _company_variants(value: object, col: Column, rng: random.Random, office: int) -> object:
    text = str(value)
    base, _, suffix = text.rpartition(" ")
    if suffix not in _SUFFIX_FORMS or not base:
        return rng.choice([text.upper(), f"The {text}"])
    forms = [f"{base} {s}".strip() for s in _SUFFIX_FORMS[suffix]]
    forms += [f"{base}, {suffix}", text.upper()]
    if " & " in base:
        forms.append(text.replace(" & ", " and "))
    return rng.choice([f for f in forms if f != text])


def _name_order(value: object, col: Column, rng: random.Random, office: int) -> object:
    first, _, last = str(value).rpartition(" ")
    return f"{last}, {first}" if first else None


def _typos(value: object, col: Column, rng: random.Random, office: int) -> object:
    text = str(value)
    spots = [i for i in range(1, len(text) - 2) if text[i:i + 2].isalpha() and text[i] != text[i + 1]]
    if not spots:
        return None
    i = rng.choice(spots)
    if rng.random() < 0.5:
        return text[:i] + text[i + 1] + text[i] + text[i + 2:]
    return text[:i] + text[i + 1:]


def _spaces(value: object, col: Column, rng: random.Random, office: int) -> object:
    text = str(value)
    forms = [f"{text} ", f" {text}", f"{text}  "]
    if " " in text:
        forms.append(text.replace(" ", "  ", 1))
        forms.append(text.replace(" ", "\u00a0", 1))
    return rng.choice(forms)


def _casing(value: object, col: Column, rng: random.Random, office: int) -> object:
    text = str(value)
    forms = [f for f in (text.upper(), text.lower()) if f != text]
    return rng.choice(forms) if forms else None


def _money_text(value: object, col: Column, rng: random.Random, office: int) -> object:
    amount = Decimal(value)
    whole = int(amount)
    forms = [f"${amount:,.2f}", f"${whole:,}", f"{whole} USD", f"USD {whole:,}", f"{whole:,}.00"]
    if whole >= 1000 and whole % 1000 == 0:
        forms.append(f"{whole // 1000}k")
    if amount != whole:
        forms = [f"${amount:,.2f}", f"{amount:.2f} USD", f"USD {amount:,.2f}"]
    return forms[office % 3] if office else rng.choice(forms)


def _phone_formats(value: object, col: Column, rng: random.Random, office: int) -> object:
    d = re.sub(r"\D", "", str(value))[-10:]
    if len(d) != 10:
        return None
    a, b, c = d[:3], d[3:6], d[6:]
    forms = [
        f"{a}-{b}-{c}", f"{a}.{b}.{c}", d, f"+1 {a} {b} {c}", f"1-{a}-{b}-{c}",
        f"({a}){b}-{c}", f"({a}) {b}-{c} x{rng.randint(10, 99)}",
    ]
    return forms[office] if office else rng.choice(forms)


def _bad_emails(value: object, col: Column, rng: random.Random, office: int) -> object:
    text = str(value)
    name, _, domain = text.partition("@")
    return rng.choice([
        f"{name}@", f"{name}{domain}", f"{name}@{domain.replace('.', ',')}",
        f"{text}; accounts@{domain}", f"{name} @{domain}",
    ])


def _lost_zeros(value: object, col: Column, rng: random.Random, office: int) -> object:
    text = str(value)
    return text.lstrip("0") if text.startswith("0") and text.strip("0") else None


def _broken_links(value: object, col: Column, rng: random.Random, office: int) -> object:
    head = str(value).rstrip("0123456789")
    return f"{head}9{rng.randint(1000, 9999)}"


def _garbled_text(value: object, col: Column, rng: random.Random, office: int) -> object:
    text = str(value)
    out = "".join(_GARBLED.get(ch, ch) for ch in text)
    return out if out != text else None


def _cell_errors(value: object, col: Column, rng: random.Random, office: int) -> object:
    return rng.choice(["#REF!", "#N/A", "#VALUE!", "#NAME?"])


# problem -> (roles it can hit, function)
CELL_PROBLEMS: dict[str, tuple[set[str], CellFn]] = {
    "broken_links": ({"link"}, _broken_links),
    "garbled_text": (_NAME_ROLES | {"text"}, _garbled_text),
    "lost_zeros": ({"zip", "id", "ref"}, _lost_zeros),
    "vague_dates": ({"date"}, _vague_dates),
    "bad_emails": ({"email"}, _bad_emails),
    "missing": (_NAME_ROLES | {"email", "phone", "date", "money", "number",
                 "category", "zip", "text"}, _missing),
    "placeholders": ({"person", "email", "phone", "date", "money", "number",
                      "category", "text"}, _placeholders),
    "cell_errors": (_NAME_ROLES | {"money", "number", "category"}, _cell_errors),
    "typos": (_NAME_ROLES | {"text"}, _typos),
    "spaces": (_TEXT_ROLES | {"id", "ref", "link", "email"}, _spaces),
    "casing": (_NAME_ROLES, _casing),
    "date_formats": ({"date"}, _date_formats),
    "value_variants": ({"category"}, _value_variants),
    "company_variants": ({"company"}, _company_variants),
    "name_order": ({"person"}, _name_order),
    "money_text": ({"money"}, _money_text),
    "phone_formats": ({"phone"}, _phone_formats),
}

# When teams' lists are pasted together these follow the team, not chance.
TEAM_HABITS = {"date_formats", "value_variants", "name_order", "money_text", "phone_formats"}
