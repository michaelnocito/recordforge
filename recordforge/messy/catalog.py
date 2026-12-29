"""The problems RecordForge can put into a list, and the ready-made mixes.

Every entry says what the problem looks like in plain words. Rates are the
share of cells that could have the problem (or of rows, for row problems).
Layout problems are on or off, so their rate is 1.0 or 0.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Problem:
    """One kind of mess."""

    key: str
    label: str
    example: str
    group: str  # "cell", "row" or "layout"
    rate: float  # a typical rate


_ALL = (
    # Values
    Problem("missing", "Missing values", "a blank cell", "cell", 0.05),
    Problem("placeholders", "Placeholder text", "N/A, TBD, unknown", "cell", 0.03),
    Problem("date_formats", "Mixed date formats", "3/7/2024, 7-Mar-24, March 7, 2024", "cell", 0.35),
    Problem("vague_dates", "Dates that aren't dates", "Q3 2024, end of March", "cell", 0.03),
    Problem("value_variants", "One value, many spellings", "Active, ACTIVE, Actve, A", "cell", 0.22),
    Problem("company_variants", "Company name variants", "Harbor Tools LLC, Harbor Tools, HARBOR TOOLS L.L.C.", "cell", 0.25),
    Problem("name_order", "Names in another order", "Cruz, Ana", "cell", 0.15),
    Problem("typos", "Typing mistakes", "Hrabor Tools LLC", "cell", 0.03),
    Problem("spaces", "Stray spaces", "two spaces, or one at the end", "cell", 0.06),
    Problem("casing", "Mixed upper and lower case", "ana cruz, ANA CRUZ", "cell", 0.05),
    Problem("money_text", "Amounts typed as text", "$48,000, 48000 USD, 48k", "cell", 0.30),
    Problem("phone_formats", "Mixed phone formats", "215.555.0142, +1 215 555 0142 x12", "cell", 0.40),
    Problem("bad_emails", "Broken email addresses", "ana.cruz@, or two in one cell", "cell", 0.05),
    Problem("lost_zeros", "Leading zeros lost", "08028 becomes 8028", "cell", 0.50),
    Problem("wrong_column", "Value in the wrong column", "a phone number under Email", "cell", 0.02),
    Problem("broken_links", "Links to a record that isn't there", "a deal for a company ID nobody has", "cell", 0.04),
    Problem("garbled_text", "Garbled characters", "MuÃ±oz for Muñoz", "cell", 0.02),
    Problem("cell_errors", "Spreadsheet errors", "#REF!, #N/A", "cell", 0.01),
    # Rows
    Problem("exact_duplicates", "Exact duplicate rows", "the same row pasted twice", "row", 0.03),
    Problem("near_duplicates", "Same record entered twice", "a second row with a new ID and a different spelling", "row", 0.05),
    Problem("reused_ids", "IDs used twice", "two different records, one ID", "row", 0.02),
    # Layout
    Problem("title_rows", "Title rows above the headers", "a report title and date in rows 1 to 3", "layout", 1.0),
    Problem("joined_columns", "Several details in one column", "Trenton, NJ 08608 in one cell", "layout", 1.0),
    Problem("header_names", "Unclear column headers", "Vend Nm, Exp Dt", "layout", 1.0),
    Problem("blank_rows", "Blank rows in the middle", "empty rows between records", "layout", 1.0),
    Problem("section_rows", "Section rows", "a merged row that names a group", "layout", 1.0),
    Problem("subtotals", "Subtotal rows", "a total under each group", "layout", 1.0),
    Problem("repeated_headers", "Headers repeated down the page", "the header row again every 40 rows", "layout", 1.0),
    Problem("empty_column", "An empty column", "a column with nothing in it", "layout", 1.0),
    Problem("unlabeled_column", "A column with no header", "side notes such as ok, see Dana", "layout", 1.0),
    Problem("footer_notes", "Notes under the data", "a comment below the last row", "layout", 1.0),
    Problem("color_meaning", "Meaning only in color", "yellow rows and no column that says why", "layout", 1.0),
    Problem("extra_tabs", "Extra tabs", "an old copy and a blank Sheet3", "layout", 1.0),
    Problem("old_encoding", "Old CSV encoding", "semicolons and a Windows character set", "layout", 1.0),
)

PROBLEMS: dict[str, Problem] = {p.key: p for p in _ALL}

EXCEL_ONLY = {"color_meaning", "extra_tabs"}
CSV_ONLY = {"old_encoding"}


@dataclass(frozen=True)
class Style:
    """How a file got messy. Real mess follows a pattern, not a coin toss."""

    key: str
    label: str
    summary: str
    problems: tuple[str, ...]


STYLES: dict[str, Style] = {
    s.key: s
    for s in (
        Style(
            "tracker", "Hand-kept tracker",
            "One person's working file, kept up for years.",
            ("missing", "placeholders", "date_formats", "vague_dates", "value_variants",
             "company_variants", "typos", "spaces", "casing", "money_text", "phone_formats",
             "near_duplicates", "title_rows", "joined_columns", "header_names", "blank_rows", "section_rows",
             "unlabeled_column", "footer_notes", "color_meaning", "extra_tabs"),
        ),
        Style(
            "export", "Old system export",
            "Pulled out of a system being switched off.",
            ("missing", "placeholders", "value_variants", "lost_zeros", "garbled_text",
             "spaces", "casing", "bad_emails", "broken_links", "exact_duplicates", "reused_ids",
             "header_names", "title_rows", "subtotals", "repeated_headers", "empty_column",
             "old_encoding"),
        ),
        Style(
            "combined", "Several teams' lists in one",
            "Three teams' files pasted together, each with its own habits.",
            ("missing", "placeholders", "date_formats", "value_variants", "company_variants",
             "name_order", "joined_columns", "money_text", "phone_formats", "lost_zeros", "wrong_column",
             "bad_emails", "cell_errors", "exact_duplicates", "near_duplicates", "reused_ids",
             "blank_rows", "repeated_headers", "empty_column"),
        ),
    )
}

LEVELS: dict[str, float] = {"light": 0.4, "typical": 1.0, "heavy": 2.0}
MAX_RATE = 0.8


def build_options(
    style: str = "tracker",
    level: str = "typical",
    problems: dict[str, float] | None = None,
) -> dict[str, float]:
    """Turn a style and level, or a hand-picked set, into problem rates.

    ``problems`` replaces the style's list when given. Raises ValueError for
    an unknown style, level or problem.
    """
    if style not in STYLES:
        raise ValueError(f"Unknown style '{style}'. Use {', '.join(STYLES)}.")
    if level not in LEVELS:
        raise ValueError(f"Unknown level '{level}'. Use {', '.join(LEVELS)}.")
    unknown = sorted(set(problems or {}) - set(PROBLEMS))
    if unknown:
        raise ValueError(
            f"Unknown problem '{unknown[0]}'. Use {', '.join(PROBLEMS)}."
        )
    if problems is not None:
        return {k: min(max(float(v), 0.0), 1.0) for k, v in problems.items() if float(v) > 0}
    scale = LEVELS[level]
    options: dict[str, float] = {}
    for key in STYLES[style].problems:
        problem = PROBLEMS[key]
        is_layout = problem.group == "layout"
        options[key] = 1.0 if is_layout else min(problem.rate * scale, MAX_RATE)
    return options
