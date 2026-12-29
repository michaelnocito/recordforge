"""Customers and contacts: companies, contacts and deals that link together.

All three lists come from one made-up set of accounts, so a contact's company
is always in the company list and a deal's contact works at the deal's company.
"""

import random
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from recordforge.messy import crm_words as words
from recordforge.messy.models import CleanSheet, Column, Join

_STATE_FORMS = {k: (v, k.lower(), f"{k[0]}.{k[1]}.") for k, v in words.STATE_NAMES.items()}
_COUNTRY_FORMS = {"United States": ("USA", "US", "U.S.", "United States of America")}

_CITY = Column("city", "City", "text", ("CITY", "Town"))
_STATE = Column("state", "State", "category", ("ST", "State/Prov"), _STATE_FORMS)
_ZIP = Column("zip", "ZIP", "zip", ("Zip Code", "POSTAL", "Postal Code"))
_COUNTRY = Column("country", "Country", "category", ("CTRY", "Country/Region"), _COUNTRY_FORMS)
_PHONE = Column("phone", "Phone", "phone", ("Ph #", "PHONE1", "Telephone", "Work Phone"))
_OWNER = Column("owner", "Account Owner", "category", ("Rep", "Sales Rep", "OWNER_NM"), words.REPS)
_ADDRESS_JOIN = Join("City/St/Zip", ("city", "state", "zip"), "{}, {} {}")

COMPANY_COLUMNS = [
    Column("company_id", "Company ID", "id", ("Acct #", "ACCT_NO", "Cust No"), required=True, unique=True),
    Column("company_name", "Company Name", "company", ("Company", "ACCT_NAME", "Business"), required=True),
    Column("industry", "Industry", "category", ("Ind.", "INDUSTRY_CD", "Type"), {
        "Manufacturing": ("Mfg", "MANUFACTURING"), "Healthcare": ("Health Care", "Medical"),
        "Construction": ("Constr.", "construction"), "Food & Beverage": ("F&B", "Food and Beverage"),
        "Retail": ("RETAIL", "retail"), "Logistics": ("Transportation", "logistics"),
        "Professional Services": ("Prof. Services", "Services"), "Technology": ("Tech", "IT"),
    }),
    Column("website", "Website", "text", ("URL", "Web")),
    _PHONE,
    Column("street", "Street", "text", ("Address", "ADDR1", "Address 1")),
    _CITY, _STATE, _ZIP, _COUNTRY,
    Column("employee_count", "Employees", "number", ("# Emp", "EMP_CNT", "Size")),
    Column("annual_revenue", "Annual Revenue", "money", ("Revenue", "ANN_REV", "Rev $")),
    _OWNER,
]

CONTACT_COLUMNS = [
    Column("contact_id", "Contact ID", "id", ("ID", "CONTACT_NO", "Rec #"), required=True, unique=True),
    Column("first_name", "First Name", "first", ("First", "FNAME", "Given Name")),
    Column("last_name", "Last Name", "last", ("Last", "LNAME", "Surname"), required=True),
    Column("company_name", "Company", "company", ("Company Nm", "ORG", "Account Name")),
    Column("job_title", "Job Title", "category", ("Title", "POSITION", "Role"), words.JOB_TITLES),
    Column("email", "Email", "email", ("E-mail Addr", "EMAIL1", "Email Address"), unique=True),
    _PHONE, _CITY, _STATE, _ZIP, _COUNTRY,
    Column("lead_source", "Lead Source", "category", ("Source", "LEAD_SRC", "How heard"), words.LEAD_SOURCES),
    Column("lifecycle_stage", "Lifecycle Stage", "category", ("Stage", "STATUS", "Type"), words.STAGES),
    Column("can_email", "Email Opt-In", "category", ("Opt in?", "EMAIL_OK", "Mailing list"), words.OPT_IN),
    Column("created_date", "Created Date", "date", ("Date Added", "CREATE_DT", "Since")),
    Column("last_contact_date", "Last Contact", "date", ("Last Touch", "LAST_ACTV", "Last spoke")),
    _OWNER,
]

DEAL_COLUMNS = [
    Column("deal_id", "Deal ID", "id", ("Opp #", "OPP_NO", "Deal #"), required=True, unique=True),
    Column("deal_name", "Deal Name", "text", ("Deal", "OPP_NAME", "Project")),
    Column("company_id", "Company ID", "link", ("Acct #", "ACCT_NO"), required=True),
    Column("company_name", "Company", "company", ("Client", "ACCT_NAME", "Customer")),
    Column("contact_email", "Contact Email", "email", ("Contact", "CONTACT_EMAIL")),
    Column("stage", "Stage", "category", ("Status", "STAGE_CD", "Where it stands"), words.DEAL_STAGES),
    Column("amount", "Amount", "money", ("Value", "AMT", "Deal Size", "$$")),
    Column("opened_date", "Opened", "date", ("Start", "OPEN_DT", "Date In")),
    Column("close_date", "Close Date", "date", ("Closed", "CLOSE_DT", "Exp. Close")),
    Column("lead_source", "Lead Source", "category", ("Source", "LEAD_SRC"), words.LEAD_SOURCES),
    _OWNER,
]


@dataclass
class Crm:
    """One made-up customer database: three lists that agree with each other."""

    companies: CleanSheet
    contacts: CleanSheet
    deals: CleanSheet


def _slug(text: str) -> str:
    """Letters and digits only, with accents taken off, for web and email names."""
    bare = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", bare.lower())


def _phone(rng: random.Random, area: str) -> str:
    """A number in the 555-01xx range, which is kept for fiction."""
    return f"({area}) 555-01{rng.randint(0, 99):02d}"


def _between(rng: random.Random, first: date, last: date) -> date:
    return first + timedelta(days=rng.randint(0, max((last - first).days, 0)))


def _company_names(rng: random.Random, count: int) -> list[tuple[str, str]]:
    """Unique (name, industry) pairs, without the LLC or Inc. ending."""
    pairs = [(f"{n} {t}", ind) for n in words.COMPANY_NAMES for ind, ts in words.TRADES.items() for t in ts]
    rng.shuffle(pairs)
    names = []
    for i in range(count):
        name, industry = pairs[i % len(pairs)]
        repeat = i // len(pairs)
        names.append((f"{name} {repeat + 1}" if repeat else name, industry))
    return names


def _companies(rng: random.Random, count: int) -> list[dict]:
    rows = []
    for i, (name, industry) in enumerate(_company_names(rng, count)):
        city, state, zip_code, area = rng.choice(words.PLACES)
        staff = rng.choice([4, 9, 12, 18, 25, 40, 65, 110, 240, 600])
        rows.append({
            "company_id": f"C-{10001 + i}", "company_name": f"{name} {rng.choice(words.SUFFIXES)}",
            "industry": industry, "website": f"www.{_slug(name)}.example", "phone": _phone(rng, area),
            "street": f"{rng.randint(10, 9900)} {rng.choice(['Mill', 'Water', 'Union', 'Depot', 'Orchard', 'Canal'])} "
                      f"{rng.choice(['St', 'Ave', 'Rd', 'Blvd'])}",
            "city": city, "state": state, "zip": zip_code, "country": "United States",
            "employee_count": staff, "annual_revenue": Decimal(staff * rng.randint(90, 260) * 1000),
            "owner": rng.choice(list(words.REPS)),
        })
    return rows


def _contacts(rng: random.Random, count: int, companies: list[dict], today: date) -> list[dict]:
    rows, taken = [], set()
    for i in range(count):
        company = companies[i] if i < len(companies) else rng.choice(companies)
        first, last = rng.choice(words.FIRST_NAMES), rng.choice(words.LAST_NAMES)
        domain = company["website"].removeprefix("www.")
        stem = f"{_slug(first)}.{_slug(last)}"
        email, n = f"{stem}@{domain}", 2
        while email in taken:
            email, n = f"{stem}{n}@{domain}", n + 1
        taken.add(email)
        area = company["phone"][1:4]
        created = _between(rng, date(today.year - 8, 1, 1), today - timedelta(days=60))
        rows.append({
            "contact_id": f"{i + 1:05d}", "first_name": first, "last_name": last,
            "company_name": company["company_name"], "job_title": rng.choice(list(words.JOB_TITLES)),
            "email": email, "phone": _phone(rng, area), "city": company["city"], "state": company["state"],
            "zip": company["zip"], "country": company["country"],
            "lead_source": rng.choice(list(words.LEAD_SOURCES)),
            "lifecycle_stage": rng.choice(list(words.STAGES)),
            "can_email": rng.choices(["Yes", "No"], [4, 1])[0],
            "created_date": created, "last_contact_date": _between(rng, created, today),
            "owner": company["owner"],
        })
    return rows


def _deals(rng: random.Random, count: int, companies: list[dict], contacts: list[dict], today: date) -> list[dict]:
    company_of = {c["company_name"]: c for c in companies}
    rows = []
    for i in range(count):
        contact = rng.choice(contacts)
        company = company_of[contact["company_name"]]
        stage = rng.choice(list(words.DEAL_STAGES))
        opened = _between(rng, contact["created_date"], today - timedelta(days=30))
        is_closed = stage.startswith("Closed")
        close = _between(rng, opened, today) if is_closed else today + timedelta(days=rng.randint(10, 180))
        amount = Decimal(rng.randint(3, 160) * 500) if rng.random() < 0.7 else Decimal(rng.randint(150000, 7999999)) / 100
        rows.append({
            "deal_id": f"D-{20001 + i}",
            "deal_name": f"{company['company_name'].rsplit(' ', 1)[0]} - {rng.choice(words.SERVICES)}",
            "company_id": company["company_id"], "company_name": company["company_name"],
            "contact_email": contact["email"], "stage": stage, "amount": amount,
            "opened_date": opened, "close_date": close, "lead_source": contact["lead_source"],
            "owner": company["owner"],
        })
    return rows


def build_crm(rng: random.Random, companies: int, contacts: int, deals: int) -> Crm:
    """Build the three lists. Every company has at least one contact when it can."""
    today = date.today()
    company_rows = _companies(rng, max(companies, 1))
    contact_rows = _contacts(rng, max(contacts, 1), company_rows, today)
    deal_rows = _deals(rng, max(deals, 1), company_rows, contact_rows, today)
    return Crm(
        CleanSheet("companies", "Companies", COMPANY_COLUMNS, company_rows, "company_id", "industry", [_ADDRESS_JOIN]),
        CleanSheet("contacts", "Contacts", CONTACT_COLUMNS, contact_rows, "contact_id", "owner",
                   [Join("Full Name", ("first_name", "last_name"), "{} {}", "{1}, {0}"), _ADDRESS_JOIN]),
        CleanSheet("deals", "Deals", DEAL_COLUMNS, deal_rows, "deal_id", "stage"),
    )
