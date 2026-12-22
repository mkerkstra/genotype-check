"""Load the allele table and refuse to run if it disagrees with the reference."""

import csv
from dataclasses import dataclass
from pathlib import Path

from .sequences import translate

KINDS = ("substitution", "insertion", "deletion", "region deletion", "unknown")


@dataclass(frozen=True)
class Allele:
    """One row of alleles.csv: a named mutation and how to recognise it."""

    name: str
    gene: str
    kind: str  # one of KINDS; docs/BUILDING_THE_TABLE.md says which columns each one needs
    ref_aa: str  # amino acid in the reference
    codon: int  # counts the start Met as 1; an insertion or deletion starts just after it
    alt_aa: str  # amino acid in the mutant; "*" is a stop
    element: str  # which mobile element was inserted, such as IS2
    effect: str
    source: str
    url: str
    checked_by: str  # the person who checked this row against the paper
    end_codon: int = 0  # deletion: the first codon that is still there
    end_gene: str = ""  # region deletion: the last gene touched; "gene" is the first
    size_bp: int = 0  # deletions: how much DNA is gone
    other_names: tuple[str, ...] = ()  # other ways labels write this name


def read_row(row: dict[str, str]) -> Allele:
    """Turn one row of alleles.csv or candidates.csv into an Allele."""
    return Allele(
        name=row["allele"],
        gene=row["gene"],
        kind=row["kind"],
        ref_aa=row["ref_aa"],
        codon=int(row["codon"] or 0),
        alt_aa=row["alt_aa"],
        element=row["element"],
        effect=row["effect"],
        source=row["source"],
        url=row["source_url"],
        checked_by=row.get("checked_by", "").strip(),
        end_codon=int(row["end_codon"] or 0),
        end_gene=row["end_gene"],
        size_bp=int(row["size_bp"] or 0),
        other_names=tuple(n.strip() for n in row["other_names"].split(";") if n.strip()),
    )


def load_alleles(path: Path) -> list[Allele]:
    """Read alleles.csv into a list of Allele objects."""
    with path.open(newline="", encoding="utf-8") as f:
        return [read_row(r) for r in csv.DictReader(f)]


def check_table(
    alleles: list[Allele], genes: dict[str, str], elements: dict[str, list[str]]
) -> None:
    """Stop if any row doesn't fit the reference genome.

    Papers number amino acids differently (some skip the start Met), so a row
    can easily be off by one. Checking the reference letter catches that.
    """
    for a in alleles:
        if a.kind not in KINDS:
            raise ValueError(f"{a.name}: unknown kind {a.kind!r} in alleles.csv.")
        if a.kind == "region deletion":
            if not a.end_gene or a.size_bp < 1:
                raise ValueError(f"{a.name}: needs its last gene and its size.")
            continue  # sequences.read_flanks checks that both genes are in the reference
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
        if a.kind == "deletion":
            gone = (a.end_codon - a.codon - 1) * 3
            if a.codon < 5 or gone < 1 or a.end_codon * 3 > len(genes[a.gene]):
                raise ValueError(f"{a.name}: needs the codons beside the gap, 5 or later.")
            if gone != a.size_bp:
                raise ValueError(
                    f"{a.name}: joining codon {a.codon} to {a.end_codon} removes {gone} bp, "
                    f"but the table says {a.size_bp}. Check the numbering."
                )
