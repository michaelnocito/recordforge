"""Build the one-file browser version from web/src.

    python web/build.py                      # writes docs/app/index.html
    python web/build.py --claude OUT.html    # the copy for a Claude artifact

The word lists, columns and document text come from the Python package (see
export_data.py). Everything is placed inside the page, so it works with no
connection and makes no requests.
"""

from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parent
REPO = WEB.parent
SRC = WEB / "src"
sys.path[:0] = [str(REPO), str(WEB)]

from export_data import collect  # noqa: E402

SITE = "https://michaelnocito.github.io"
# The browser itself blocks every connection, so the page cannot send data.
CSP = (
    "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; "
    "script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:; "
    "connect-src 'none'; form-action 'none'; base-uri 'none'\">"
)
ABOUT = "Make messy test spreadsheets with an answer key, and sample documents, in your browser. Every name and number is made up."
META = f"""<meta name="description" content="{ABOUT}">
<link rel="canonical" href="{SITE}/recordforge/app/">
<meta property="og:title" content="RecordForge">
<meta property="og:description" content="{ABOUT}">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}/recordforge/app/">"""
CRUMB = '<nav class="crumb" aria-label="Breadcrumb"><a href="../"><span aria-hidden="true">&lsaquo;&nbsp;</span>About</a></nav>'
CREDIT = "Names and data are fictional. v@VERSION@. Art: Fluent Emoji by Microsoft (MIT)."
FOOTER = f"""<footer class="foot"><nav aria-label="Site"><ul><li><a href="{SITE}/">Home</a></li><li><a href="../">About this tool</a></li><li><a href="{SITE}/privacy.html">Privacy</a></li><li><a href="{SITE}/analyst-prep-kit/contact.html">Contact</a></li></ul></nav><p>This page counts no visits and sends nothing. {CREDIT} &copy; 2026 Michael Nocito.</p></footer>"""
CLAUDE_FOOTER = f'<footer class="foot"><p>{CREDIT}</p></footer>'


def data_uri(path: Path, mime: str) -> str:
    """A file as text that can sit inside the page."""
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def build(for_claude: bool) -> str:
    """Put the whole page together."""
    def read(name: str) -> str:
        return (SRC / name).read_text(encoding="utf-8")

    data = collect()
    facts = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    engine = "\n".join([f"const DATA = {facts};", *(read(n) for n in ("rng.js", "engine.js", "files.js", "documents.js"))])
    parts = {
        "<!--HEADER-->": "<!--\n" + read("header.txt").strip() + "\n-->",
        "<!--CSP-->": "" if for_claude else CSP,
        "<!--META-->": "" if for_claude else META,
        "<!--CRUMB-->": "" if for_claude else CRUMB,
        "<!--FOOTER-->": CLAUDE_FOOTER if for_claude else FOOTER,
        "/*CSS*/": read("style.css").replace(
            "/*FIGTREE*/", data_uri(SRC / "fonts/figtree-latin-wght-normal.woff2", "font/woff2")),
        "/*ENGINE*/": engine,
        "/*UI*/": read("ui.js"),
        "/*LOGO*/": data_uri(REPO / "docs/assets/art/memo_3d_v01.webp", "image/webp"),
        "@VERSION@": data["version"],
    }
    page = read("page.html")
    for key, value in parts.items():
        page = page.replace(key, value)
    return page


if __name__ == "__main__":
    is_claude = "--claude" in sys.argv
    out = Path(sys.argv[sys.argv.index("--claude") + 1]) if is_claude else REPO / "docs/app/index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(is_claude), encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size / 1024:.0f} KB)")
