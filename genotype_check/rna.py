"""Compare RNA genes, such as tRNAs. They make no protein, so we compare their DNA.

Many have identical copies: glnV and glnX are the same, letter for letter. Looking for the
gene itself can't tell you which copy you found. So we look for the DNA on both sides of it:
an ANCHOR is a piece of 30 letters found only once in MG1655. Between a gene's two anchors
there is only one place it can be.
"""

import csv
import gzip
from collections import defaultdict
from dataclasses import dataclass
from io import StringIO
from pathlib import Path

from .alleles import Allele
from .evidence import MIN_RUN, SAME_COPY, WORD, Evidence, Place, Status, Strands

ANCHOR = WORD + MIN_RUN - 1  # long enough that reading every 10th word can't miss one
MANY = 5  # with more changed letters than this, count them instead of listing them


@dataclass(frozen=True)
class RnaGene:
    """One RNA gene and the DNA around it, read in the gene's own direction."""

    name: str
    product: str
    dna: str  # from its furthest anchor on the left to its furthest on the right
    first: int  # where the gene starts in that DNA
    last: int  # one past where it ends
    left: tuple[int, ...]  # where the anchors before the gene start, nearest first
    right: tuple[int, ...]  # where the anchors after it start, nearest first

    @property
    def own(self) -> str:
        """The gene without the DNA around it."""
        return self.dna[self.first : self.last]


@dataclass(frozen=True)
class Reading:
    """What the assembly has where an RNA gene belongs.

    state is "identical", "altered", "unclear" or "unplaced" (we couldn't find both sides).
    """

    state: str
    what: str = ""
    dna: str = ""  # the gene as it is here, if its length hasn't changed


def load_rna_genes(path: Path) -> list[RnaGene]:
    """Read the file made by scripts/build_reference.py."""
    text = gzip.decompress(path.read_bytes()).decode()
    return [
        RnaGene(
            name=row["name"],
            product=row["product"],
            dna=row["dna"],
            first=int(row["first"]),
            last=int(row["last"]),
            left=tuple(int(i) for i in row["left"].split()),
            right=tuple(int(i) for i in row["right"].split()),
        )
        for row in csv.DictReader(StringIO(text), delimiter="\t")
    ]


def _find_anchors(genes: list[RnaGene], strands: Strands) -> dict[str, list[tuple[Place, int]]]:
    """Find every anchor in one pass. Returns {anchor: [(place, position), ...]}."""
    anchors = {g.dna[i : i + ANCHOR] for g in genes for i in (*g.left, *g.right)}
    words: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for anchor in sorted(anchors):
        for i in range(MIN_RUN):
            words[anchor[i : i + WORD]].append((anchor, i))
    found: dict[str, list[tuple[Place, int]]] = defaultdict(list)
    for place, dna in strands.items():
        for pos in range(0, len(dna) - WORD + 1, MIN_RUN):
            for anchor, i in words.get(dna[pos : pos + WORD], ()):
                if pos >= i and dna.startswith(anchor, pos - i):
                    found[anchor].append((place, pos - i))
    return found


def read_rna_genes(genes: list[RnaGene], strands: Strands) -> dict[str, Reading]:
    """Read each RNA gene from the assembly. Returns {gene name: Reading}."""
    spots = _find_anchors(genes, strands)
    return {g.name: _read_gene(g, spots, strands) for g in genes}


def _read_gene(
    gene: RnaGene, spots: dict[str, list[tuple[Place, int]]], strands: Strands
) -> Reading:
    """Read one gene between the nearest pair of anchors that are both here, once each."""
    for a, b in sorted(((a, b) for a in gene.left for b in gene.right), key=lambda p: p[1] - p[0]):
        lefts, rights = (spots.get(gene.dna[i : i + ANCHOR], []) for i in (a, b))
        if len(lefts) != 1 or len(rights) != 1:
            continue
        (place, start), (other_place, end) = lefts[0], rights[0]
        if place == other_place and start < end < start + (b - a) + SAME_COPY:
            return _compare(gene, a, b, strands[place][start:end])
    return Reading("unplaced")


def _compare(gene: RnaGene, a: int, b: int, here: str) -> Reading:
    """Compare the DNA between two anchors with the reference."""
    normal, size = gene.dna[a:b], len(here) - (b - a)
    if size:
        # Something nearby changed length. If every identical copy is still whole, it wasn't us.
        if here.count(gene.own) == normal.count(gene.own):
            return Reading("identical", dna=gene.own)
        if "N" in here:
            return Reading("unclear", "has unreadable bases in or near it")
        word = "added" if size > 0 else "removed"
        return Reading("altered", f"{abs(size):,} bp {word} in or near it")
    dna = here[gene.first - a : gene.last - a]
    if dna == gene.own:
        return Reading("identical", dna=dna)
    if "N" in dna:
        return Reading("unclear", "has unreadable bases", dna)
    swaps = [
        f"letter {n} is {y}, normally {x}"
        for n, (x, y) in enumerate(zip(gene.own, dna, strict=True), 1)
        if x != y
    ]
    what = "; ".join(swaps) if len(swaps) <= MANY else f"{len(swaps)} letters differ"
    return Reading("altered", what, dna)


def check_rna(allele: Allele, genes: list[RnaGene], strands: Strands) -> Evidence:
    """Look for a changed letter in an RNA gene, or in a copy identical to it.

    Identical copies do the same job, and old names were given without knowing which copy
    changed. So a change in any of them counts, and we say which one it was.
    """
    own = next(g.own for g in genes if g.name == allele.gene)
    readings = read_rna_genes([g for g in genes if g.own == own], strands)
    spot = f"letter {allele.codon}"
    unclear, other = [], []
    for name, reading in readings.items():
        letter = reading.dna[allele.codon - 1 : allele.codon]
        if letter == allele.alt_aa:
            twin = "" if name == allele.gene else f" (an identical copy of {allele.gene})"
            return Evidence(
                Status.PRESENT, f"{name}{twin} has {letter} at {spot}, the {allele.name} change"
            )
        if letter in ("", "N"):
            unclear.append(name)
        elif letter != allele.ref_aa:
            other.append(
                f"{name} has {letter} at {spot}: changed, but not the {allele.name} change"
            )
    if unclear:
        return Evidence(Status.CANT_TELL, f"{' and '.join(unclear)} can't be read at {spot}")
    normal = f"{' and '.join(readings)} {'has' if len(readings) == 1 else 'both have'}"
    if len(readings) > 2:
        normal = f"all {len(readings)} copies ({', '.join(readings)}) have"
    return Evidence(
        Status.ABSENT, "; ".join(other) or f"{normal} {allele.ref_aa} at {spot}, as in MG1655"
    )


def check_rna_row(allele: Allele, genes: list[RnaGene]) -> None:
    """Stop if a row's gene or letter doesn't fit MG1655."""
    own = next((g.own for g in genes if g.name == allele.gene), None)
    if own is None:
        raise ValueError(f"{allele.name}: RNA gene {allele.gene} is not in the reference file.")
    found = own[allele.codon - 1 : allele.codon] if allele.codon > 0 else ""
    if found != allele.ref_aa or allele.alt_aa not in tuple("ACGT"):
        raise ValueError(
            f"{allele.name}: the table says letter {allele.codon} of {allele.gene} is "
            f"{allele.ref_aa}, but the reference has {found or 'nothing'}. Check the numbering."
        )
