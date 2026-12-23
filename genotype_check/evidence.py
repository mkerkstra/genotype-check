"""Find each gene in the assembly and say what is there, with no guessing.

How it works: cut the reference gene into overlapping 21-letter words and look
for them in the assembly. For each match, work out the OFFSET: position in the
assembly minus position in the gene. Matches with the same offset line up with
no gap. If the offset jumps partway through a gene, DNA was added or removed.
"""

from collections import defaultdict
from dataclasses import dataclass
from enum import StrEnum
from itertools import pairwise

from .alleles import Allele
from .sequences import FLANK, Flanks, reverse_complement, translate

WORD = 21  # long enough that a chance match in a bacterial genome is very unlikely
MIN_RUN = 10  # a line-up needs this many matching words in a row: short pieces turn up by chance
JOIN = 15  # how many letters to read on each side of the join in a deletion
NEAR = 120  # how close matches must be to both sides of a site to trust it
SAME_COPY = 12_000  # pieces of one gene can be this far apart if something jumped into it
GAP = "N" * 10  # assemblers write a row of Ns where they don't know how much DNA is missing

# Names for the nested data below, so the function signatures stay readable.
type Place = tuple[str, str]  # (contig name, "+" or "-" strand)
type Strands = dict[Place, str]  # the DNA of each strand
type GeneMatches = dict[Place, dict[int, list[int]]]  # place -> offset -> positions in the gene


class Status(StrEnum):
    """The only three answers the evidence can give."""

    PRESENT = "present"
    ABSENT = "absent"
    CANT_TELL = "can't tell"


@dataclass(frozen=True)
class Evidence:
    """What the assembly shows for one allele, and why we think so."""

    status: Status
    reason: str


def find_genes(
    contigs: dict[str, str], genes: dict[str, str]
) -> tuple[Strands, dict[str, GeneMatches]]:
    """Scan both strands of the assembly once, for every gene.

    It only looks up every 10th word (MIN_RUN) of the assembly. A line-up worth keeping
    has at least 10 matching words in a row, so one of them is always looked up. That
    gives the offset, and then the whole gene is compared at that offset.

    Returns (strands, matches):
      strands: {(contig, "+" or "-"): DNA}
      matches: {gene: {(contig, strand): {offset: sorted positions in the gene}}}
    """
    words: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for gene, dna in genes.items():
        for i in range(len(dna) - WORD + 1):
            words[dna[i : i + WORD]].append((gene, i))
    strands: Strands = {}
    for name, dna in contigs.items():
        strands[name, "+"], strands[name, "-"] = dna, reverse_complement(dna)
    matches: dict[str, GeneMatches] = {g: {} for g in genes}
    for where, dna in strands.items():
        found: dict[tuple[str, int], None] = {}  # a dict, because a set forgets the order
        for pos in range(0, len(dna) - WORD + 1, MIN_RUN):
            for gene, i in words.get(dna[pos : pos + WORD], ()):
                found[gene, pos - i] = None
        for gene, offset in found:
            hits = _matching_words(genes[gene], dna, offset)
            if _has_long_run(hits):
                matches[gene].setdefault(where, {})[offset] = hits
    return strands, matches


def _matching_words(gene: str, dna: str, offset: int) -> list[int]:
    """List the positions in the gene whose word is the same in the assembly at this offset."""
    first = max(0, -offset)  # the gene may start before the contig does
    return [
        i
        for i in range(first, len(gene) - WORD + 1)
        if gene[i : i + WORD] == dna[i + offset : i + offset + WORD]
    ]


def _has_long_run(hits: list[int]) -> bool:
    """Say whether at least MIN_RUN of these sorted positions follow each other without a gap."""
    return any(b - a == MIN_RUN - 1 for a, b in zip(hits, hits[MIN_RUN - 1 :], strict=False))


def _touching(
    offsets: dict[int, list[int]], left_end: int, right_start: int
) -> tuple[list[int], list[int]]:
    """List the offsets with a match just left of a site, and just right of it."""
    left = [
        o
        for o, hits in offsets.items()
        if any(left_end - NEAR <= i + WORD <= left_end for i in hits)
    ]
    right = [
        o
        for o, hits in offsets.items()
        if any(right_start <= i <= right_start + NEAR for i in hits)
    ]
    return left, right


def check_substitution(allele: Allele, strands: Strands, gene_matches: GeneMatches) -> Evidence:
    """Read the codon the allele changes, and compare it with the mutant."""
    start = (allele.codon - 1) * 3
    seen = set()
    for where, offsets in gene_matches.items():
        left, right = _touching(offsets, start, start + 3)
        for offset in set(left) & set(right):  # lined up on both sides
            seen.add(translate(strands[where][start + offset : start + offset + 3]))
    if not seen:
        return Evidence(
            Status.CANT_TELL,
            f"{allele.gene} codon {allele.codon} isn't cleanly covered by the assembly",
        )
    if len(seen) > 1:
        return Evidence(
            Status.CANT_TELL,
            f"copies of {allele.gene} disagree at codon {allele.codon}: {', '.join(sorted(seen))}",
        )
    aa = seen.pop()
    shown = "a stop" if aa == "*" else aa
    if aa == "?":
        return Evidence(
            Status.CANT_TELL, f"{allele.gene} codon {allele.codon} has unreadable bases"
        )
    if aa == allele.alt_aa:
        return Evidence(
            Status.PRESENT,
            f"{allele.gene} codon {allele.codon} is {shown}, the {allele.name} change",
        )
    if aa == allele.ref_aa:
        return Evidence(
            Status.ABSENT, f"{allele.gene} codon {allele.codon} is {aa}, same as the reference"
        )
    return Evidence(
        Status.ABSENT,
        f"{allele.gene} codon {allele.codon} is {shown}: changed, but not the {allele.name} change",
    )


def similarity(piece: str, copies: list[str]) -> float:
    """Share of the inserted DNA's words that also occur in a known element (0 to 1)."""
    known = {
        c[i : i + WORD]
        for copy in copies
        for c in (copy, reverse_complement(copy))
        for i in range(len(c) - WORD + 1)
    }
    words = [piece[i : i + WORD] for i in range(len(piece) - WORD + 1)]
    return sum(w in known for w in words) / len(words) if words else 0


def _sides_of_insertions(left: set[int], right: set[int]) -> list[tuple[int, int]]:
    """Pair up the two sides of each interrupted copy of a gene.

    Extra DNA pushes the right side further along, so a left side belongs with the next
    right side after it. If another left side comes first, that one is the closer match.
    """
    pairs = []
    for a in left:
        b = min((r for r in right if a < r < a + SAME_COPY), default=None)
        if b is not None and a == max(o for o in left if o < b):
            pairs.append((a, b))
    return pairs


def check_insertion(
    allele: Allele, strands: Strands, gene_matches: GeneMatches, copies: list[str]
) -> Evidence:
    """Look for extra DNA at the expected spot, and check it is the right element."""
    site = allele.codon * 3
    slack = 15  # insertions copy a few bases at the join, which blurs the exact spot
    full = max(map(len, copies))
    spot = f"{allele.gene} codon {allele.codon}"
    found = []
    for where, offsets in gene_matches.items():
        dna = strands[where]
        before, after = _touching(offsets, site, site)
        straight = set(before) & set(after)  # the same offset on both sides: nothing inserted
        for offset in straight:
            if "N" in dna[site - slack + offset : site + slack + offset]:
                found.append(Evidence(Status.CANT_TELL, f"{spot} has unreadable bases around it"))
            else:
                what = f"{allele.gene} runs straight through codon {allele.codon}, nothing inserted"
                found.append(Evidence(Status.ABSENT, what))
        left, right = _touching(offsets, site + slack, site - slack)
        for a, b in _sides_of_insertions(set(left) - straight, set(right) - straight):
            piece = dna[site + a : site + b]
            if similarity(piece, copies) > 0.8 and 0.9 * full < len(piece) < 1.1 * full:
                what = f"{len(piece)} bp inserted after {spot}, and it matches {allele.element}"
                found.append(Evidence(Status.PRESENT, what))
            elif "N" in piece:
                what = f"there's extra DNA near {spot}, but some of it is unreadable"
                found.append(Evidence(Status.CANT_TELL, what))
            else:
                what = f"{len(piece)} bp inserted near {spot}, but it isn't a full {allele.element}"
                found.append(Evidence(Status.ABSENT, what))
    if not found:
        return Evidence(
            Status.CANT_TELL,
            f"{allele.gene} isn't continuous around codon {allele.codon}. An insertion "
            "can cause this by splitting the gene across contigs",
        )
    return _agree(found, f"{allele.gene} around codon {allele.codon}") or found[0]


def _agree(found: list[Evidence], place: str) -> Evidence | None:
    """Return the answer if every copy gives the same one, or None if there were no copies."""
    if len({e.status for e in found}) > 1:
        return Evidence(Status.CANT_TELL, f"copies of {place} disagree")
    return found[0] if found else None


def _sides_of_copies(left: list[int], right: list[int]) -> list[tuple[int, int]]:
    """Pair up the two sides of each copy of a gene: the ones closest to each other."""
    pairs = []
    for a in left:
        b = min(right, key=lambda o: abs(o - a), default=None)
        if b is not None and a == min(left, key=lambda o: abs(o - b)):
            pairs.append((a, b))
    return pairs


def check_deletion(
    allele: Allele, gene: str, strands: Strands, gene_matches: GeneMatches
) -> Evidence:
    """Look for a gene that skips straight from one codon to a later one.

    The size alone isn't enough: 93 bp could be gone from a little further along. So the
    protein across the join must be the one we expect. We compare protein, not DNA, because
    the cut can fall inside a codon: M15 really turns codon 11 from GTT to GTG, both V.
    """
    left_end, right_start = allele.codon * 3, (allele.end_codon - 1) * 3
    expected = translate(gene[left_end - JOIN : left_end] + gene[right_start : right_start + JOIN])
    found = []
    for where, offsets in gene_matches.items():
        dna = strands[where]
        for a, b in _sides_of_copies(*_touching(offsets, left_end, right_start)):
            gone = a - b  # removed DNA brings the right side closer
            spot = left_end + a
            across = translate(dna[spot - JOIN : spot + JOIN])
            if GAP in dna[spot - NEAR : right_start + b + NEAR]:
                what = f"{allele.gene} has a gap of unreadable bases there"
                found.append(Evidence(Status.CANT_TELL, what))
            elif gone == allele.size_bp and across != expected:
                what = f"{gone} bp of {allele.gene} are gone, but the join isn't quite the one "
                found.append(Evidence(Status.CANT_TELL, f"{what}we expect"))
            elif gone == allele.size_bp:
                what = f"{gone} bp of {allele.gene} are gone, joining codon {allele.codon} "
                found.append(Evidence(Status.PRESENT, f"{what}to {allele.end_codon}"))
            elif gone == 0:
                what = f"{allele.gene} still has codons {allele.codon + 1} to "
                found.append(Evidence(Status.ABSENT, f"{what}{allele.end_codon - 1}"))
            else:
                word = "gone" if gone > 0 else "added"
                what = f"{abs(gone):,} bp {word} there, not {allele.size_bp} bp gone"
                found.append(Evidence(Status.ABSENT, f"{allele.gene} has {what}"))
    return _agree(found, allele.gene) or Evidence(
        Status.CANT_TELL,
        f"{allele.gene} isn't cleanly covered around codons {allele.codon} to {allele.end_codon}",
    )


def check_region(
    allele: Allele, flanks: Flanks, strands: Strands, flank_matches: GeneMatches
) -> Evidence:
    """Measure how far apart the two sides of a region are, and so how much is gone.

    This needs both sides on one contig. Genes from the region may still turn up
    elsewhere: in NEB 5-alpha, a prophage brought some of them back.
    """
    region = f"{allele.gene} to {allele.end_gene}"
    slack = allele.size_bp // 100  # papers round, and mobile elements come and go
    found = []
    for where, offsets in flank_matches.items():
        left, right = _touching(offsets, FLANK, FLANK)
        for a in left:
            for b in right:
                gone = flanks.apart - (b - a)
                if b < a:  # the sides are in the wrong order, so this pair says nothing
                    continue
                if GAP in strands[where][FLANK + a : FLANK + b]:
                    what = f"there's a gap of unknown size between the two sides of {region}"
                    found.append(Evidence(Status.CANT_TELL, what))
                elif abs(gone - allele.size_bp) <= slack:
                    found.append(Evidence(Status.PRESENT, f"{gone:,} bp are gone from {region}"))
                elif abs(gone) <= slack:
                    found.append(Evidence(Status.ABSENT, f"nothing big is gone from {region}"))
                else:
                    word = "gone from" if gone > 0 else "added to"
                    what = f"{abs(gone):,} bp are {word} {region}, not {allele.size_bp:,} bp gone"
                    found.append(Evidence(Status.ABSENT, what))
    return _agree(found, region) or Evidence(
        Status.CANT_TELL, f"the two sides of {region} aren't both on one contig"
    )


def check_allele(
    allele: Allele,
    strands: Strands,
    matches: dict[str, GeneMatches],
    elements: dict[str, list[str]],
    flanks: dict[str, Flanks],
    genes: dict[str, str],
) -> Evidence:
    """Pick the right check for this kind of allele."""
    if allele.kind == "region deletion":
        return check_region(allele, flanks[allele.name], strands, matches[allele.name])
    gene_matches = matches[allele.gene]
    if allele.kind == "unknown":
        return Evidence(
            Status.CANT_TELL,
            "no person has confirmed a source for the exact change yet",
        )
    if not gene_matches:
        return Evidence(
            Status.CANT_TELL, f"{allele.gene} wasn't found: deleted, or missing from the assembly"
        )
    if allele.kind == "substitution":
        return check_substitution(allele, strands, gene_matches)
    if allele.kind == "deletion":
        return check_deletion(allele, genes[allele.gene], strands, gene_matches)
    return check_insertion(allele, strands, gene_matches, elements[allele.element])


def protein_changes(ref_dna: str, strands: Strands, gene_matches: GeneMatches) -> list[str]:
    """Describe every protein difference from the reference in one gene.

    Returns a list like ["G161D"]. This is what catches mutations that are not
    in the table. Changes that leave the protein the same are not listed. If DNA was
    added or removed, amino acids are only compared when the reading frame is kept.
    """
    notes = []
    for where, offsets in gene_matches.items():
        dna = strands[where]
        runs = sorted(offsets, key=lambda o: min(offsets[o]))
        in_frame = all((offset - runs[0]) % 3 == 0 for offset in runs)
        for offset in runs:
            first = -(-min(offsets[offset]) // 3)  # first whole codon covered
            last = (max(offsets[offset]) + WORD) // 3  # one past the last
            old = translate(ref_dna[first * 3 : last * 3])
            new = translate(dna[first * 3 + offset : last * 3 + offset])
            if in_frame:
                notes += [
                    f"{a}{first + n + 1}{b}"
                    for n, (a, b) in enumerate(zip(old, new, strict=False))
                    if a != b
                ]
        for a, b in pairwise(runs):
            size, codon = b - a, max(offsets[a]) // 3 + WORD // 3
            notes.append(f"{abs(size)} bp {'added' if size > 0 else 'removed'} near codon {codon}")
    covered = {i for offsets in gene_matches.values() for hits in offsets.values() for i in hits}
    if not covered:
        return ["not found in the assembly"]
    if min(covered) > 0 or max(covered) < len(ref_dna) - WORD:
        notes.append("one end is missing or changed")
    if len(gene_matches) > 1:
        notes.append("found in more than one place, or split across contigs")
    return notes
