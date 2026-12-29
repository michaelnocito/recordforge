"""Writes the rules a clean version of the list must meet.

The file is a target schema in Spreadsheet Cleaner's format, so the cleaned
list can be checked against it with no extra setup.
"""

from pathlib import Path

import yaml

from recordforge.messy.models import CleanSheet, plain

_TYPES = {"date": "date", "money": "decimal", "email": "email", "phone": "phone", "number": "integer"}


def build_rules(sheet: CleanSheet) -> dict:
    """Describe each column: its type, and the values it may hold."""
    fields = []
    for col in sheet.columns:
        rule: dict = {"name": col.key, "source": col.label}
        if col.role in _TYPES:
            rule["type"] = _TYPES[col.role]
        if col.required:
            rule["required"] = True
        if col.unique:
            rule["unique"] = True
        if col.role == "category":
            seen = {plain(r[col.key]) for r in sheet.rows if r[col.key] is not None}
            rule["allowed"] = sorted(set(col.variants) | seen)
        fields.append(rule)
    return {
        "target": sheet.title, "key": sheet.key_column, "fields": fields,
        "settings": {"extra_columns": "warn"},
    }


def write_rules(sheet: CleanSheet, path: Path) -> None:
    """Write the rules file as YAML."""
    text = yaml.safe_dump(build_rules(sheet), sort_keys=False, allow_unicode=True)
    path.write_text(text, encoding="utf-8")
