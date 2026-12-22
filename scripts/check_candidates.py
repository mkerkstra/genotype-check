"""Test AI-proposed allele rows before a person reviews them.

Two mechanical checks catch the most common AI mistakes:
  1. The quote must appear word for word in the paper's text (no invented evidence).
  2. The numbering must fit the reference genome (no off-by-one).
Passing means "worth a person's time", NOT "true". This never edits alleles.csv.

Run: uv run python scripts/check_candidates.py
"""

import csv
from pathlib import Path

from genotype_check.alleles import Allele, check_table
from genotype_check.sequences import read_reference

ROOT = Path(__file__).resolve().parent.parent


def squash(text: str) -> str:
    """Ignore line breaks and capitals, which change when text is copied from a PDF."""
    return " ".join(text.lower().split())


def problems(
    row: dict[str, str], papers: Path, genes: dict[str, str], elements: dict[str, list[str]]
) -> list[str]:
    """List what is wrong with one proposed row. An empty list means it passes."""
    found = []
    paper = papers / row["text_file"]
    quote = squash(row["quote"])
    if not row["text_file"] or not paper.is_file():
        found.append("paper text not found")
    elif len(quote) < 15 or quote not in squash(
        paper.read_text(encoding="utf-8", errors="replace")
    ):
        found.append("quote is too short or isn't in the paper")
    try:
        check_table(
            [
                Allele(
                    row["allele"],
                    row["gene"],
                    row["kind"],
                    row["ref_aa"],
                    int(row["codon"] or 0),
                    row["alt_aa"],
                    row["element"],
                    row["effect"],
                    row["source"],
                    row["source_url"],
                    "",
                )
            ],
            genes,
            elements,
        )
    except ValueError as e:
        found.append(str(e))
    return found


def main() -> None:
    """Check every row in candidates.csv and print the result."""
    genes, elements = read_reference(ROOT / "data" / "MG1655.gb")
    with (ROOT / "candidates.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            bad = problems(row, ROOT / "data" / "papers", genes, elements)
            answer = f"REJECT: {'; '.join(bad)}" if bad else "ready for a person to review"
            print(f"{row['allele']}: {answer}")


if __name__ == "__main__":
    main()
