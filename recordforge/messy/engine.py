"""Applies cell and row problems to a clean list and logs every change."""

import random

from recordforge.messy.cells import CELL_PROBLEMS, TEAM_HABITS
from recordforge.messy.crm_words import NICKNAMES
from recordforge.messy.models import Change, CleanSheet, Column, MessyRow

_SWAPS = (("email", "phone"), ("phone", "email"), ("person", "company"), ("money", "date"))


def _share(rate: float, total: int, rng: random.Random) -> int:
    """How many to hit. A chosen problem always shows up at least once."""
    return min(total, max(1, round(rate * total))) if total and rate > 0 else 0


def _free_cells(rows: list[MessyRow], columns: list[Column]) -> list[tuple[MessyRow, Column]]:
    """Cells that hold a value and have not been broken yet."""
    free = []
    for row in rows:
        broken = {c.column for c in row.changes}
        free += [
            (row, col) for col in columns
            if col.key not in broken and row.cells.get(col.key) not in (None, "")
        ]
    return free


def _set(row: MessyRow, col: Column, problem: str, new: object) -> None:
    row.changes.append(Change(problem, col.key, new, row.cells[col.key]))
    row.cells[col.key] = new


def _break_cells(
    rows: list[MessyRow], sheet: CleanSheet, problem: str, rate: float,
    rng: random.Random, is_combined: bool, is_joined: bool,
) -> None:
    """Apply one cell problem to a share of the cells it fits."""
    roles, fn = CELL_PROBLEMS[problem]
    columns = [c for c in sheet.columns if c.role in roles]
    if problem in ("missing", "placeholders"):
        columns = [c for c in columns if c.key != sheet.key_column]
    if problem == "placeholders" and is_joined:
        # Nobody types "Trenton, TBD 08608". They leave the part out.
        parts = {p for j in sheet.joins for p in j.parts}
        columns = [c for c in columns if c.key not in parts]
    is_habit = is_combined and problem in TEAM_HABITS
    pool = _free_cells(rows, columns)
    if is_habit:
        pool = [(r, c) for r, c in pool if r.office]
    else:
        # Keep only cells this problem can change, so rates mean something.
        pool = [(r, c) for r, c in pool
                if fn(r.cells[c.key], c, random.Random(0), 0) is not None]
        pool = rng.sample(pool, _share(rate, len(pool), rng))
    for row, col in pool:
        value = row.cells[col.key]
        new = fn(value, col, rng, row.office if is_habit else 0)
        if new is not None and new != value:
            _set(row, col, problem, new)


def _swap_columns(rows: list[MessyRow], sheet: CleanSheet, rate: float, rng: random.Random) -> None:
    """Put a value under the wrong header, leaving its own cell blank."""
    pairs = []
    for from_role, to_role in _SWAPS:
        source = next((c for c in sheet.columns if c.role == from_role), None)
        target = next((c for c in sheet.columns if c.role == to_role), None)
        if source and target:
            pairs.append((source, target))
    if not pairs:
        return
    free = [r for r in rows if not r.changes]
    for row in rng.sample(free, _share(rate, len(free), rng)):
        source, target = rng.choice(pairs)
        moved, lost = row.cells[source.key], row.cells[target.key]
        if moved in (None, "") or lost in (None, ""):
            continue
        row.changes.append(Change("wrong_column", target.key, moved, lost))
        row.changes.append(Change("wrong_column", source.key, "", moved))
        row.cells[target.key], row.cells[source.key] = moved, ""


def _reuse_ids(rows: list[MessyRow], sheet: CleanSheet, rate: float, rng: random.Random) -> None:
    """Give a record an ID that another record already has."""
    col = sheet.column(sheet.key_column)
    free = [r for r in rows if not any(c.column == col.key for c in r.changes)]
    count = min(_share(rate, len(free), rng), len(free) // 2)
    picked = rng.sample(free, count * 2)
    for taker, owner in zip(picked[:count], picked[count:]):
        _set(taker, col, "reused_ids", owner.cells[col.key])


def _next_id(value: str, step: int) -> str:
    digits = len(value) - len(value.rstrip("0123456789"))
    head, number = value[:len(value) - digits], value[len(value) - digits:]
    return f"{head}{int(number or 0) + step:0{digits or 1}d}"


def _other_name(value: object, col: Column, rng: random.Random) -> object:
    """The same company or person, written the way someone else would."""
    if str(value) in NICKNAMES:
        return NICKNAMES[str(value)]
    fn = CELL_PROBLEMS["company_variants" if col.role == "company" else "casing"][1]
    return fn(value, col, rng, 0) or value


def _near_duplicates(
    rows: list[MessyRow], sheet: CleanSheet, rate: float, rng: random.Random,
) -> list[MessyRow]:
    """Enter some records a second time, with a new ID and small differences."""
    names = [c for c in sheet.columns if c.role in ("company", "person", "first")]
    last = max(str(r[sheet.key_column]) for r in sheet.rows)
    extras = []
    for n, row in enumerate(rng.sample(rows, _share(rate, len(rows), rng)), start=1):
        cells = dict(sheet.rows[row.source])
        cells[sheet.key_column] = _next_id(last, n)
        for col in names:
            cells[col.key] = _other_name(cells[col.key], col, rng)
        for col in sheet.columns:
            if col.role == "phone" and cells[col.key]:
                cells[col.key] = CELL_PROBLEMS["phone_formats"][1](cells[col.key], col, rng, 0)
        extra = MessyRow(cells, row.source, is_extra=True, office=row.office)
        extra.changes.append(Change("near_duplicates", None, cells[sheet.key_column], None))
        extras.append(extra)
    return extras


def _exact_duplicates(rows: list[MessyRow], rate: float, rng: random.Random) -> list[MessyRow]:
    """Paste some finished rows in again, character for character."""
    copies = []
    for row in rng.sample(rows, _share(rate, len(rows), rng)):
        copy = MessyRow(dict(row.cells), row.source, is_extra=True, office=row.office)
        copy.changes.append(Change("exact_duplicates", None, None, None))
        copy.repeats = id(row)
        copies.append(copy)
    return copies


def _insert(rows: list[MessyRow], extras: list[MessyRow], rng: random.Random) -> list[MessyRow]:
    """Slip extra rows in at random places, keeping team blocks together."""
    out = list(rows)
    for extra in extras:
        spots = [i for i, r in enumerate(out, start=1) if r.office == extra.office]
        out.insert(rng.choice(spots or [len(out)]), extra)
    return out


def break_rows(
    sheet: CleanSheet, options: dict[str, float], rng: random.Random, is_combined: bool = False,
) -> list[MessyRow]:
    """Return the list with its cell and row problems in, each change logged."""
    total = len(sheet.rows)
    rows = [
        MessyRow(dict(r), i, office=(i * 3 // max(total, 1)) if is_combined else 0)
        for i, r in enumerate(sheet.rows)
    ]
    if options.get("wrong_column"):
        _swap_columns(rows, sheet, options["wrong_column"], rng)
    if options.get("reused_ids"):
        _reuse_ids(rows, sheet, options["reused_ids"], rng)
    for problem in CELL_PROBLEMS:
        if options.get(problem):
            _break_cells(rows, sheet, problem, options[problem], rng, is_combined, bool(options.get("joined_columns")))
    extras: list[MessyRow] = []
    if options.get("near_duplicates"):
        extras += _near_duplicates(rows, sheet, options["near_duplicates"], rng)
    if options.get("exact_duplicates"):
        extras += _exact_duplicates(rows, options["exact_duplicates"], rng)
    return _insert(rows, extras, rng)
