"""Realistic messy lists for data migration practice and testing.

Each messy list comes as a set: the list, an answer key that names every
problem by row, the clean list, and the rules the clean list has to meet.
Customer lists can bring matching documents too.
"""

import csv
import random
import secrets
from pathlib import Path

from recordforge.core.models import GeneratedDoc
from recordforge.messy import workbook
from recordforge.messy.catalog import LEVELS, PROBLEMS, STYLES, build_options
from recordforge.messy.crm import Crm
from recordforge.messy.crm_documents import build_documents
from recordforge.messy.engine import break_rows
from recordforge.messy.layout import lay_out
from recordforge.messy.lists import LIST_KEYS, build_lists, list_cards
from recordforge.messy.models import CleanSheet, MessyTable
from recordforge.messy.target_rules import write_rules

MESSY_FORMATS = ("xlsx", "csv")


def make_table(
    sheet: CleanSheet, options: dict[str, float], rng: random.Random, style: str = "tracker",
) -> MessyTable:
    """Break a clean list and lay it out. Nothing is written to disk."""
    broken = break_rows(sheet, options, rng, is_combined=style == "combined")
    return lay_out(sheet, broken, options, rng)


def new_stem(key: str) -> str:
    """A short name shared by all the files of one set."""
    return f"{key}_{secrets.token_hex(3)}"


def write_set(
    table: MessyTable, fmt: str, out_dir: Path, stem: str, lookups: dict[str, dict] | None = None,
) -> list[GeneratedDoc]:
    """Write the messy file and the three files that go with it."""
    key = table.sheet.key
    messy = out_dir / f"{stem}_messy.{fmt}"
    (workbook.write_xlsx if fmt == "xlsx" else workbook.write_csv)(table, messy)
    answer_key = out_dir / f"{stem}_answer_key.xlsx"
    workbook.write_answer_key(table, messy.name, answer_key)
    clean = out_dir / f"{stem}_clean.csv"
    workbook.write_clean_csv(table.sheet, clean)
    rules = out_dir / f"{stem}_rules.yml"
    write_rules(table.sheet, rules, lookups)
    return [
        GeneratedDoc(messy, key, fmt), GeneratedDoc(answer_key, "answer_key", "xlsx"),
        GeneratedDoc(clean, "clean_list", "csv"), GeneratedDoc(rules, "rules", "yml"),
    ]


def write_documents(
    crm: Crm, count: int, fmt: str, out_dir: Path, stem: str, rng: random.Random,
) -> list[GeneratedDoc]:
    """Write documents that match the clean records, and a list of what they match."""
    from recordforge.renderers import docx, html, pdf

    render = {"pdf": pdf.render, "docx": docx.render, "html": html.render}[fmt]
    folder = out_dir / f"{stem}_documents"
    folder.mkdir(exist_ok=True)
    made, lines = [], []
    for item in build_documents(rng, crm, count):
        doc = render(item.data, folder)
        made.append(doc)
        subtotal = f"{item.data.subtotal:.2f}" if item.data.line_items else ""
        lines.append([doc.path.name, item.data.doc_type, item.contact_id, item.company_id, item.deal_id, subtotal])
    index = out_dir / f"{stem}_document_index.csv"
    with index.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["file", "document_type", "contact_id", "company_id", "deal_id", "amount_before_tax"])
        writer.writerows(lines)
    return made + [GeneratedDoc(index, "document_index", "csv")]


__all__ = [
    "LEVELS", "LIST_KEYS", "MESSY_FORMATS", "PROBLEMS", "STYLES", "build_lists",
    "build_options", "list_cards", "make_table", "new_stem", "write_documents", "write_set",
]
