"""Read genome files and do basic DNA operations. No biology decisions here."""

import re
from dataclasses import dataclass
from itertools import product
from pathlib import Path

COMPLEMENT = str.maketrans("ACGTN", "TGCAN")

# The bacterial codon table, in the standard T, C, A, G order. "*" means stop.
_AMINO_ACIDS = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
CODONS = {"".join(c): aa for c, aa in zip(product("TCAG", repeat=3), _AMINO_ACIDS, strict=True)}


def reverse_complement(dna: str) -> str:
    """Return the sequence of the opposite DNA strand, read in its own direction."""
    return dna.translate(COMPLEMENT)[::-1]


def translate(dna: str) -> str:
    """Turn DNA into amino-acid letters. Any codon we can't read becomes "?"."""
    return "".join(CODONS.get(dna[i : i + 3], "?") for i in range(0, len(dna) - 2, 3))


def read_fasta(path: Path) -> dict[str, str]:
    """Read an assembled genome. Returns {contig name: DNA}.

    Refuses anything that isn't DNA in FASTA format, because a wrong file
    could otherwise look like a genome with every gene missing.
    """
    parts: dict[str, list[str]] = {}
    name = None
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not parts and line.startswith("@"):
                raise ValueError(
                    f"{path} looks like raw reads (FASTQ). Assemble them first; "
                    "this tool needs an assembled genome in FASTA format."
                )
            if line.startswith(">"):
                name = (line[1:].split() or ["unnamed"])[0]
                if name in parts:
                    raise ValueError(f"{path} has two contigs called {name}.")
                parts[name] = []
            elif line:
                if name is None:
                    raise ValueError(f"{path} is not FASTA: it should start with a '>' line.")
                parts[name].append(line.upper())
    contigs = {n: "".join(lines) for n, lines in parts.items()}
    if not any(contigs.values()):
        raise ValueError(f"{path} has no sequence in it.")
    for n, dna in contigs.items():
        if re.search("[^ACGTNRYSWKMBDHV]", dna):
            raise ValueError(
                f"{path}: contig {n} has letters that aren't DNA. Is it a protein file?"
            )
        contigs[n] = re.sub("[^ACGT]", "N", dna)  # ambiguous bases count as unknown
    return contigs


@dataclass(frozen=True)
class Feature:
    """One annotated piece of the reference genome."""

    kind: str  # such as "CDS" (a protein-coding gene) or "mobile_element"
    start: int  # counted from 0
    end: int
    dna: str  # read in the feature's own direction
    notes: str  # the rest of its annotation


def read_features(path: Path) -> list[Feature]:
    """Read every simple feature of a GenBank file. Split features are left out."""
    text = path.read_text(encoding="utf-8")
    if "\nORIGIN" not in text or "\nFEATURES" not in text:
        raise ValueError(f"{path} is not a full GenBank file with annotation and sequence.")
    head, origin = text.split("\nORIGIN", 1)
    dna = re.sub("[^A-Z]", "", origin.split("\n", 1)[1].split("//")[0].upper())
    features = []
    # A feature starts with its type in column 6; its details are indented further.
    for block in re.split(r"\n {5}(?=\S)", head.split("\nFEATURES", 1)[1]):
        kind, _, rest = block.partition(" ")
        where = re.match(r"\s*(complement\()?(\d+)\.\.(\d+)", rest)
        if not where:
            continue
        start, end = int(where[2]) - 1, int(where[3])
        piece = reverse_complement(dna[start:end]) if where[1] else dna[start:end]
        features.append(Feature(kind, start, end, piece, rest))
    return features


def note(feature: Feature, name: str) -> str:
    """Return one annotation from a feature, such as its gene name, or "" if it has none."""
    found = re.search(rf'/{name}="([^"]+)"', feature.notes)
    return " ".join(found[1].split()) if found else ""


def element_family(feature: Feature) -> str:
    """Return a mobile element's family. NCBI adds a letter per copy: IS2A and IS2D are IS2."""
    found = re.match(r"insertion sequence:(IS\d+)", note(feature, "mobile_element_type"))
    return found[1] if found else ""


FLANK = 1000  # how much DNA to keep on each side of a region that can be deleted


@dataclass(frozen=True)
class Flanks:
    """The DNA on both sides of a region, and how far apart the two sides normally are."""

    dna: str  # FLANK letters from before the region, then FLANK letters from after it
    apart: int


def read_flanks(path: Path, name: str, first: str, last: str) -> Flanks:
    """Get the flanks of the region from one gene to another.

    The short reference has them ready made, stored under the allele's name. In a full
    genome they are cut out here.
    """
    features = read_features(path)
    for f in features:
        if f.kind == "misc_feature" and note(f, "label") == name:
            return Flanks(f.dna, int(note(f, "note")))
    genome = next((f.dna for f in features if f.kind == "source"), "")
    spots = {note(f, "gene"): (f.start, f.end) for f in features if f.kind == "CDS"}
    if not genome or first not in spots or last not in spots:
        raise ValueError(
            f"{name}: the reference has no DNA around {first} to {last}. "
            "Run scripts/build_reference.py."
        )
    start, end = spots[first][0], spots[last][1]
    if not FLANK <= start < end <= len(genome) - FLANK:
        raise ValueError(f"{name}: {first} must come before {last}. Swap them.")
    return Flanks(genome[start - FLANK : start] + genome[end : end + FLANK], end - start)


def read_reference(path: Path) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Read the annotated reference (GenBank). Returns (genes, elements).

    genes:    {gene name: coding DNA, starting at the start codon}
    elements: {"IS2": [DNA of each copy], ...} for the mobile elements
    """
    genes: dict[str, str] = {}
    elements: dict[str, list[str]] = {}
    for f in read_features(path):
        if f.kind == "CDS" and note(f, "gene"):
            genes.setdefault(note(f, "gene"), f.dna)
        elif f.kind == "mobile_element" and element_family(f):
            elements.setdefault(element_family(f), []).append(f.dna)
    return genes, elements
