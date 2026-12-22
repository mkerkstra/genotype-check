"""Read genome files and do basic DNA operations. No biology decisions here."""

import re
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


def read_reference(path: Path) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Read the annotated reference (GenBank). Returns (genes, elements).

    genes:    {gene name: coding DNA, starting at the start codon}
    elements: {"IS2": [DNA of each copy], ...} for the mobile elements
    """
    text = path.read_text(encoding="utf-8")
    if "\nORIGIN" not in text or "\nFEATURES" not in text:
        raise ValueError(f"{path} is not a full GenBank file with annotation and sequence.")
    head, origin = text.split("\nORIGIN", 1)
    dna = re.sub("[^A-Z]", "", origin.split("\n", 1)[1].split("//")[0].upper())
    genes: dict[str, str] = {}
    elements: dict[str, list[str]] = {}
    # A feature starts with its type in column 6; its details are indented further.
    for block in re.split(r"\n {5}(?=\S)", head.split("\nFEATURES", 1)[1]):
        kind, _, rest = block.partition(" ")
        where = re.match(r"\s*(complement\()?(\d+)\.\.(\d+)", rest)
        if not where:
            continue  # split or partial features: not needed for our genes
        piece = dna[int(where[2]) - 1 : int(where[3])]
        if where[1]:
            piece = reverse_complement(piece)
        gene = re.search(r'/gene="([^"]+)"', rest)
        # NCBI adds a letter per copy (IS2A, IS2D); we want the family, IS2.
        element = re.search(r'/mobile_element_type="insertion sequence:(IS\d+)', rest)
        if kind == "CDS" and gene:
            genes.setdefault(gene[1], piece)
        elif kind == "mobile_element" and element:
            elements.setdefault(element[1], []).append(piece)
    return genes, elements
