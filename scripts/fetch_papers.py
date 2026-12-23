"""Download the papers that alleles.csv quotes, as plain text, into data/papers/.

Only takes papers under the CC BY license, which allows reuse with credit, and only through
Europe PMC's public API. The text stays out of Git. Credits are in docs/SOURCES.md.

Run: uv run python scripts/fetch_papers.py
"""

import csv
import html
import re
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
PAPERS = ROOT / "data" / "papers"
URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/{}/fullTextXML"


def plain_text(xml: str) -> str:
    """Drop the tags and tidy the spaces."""
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", xml))).strip()


def is_cc_by(xml: str) -> bool:
    """Read the paper's own license. A CC BY link elsewhere, such as in a reference, won't do."""
    header = xml.partition("</front>")[0]
    licenses = re.findall(r"<license\b.*?</license>", header, re.DOTALL)
    return any("creativecommons.org/licenses/by/" in text for text in licenses)


def main() -> None:
    """Fetch each paper we don't have yet, and refuse any that isn't CC BY."""
    PAPERS.mkdir(parents=True, exist_ok=True)
    with (ROOT / "alleles.csv").open(newline="", encoding="utf-8") as f:
        files = sorted({r["text_file"] for r in csv.DictReader(f)} - {""})
    for name in files:
        if (PAPERS / name).exists():
            print(f"{name}: already here")
            continue
        paper = name.removesuffix(".txt")
        if not re.fullmatch(r"PMC\d+", paper):
            raise SystemExit(f"{name}: expected a name like PMC1234567.txt")
        try:
            with urlopen(URL.format(paper), timeout=60) as reply:
                xml = reply.read().decode()
        except OSError as problem:
            raise SystemExit(f"{paper}: couldn't download it ({problem}). Try again.") from None
        if not is_cc_by(xml):
            raise SystemExit(f"{paper} isn't under CC BY, so don't copy it. Read it yourself.")
        (PAPERS / name).write_text(plain_text(xml), encoding="utf-8")
        print(f"{name}: downloaded, CC BY")


if __name__ == "__main__":
    main()
