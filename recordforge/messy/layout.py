"""Puts the broken rows on a sheet, with the clutter real files carry."""

import random
from datetime import date, timedelta
from decimal import Decimal

from recordforge.messy.models import (
    Change, CleanSheet, MessyRow, MessyTable, SheetRow,
)

_SIDE_NOTES = ("ok", "see Dana", "dup?", "called 3/4", "check this", "left msg", "per Tom", "??")
_REPEAT_EVERY = 40


def _headers(sheet: CleanSheet, options: dict, rng: random.Random) -> tuple[list[str], list[Change]]:
    """Pick the header text, swapping in the odd names real files use."""
    headers, changes = [], []
    for col in sheet.columns:
        text = col.label
        if options.get("header_names") and col.aliases:
            text = rng.choice(col.aliases)
            changes.append(Change("header_names", col.key, text, col.label))
        headers.append(text)
    return headers, changes


def _title_rows(sheet: CleanSheet, width: int, rng: random.Random) -> list[SheetRow]:
    day = date.today() - timedelta(days=rng.randint(20, 400))
    lines = [
        sheet.title.upper(),
        f"Last updated {day.month}/{day.day}/{day.year}, do not sort!!",
        "",
    ]
    return [SheetRow("title" if t else "blank", [t] + [""] * (width - 1)) for t in lines]


def _money_columns(sheet: CleanSheet) -> list[int]:
    return [i for i, c in enumerate(sheet.columns) if c.role == "money"]


def _subtotal(sheet: CleanSheet, block: list[MessyRow], label: str) -> SheetRow:
    """A total of the correct amounts, so it can be checked."""
    values: list = [""] * len(sheet.columns)
    values[0] = label
    for i in _money_columns(sheet):
        key = sheet.columns[i].key
        amounts = [sheet.rows[r.source][key] for r in block if not r.is_extra]
        values[i] = sum((Decimal(a) for a in amounts if a is not None), Decimal(0))
    return SheetRow("subtotal", values)


def _blocks(sheet: CleanSheet, rows: list[MessyRow], options: dict) -> list[tuple[str, list[MessyRow]]]:
    """Split rows into the groups that section and subtotal rows belong to."""
    if not sheet.group_column or not (options.get("section_rows") or options.get("subtotals")):
        return [("", rows)]
    blocks: dict[str, list[MessyRow]] = {}
    for row in rows:
        blocks.setdefault(str(sheet.rows[row.source][sheet.group_column]), []).append(row)
    return sorted(blocks.items())


def _data_rows(sheet: CleanSheet, block: list[MessyRow]) -> list[SheetRow]:
    return [SheetRow("data", [r.cells[c.key] for c in sheet.columns], r) for r in block]


def _add_blank_rows(rows: list[SheetRow], width: int, rng: random.Random) -> None:
    spots = [i for i, r in enumerate(rows) if r.kind == "data" and i > 0 and rows[i - 1].kind == "data"]
    for i in sorted(rng.sample(spots, min(len(spots), max(1, len(rows) // 25))), reverse=True):
        rows.insert(i, SheetRow("blank", [""] * width))


def _add_repeated_headers(rows: list[SheetRow], headers: list[str]) -> None:
    """Repeat the header the way a printed report does on each page."""
    spots = list(range(_REPEAT_EVERY, len(rows), _REPEAT_EVERY)) or [len(rows) // 2]
    for i in reversed(spots):
        rows.insert(i, SheetRow("header_repeat", list(headers)))


def _add_columns(
    headers: list[str], rows: list[SheetRow], options: dict, rng: random.Random,
) -> list[Change]:
    """Add a column nobody filled in and a column nobody named."""
    changes = []
    if options.get("empty_column"):
        spot = len(headers) // 2
        headers.insert(spot, "Field_07")
        for row in rows:
            row.values.insert(spot, "Field_07" if row.kind == "header_repeat" else "")
        changes.append(Change("empty_column", None, "Field_07", "Leave this column out"))
    if options.get("unlabeled_column"):
        headers.append("")
        for row in rows:
            has_note = row.kind == "data" and rng.random() < 0.15
            row.values.append(rng.choice(_SIDE_NOTES) if has_note else "")
        changes.append(Change("unlabeled_column", None, "side notes", "Name it or leave it out"))
    return changes


_ROW_FIXES = {
    "title": ("title_rows", "Not data. Leave it out"),
    "section": ("section_rows", "Not data. It names the group below it"),
    "subtotal": ("subtotals", "Not data. Leave it out"),
    "header_repeat": ("repeated_headers", "Not data. Leave it out"),
    "footer": ("footer_notes", "Not data. Leave it out"),
}


def _number_changes(table: MessyTable) -> None:
    """Fill in the spreadsheet row number of every change."""
    row_of: dict[int, int] = {}
    first_of: dict[int, int] = {}
    for number, row in enumerate(table.rows, start=1):
        if row.messy is not None:
            row_of[id(row.messy)] = number
            if not row.messy.is_extra:
                first_of[row.messy.source] = number
    for number, row in enumerate(table.rows, start=1):
        if row.kind in _ROW_FIXES:
            problem, fix = _ROW_FIXES[row.kind]
            text = next((v for v in row.values if v != ""), "")
            table.changes.append(Change(problem, None, text, fix, number))
        elif row.kind == "blank" and number > table.header_row:
            table.changes.append(Change("blank_rows", None, "", "Leave it out", number))
        for change in row.messy.changes if row.messy else ():
            change.row = number
            if change.problem == "near_duplicates":
                change.clean = f"Same record as row {first_of[row.messy.source]}. Keep one"
            elif change.problem == "exact_duplicates":
                change.clean = f"Copy of row {row_of[row.messy.repeats]}. Keep one"
            table.changes.append(change)


def lay_out(
    sheet: CleanSheet, broken: list[MessyRow], options: dict[str, float], rng: random.Random,
) -> MessyTable:
    """Build the physical sheet and finish the list of changes."""
    headers, changes = _headers(sheet, options, rng)
    width = len(headers)
    body: list[SheetRow] = []
    for name, block in _blocks(sheet, broken, options):
        if options.get("section_rows") and name:
            body.append(SheetRow("section", [name.upper()] + [""] * (width - 1)))
        body += _data_rows(sheet, block)
        if options.get("subtotals") and _money_columns(sheet):
            body.append(_subtotal(sheet, block, f"{name} total".strip()))
    if options.get("blank_rows"):
        _add_blank_rows(body, width, rng)
    if options.get("repeated_headers"):
        _add_repeated_headers(body, headers)
    if options.get("footer_notes"):
        body.append(SheetRow("blank", [""] * width))
        note = "* Yellow = waiting on an answer. Ask before you delete anything."
        body.append(SheetRow("footer", [note] + [""] * (width - 1)))
    changes += _add_columns(headers, body, options, rng)
    top = _title_rows(sheet, len(headers), rng) if options.get("title_rows") else []
    table = MessyTable(
        sheet=sheet, headers=headers,
        rows=top + [SheetRow("header", list(headers))] + body,
        changes=[], header_row=len(top) + 1, options=options,
    )
    for change in changes:
        change.row = table.header_row
    table.changes = changes
    if options.get("color_meaning"):
        numbers = [n for n, r in enumerate(table.rows, start=1) if r.kind == "data"]
        table.highlighted = set(rng.sample(numbers, max(1, len(numbers) // 12)))
        table.changes += [
            Change("color_meaning", None, "yellow row", "Waiting on an answer. Needs a status column", n)
            for n in sorted(table.highlighted)
        ]
    _number_changes(table)
    return table
