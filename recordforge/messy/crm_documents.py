"""Documents that match the customer lists: invoices, quotes, letters, forms.

They are written from the clean records, so a document can settle what a
messy row should say. Each comes with a line that ties it to its record IDs.
"""

import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Callable

from recordforge.core.models import DocumentData, LineItem, Party
from recordforge.messy.crm import Crm
from recordforge.messy.crm_words import SERVICES
from recordforge.messy.models import plain

_SELLER = Party(
    "Lanternfield Software Inc.", "48 Depot St, Suite 300", "Philadelphia, PA 19103",
    "(215) 555-0100", "accounts@lanternfield.example",
)


@dataclass
class CrmDocument:
    """A document and the records it was written from."""

    data: DocumentData
    company_id: str
    contact_id: str
    deal_id: str = ""


def _long(value: date) -> str:
    return f"{value.strftime('%B')} {value.day}, {value.year}"


def _party(company: dict, contact: dict) -> Party:
    return Party(
        company["company_name"], company["street"],
        f"{company['city']}, {company['state']} {company['zip']}",
        contact["phone"], contact["email"],
    )


def _line_items(rng: random.Random, amount: Decimal, first: str) -> list[LineItem]:
    """Split the deal amount over two or three services that add up to it."""
    names = [first] + rng.sample([s for s in SERVICES if s != first], rng.randint(1, 2))
    left, items = amount, []
    for name in names[1:]:
        part = (amount * Decimal(rng.randint(10, 30)) / 100).quantize(Decimal("0.01"))
        items.append(LineItem(name, 1, part))
        left -= part
    return [LineItem(first, 1, left)] + items


def _deal_document(rng: random.Random, kind: str, deal: dict, company: dict, contact: dict) -> CrmDocument:
    is_invoice = kind == "invoice"
    start = deal["close_date"] if is_invoice else deal["opened_date"]
    number = deal["deal_id"].removeprefix("D-")
    name = f"{contact['first_name']} {contact['last_name']}"
    ending = (
        f"Please pay within 30 days and put INV-{number} on your payment."
        if is_invoice else
        f"This quote is good for 45 days. Reply to {_SELLER.email} to accept it or ask for changes."
    )
    data = DocumentData(
        doc_type=kind, doc_number=f"{'INV' if is_invoice else 'Q'}-{number}",
        doc_date=_long(start), due_date=_long(start + timedelta(days=30 if is_invoice else 45)),
        buyer=_party(company, contact), vendor=_SELLER,
        line_items=_line_items(rng, deal["amount"], deal["deal_name"].rsplit(" - ", 1)[1]),
        notes=f"Attention: {name}, {contact['job_title']}\nYour account manager: {deal['owner']}\n"
              f"Account number: {company['company_id']}\n\n{ending}",
        buyer_label="Bill To" if is_invoice else "Prepared For",
    )
    return CrmDocument(data, company["company_id"], contact["contact_id"], deal["deal_id"])


def _letter(rng: random.Random, contact: dict, company: dict) -> CrmDocument:
    sent = contact["last_contact_date"]
    notes = (
        f"Dear {contact['first_name']} {contact['last_name']},\n\n"
        f"Thank you for your time. {company['company_name']} has been with us since "
        f"{contact['created_date'].year}, and we want to keep your details right.\n\n"
        f"We have you as {contact['job_title']}, at {contact['phone']} and {contact['email']}. "
        f"Our mail goes to {company['street']}, {company['city']}, {company['state']} {company['zip']}.\n\n"
        f"If any of that has changed, please call {contact['owner']} at {_SELLER.phone}.\n\n"
        f"Sincerely,\n{contact['owner']}\n{_SELLER.name}"
    )
    data = DocumentData(
        "account_letter", f"Account {company['company_id']}", _long(sent), None,
        _party(company, contact), _SELLER, notes=notes, buyer_label="To",
    )
    return CrmDocument(data, company["company_id"], contact["contact_id"])


def _form(rng: random.Random, contact: dict, company: dict) -> CrmDocument:
    fields = [
        ("First name", "first_name"), ("Last name", "last_name"), ("Job title", "job_title"),
        ("Email", "email"), ("Phone", "phone"), ("How did you hear about us?", "lead_source"),
        ("May we email you?", "can_email"),
    ]
    lines = [f"{label}: {plain(contact[key])}" for label, key in fields]
    lines += [f"Company: {company['company_name']}", f"Industry: {company['industry']}",
              f"Website: {company['website']}", f"Employees: {company['employee_count']}"]
    data = DocumentData(
        "contact_form", f"Form {contact['contact_id']}", _long(contact["created_date"]), None,
        _party(company, contact), _SELLER, notes="CONTACT DETAILS\n\n" + "\n".join(lines),
        buyer_label="Filled In By", vendor_label="Sent To",
    )
    return CrmDocument(data, company["company_id"], contact["contact_id"])


def build_documents(rng: random.Random, crm: Crm, count: int) -> list[CrmDocument]:
    """Build a mix of the four kinds, taking turns so small batches vary."""
    companies = {c["company_name"]: c for c in crm.companies.rows}
    contacts = {c["email"]: c for c in crm.contacts.rows}
    won = [d for d in crm.deals.rows if d["stage"] == "Closed Won"]
    customers = [c for c in crm.contacts.rows if c["lifecycle_stage"] == "Customer"] or crm.contacts.rows
    still_open = [d for d in crm.deals.rows if not d["stage"].startswith("Closed")]

    def for_deal(kind: str, pool: list[dict]) -> Callable[[], CrmDocument]:
        def make() -> CrmDocument:
            deal = rng.choice(pool)
            contact = contacts[deal["contact_email"]]
            return _deal_document(rng, kind, deal, companies[deal["company_name"]], contact)
        return make

    def for_contact(build: Callable, pool: list[dict]) -> Callable[[], CrmDocument]:
        def make() -> CrmDocument:
            contact = rng.choice(pool)
            return build(rng, contact, companies[contact["company_name"]])
        return make

    makers = [for_deal("invoice", won)] if won else []
    makers += [for_contact(_letter, customers)]
    makers += [for_deal("quote", still_open)] if still_open else []
    makers += [for_contact(_form, crm.contacts.rows)]
    return [makers[i % len(makers)]() for i in range(count)]
