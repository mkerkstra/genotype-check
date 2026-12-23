"""Check what alleles.csv claims about each row, and show how sure we are of it.

The label people see, such as "Machine-checked", depends on what the row says was checked.
So this checks it for real:
  1. The quote must appear word for word in the paper's text (no invented evidence).
  2. The numbering must fit MG1655 (no off-by-one).
  3. `seen_in` must list exactly the published genomes where our own code finds the change.
It never edits the table. Passing still doesn't mean "true": only a person can judge that.

Run: uv run python -m scripts.check_rows (after fetch_genomes.py and fetch_papers.py)
"""

import csv
from pathlib import Path

from genotype_check.__main__ import RNA_GENES, analyse
from genotype_check.alleles import check_table, confidence, read_row
from genotype_check.rna import check_rna_row, load_rna_genes
from genotype_check.sequences import read_flanks, read_reference

ROOT = Path(__file__).resolve().parent.parent
GENOMES = {"NEB 5-alpha": "NEB5alpha.fasta", "DH10B": "DH10B.fasta"}


def squash(text: str) -> str:
    """Ignore line breaks and capitals, which change when text is copied from a PDF."""
    return " ".join(text.lower().split())


def problems(
    row: dict[str, str],
    papers: Path,
    genes: dict[str, str],
    elements: dict[str, list[str]],
    reference: Path,
) -> list[str]:
    """List what is wrong with one row's quote and numbering. An empty list means it passes."""
    found = []
    quote = squash(row["quote"])
    paper = papers / row["text_file"]
    if quote or row["text_file"]:
        if not row["source"]:
            found.append("it has a quote but no source")
        if not row["text_file"] or not paper.is_file():
            found.append("paper text not found")
        elif len(quote) < 15 or quote not in squash(
            paper.read_text(encoding="utf-8", errors="replace")
        ):
            found.append("quote is too short or isn't in the paper")
    try:
        allele = read_row(row)
        check_table([allele], genes, elements)
        if allele.kind == "region deletion":
            read_flanks(reference, allele.name, allele.gene, allele.end_gene)
        if allele.kind == "RNA substitution":
            check_rna_row(allele, load_rna_genes(RNA_GENES))
    except ValueError as e:
        found.append(str(e))
    return found


def seen_in() -> dict[str, tuple[str, ...]]:
    """Run the real check on each published genome. Returns {allele: genomes that have it}."""
    small, table = ROOT / "reference" / "MG1655_genes.gb", ROOT / "alleles.csv"
    found = {
        genome: analyse(ROOT / "data" / file, small, table)["found"]
        for genome, file in GENOMES.items()
    }
    with table.open(newline="", encoding="utf-8") as f:
        names = [row["allele"] for row in csv.DictReader(f)]
    return {name: tuple(g for g in GENOMES if name in found[g]) for name in names}


def main() -> None:
    """Check every row, print the result, and fail if any claim doesn't hold."""
    reference = ROOT / "data" / "MG1655.gb"
    genes, elements = read_reference(reference)
    seen = seen_in()
    failed = False
    with (ROOT / "alleles.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            bad = problems(row, ROOT / "data" / "papers", genes, elements, reference)
            allele = read_row(row)
            if allele.seen_in != seen[allele.name]:
                bad.append(f"seen_in should be: {'; '.join(seen[allele.name]) or 'nothing'}")
            failed |= bool(bad)
            print(f"{allele.name}: {'WRONG: ' + '; '.join(bad) if bad else confidence(allele)}")
    if failed:
        raise SystemExit("Fix the rows marked WRONG.")


if __name__ == "__main__":
    main()
