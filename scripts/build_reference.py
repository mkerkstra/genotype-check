"""Cut the genes we check, and IS2, out of the full MG1655 file.

Makes reference/MG1655_genes.gb: small enough to keep in Git and send to a
browser. Run this again after adding an allele in a new gene. It needs the full
file, from scripts/fetch_genomes.py.
"""

from pathlib import Path

from genotype_check.alleles import load_alleles
from genotype_check.sequences import read_reference

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reference" / "MG1655_genes.gb"


def small_reference(genes: dict[str, str], elements: dict[str, list[str]]) -> str:
    """Write the chosen pieces end to end, in GenBank layout, and return the text."""
    features: list[str] = []
    dna = ""
    pieces = [("CDS", f'/gene="{n}"', s) for n, s in genes.items()]
    pieces += [
        ("mobile_element", f'/mobile_element_type="insertion sequence:{n}"', s)
        for n, copies in elements.items()
        for s in copies
    ]
    for kind, note, seq in pieces:
        features += [f"     {kind:<16}{len(dna) + 1}..{len(dna) + len(seq)}", " " * 21 + note]
        dna += seq
    lines = [
        "LOCUS       MG1655_genes",
        "COMMENT     Pieces of NC_000913.3 (E. coli K-12 MG1655), "
        "made by scripts/build_reference.py",
        "FEATURES             Location/Qualifiers",
        *features,
        "ORIGIN",
    ]
    lines += [f"{i + 1:9} {dna[i : i + 60].lower()}" for i in range(0, len(dna), 60)]
    return "\n".join([*lines, "//", ""])


def main() -> None:
    """Pick out what alleles.csv needs and save it."""
    genes, elements = read_reference(ROOT / "data" / "MG1655.gb")
    alleles = load_alleles(ROOT / "alleles.csv")
    OUT.write_text(
        encoding="utf-8",
        data=small_reference(
            {a.gene: genes[a.gene] for a in alleles},
            {a.element: elements[a.element] for a in alleles if a.element},
        ),
    )
    print(f"{OUT.name}: {OUT.stat().st_size / 1000:.0f} KB")


if __name__ == "__main__":
    main()
