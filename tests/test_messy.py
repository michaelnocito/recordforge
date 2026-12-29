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
    LEVELS, LIST_KEYS, PROBLEMS, STYLES, build_lists, build_options, make_table, write_set,
)
from recordforge.messy.crm_documents import build_documents
from recordforge.messy.models import Join, plain
from recordforge.messy.workbook import problem_counts, usable_options

ROW_FIX_WORDS = ("Leave it out", "Keep one", "It names the group")
SINGLE_LISTS = [k for k in LIST_KEYS if k != "crm"]


def _clean(key: str, rng: random.Random, rows: int):
    return build_lists(key, rng, rows)[0][0]


def _make(tmp_path: Path, key: str, style: str, fmt: str = "xlsx", level: str = "typical", rows: int = 90):
    rng = random.Random(11)
    options = usable_options(build_options(style, level), fmt)
    table = make_table(_clean(key, rng, rows), options, rng, style)
    return table, [d.path for d in write_set(table, fmt, tmp_path, "t")]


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


def _shown(table) -> list:
    """The columns the file shows: plain ones, and ones squeezed together."""
    joins = table.sheet.joins if table.options.get("joined_columns") else []
    owner = {p: j for j in joins for p in j.parts}
    return list(dict.fromkeys(owner.get(c.key, c) for c in _hashable(table.sheet.columns)))


class _Col:
    def __init__(self, col):
        self.key, self.label, self.role = col.key, col.label, col.role


def _hashable(columns) -> list:
    return [_Col(c) for c in columns]


def _same(cell: str, value: object) -> bool:
    """Excel stores 1547.00 as 1547, so whole amounts match without cents."""
    return _text(value) in (cell, f"{cell}.00")


def _repair(table, messy: Path, key: Path) -> list[dict]:
    """Use the answer key alone to turn the messy file back into the clean list.

    A squeezed column is checked by building it again from its parts, with
    this row's messy values in, and comparing that with the cell.
    """
    grid = _read_messy(messy)
    shown = _shown(table)
    headers = grid[table.header_row - 1]
    keep = [i for i, h in enumerate(headers) if h not in ("Field_07", "")]
    assert len(keep) == len(shown)
    fixes: dict[int, dict] = {}
    drop = set()
    names = {c.label: c.key for c in table.sheet.columns}
    for row, column, problem, seen, fix in load_workbook(key)["Every change"].iter_rows(min_row=2, values_only=True):
        label = column.split(" (in ")[0]
        if row > table.header_row and label in names:
            fixes.setdefault(row, {})[names[label]] = (_text(seen), _text(fix))
        elif problem == PROBLEMS["name_order"].label:
            fixes.setdefault(row, {})[label] = (_text(seen), _text(fix))
        elif row != table.header_row and any(w in str(fix) for w in ROW_FIX_WORDS):
            drop.add(row)
    source = {n: r.messy.source for n, r in enumerate(table.rows, start=1) if r.messy}
    out = []
    for number, cells in enumerate(grid, start=1):
        if number <= table.header_row or number in drop:
            continue
        clean = {k: plain(v) for k, v in table.sheet.rows[source[number]].items()}
        fix, record = fixes.get(number, {}), {}
        for i, item in zip(keep, shown):
            if isinstance(item, Join):
                parts = {p: fix[p][0] if p in fix else clean[p] for p in item.parts}
                assert item.render(parts, item.label in fix) == cells[i], (number, item.label)
                record.update({p: fix[p][1] if p in fix else clean[p] for p in item.parts})
            elif item.key in fix:
                assert _same(cells[i], fix[item.key][0]), (number, item.key)
                record[item.key] = fix[item.key][1]
            else:
                is_whole = item.role == "money" and cells[i].isdigit()
                record[item.key] = f"{cells[i]}.00" if is_whole else cells[i]
        out.append(record)
    return sorted(out, key=lambda r: list(r.values())[0])


def _expected(clean: Path) -> list[dict]:
    rows = list(csv.DictReader(clean.read_text(encoding="utf-8").splitlines()))
    return sorted(rows, key=lambda r: list(r.values())[0])


@pytest.mark.parametrize("fmt", ["xlsx", "csv"])
@pytest.mark.parametrize("style", list(STYLES))
@pytest.mark.parametrize("key", SINGLE_LISTS)
def test_answer_key_repairs_the_messy_file(tmp_path: Path, key: str, style: str, fmt: str):
    table, (messy, answer_key, clean, _) = _make(tmp_path, key, style, fmt)
    assert _repair(table, messy, answer_key) == _expected(clean)


@pytest.mark.parametrize("key", SINGLE_LISTS)
def test_heavy_files_still_repair(tmp_path: Path, key: str):
    table, (messy, answer_key, clean, _) = _make(tmp_path, key, "combined", level="heavy", rows=200)
    assert _repair(table, messy, answer_key) == _expected(clean)


def test_same_seed_same_mess():
    def run() -> list:
        rng = random.Random(5)
        table = make_table(_clean("vendors", rng, 60), build_options("combined"), rng, "combined")
        return [[plain(v) for v in r.values] for r in table.rows]
    assert run() == run()


def test_a_chosen_problem_always_shows_up():
    seen: set[str] = set()
    for key in SINGLE_LISTS:
        for problem in PROBLEMS:
            rng = random.Random(3)
            table = make_table(_clean(key, rng, 12), build_options(problems={problem: 0.01}), rng)
            seen |= set(problem_counts(table))
    missing = set(PROBLEMS) - seen - {"extra_tabs", "old_encoding"}
    assert not missing


def test_levels_get_messier():
    counts = []
    for level in LEVELS:
        rng = random.Random(2)
        table = make_table(_clean("customers", rng, 200), build_options("tracker", level), rng)
        counts.append(sum(problem_counts(table).values()))
    assert counts == sorted(counts) and counts[0] < counts[-1]


def test_no_problems_means_a_clean_sheet():
    rng = random.Random(1)
    table = make_table(_clean("customers", rng, 20), build_options(problems={}), rng)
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
        "messy": {"list": "contacts", "style": "export", "level": "light",
                  "problems": None, "format": "csv", "rows": 25},
    })
    assert result["success"] and len(result["files"]) == 8


# --- Customers and contacts ---

def test_customer_lists_link_together():
    contacts, companies, deals = build_lists("crm", random.Random(8), 150)[0]
    names = {c["company_name"]: c["company_id"] for c in companies.rows}
    works_at = {c["email"]: c["company_name"] for c in contacts.rows}
    assert len(names) == len(companies.rows) and len(works_at) == len(contacts.rows)
    assert all(c["company_name"] in names for c in contacts.rows)
    assert all(names[d["company_name"]] == d["company_id"] for d in deals.rows)
    assert all(works_at[d["contact_email"]] == d["company_name"] for d in deals.rows)
    assert all(d["opened_date"] <= d["close_date"] for d in deals.rows)
    assert all(c["created_date"] <= c["last_contact_date"] for c in contacts.rows)


def test_customer_data_can_only_be_fiction():
    contacts, companies, _ = build_lists("crm", random.Random(8), 300)[0]
    assert all(c["email"].endswith(".example") for c in contacts.rows)
    assert all(c["website"].endswith(".example") for c in companies.rows)
    assert all(") 555-01" in r["phone"] for r in contacts.rows + companies.rows)


def test_documents_match_their_records():
    sheets, crm = build_lists("crm", random.Random(4), 90)
    contacts = {c["contact_id"]: c for c in crm.contacts.rows}
    companies = {c["company_id"]: c for c in crm.companies.rows}
    deals = {d["deal_id"]: d for d in crm.deals.rows}
    docs = build_documents(random.Random(1), crm, 40)
    assert {d.data.doc_type for d in docs} == {"invoice", "quote", "account_letter", "contact_form"}
    for doc in docs:
        assert doc.data.buyer.email == contacts[doc.contact_id]["email"]
        assert doc.data.buyer.name == companies[doc.company_id]["company_name"]
        if doc.deal_id:
            assert doc.data.subtotal == deals[doc.deal_id]["amount"]
            assert min(i.unit_price for i in doc.data.line_items) > 0


@pytest.mark.parametrize("fmt", ["pdf", "docx", "html"])
def test_customer_set_writes_everything(tmp_path: Path, fmt: str):
    import recordforge as rf
    made = rf.generate_messy("crm", rows=30, seed=1, output=tmp_path, documents=5, document_format=fmt)
    names = [d.path.name for d in made]
    assert len(made) == 3 * 4 + 5 + 1 and all(d.path.stat().st_size > 0 for d in made)
    index = list(csv.DictReader(made[-1].path.read_text(encoding="utf-8").splitlines()))
    assert {r["file"] for r in index} <= set(names)


def test_documents_need_a_customer_list(tmp_path: Path):
    import recordforge as rf
    with pytest.raises(ValueError):
        rf.generate_messy("inventory", output=tmp_path, documents=2)
