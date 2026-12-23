"""Survey every gene, not just those in alleles.csv, and describe what changed.

This finds changes but never names them. "recA is cut short" comes from the DNA;
"recA1" is a historical name, and only alleles.csv can link a name to a change.

How it works:
  1. Take a 21-letter word every 25 letters of each gene, and find them all in the
     assembly in one pass. That shows where each gene is.
  2. Compare the gene there with the reference. Most are identical, so this is quick.
  3. Look closely at the rest: read the protein the changed gene would now make.
"""

import csv
import gzip
from collections import Counter, defaultdict
from dataclasses import dataclass
from io import StringIO
from itertools import groupby, pairwise
from pathlib import Path
from typing import TypedDict

from .evidence import SAME_COPY, WORD, Place, Strands, similarity
from .rna import RnaGene, read_rna_genes
from .sequences import reverse_complement, translate

STARTS = ("ATG", "GTG", "TTG")  # the usual start codons
STEP = 25  # one word every 25 letters is plenty to locate a gene
WHOLE_GENOME = 0.8  # below this share of genes found, it isn't a whole K-12 genome
SCRAP = 0.2  # ignore a match holding less than this share of a gene's words
LOOK = 20  # how many genes past a deletion to look for its edges
MOSTLY_SAME = 0.6  # below this share of identical genes, it probably isn't K-12


@dataclass(frozen=True)
class Gene:
    """One reference gene. Genes are kept in the order they sit on the chromosome."""

    name: str
    start: int
    end: int
    product: str
    repeats: frozenset[int]  # words starting here also occur elsewhere in the genome
    dna: str


class Change(TypedDict):
    """One line of the survey: a gene, or a run of neighbours lost together."""

    genes: list[str]
    kind: str  # "lost", "broken", "altered", "rna" (an altered RNA) or "unclear"
    what: str
    product: str


class Survey(TypedDict):
    """The survey of a whole genome."""

    problem: str  # why there is no survey, or "" if there is one
    warning: str
    surveyed: int
    identical: int
    silent: int  # DNA differs but the protein is the same
    skipped: int  # repeated genes we can't tell apart
    changes: list[Change]
    unchanged: dict[str, str]  # every other gene: "identical", "silent", "skipped" or "unplaced"
    rna_surveyed: int
    rna_identical: int
    rna_unplaced: int  # RNA genes we couldn't find both sides of


@dataclass(frozen=True)
class Copy:
    """One place in the assembly where a gene was found."""

    place: Place
    offsets: tuple[int, ...]  # assembly position minus gene position, in gene order


def load_genes(path: Path) -> tuple[list[Gene], dict[str, list[str]]]:
    """Read the file made by scripts/build_reference.py: the genes, and the mobile elements."""
    genes: list[Gene] = []
    elements: dict[str, list[str]] = defaultdict(list)
    text = gzip.decompress(path.read_bytes()).decode()
    for row in csv.DictReader(StringIO(text), delimiter="\t"):
        if row["kind"] == "gene":
            repeats = frozenset(int(i) for i in row["repeats"].split())
            start, end = int(row["start"]), int(row["end"])
            genes.append(Gene(row["name"], start, end, row["product"], repeats, row["dna"]))
        else:
            elements[row["name"]].append(row["dna"])
    return genes, dict(elements)


def locate(genes: list[Gene], strands: Strands) -> tuple[dict[str, list[Copy]], set[str]]:
    """Find every gene in one pass. Returns the copies of each gene, and the genes skipped.

    Only words found once in the reference genome are used. A gene with none is a
    repeat, like the ones inside mobile elements, and can't be told apart.

    Two things keep this quick:
      - It reads only the "+" strand. A gene on the "-" strand shows up there backwards,
        so we look for each word backwards too.
      - Most genes are identical. After one word matches, we compare the whole gene, and
        if it's the same we jump to its end.
    """
    spots = {g.name: word_spots(g.dna, g.repeats) for g in genes}
    forward = {g.dna[i : i + WORD]: (g, i) for g in genes for i in spots[g.name]}
    words = {word: (g, i, "+") for word, (g, i) in forward.items()}
    words |= {reverse_complement(word): (g, i, "-") for word, (g, i) in forward.items()}
    total = Counter(g.name for g, _ in forward.values())
    backward = {g.name: reverse_complement(g.dna) for g in genes}
    shared = _overlapping(genes)

    hits: dict[Place, dict[str, list[tuple[int, int]]]] = {
        place: defaultdict(list) for place in strands
    }
    for contig, dna in ((name, d) for (name, strand), d in strands.items() if strand == "+"):
        end = len(dna) - WORD + 1
        pos = 0
        while pos < end:
            pos = next((p for p in range(pos, end) if dna[p : p + WORD] in words), end)
            if pos == end:
                break
            gene, i, strand = words[dna[pos : pos + WORD]]
            size = len(gene.dna)
            if strand == "+":
                start, whole = pos - i, gene.dna
            else:
                start, whole = pos - (size - WORD - i), backward[gene.name]
            # Where the gene starts, counted along its own strand.
            own_start = start if strand == "+" else len(dna) - start - size
            pairs = hits[contig, strand][gene.name]
            if gene.name not in shared and start >= 0 and dna.startswith(whole, start):
                pairs += [(own_start + n, n) for n in spots[gene.name]]
                pos = start + size - WORD + 1  # the first word that isn't all inside this gene
            else:
                pairs.append((own_start + i, i))
                pos += 1

    copies: dict[str, list[Copy]] = defaultdict(list)
    for place, by_gene in hits.items():
        for name, found_pairs in by_gene.items():
            for group in _split_copies(found_pairs):
                if len(group) >= SCRAP * total[name]:
                    offsets = tuple(dict.fromkeys(pos - i for pos, i in group))
                    copies[name].append(Copy(place, offsets))
    return copies, {g.name for g in genes} - total.keys()


def _overlapping(genes: list[Gene]) -> set[str]:
    """Name the genes that overlap another by a whole word or more.

    Jumping over one of these could miss words of the gene it overlaps.
    """
    found: set[str] = set()
    ordered = sorted(genes, key=lambda g: g.start)
    for n, a in enumerate(ordered):
        for b in ordered[n + 1 :]:
            if a.end - b.start < WORD:
                break
            if min(a.end, b.end) - b.start >= WORD:
                found |= {a.name, b.name}
    return found


def word_spots(dna: str, repeats: frozenset[int] = frozenset()) -> list[int]:
    """Where to take words from a gene: every STEP letters and the very end, minus repeats."""
    last = len(dna) - WORD
    return [i for i in [*range(0, last, STEP), last] if i >= 0 and i not in repeats]


def _split_copies(pairs: list[tuple[int, int]]) -> list[list[tuple[int, int]]]:
    """Group matches into copies. Going back to an earlier part of the gene starts a new copy."""
    groups: list[list[tuple[int, int]]] = []
    for pos, i in sorted(pairs):
        last = groups[-1][-1] if groups else None
        if last and i > last[1] and pos - last[0] < SAME_COPY:
            groups[-1].append((pos, i))
        else:
            groups.append([(pos, i)])
    return groups


def _read_protein(dna: str, start: int, limit: int) -> str:
    """Translate from a start position up to and including the first stop codon."""
    protein = translate(dna[start : start + limit * 3])
    stop = protein.find("*")
    return protein[: stop + 1] if stop >= 0 else protein


def _join_spot(gene: str, dna: str, before: int, after: int) -> int:
    """Find where in the gene the first offset stops fitting and the second takes over.

    Tries every spot and keeps the one that leaves the fewest letters unexplained.
    """

    def wrong(offset: int) -> list[bool]:
        padded = dna[max(offset, 0) : offset + len(gene)].ljust(len(gene))
        return [a != b for a, b in zip(gene, padded, strict=False)]

    left, right = wrong(before), wrong(after)
    cost = best = sum(right)  # joining at the very start: everything uses the second offset
    spot = 0
    for i in range(len(gene)):
        cost += left[i] - right[i]
        if cost < best:
            best, spot = cost, i + 1
    return spot


def _describe_shift(
    gene: str, dna: str, before: int, after: int, elements: dict[str, list[str]]
) -> str:
    """Describe DNA added or removed partway through a gene."""
    size, spot = after - before, _join_spot(gene, dna, before, after)
    codon = spot // 3 + 1
    if size < 0:
        return f"{-size:,} bp removed near codon {codon}"
    piece = dna[spot + before : spot + after]
    if size > 500:
        name, score = max(
            ((n, similarity(piece, copies)) for n, copies in elements.items()),
            key=lambda pair: pair[1],
            default=("", 0.0),
        )
        if score > 0.8:
            return f"{name} inserted near codon {codon} ({size:,} bp)"
        return f"{size:,} bp of DNA not found in MG1655's mobile elements added near codon {codon}"
    return f"{size:,} bp added near codon {codon}"


def describe_copy(
    gene: Gene, copy: Copy, strands: Strands, elements: dict[str, list[str]]
) -> tuple[str, str]:
    """Compare one copy with the reference. Returns (kind, description).

    kind is "same", "silent", "altered", "broken" or "unclear".
    """
    dna, ref = strands[copy.place], gene.dna
    first, last = copy.offsets[0], copy.offsets[-1]
    if len(copy.offsets) == 1 and dna[max(first, 0) : first + len(ref)] == ref:
        return "same", ""
    if first < 0 or last + len(ref) > len(dna):
        return "unclear", "runs off the end of a contig"
    here = dna[first : last + len(ref)]
    if "N" in here:
        return "unclear", "has unreadable bases"

    shifts = [_describe_shift(ref, dna, a, b, elements) for a, b in pairwise(copy.offsets)]
    if _differences(ref[:WORD], here[:WORD]) > 5:
        return "broken", "; ".join(["the start of the gene is missing or replaced", *shifts])
    if ref[:3] in STARTS and here[:3] not in STARTS:
        return "broken", "; ".join([f"start codon lost ({ref[:3]} to {here[:3]})", *shifts])
    if _differences(ref[-WORD:], here[-WORD:]) > 5:
        shifts.append("the end of the gene is missing or replaced")

    # Every start codon is read as M, whichever of the three it is.
    old = "M" + translate(ref)[1:]
    # Room to read past the old end, in case the stop codon was lost.
    new = "M" + _read_protein(dna, first, len(old) + 400)[1:]
    if "*" in old[:-1]:  # genes that read through a stop, such as fdnG
        new = "M" + translate(dna[first : first + len(ref)])[1:]
    if new == old:
        return "silent", ""
    size, full = len(new.rstrip("*")), len(old.rstrip("*"))
    if len(new) == len(old):
        swaps = [f"{a}{n}{b}" for n, (a, b) in enumerate(zip(old, new, strict=True), 1) if a != b]
        if len(swaps) <= 10:
            return "altered", ", ".join(swaps)
        return "altered", "; ".join([*shifts, f"{len(swaps)} amino acids differ"])
    if not shifts and size < full and old.startswith(new[:-1]):
        shifts = [f"stop codon at {old[size]}{size + 1}"]
    if size < full * 0.9 and new[-10:] == old[-10:]:  # a piece is missing, but the end is intact
        made = f"protein is {size:,} amino acids, normally {full:,}"
        return "broken", "; ".join([*shifts, made])
    if size < full * 0.9 or not new.endswith("*"):
        made = f"protein ends after {size:,} of {full:,} amino acids"
        return "broken", "; ".join([*shifts, made])
    return "altered", "; ".join([*shifts, f"protein is {size:,} amino acids, normally {full:,}"])


def _differences(a: str, b: str) -> int:
    """Count the positions where two pieces of DNA differ."""
    return sum(x != y for x, y in zip(a, b, strict=False)) + abs(len(a) - len(b))


def _gap(left: Copy, right: Copy, left_gene: Gene, right_gene: Gene, length: int) -> int | None:
    """Return the distance between two found genes in the assembly, or None if on other contigs.

    It never measures around the ends of a contig. The chromosome is a circle, but a file
    that stops early looks the same as one cut open at a deletion, so we can't tell.
    """
    if left.place[0] != right.place[0]:
        return None

    def span(copy: Copy, gene: Gene) -> tuple[int, int]:
        a, b = copy.offsets[0], copy.offsets[-1] + len(gene.dna)
        return (a, b) if copy.place[1] == "+" else (length - b, length - a)

    (a1, a2), (b1, b2) = span(left, left_gene), span(right, right_gene)
    return max(a1, b1) - min(a2, b2)


def _describe_lost(
    run: list[int], genes: list[Gene], copies: dict[str, list[Copy]], strands: Strands
) -> str:
    """Say whether a run of missing genes is really deleted, or just not in the assembly."""
    # The nearest neighbours may be damaged or moved too, so look a few genes further out.
    length = max(g.end for g in genes)  # near enough: the last gene ends close to the end
    outward = sorted(((n, m) for n in range(1, LOOK) for m in range(1, LOOK)), key=sum)
    for back, ahead in outward:
        left, right = genes[run[0] - back], genes[(run[-1] + ahead) % len(genes)]
        a, b = copies.get(left.name, []), copies.get(right.name, [])
        if len(a) != 1 or len(b) != 1:
            continue
        gap = _gap(a[0], b[0], left, right, len(strands[a[0].place]))
        normal = right.start - left.end
        if right.start < left.start:  # past the reference's last gene, and on from its first
            normal += length
        if normal > length / 2:  # on a circle, the short way round would be the other side
            continue
        if gap is not None and gap < normal:
            size = f"about {(normal - gap) / 1000:,.1f} kb shorter"
            return f"deleted: the stretch from {left.name} to {right.name} is {size}"
    return "not found: deleted, or missing from the assembly"


def survey(
    genes: list[Gene],
    elements: dict[str, list[str]],
    contigs: dict[str, str],
    rna_genes: list[RnaGene] | None = None,
) -> Survey:
    """Compare every gene with the reference, and list what changed."""
    strands: Strands = {}
    for name, dna in contigs.items():
        strands[name, "+"], strands[name, "-"] = dna, reverse_complement(dna)
    copies, repeats = locate(genes, strands)
    usable = [g for g in genes if g.name not in repeats]
    result = Survey(
        problem="",
        warning="",
        surveyed=len(usable),
        identical=0,
        silent=0,
        skipped=len(repeats),
        changes=[],
        unchanged=dict.fromkeys(sorted(repeats), "skipped"),
        rna_surveyed=0,
        rna_identical=0,
        rna_unplaced=0,
    )
    if sum(g.name in copies for g in usable) < WHOLE_GENOME * len(usable):
        result["problem"] = (
            "This isn't a whole E. coli K-12 genome, so other genes weren't checked."
        )
        return result

    lost = [n for n, g in enumerate(usable) if g.name not in copies]
    for _, group in groupby(enumerate(lost), key=lambda pair: pair[1] - pair[0]):
        run = [n for _, n in group]
        result["changes"].append(
            Change(
                genes=[usable[n].name for n in run],
                kind="lost",
                what=_describe_lost(run, usable, copies, strands),
                product=usable[run[0]].product if len(run) == 1 else "",
            )
        )
    for gene in usable:
        found = [describe_copy(gene, c, strands, elements) for c in copies.get(gene.name, [])]
        if not found:
            continue
        kinds = {kind for kind, _ in found}
        if "same" in kinds:  # a good copy is there; extra scraps don't matter
            result["identical"] += 1
            result["unchanged"][gene.name] = "identical"
        elif "silent" in kinds:
            result["silent"] += 1
            result["unchanged"][gene.name] = "silent"
        else:
            kind, what = found[0] if len(found) == 1 else _several(found)
            result["changes"].append(
                Change(genes=[gene.name], kind=kind, what=what, product=gene.product)
            )
    _survey_rna(rna_genes or [], strands, result)
    if result["identical"] < MOSTLY_SAME * len(usable):
        result["warning"] = "Many genes differ from K-12 MG1655. Is this strain really K-12?"
    return result


def _survey_rna(genes: list[RnaGene], strands: Strands, result: Survey) -> None:
    """Add every RNA gene to the result. A gene we can't place isn't listed as a change."""
    result["rna_surveyed"] = len(genes)
    products = {g.name: g.product for g in genes}
    for name, reading in read_rna_genes(genes, strands).items():
        if reading.state == "identical":
            result["rna_identical"] += 1
            result["unchanged"][name] = "identical"
        elif reading.state == "unplaced":
            result["rna_unplaced"] += 1
            result["unchanged"][name] = "unplaced"
        else:
            kind = "rna" if reading.state == "altered" else "unclear"
            result["changes"].append(
                Change(genes=[name], kind=kind, what=reading.what, product=products[name])
            )


def _several(found: list[tuple[str, str]]) -> tuple[str, str]:
    """Describe a gene found in more than one place, none of them a good copy."""
    if all(kind == "broken" for kind, _ in found):
        return "broken", f"split into {len(found)} separate pieces"
    return "unclear", f"found in {len(found)} places: " + " / ".join(what for _, what in found)
