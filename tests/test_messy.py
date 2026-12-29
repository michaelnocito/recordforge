"""Tests for the messy-list engine.

The main one repairs each messy file using only its answer key, then checks
that the result is the clean list. If the key ever misses a change, it fails.
"""

import csv
import random
from datetime import datetime
from pathlib import Path

import pytest
import yaml
from openpyxl import load_workbook

from recordforge.messy import (
    LEVELS, LIST_REGISTRY, PROBLEMS, STYLES, build_options, make_table, write_set,
)
from recordforge.messy.models import plain
from recordforge.messy.workbook import problem_counts, usable_options

ROW_FIX_WORDS = ("Leave it out", "Keep one", "It names the group")


def _make(tmp_path: Path, key: str, style: str, fmt: str = "xlsx", level: str = "typical", rows: int = 90):
    rng = random.Random(11)
    options = usable_options(build_options(style, level), fmt)
    table = make_table(LIST_REGISTRY[key](rng, rows), options, rng, style)
    return table, [d.path for d in write_set(table, fmt, tmp_path)]


def _text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def _read_messy(path: Path) -> list[list[str]]:
    if path.suffix == ".xlsx":
        ws = load_workbook(path).worksheets[0]
        return [[_text(v) for v in row] for row in ws.iter_rows(values_only=True)]
    raw = path.read_bytes()
    is_old = raw.count(b";") > raw.count(b",")
    text = raw.decode("cp1252" if is_old else "utf-8")
    return list(csv.reader(text.splitlines(), delimiter=";" if is_old else ","))


def _repair(table, messy: Path, key: Path) -> list[list[str]]:
    """Use the answer key alone to turn the messy file back into the clean list."""
    grid = _read_messy(messy)
    labels = {c.label: i for i, c in enumerate(table.sheet.columns)}
    headers = grid[table.header_row - 1]
    keep = [i for i, h in enumerate(headers) if h not in ("Field_07", "")]
    drop = set()
    for row, column, problem, seen, fix in load_workbook(key)["Every change"].iter_rows(min_row=2, values_only=True):
        if column in labels and row > table.header_row:
            cell = keep[labels[column]]
            assert _text(seen) in (grid[row - 1][cell], f"{grid[row - 1][cell]}.00"), (row, column, problem)
            grid[row - 1][cell] = _text(fix)
        elif row != table.header_row and any(w in str(fix) for w in ROW_FIX_WORDS):
            drop.add(row)
    body = [r for n, r in enumerate(grid, start=1) if n > table.header_row and n not in drop]
    # Excel stores 1547.00 as 1547, so whole amounts get their cents back.
    is_money = [c.role == "money" for c in table.sheet.columns]
    return sorted(
        [f"{r[i]}.00" if m and r[i].isdigit() else r[i] for i, m in zip(keep, is_money)] for r in body
    )


@pytest.mark.parametrize("fmt", ["xlsx", "csv"])
@pytest.mark.parametrize("style", list(STYLES))
@pytest.mark.parametrize("key", list(LIST_REGISTRY))
def test_answer_key_repairs_the_messy_file(tmp_path: Path, key: str, style: str, fmt: str):
    table, (messy, answer_key, clean, _) = _make(tmp_path, key, style, fmt)
    expected = list(csv.reader(clean.read_text(encoding="utf-8").splitlines()))[1:]
    assert _repair(table, messy, answer_key) == sorted(expected)


@pytest.mark.parametrize("key", list(LIST_REGISTRY))
def test_heavy_files_still_repair(tmp_path: Path, key: str):
    table, (messy, answer_key, clean, _) = _make(tmp_path, key, "combined", level="heavy", rows=200)
    expected = list(csv.reader(clean.read_text(encoding="utf-8").splitlines()))[1:]
    assert _repair(table, messy, answer_key) == sorted(expected)


def test_same_seed_same_mess():
    def run() -> list:
        rng = random.Random(5)
        table = make_table(LIST_REGISTRY["vendors"](rng, 60), build_options("combined"), rng, "combined")
        return [[plain(v) for v in r.values] for r in table.rows]
    assert run() == run()


def test_a_chosen_problem_always_shows_up():
    fits_nowhere = {"garbled_text", "lost_zeros"}  # these lists hold no such values
    seen: set[str] = set()
    for key, build in LIST_REGISTRY.items():
        for problem in PROBLEMS:
            rng = random.Random(3)
            table = make_table(build(rng, 12), build_options(problems={problem: 0.01}), rng)
            seen |= set(problem_counts(table))
    missing = set(PROBLEMS) - seen - fits_nowhere - {"extra_tabs", "old_encoding"}
    assert not missing


def test_levels_get_messier():
    counts = []
    for level in LEVELS:
        rng = random.Random(2)
        table = make_table(LIST_REGISTRY["customers"](rng, 200), build_options("tracker", level), rng)
        counts.append(sum(problem_counts(table).values()))
    assert counts == sorted(counts) and counts[0] < counts[-1]


def test_no_problems_means_a_clean_sheet():
    rng = random.Random(1)
    table = make_table(LIST_REGISTRY["customers"](rng, 20), build_options(problems={}), rng)
    assert table.changes == [] and table.header_row == 1 and len(table.rows) == 21


def test_clean_list_meets_its_own_rules(tmp_path: Path):
    table, paths = _make(tmp_path, "employees", "tracker")
    rules = yaml.safe_load(paths[3].read_text(encoding="utf-8"))
    rows = list(csv.DictReader(paths[2].read_text(encoding="utf-8").splitlines()))
    ids = [r[rules["key"]] for r in rows]
    assert len(ids) == len(set(ids)) == 90
    for field in rules["fields"]:
        if "allowed" in field:
            assert {r[field["name"]] for r in rows} <= set(field["allowed"])


@pytest.mark.parametrize("bad", [
    {"style": "nope"}, {"level": "nope"}, {"problems": {"nope": 0.1}},
])
def test_unknown_choices_are_refused(bad: dict):
    with pytest.raises(ValueError):
        build_options(**bad)


def test_ready_made_mixes_only_name_real_problems():
    for style in STYLES.values():
        assert set(style.problems) <= set(PROBLEMS)


def test_window_makes_a_messy_set(tmp_path: Path):
    from recordforge.ui.app import API
    api = API()
    catalog = api.messy_catalog()
    assert {p["key"] for p in catalog["problems"]} == set(PROBLEMS)
    result = api.generate({
        "mode": "messy", "quantity": 2, "seed": 3, "outputFolder": str(tmp_path),
        "messy": {"list": catalog["lists"][0]["key"], "style": "export", "level": "light",
                  "problems": None, "format": "csv", "rows": 25},
    })
    assert result["success"] and len(result["files"]) == 8
