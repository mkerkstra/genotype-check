"""Load the allele table, say how sure we are of each row, and refuse any that can't be right."""

import csv
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from .sequences import translate

IN_ONE_GENE = ("substitution", "insertion", "deletion", "unknown")  # in a protein-coding gene
KINDS = (*IN_ONE_GENE, "region deletion", "RNA substitution")


class Confidence(StrEnum):
    """How sure we are that a name means the change in our table, best first.

    This is about the definition, not the DNA. "Can't tell" covers unclear DNA.
    """

    PERSON = "Checked by a person"
    MACHINE = "Machine-checked"
    SOURCE = "From a source, not validated"
    GUESS = "AI guess"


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
    quote: str = ""  # the source's own words, checked by scripts/check_rows.py
    seen_in: tuple[str, ...] = ()  # published genomes with this change, checked the same way


def confidence(a: Allele) -> Confidence:
    """Work out how sure we are of a row from what has been checked. Nobody types this in."""
    if a.checked_by:
        return Confidence.PERSON
    if not a.source:
        return Confidence.GUESS
    return Confidence.MACHINE if a.quote and a.seen_in else Confidence.SOURCE


def checks(a: Allele) -> list[tuple[bool, str]]:
    """List what has been checked about a row and what hasn't: (done, what)."""
    seen = " and ".join(a.seen_in)
    return [
        (True, f"A person read the source ({a.checked_by})")
        if a.checked_by
        else (False, "A person has read the source"),
        (bool(a.quote), "The source's own words are on file"),
        (a.kind != "unknown", "The position fits MG1655"),
        (True, f"The change is in the published genome of {seen}")
        if seen
        else (False, "The change is in a published genome"),
    ]


def describe(a: Allele) -> str:
    """Say in words which change a row stands for."""
    if a.kind == "substitution":
        new = "a stop" if a.alt_aa == "*" else a.alt_aa
        return f"{a.gene} codon {a.codon} changes from {a.ref_aa} to {new}"
    if a.kind == "RNA substitution":
        where = f"Letter {a.codon} of {a.gene}, or of an identical copy,"
        return f"{where} changes from {a.ref_aa} to {a.alt_aa}"
    if a.kind == "insertion":
        return f"{a.element} goes into {a.gene} after codon {a.codon}"
    if a.kind == "deletion":
        gone = f"{a.size_bp:,} bp of {a.gene} are gone"
        return f"{gone}, joining codon {a.codon} to {a.end_codon}"
    if a.kind == "region deletion":
        return f"{a.size_bp:,} bp are gone, from {a.gene} to {a.end_gene}"
    return "We don't know the exact change"


def read_row(row: dict[str, str]) -> Allele:
    """Turn one row of alleles.csv into an Allele."""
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
        other_names=_split(row["other_names"]),
        quote=row.get("quote", "").strip(),
        seen_in=_split(row.get("seen_in", "")),
    )


def _split(text: str) -> tuple[str, ...]:
    """Split a cell that holds several values, with ; between them."""
    return tuple(part.strip() for part in text.split(";") if part.strip())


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
        if a.kind == "RNA substitution":
            continue  # rna.check_rna_row does this one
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
