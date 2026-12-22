"""Load the allele table and refuse to run if it disagrees with the reference."""

import csv
from dataclasses import dataclass
from pathlib import Path

from .sequences import translate


@dataclass(frozen=True)
class Allele:
    """One row of alleles.csv: a named mutation and how to recognise it."""

    name: str
    gene: str
    kind: str  # "substitution", "insertion" or "unknown"
    ref_aa: str  # amino acid in the reference
    codon: int  # counts the start Met as 1; an insertion sits just after this codon
    alt_aa: str  # amino acid in the mutant
    element: str  # which mobile element was inserted, such as IS2
    effect: str
    source: str
    url: str
    checked_by: str  # the person who checked this row against the paper


def load_alleles(path: Path) -> list[Allele]:
    """Read alleles.csv into a list of Allele objects."""
    with path.open(newline="", encoding="utf-8") as f:
        return [
            Allele(
                r["allele"],
                r["gene"],
                r["kind"],
                r["ref_aa"],
                int(r["codon"] or 0),
                r["alt_aa"],
                r["element"],
                r["effect"],
                r["source"],
                r["source_url"],
                r["checked_by"].strip(),
            )
            for r in csv.DictReader(f)
        ]


def check_table(
    alleles: list[Allele], genes: dict[str, str], elements: dict[str, list[str]]
) -> None:
    """Stop if any row doesn't fit the reference genome.

    Papers number amino acids differently (some skip the start Met), so a row
    can easily be off by one. Checking the reference letter catches that.
    """
    for a in alleles:
        if a.kind not in ("substitution", "insertion", "unknown"):
            raise ValueError(f"{a.name}: unknown kind {a.kind!r} in alleles.csv.")
        if a.gene not in genes:
            raise ValueError(f"{a.name}: gene {a.gene} is not in the reference file.")
        if a.kind == "substitution":
            found = translate(genes[a.gene])[a.codon - 1 : a.codon]
            if a.codon < 1 or found != a.ref_aa:
                raise ValueError(
                    f"{a.name}: the table says codon {a.codon} of {a.gene} is {a.ref_aa}, "
                    f"but the reference has {found or 'nothing'}. Check the numbering."
                )
        if a.kind == "insertion" and (a.element not in elements or a.codon < 1):
            raise ValueError(f"{a.name}: needs a codon and an element found in the reference.")
