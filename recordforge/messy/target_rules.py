"""Writes the rules a clean version of the list must meet.

The file is a target schema in Spreadsheet Cleaner's format. It names the
target's own columns, so matching the messy headers to them is part of the
job, as it is in a real move. The clean list passes as it is.
"""

from pathlib import Path

import yaml

from recordforge.messy.models import CleanSheet, plain

_TYPES = {"date": "date", "money": "decimal", "email": "email", "phone": "phone", "number": "integer"}


def _same_length(sheet: CleanSheet, key: str) -> int | None:
    """The length every value shares, which is how a lost zero shows up."""
    lengths = {len(plain(r[key])) for r in sheet.rows}
    return lengths.pop() if len(lengths) == 1 else None


def build_rules(sheet: CleanSheet, lookups: dict[str, dict] | None = None) -> dict:
    """Describe each column: its type, the values it may hold, and its links.

    ``lookups`` maps a column to the file and column its values must exist in.
    """
    fields = []
    for col in sheet.columns:
        rule: dict = {"name": col.key}
        if col.role in _TYPES:
            rule["type"] = _TYPES[col.role]
        if col.required:
            rule["required"] = True
        if col.unique:
            rule["unique"] = True
        if col.role in ("id", "zip") and (length := _same_length(sheet, col.key)):
            rule["min_length"] = rule["max_length"] = length
        if lookups and col.key in lookups:
            rule["lookup"] = lookups[col.key]
        if col.role == "category":
            seen = {plain(r[col.key]) for r in sheet.rows if r[col.key] is not None}
            rule["allowed"] = sorted(set(col.variants) | seen)
        fields.append(rule)
    return {
        "target": sheet.title, "key": sheet.key_column, "fields": fields,
        "settings": {"extra_columns": "warn"},
    }


def write_rules(sheet: CleanSheet, path: Path, lookups: dict[str, dict] | None = None) -> None:
    """Write the rules file as YAML."""
    text = yaml.safe_dump(build_rules(sheet, lookups), sort_keys=False, allow_unicode=True)
    path.write_text(text, encoding="utf-8")
