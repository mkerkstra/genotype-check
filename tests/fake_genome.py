"""A small made-up genome where we know every mutation, because we put it there.

The genes are random, but have the real alleles' amino acids at the real
positions. That way the tests exercise the alleles.csv we actually ship.
"""

import random

from genotype_check.sequences import CODONS, reverse_complement

_RANDOM = random.Random(1)  # a fixed seed gives the same "random" genome every time


def random_dna(length: int) -> str:
    """Return random DNA."""
    return "".join(_RANDOM.choices("ACGT", k=length))


def _gene(codons: int, position: int = 0, codon: str = "") -> str:
    """Make a random gene, optionally with one chosen codon (the start counts as 1)."""
    middle = _RANDOM.choices([c for c, aa in CODONS.items() if aa != "*"], k=codons - 2)
    parts = ["ATG", *middle, "TAA"]
    if position:
        parts[position - 1] = codon
    return "".join(parts)


GENES = {
    "recA": _gene(353, 161, "GGT"),
    "endA": _gene(235, 208, "GAA"),
    "gyrA": _gene(875, 87, "GAC"),
    "relA": _gene(744),
    "hsdR": _gene(1170),
}
IS2 = random_dna(1331)
_SPACERS = [random_dna(500) for _ in range(7)]


def genome(**changed: str) -> str:
    """Lay out the genes, using any changed versions given. recA is on the reverse strand."""
    genes = {**GENES, **changed}
    genes["recA"] = reverse_complement(genes["recA"])
    parts = [*genes.values(), IS2]
    return _SPACERS[0] + "".join(p + s for p, s in zip(parts, _SPACERS[1:], strict=True))


def genbank() -> str:
    """Write the unchanged genome the way NCBI does."""
    dna = genome()
    lines = ["LOCUS       TEST", "FEATURES             Location/Qualifiers"]
    lines.append(f"     source          1..{len(dna)}")
    for name, seq in GENES.items():
        at = dna.index(reverse_complement(seq) if name == "recA" else seq)
        where = f"{at + 1}..{at + len(seq)}"
        if name == "recA":
            where = f"complement({where})"
        lines += [f"     CDS             {where}", f'                     /gene="{name}"']
    at = dna.index(IS2)
    lines += [
        f"     mobile_element  {at + 1}..{at + len(IS2)}",
        '                     /mobile_element_type="insertion sequence:IS2A"',
        "ORIGIN",
    ]
    lines += [f"{i + 1:9} {dna[i : i + 60].lower()}" for i in range(0, len(dna), 60)]
    return "\n".join([*lines, "//", ""])


def swap(name: str, codon: int, new: str) -> str:
    """Return a gene with one codon replaced."""
    i = (codon - 1) * 3
    return GENES[name][:i] + new + GENES[name][i + 3 :]


def insert(name: str, codon: int, piece: str, copied: int = 5) -> str:
    """Insert DNA after a codon, copying a few bases at the join as real elements do."""
    i = codon * 3
    return GENES[name][: i + copied] + piece + GENES[name][i:]
