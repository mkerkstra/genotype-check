"""Cut what we need out of the full MG1655 file, small enough for Git and a browser.

Makes three files in reference/:
  MG1655_genes.gb           what alleles.csv needs: genes, IS2, and the edges of big deletions
  MG1655_all_genes.tsv.gz   every protein-coding gene, for the survey
  MG1655_rna_genes.tsv.gz   every RNA gene, with the DNA around it

Run this again after adding a row to alleles.csv. It needs the full file, from
scripts/fetch_genomes.py.
"""

import csv
import gzip
from io import StringIO
from pathlib import Path

from genotype_check.alleles import IN_ONE_GENE, load_alleles
from genotype_check.evidence import WORD
from genotype_check.rna import ANCHOR
from genotype_check.sequences import (
    Feature,
    Flanks,
    element_family,
    note,
    read_features,
    read_flanks,
    read_reference,
    reverse_complement,
)
from genotype_check.survey import word_spots

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reference" / "MG1655_genes.gb"
ALL = ROOT / "reference" / "MG1655_all_genes.tsv.gz"
RNA = ROOT / "reference" / "MG1655_rna_genes.tsv.gz"
RNA_KINDS = ("tRNA", "rRNA", "ncRNA", "tmRNA")
ANCHORS = 3  # how many to keep on each side, in case a strain has a change inside one
APART = 40  # how far apart they are
FURTHEST = 10_000  # how far from a gene to look for them; rRNA genes sit in long repeats


def small_reference(
    genes: dict[str, str], elements: dict[str, list[str]], flanks: dict[str, Flanks]
) -> str:
    """Write the chosen pieces end to end, in GenBank layout, and return the text."""
    features: list[str] = []
    dna = ""
    pieces = [("CDS", f'/gene="{n}"', s) for n, s in genes.items()]
    pieces += [
        ("mobile_element", f'/mobile_element_type="insertion sequence:{n}"', s)
        for n, copies in elements.items()
        for s in copies
    ]
    pieces += [
        ("misc_feature", f'/label="{n}"\n{" " * 21}/note="{f.apart}"', f.dna)
        for n, f in flanks.items()
    ]
    for kind, label, seq in pieces:
        features += [f"     {kind:<16}{len(dna) + 1}..{len(dna) + len(seq)}", " " * 21 + label]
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


def repeated_words(genes: list[Feature], genome: str) -> set[str]:
    """Return the words the survey would use that occur more than once in the genome."""
    wanted = {f.dna[i : i + WORD] for f in genes for i in word_spots(f.dna)}
    seen: set[str] = set()
    repeated: set[str] = set()
    for strand in (genome, reverse_complement(genome)):
        for i in range(len(strand) - WORD + 1):
            word = strand[i : i + WORD]
            if word in wanted:
                (repeated if word in seen else seen).add(word)
    return repeated


def all_genes(features: list[Feature], genome: str) -> bytes:
    """Return every protein-coding gene and mobile element as a zipped table."""
    longest: dict[str, Feature] = {}  # a few genes are listed twice, with a short version
    for f in features:
        name = note(f, "gene")
        if f.kind != "CDS" or not name or "/pseudo" in f.notes:
            continue
        if name not in longest or len(f.dna) > len(longest[name].dna):
            longest[name] = f
    genes = list(longest.values())
    repeated = repeated_words(genes, genome)

    out = StringIO()
    table = csv.writer(out, delimiter="\t", lineterminator="\n")
    table.writerow(["kind", "name", "start", "end", "product", "repeats", "dna"])
    for f in genes:
        spots = [str(i) for i in word_spots(f.dna) if f.dna[i : i + WORD] in repeated]
        product = note(f, "product")
        table.writerow(["gene", note(f, "gene"), f.start, f.end, product, " ".join(spots), f.dna])
    for f in features:
        if f.kind == "mobile_element" and element_family(f):
            table.writerow(["element", element_family(f), f.start, f.end, "", "", f.dna])
    return gzip.compress(out.getvalue().encode(), mtime=0)  # same input, same file


def anchors(genome: str, both: str, edge: int, step: int) -> list[int]:
    """Walk away from a gene's edge, and list where the first few unique pieces start."""
    found: list[int] = []
    pos = edge - ANCHOR if step < 0 else edge
    while len(found) < ANCHORS and abs(pos - edge) < FURTHEST:
        piece = genome[pos : pos + ANCHOR]
        if pos < 0 or len(piece) < ANCHOR:
            break
        if both.find(piece) == both.rfind(piece):
            found.append(pos)
        pos += step
    return found


def rna_genes(features: list[Feature], genome: str) -> bytes:
    """Return every RNA gene and the DNA around it, as a zipped table."""
    out = StringIO()
    table = csv.writer(out, delimiter="\t", lineterminator="\n")
    table.writerow(["name", "product", "first", "last", "left", "right", "dna"])
    both = f"{genome}|{reverse_complement(genome)}"
    longest: dict[str, Feature] = {}  # istR is listed twice, with a short version
    for f in features:
        name = note(f, "gene")
        if f.kind not in RNA_KINDS or not name or "/pseudo" in f.notes:
            continue
        if name not in longest or len(f.dna) > len(longest[name].dna):
            longest[name] = f
    for name, f in longest.items():
        before = anchors(genome, both, f.start, -APART)
        after = anchors(genome, both, f.end, APART)
        if not before or not after:
            print(f"{name}: nothing unique beside it, so it's left out")
            continue
        start, end = before[-1], after[-1] + ANCHOR
        dna = genome[start:end]
        spans = [f.start - start, f.end - start]
        if f.dna != genome[f.start : f.end]:  # it reads the other way, so turn everything round
            dna, size = reverse_complement(dna), end - start
            spans = [size - spans[1], size - spans[0]]
            before, after = (
                [end - i - ANCHOR for i in after],
                [end - i - ANCHOR for i in before],
            )
        else:
            before, after = [i - start for i in before], [i - start for i in after]
        lists = [" ".join(map(str, side)) for side in (before, after)]
        table.writerow([name, note(f, "product"), *spans, *lists, dna])
    return gzip.compress(out.getvalue().encode(), mtime=0)


def main() -> None:
    """Pick out what alleles.csv needs and save it."""
    full = ROOT / "data" / "MG1655.gb"
    genes, elements = read_reference(full)
    alleles = load_alleles(ROOT / "alleles.csv")
    OUT.write_text(
        encoding="utf-8",
        data=small_reference(
            {a.gene: genes[a.gene] for a in alleles if a.kind in IN_ONE_GENE},
            {a.element: elements[a.element] for a in alleles if a.element},
            {
                a.name: read_flanks(full, a.name, a.gene, a.end_gene)
                for a in alleles
                if a.kind == "region deletion"
            },
        ),
    )
    features = read_features(ROOT / "data" / "MG1655.gb")
    genome = next(f.dna for f in features if f.kind == "source")
    ALL.write_bytes(all_genes(features, genome))
    RNA.write_bytes(rna_genes(features, genome))
    print(f"{RNA.name}: {RNA.stat().st_size / 1000:.0f} KB")
    print(f"{ALL.name}: {ALL.stat().st_size / 1000:.0f} KB")
    print(f"{OUT.name}: {OUT.stat().st_size / 1000:.0f} KB")


if __name__ == "__main__":
    main()
