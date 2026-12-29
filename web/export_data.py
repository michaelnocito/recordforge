"""Collects the word lists, columns and document text the browser app needs.

The Python package stays the only place these are written down. The browser
engine gets a copy each time web/build.py runs.
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
from types import ModuleType

from reportlab.pdfbase.pdfmetrics import stringWidth

from recordforge import __version__
from recordforge.core import faker_utils
from recordforge.generators.documents import (
    contract, intake_form, invoice, offer_letter, purchase_order, sop,
)
from recordforge.messy import catalog, cells, crm, crm_documents, crm_words, engine, layout, lists

_DOCUMENTS = {
    "invoice": invoice, "purchase_order": purchase_order, "intake_form": intake_form,
    "sop": sop, "contract": contract, "offer_letter": offer_letter,
}


def _column(col) -> dict:
    out = dataclasses.asdict(col)
    return {k: v for k, v in out.items() if v not in ("", (), {}, False)}


def _notes_template(module: ModuleType) -> list:
    """The document's text as plain strings and [expression, format] pairs."""
    tree = ast.parse(inspect.getsource(module.build))
    text = next(
        n.value for n in ast.walk(tree)
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "notes"
    )
    parts: list = []
    for piece in text.values:
        if isinstance(piece, ast.Constant):
            parts.append(piece.value)
        else:
            spec = piece.format_spec.values[0].value if piece.format_spec else ""
            parts.append([ast.unparse(piece.value), spec])
    return parts


def _document(module: ModuleType) -> dict:
    """The document's text and the choices it draws from."""
    choices = {
        k.strip("_").lower(): v for k, v in vars(module).items()
        if k.startswith("_") and k[1:2].isupper()
    }
    return {"notes": _notes_template(module), **choices}


def _widths(font: str) -> list[int]:
    """Character widths for Windows-1252 codes 32 to 255, for laying out PDFs."""
    chars = [bytes([c]).decode("cp1252", errors="replace") for c in range(32, 256)]
    return [round(stringWidth(ch, font, 1000)) if ch != "\ufffd" else 0 for ch in chars]


def collect() -> dict:
    """Everything the browser engine needs, ready for JSON."""
    lists_out = {
        "companies": crm.COMPANY_COLUMNS, "contacts": crm.CONTACT_COLUMNS, "deals": crm.DEAL_COLUMNS,
        **{k: v[2] for k, v in lists._COLUMNS.items()},
    }
    words = {k: v for k, v in vars(crm_words).items() if k.isupper()}
    fakes = {k: getattr(faker_utils, k) for k in (
        "FIRST_WORDS", "INDUSTRY_WORDS", "CORP_SUFFIXES", "STREETS", "STREET_TYPES", "CITIES",
        "FIRST_NAMES", "LAST_NAMES", "EMAIL_DOMAINS", "_EMAIL_PREFIXES", "PRODUCTS", "SERVICES",
    )}
    return {
        "version": __version__,
        "words": words,
        "fakes": fakes,
        "columns": {k: [_column(c) for c in v] for k, v in lists_out.items()},
        "simple": {k: [title, group] for k, (title, group, _) in lists._COLUMNS.items()},
        "crmLists": {k: list(v) for k, v in lists.CRM_LISTS.items()},
        "cards": lists.list_cards(),
        "problems": [dataclasses.asdict(p) for p in catalog.PROBLEMS.values()],
        "styles": [dataclasses.asdict(s) for s in catalog.STYLES.values()],
        "levels": catalog.LEVELS,
        "maxRate": catalog.MAX_RATE,
        "excelOnly": sorted(catalog.EXCEL_ONLY),
        "csvOnly": sorted(catalog.CSV_ONLY),
        # Order matters: it is the order the engine applies them in.
        "cellProblems": [[k, sorted(roles)] for k, (roles, _) in cells.CELL_PROBLEMS.items()],
        "teamHabits": sorted(cells.TEAM_HABITS),
        "garbled": cells._GARBLED,
        "suffixForms": cells._SUFFIX_FORMS,
        "swaps": engine._SWAPS,
        "sideNotes": layout._SIDE_NOTES,
        "repeatEvery": layout._REPEAT_EVERY,
        "rowFixes": layout._ROW_FIXES,
        "seller": dataclasses.asdict(crm_documents._SELLER),
        "documents": {k: _document(m) for k, m in _DOCUMENTS.items()},
        "helvetica": _widths("Helvetica"),
        "helveticaBold": _widths("Helvetica-Bold"),
    }
