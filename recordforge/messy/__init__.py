"""Realistic messy lists for data migration practice and testing.

One call makes four files: the messy list, an answer key that names every
problem by row, the clean list, and the rules the clean list has to meet.
"""

import random
import secrets
from pathlib import Path

from recordforge.core.faker_utils import sanitize_filename
from recordforge.core.models import GeneratedDoc
from recordforge.messy import workbook
from recordforge.messy.catalog import LEVELS, PROBLEMS, STYLES, build_options
from recordforge.messy.engine import break_rows
from recordforge.messy.layout import lay_out
from recordforge.messy.lists import LIST_REGISTRY, list_cards
from recordforge.messy.models import CleanSheet, MessyTable
from recordforge.messy.target_rules import write_rules

MESSY_FORMATS = ("xlsx", "csv")


def make_table(
    sheet: CleanSheet, options: dict[str, float], rng: random.Random, style: str = "tracker",
) -> MessyTable:
    """Break a clean list and lay it out. Nothing is written to disk."""
    broken = break_rows(sheet, options, rng, is_combined=style == "combined")
    return lay_out(sheet, broken, options, rng)


def write_set(table: MessyTable, fmt: str, out_dir: Path) -> list[GeneratedDoc]:
    """Write the messy file and the three files that go with it."""
    key = table.sheet.key
    stem = sanitize_filename(f"{key}_{secrets.token_hex(3)}")
    messy = out_dir / f"{stem}_messy.{fmt}"
    (workbook.write_xlsx if fmt == "xlsx" else workbook.write_csv)(table, messy)
    answer_key = out_dir / f"{stem}_answer_key.xlsx"
    workbook.write_answer_key(table, messy.name, answer_key)
    clean = out_dir / f"{stem}_clean.csv"
    workbook.write_clean_csv(table.sheet, clean)
    rules = out_dir / f"{stem}_rules.yml"
    write_rules(table.sheet, rules)
    return [
        GeneratedDoc(messy, key, fmt), GeneratedDoc(answer_key, "answer_key", "xlsx"),
        GeneratedDoc(clean, "clean_list", "csv"), GeneratedDoc(rules, "rules", "yml"),
    ]


__all__ = [
    "LEVELS", "LIST_REGISTRY", "MESSY_FORMATS", "PROBLEMS", "STYLES",
    "build_options", "list_cards", "make_table", "write_set",
]
