"""Writes the messy file (Excel or CSV) and its answer key."""

import csv
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from recordforge.messy.catalog import CSV_ONLY, EXCEL_ONLY, PROBLEMS
from recordforge.messy.models import CleanSheet, MessyTable, plain
from recordforge.renderers.xlsx import add_notice_sheet, xlsx_safe

_HEADER_FILL = PatternFill("solid", fgColor="D9EAD3")
_YELLOW = PatternFill("solid", fgColor="FFF2A8")
_SECTION_FILL = PatternFill("solid", fgColor="D9E2EC")
_MERGED_KINDS = {"title", "section"}


def _cell_value(value: object) -> object:
    if isinstance(value, Decimal):
        return float(value)  # a spreadsheet cell can only hold a float
    if value == "":
        return None
    return xlsx_safe(value)


def _widths(ws) -> None:
    """Fit columns to their usual text, so one long title can't stretch one."""
    for number, cells in enumerate(ws.columns, start=1):
        lengths = sorted(len(str(c.value)) for c in cells[:200] if c.value is not None)
        usual = lengths[int(len(lengths) * 0.9)] if lengths else 0
        ws.column_dimensions[get_column_letter(number)].width = min(max(usual + 2, 9), 34)


def _write_messy_sheet(ws, table: MessyTable) -> None:
    for row in table.rows:
        ws.append([_cell_value(v) for v in row.values])
    # Widths first: a merged title would otherwise count as one long cell.
    width = len(table.headers)
    for number, row in enumerate(table.rows, start=1):
        if row.kind in ("header", "header_repeat"):
            for cell in ws[number]:
                cell.font, cell.fill = Font(bold=True), _HEADER_FILL
        elif row.kind in _MERGED_KINDS:
            ws.merge_cells(start_row=number, end_row=number, start_column=1, end_column=width)
            ws.cell(number, 1).font = Font(bold=True, size=14 if number == 1 else 11)
            if row.kind == "section":
                ws.cell(number, 1).fill = _SECTION_FILL
        elif row.kind == "subtotal":
            for cell in ws[number]:
                cell.font = Font(bold=True)
        if number in table.highlighted:
            for col in range(1, width + 1):
                ws.cell(number, col).fill = _YELLOW
        for value, col in zip(row.values, range(1, width + 1)):
            if isinstance(value, Decimal):
                ws.cell(number, col).number_format = "#,##0.00"
            elif isinstance(value, date):
                ws.cell(number, col).number_format = "m/d/yyyy"
    _widths(ws)


def _write_extra_tabs(wb: Workbook, table: MessyTable) -> None:
    """An out-of-date copy and an empty sheet, as real workbooks collect."""
    old = wb.create_sheet("OLD do not use")
    for row in table.rows[table.header_row - 1:table.header_row + 12]:
        old.append([_cell_value(v) for v in row.values])
    wb.create_sheet("Sheet3")


def write_xlsx(table: MessyTable, path: Path) -> None:
    """Write the messy list as a workbook. The list is always the first tab."""
    wb = Workbook()
    ws = wb.active
    ws.title = table.sheet.title[:31]
    _write_messy_sheet(ws, table)
    if table.options.get("extra_tabs"):
        _write_extra_tabs(wb, table)
    add_notice_sheet(wb)
    wb.save(str(path))


def write_csv(table: MessyTable, path: Path) -> None:
    """Write the messy list as CSV, in an old encoding when asked."""
    is_old = bool(table.options.get("old_encoding"))
    encoding = "cp1252" if is_old else "utf-8"
    with path.open("w", newline="", encoding=encoding, errors="replace") as f:
        writer = csv.writer(f, delimiter=";" if is_old else ",")
        writer.writerows([[plain(v) for v in row.values] for row in table.rows])


def write_clean_csv(sheet: CleanSheet, path: Path) -> None:
    """Write the correct version of the list, ready to compare against."""
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([c.key for c in sheet.columns])
        writer.writerows([[plain(r[c.key]) for c in sheet.columns] for r in sheet.rows])


def problem_counts(table: MessyTable) -> Counter:
    """How many times each problem was put in."""
    return Counter(c.problem for c in table.changes)


def _sheet(wb: Workbook, title: str, headers: list[str], rows: list[list]) -> None:
    ws = wb.create_sheet(title)
    ws.append(headers)
    for row in rows:
        ws.append([xlsx_safe(v) for v in row])
    for cell in ws[1]:
        cell.font, cell.fill = Font(bold=True), _HEADER_FILL
        cell.alignment = Alignment(vertical="center")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    _widths(ws)


def _labels(table: MessyTable) -> dict[str, str]:
    """What the answer key calls each column. Squeezed ones say where to look."""
    labels = {c.key: c.label for c in table.sheet.columns}
    if table.options.get("joined_columns"):
        for join in table.sheet.joins:
            labels[join.label] = join.label
            labels.update({p: f"{labels[p]} (in {join.label})" for p in join.parts})
    return labels


def write_answer_key(table: MessyTable, messy_name: str, path: Path) -> None:
    """Write what was broken, where, and the correct list."""
    sheet = table.sheet
    labels = _labels(table)
    counts = problem_counts(table)
    wb = Workbook()
    wb.remove(wb.active)
    _sheet(wb, "Summary", ["problem", "what_it_looks_like", "times"], [
        [PROBLEMS[k].label, PROBLEMS[k].example, counts[k]] for k in PROBLEMS if counts[k]
    ])
    ordered = sorted(table.changes, key=lambda c: (c.row or 0))
    _sheet(wb, "Every change", ["row", "column", "problem", "in_the_file", "should_be"], [
        [c.row, labels.get(c.column, "(whole row)" if c.row != table.header_row else "(whole column)"),
         PROBLEMS[c.problem].label, plain(c.messy), plain(c.clean)]
        for c in ordered
    ])
    _sheet(wb, "Clean list", [c.key for c in sheet.columns], [
        [plain(r[c.key]) for c in sheet.columns] for r in sheet.rows
    ])
    add_notice_sheet(wb, f"Answer key for {messy_name}. Row numbers match that file.")
    wb.save(str(path))


def usable_options(options: dict[str, float], fmt: str) -> dict[str, float]:
    """Drop problems the chosen file type can't hold, such as color in CSV."""
    blocked = CSV_ONLY if fmt == "xlsx" else EXCEL_ONLY
    return {k: v for k, v in options.items() if k not in blocked}
