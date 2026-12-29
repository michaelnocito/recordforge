"""Clean lists the messy engine can start from.

The customer lists come from one linked set (see crm.py). The rest describe
RecordForge's simple data types, so any of them can be made messy too.
"""

import random
from datetime import date
from decimal import Decimal
from typing import Callable

from recordforge.generators.data import DATA_REGISTRY
from recordforge.messy.crm import Crm, build_crm
from recordforge.messy.models import CleanSheet, Column

_PHONE = Column("phone", "Phone", "phone", ("Ph #", "Telephone", "Contact No"))

_COLUMNS: dict[str, tuple[str, str | None, list[Column]]] = {
    # type: (title, group column, columns)
    "customers": ("Short customer list", None, [
        Column("customer_id", "Customer ID", "id", ("Cust #", "CUST_NO", "Acct"), required=True, unique=True),
        Column("name", "Contact Name", "person", ("Name", "CONTACT", "Cust Contact")),
        Column("company", "Company", "company", ("Company Nm", "ORG", "Account")),
        Column("email", "Email", "email", ("E-mail Addr", "EMAIL1")),
        _PHONE,
    ]),
    "vendors": ("Vendor list", "status", [
        Column("vendor_id", "Vendor ID", "id", ("Vend #", "VENDOR_NO", "Supplier #"), required=True, unique=True),
        Column("vendor_name", "Vendor Name", "company", ("Vend Nm", "Supplier", "VENDOR")),
        Column("contact_name", "Contact Name", "person", ("Contact", "Rep")),
        _PHONE,
        Column("status", "Status", "category", ("Stat", "Active?"), {
            "Active": ("ACTIVE", "active", "A", "Actve"), "Pending": ("pending", "Pend.", "P"),
            "Inactive": ("INACTIVE", "inactive", "I", "In-active"),
        }),
    ]),
    "transactions": ("Transactions", None, [
        Column("txn_id", "Transaction ID", "id", ("Txn #", "TRANS_NO", "Ref"), required=True, unique=True),
        Column("account", "Account", "ref", ("Acct", "ACCT_NO")),
        Column("amount", "Amount", "money", ("Amt", "AMOUNT_USD", "Total")),
        Column("currency", "Currency", "category", ("Curr", "CCY"), {"USD": ("US$", "usd", "Dollars", "US Dollar")}),
        Column("posted_date", "Posted Date", "date", ("Post Dt", "DATE", "Posted")),
    ]),
    "employees": ("Employee list", "department", [
        Column("employee_id", "Employee ID", "id", ("Emp #", "EMP_NO", "Badge"), required=True, unique=True),
        Column("name", "Name", "person", ("Emp Name", "EMPLOYEE")),
        Column("department", "Department", "category", ("Dept", "DEPT_NM"), {
            "HR": ("Human Resources", "H.R.", "hr"), "Finance": ("Fin", "FINANCE", "Finance Dept"),
            "IT": ("I.T.", "Info Tech", "Information Technology"), "Operations": ("Ops", "OPERATIONS", "Operatons"),
            "Legal": ("LEGAL", "Legal Dept"), "Marketing": ("Mktg", "MARKETING"),
            "Procurement": ("Purchasing", "Procurment"),
        }),
        Column("title", "Job Title", "category", ("Title", "POSITION"), {
            "Manager": ("Mgr", "MANAGER", "Mgr."), "Director": ("Dir.", "DIRECTOR"),
            "Coordinator": ("Coord.", "Co-ordinator"), "Specialist": ("Spec.", "SPECIALIST"),
            "Associate": ("Assoc.", "ASSOCIATE"), "Analyst": ("ANALYST", "analyst"), "Lead": ("Team Lead", "LEAD"),
        }),
        _PHONE,
    ]),
    "inventory": ("Inventory", "warehouse", [
        Column("sku", "SKU", "id", ("Item #", "SKU_NO", "Part"), required=True, unique=True),
        Column("item_name", "Item", "text", ("Item Nm", "DESCR", "Product")),
        Column("quantity", "Quantity", "number", ("Qty", "ON_HAND")),
        Column("warehouse", "Warehouse", "category", ("Whse", "LOC"), {
            "East": ("EAST", "E", "East WH"), "West": ("WEST", "W", "West WH"), "Central": ("CENTRAL", "Ctr", "Cental"),
        }),
        Column("status", "Status", "category", ("Stat", "STATUS_CD"), {
            "In Stock": ("in stock", "In-Stock", "INSTOCK"), "Low Stock": ("Low", "low stock"),
            "Backorder": ("Back Order", "B/O", "backordered"),
        }),
    ]),
}


def _typed(row: dict, columns: list[Column]) -> dict:
    """Turn text dates and whole-number amounts into real dates and money."""
    out = dict(row)
    for col in columns:
        value = out.get(col.key)
        if col.role == "date" and isinstance(value, str):
            out[col.key] = date.fromisoformat(value)
        elif col.role == "money" and value is not None:
            out[col.key] = Decimal(value)
    return out


def _from_data_type(key: str) -> Callable[[random.Random, int], CleanSheet]:
    title, group, columns = _COLUMNS[key]

    def build(rng: random.Random, count: int) -> CleanSheet:
        rows = [_typed(r, columns) for r in DATA_REGISTRY[key](rng, count)]
        return CleanSheet(key, title, columns, rows, columns[0].key, group)

    return build


SIMPLE_LISTS: dict[str, Callable[[random.Random, int], CleanSheet]] = {
    key: _from_data_type(key) for key in _COLUMNS
}

# Name, what is inside, and which lists come out.
CRM_LISTS: dict[str, tuple[str, str, tuple[str, ...]]] = {
    "crm": ("Full customer set", "Contacts, companies and deals that link together", ("contacts", "companies", "deals")),
    "contacts": ("Contacts", "Names, titles, emails, phones, addresses, sources, stages", ("contacts",)),
    "companies": ("Companies", "Names, industries, addresses, staff, revenue", ("companies",)),
    "deals": ("Deals", "Stages, amounts, dates, and the company each belongs to", ("deals",)),
}

LIST_KEYS: tuple[str, ...] = (*CRM_LISTS, *SIMPLE_LISTS)


def _crm_for(key: str, rng: random.Random, count: int) -> Crm:
    """Size the linked set so the list that was asked for has ``count`` rows."""
    if key == "companies":
        return build_crm(rng, count, count, count // 2)
    if key == "deals":
        return build_crm(rng, count // 4 + 1, count // 2 + 1, count)
    return build_crm(rng, count // 3 + 1, count, count // 2 + 1)


def build_lists(key: str, rng: random.Random, count: int) -> tuple[list[CleanSheet], Crm | None]:
    """Build the clean list or lists for a key, and the linked set behind them."""
    if key in CRM_LISTS:
        crm = _crm_for(key, rng, count)
        return [getattr(crm, name) for name in CRM_LISTS[key][2]], crm
    if key in SIMPLE_LISTS:
        return [SIMPLE_LISTS[key](rng, count)], None
    raise ValueError(f"Unknown list '{key}'. Use {', '.join(LIST_KEYS)}.")


def list_cards() -> list[dict]:
    """Name and contents of each list, for the app's picker."""
    cards = [
        {"key": k, "title": title, "text": text, "has_documents": True}
        for k, (title, text, _) in CRM_LISTS.items()
    ]
    for key, (title, _, columns) in _COLUMNS.items():
        text = ", ".join(c.label for c in columns)
        cards.append({"key": key, "title": title, "text": text, "has_documents": False})
    return cards
