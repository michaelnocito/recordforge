"""Dataclasses shared by the messy-file engine."""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

ROLES = (
    "id", "ref", "link", "company", "person", "first", "last", "email", "phone",
    "date", "money", "number", "category", "zip", "text",
)


@dataclass(frozen=True)
class Column:
    """One column of a clean list, described well enough to be messed up.

    ``variants`` maps a correct value to the other ways people write it.
    ``aliases`` are other headers the same column gets in real files.
    """

    key: str
    label: str
    role: str
    aliases: tuple[str, ...] = ()
    variants: dict[str, tuple[str, ...]] = field(default_factory=dict)
    required: bool = False
    unique: bool = False


@dataclass(frozen=True)
class Join:
    """Several columns that messy files squeeze into one, such as a full name.

    ``flipped`` is the other order people write it in, as in "Cruz, Ana".
    """

    label: str
    parts: tuple[str, ...]
    layout: str
    flipped: str | None = None

    def render(self, cells: dict, is_flipped: bool = False) -> str:
        """Write the parts as one value, without stray commas for blanks."""
        values = [plain(cells[p]) for p in self.parts]
        layout = self.flipped if is_flipped and self.flipped else self.layout
        text = layout.format(*values)
        return text if all(values) else " ".join(text.split()).strip(" ,").replace(" ,", ",")


@dataclass
class CleanSheet:
    """A correct list, before anything goes wrong with it."""

    key: str
    title: str
    columns: list[Column]
    rows: list[dict]
    key_column: str
    group_column: str | None = None
    joins: list[Join] = field(default_factory=list)

    def column(self, key: str) -> Column:
        """Return the column with this key."""
        return next(c for c in self.columns if c.key == key)


@dataclass
class Change:
    """One thing that was broken, and what it should have been."""

    problem: str
    column: str | None
    messy: object
    clean: object
    row: int | None = None


@dataclass
class MessyRow:
    """A data row on its way into the messy file."""

    cells: dict
    source: int
    changes: list[Change] = field(default_factory=list)
    is_extra: bool = False
    office: int = 0
    repeats: int | None = None


@dataclass
class SheetRow:
    """A physical spreadsheet row: data, or something around the data."""

    kind: str
    values: list
    messy: MessyRow | None = None


@dataclass
class MessyTable:
    """The finished layout plus every change that was made."""

    sheet: CleanSheet
    headers: list[str]
    rows: list[SheetRow]
    changes: list[Change]
    header_row: int
    highlighted: set[int] = field(default_factory=set)
    options: dict[str, float] = field(default_factory=dict)


def plain(value: object) -> str:
    """Write a clean value the way the answer key and clean file show it."""
    if value is None:
        return ""
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    return str(value)
