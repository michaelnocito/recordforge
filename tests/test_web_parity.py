"""The browser version must make the same files as the Python package.

Both start from the same repeat number, so every row, every logged change and
every file can be compared directly. Skipped when Node is not installed.
"""

import csv
import json
import re
import os
import random
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest
import yaml
from docx import Document
from openpyxl import load_workbook

from recordforge.generators.documents import DOCUMENT_REGISTRY
from recordforge.messy import LEVELS, LIST_KEYS, STYLES, build_lists, build_options, make_table, write_set
from recordforge.messy.crm_documents import build_documents
from recordforge.messy.models import plain
from recordforge.messy.workbook import usable_options

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "web"))
from export_data import collect  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node")
SEEDS = range(int(os.environ.get("PARITY_SEEDS", "3")))  # raise it for a deeper run
LINKS = {"company_id": {"file": "t_companies_clean.csv", "column": "company_id"}}


def _browser(tmp_path: Path, jobs: list[dict]) -> list[dict]:
    today = date.today().isoformat()
    request = tmp_path / "request.json"
    request.write_text(json.dumps({"data": collect(), "jobs": [{"today": today, **j} for j in jobs]}), encoding="utf-8")
    done = subprocess.run(["node", str(HERE / "web_runner.mjs"), str(request)], capture_output=True, check=False)
    assert done.returncode == 0, done.stderr.decode()[-2000:]
    return json.loads(done.stdout)


def _python(job: dict):
    rng = random.Random(job["seed"])
    options = usable_options(build_options(job["style"], job["level"]), job["format"])
    if job.get("problems"):
        rates = build_options(job["style"], job["level"])
        full = {k: v for s in STYLES for k, v in build_options(s, job["level"]).items()}
        options = usable_options({k: rates.get(k, full[k]) for k in job["problems"]}, job["format"])
    sheets, crm = build_lists(job["list"], rng, job["rows"])
    return [make_table(s, options, rng, job["style"]) for s in sheets], crm, rng


def _seen(value: object) -> str | None:
    return None if value is None else plain(value)


def _items(data) -> list:
    return [[i.description, i.quantity, f"{i.unit_price:.2f}"] for i in data.line_items]


def _party(p) -> dict:
    return {k: getattr(p, k) for k in ("name", "address1", "address2", "phone", "email")}


@pytest.mark.parametrize("style", STYLES)
def test_same_rows_and_changes(tmp_path, style):
    jobs = [
        {"list": key, "style": style, "level": level, "format": fmt, "rows": rows, "seed": seed}
        for key in LIST_KEYS for level in LEVELS for seed in SEEDS
        for fmt, rows in (("xlsx", 60 + seed * 37), ("csv", 1 + seed))
    ]
    for job, web in zip(jobs, _browser(tmp_path, jobs)):
        tables, _, _ = _python(job)
        for t, w in zip(tables, web["tables"], strict=True):
            assert w["headers"] == t.headers, job
            assert w["headerRow"] == t.header_row, job
            assert w["kinds"] == [r.kind for r in t.rows], job
            assert w["rows"] == [[_seen(v) for v in r.values] for r in t.rows], job
            assert w["highlighted"] == sorted(t.highlighted), job
            assert w["changes"] == [[c.problem, c.column, plain(c.messy), plain(c.clean), c.row] for c in t.changes], job


def test_own_mix_and_matching_documents(tmp_path):
    jobs = [
        {"list": "crm", "style": "tracker", "level": "typical", "format": "xlsx", "rows": 80, "seed": 5 + s,
         "problems": ["missing", "phone_formats", "subtotals", "repeated_headers"], "documents": 12}
        for s in SEEDS
    ]
    for job, web in zip(jobs, _browser(tmp_path, jobs)):
        tables, crm, rng = _python(job)
        assert web["tables"][0]["rows"] == [[_seen(v) for v in r.values] for r in tables[0].rows]
        for w, d in zip(web["documents"], build_documents(rng, crm, 12), strict=True):
            assert w["ids"] == [d.contact_id, d.company_id, d.deal_id]
            assert (w["type"], w["number"], w["date"], w["due"]) == (d.data.doc_type, d.data.doc_number, d.data.doc_date, d.data.due_date)
            assert (w["notes"], w["items"]) == (d.data.notes, _items(d.data))
            assert (w["buyer"], w["vendor"]) == (_party(d.data.buyer), _party(d.data.vendor))
            assert (w["buyerLabel"], w["vendorLabel"]) == (d.data.buyer_label, d.data.vendor_label)


def test_same_stand_alone_documents(tmp_path):
    jobs = [{"document": k, "seed": s, "dir": str(tmp_path)} for k in DOCUMENT_REGISTRY for s in range(12)]
    for job, w in zip(jobs, _browser(tmp_path, jobs)):
        d = DOCUMENT_REGISTRY[job["document"]](random.Random(job["seed"]))
        web_notes, notes, number = w["notes"], d.notes, w["number"]
        if job["document"] == "intake_form":  # its record ID is random in both
            web_notes, notes = web_notes.replace(number[4:], ""), notes.replace(d.doc_number[4:], "")
        else:
            assert number == d.doc_number
        assert web_notes == notes, job
        assert (w["date"], w["due"], w["items"]) == (d.doc_date, d.due_date, _items(d)), job
        if d.line_items:
            assert w["totals"] == [f"{v:.2f}" for v in (d.subtotal, d.tax, d.total_due)], job
        assert (w["buyer"], w["vendor"]) == (_party(d.buyer), _party(d.vendor)), job
    for key in DOCUMENT_REGISTRY:
        assert (tmp_path / f"{key}.pdf").read_bytes().startswith(b"%PDF-1.4")
        word = Document(str(tmp_path / f"{key}.docx"))
        assert "SAMPLE" in word.sections[0].header.paragraphs[0].text


def _cells(path: Path) -> dict:
    """Every cell of every tab, with the look that carries meaning."""
    out = {}
    for ws in load_workbook(path).worksheets:
        out[ws.title] = [
            # The old copy is a throwaway tab, so only its values have to match.
            [c.value for c in row] if ws.title.startswith("OLD") else
            [(c.value, c.number_format if isinstance(c.value, (float, int, date)) else "", bool(c.font.b),
              c.fill.fgColor.rgb[-6:] if c.fill.fill_type else None) for c in row]
            for row in ws.iter_rows()
        ]
        out[f"{ws.title} merged"] = sorted(str(m) for m in ws.merged_cells.ranges)
        out[f"{ws.title} filter"] = ws.auto_filter.ref
    return out


@pytest.mark.parametrize("fmt", ["xlsx", "csv"])
@pytest.mark.parametrize("style", STYLES)
def test_same_files(tmp_path, style, fmt):
    web_dir, py_dir = tmp_path / "web", tmp_path / "py"
    web_dir.mkdir(), py_dir.mkdir()
    job = {"list": "crm", "style": style, "level": "heavy", "format": fmt, "rows": 90, "seed": 21, "dir": str(web_dir)}
    _browser(tmp_path, [job])
    for t in _python(job)[0]:
        write_set(t, fmt, py_dir, f"t_{t.sheet.key}", LINKS if t.sheet.key == "deals" else None)
    names = sorted(p.name for p in py_dir.iterdir())
    assert names == sorted(p.name for p in web_dir.iterdir())
    for name in names:
        ours, theirs = web_dir / name, py_dir / name
        if name.endswith(".csv"):
            assert ours.read_bytes() == theirs.read_bytes(), name
        elif name.endswith(".yml"):
            assert yaml.safe_load(ours.read_text("utf-8")) == yaml.safe_load(theirs.read_text("utf-8")), name
        else:
            assert _cells(ours) == _cells(theirs), name


def test_long_ids_and_zeros_stay_text(tmp_path):
    """IDs such as 00042 must not turn into numbers on the way into Excel."""
    job = {"list": "contacts", "style": "export", "level": "light", "format": "xlsx", "rows": 30, "seed": 2, "dir": str(tmp_path)}
    _browser(tmp_path, [job])
    ids = [r[0] for r in load_workbook(tmp_path / "t_contacts_answer_key.xlsx")["Clean list"].iter_rows(min_row=2, values_only=True)]
    assert ids == [f"{i:05d}" for i in range(1, 31)]
    with (tmp_path / "t_contacts_clean.csv").open(encoding="utf-8", newline="") as f:
        assert [r["contact_id"] for r in csv.DictReader(f)] == ids


def test_built_page_is_up_to_date():
    """docs/app/index.html must be rebuilt after a change (python web/build.py)."""
    from build import build

    page = HERE.parent / "docs/app/index.html"
    assert page.read_text(encoding="utf-8") == build(False)


def test_row_styles_do_not_clash_with_the_page():
    """A list row must not share a class with a page part, or it picks up that part's layout."""
    src = HERE.parent / "web/src"
    css, ui = (src / "style.css").read_text("utf-8"), (src / "ui.js").read_text("utf-8")
    assert '<tr class="row-${r.kind}' in ui
    assert not re.findall(r"(?:^|[},\s])\.row-", re.sub(r"\.grid \.row-", "", css))
    assert "row-" not in (src / "page.html").read_text("utf-8")


def test_document_preview_keeps_paper_colors():
    """The preview is white paper in dark mode too, so its cells must not take the list's color."""
    css = (HERE.parent / "web/src/style.css").read_text("utf-8")
    cells = css.index(".paper th,.paper td{")
    assert "background:#fff" in css[cells:css.index("}", cells)]
    assert cells > css.index(".grid th,.grid td{")
