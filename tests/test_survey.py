"""Survey a made-up chromosome of 40 genes where we choose every change."""

import random
from dataclasses import replace

import pytest

from genotype_check.report import match_label_genes
from genotype_check.sequences import CODONS, reverse_complement, translate
from genotype_check.survey import Change, Gene, Survey, survey

_RANDOM = random.Random(7)
SENSE = [c for c, aa in CODONS.items() if aa != "*"]


def dna(length: int) -> str:
    return "".join(_RANDOM.choices("ACGT", k=length))


SEQS = ["ATG" + "".join(_RANDOM.choices(SENSE, k=298)) + "TAA" for _ in range(40)]
SPACERS = [dna(200) for _ in range(41)]
NAMES = [f"gen{chr(65 + n % 26)}{n}" for n in range(40)]
GENES = [
    Gene(name, 200 + n * 1100, 1100 + n * 1100, "made-up protein", frozenset(), seq)
    for n, (name, seq) in enumerate(zip(NAMES, SEQS, strict=True))
]
IS_X = dna(1300)
ELEMENTS = {"IS2": [IS_X]}
TARGET = SEQS[20]


def chromosome(changed: dict[int, str] | None = None) -> str:
    """Join the genes, swapping in changed versions. Every third gene is on the other strand."""
    seqs = [(changed or {}).get(n, s) for n, s in enumerate(SEQS)]
    seqs = [reverse_complement(s) if n % 3 == 0 else s for n, s in enumerate(seqs)]
    return SPACERS[0] + "".join(s + gap for s, gap in zip(seqs, SPACERS[1:], strict=True))


def look(*contigs: str) -> Survey:
    return survey(GENES, ELEMENTS, {f"c{n}": c for n, c in enumerate(contigs)})


def only_change(result: Survey) -> Change:
    assert len(result["changes"]) == 1, result["changes"]
    return result["changes"][0]


def codon(n: int, new: str) -> str:
    """TARGET with codon n replaced."""
    return TARGET[: (n - 1) * 3] + new + TARGET[n * 3 :]


def at(position: int, new: str, removed: int = 0) -> str:
    """TARGET with DNA put in, taken out, or both."""
    return TARGET[:position] + new + TARGET[position + removed :]


@pytest.mark.parametrize("flip", [False, True], ids=["forward", "reversed"])
def test_reference_has_no_changes(flip: bool) -> None:
    whole = chromosome()
    result = look(reverse_complement(whole) if flip else whole)
    assert result["changes"] == []
    assert result["identical"] == result["surveyed"] == 40


OLD_AA = translate(TARGET)[99]
NEW_CODON = "TGG" if OLD_AA != "W" else "GCT"


@pytest.mark.parametrize(
    ("seq", "kind", "words"),
    [
        pytest.param(codon(100, NEW_CODON), "altered", f"{OLD_AA}100", id="one amino acid"),
        pytest.param(codon(100, "TAA"), "broken", "ends after 99 of 299", id="early stop"),
        pytest.param(codon(295, "TAA"), "altered", "normally 299", id="stop near the end"),
        pytest.param(codon(1, "ATA"), "broken", "start codon lost", id="start codon lost"),
        pytest.param(at(300, "", 1), "broken", "1 bp removed", id="frameshift"),
        pytest.param(at(300, "", 90), "broken", "protein is 269", id="in-frame deletion"),
        pytest.param(at(300, IS_X), "broken", "IS2 inserted", id="known element"),
        pytest.param(at(300, reverse_complement(IS_X)), "broken", "IS2 ins", id="element flipped"),
        pytest.param(at(300, dna(1300)), "broken", "not found in MG1655", id="unknown DNA"),
        pytest.param(at(300, "NNN", 3), "unclear", "unreadable", id="unreadable bases"),
        pytest.param(dna(450) + TARGET[450:], "broken", "start of the gene", id="start replaced"),
        pytest.param(TARGET[:450] + dna(450), "broken", "end of the gene", id="end replaced"),
    ],
)
def test_change_is_described(seq: str, kind: str, words: str) -> None:
    change = only_change(look(chromosome({20: seq})))
    assert change["genes"] == [NAMES[20]]
    assert change["kind"] == kind
    assert words in change["what"]


def test_silent_change_is_counted_not_listed() -> None:
    old = TARGET[297:300]
    same = [c for c, aa in CODONS.items() if aa == CODONS[old] and c != old]
    assert same, "pick another seed: this codon has no synonym"
    result = look(chromosome({20: codon(100, same[0])}))
    assert result["changes"] == []
    assert result["silent"] == 1


def test_deleted_run_is_one_line() -> None:
    whole = chromosome()
    start, end = 200 + 10 * 1100 - 50, 200 + 15 * 1100 - 50
    change = only_change(look(whole[:start] + whole[end:]))
    assert change["genes"] == NAMES[10:15]
    assert change["what"].startswith("deleted")


@pytest.mark.parametrize("lost", [[0, 1], [38, 39], [0]], ids=["start", "end", "one gene"])
def test_deletion_where_the_reference_starts(lost: list[int]) -> None:
    """The chromosome is a circle, so the genes beside a deletion can be the last and first."""
    whole = chromosome()
    kept = whole[whole.index(SPACERS[2]) :] if 0 in lost else whole[: whole.index(SPACERS[38])]
    if lost == [0]:
        kept = whole[whole.index(SPACERS[1]) :]
    middle = kept.index(SPACERS[20]) + 100
    change = only_change(look(kept[middle:] + kept[:middle]))
    assert change["genes"] == [NAMES[n] for n in lost]
    assert change["what"].startswith("deleted")
    # If the file itself starts or ends there, the rest may just be missing from it.
    assert only_change(look(kept))["what"].startswith("not found")


def test_missing_between_contigs_is_not_called_deleted() -> None:
    whole = chromosome()
    start, end = 200 + 10 * 1100 - 50, 200 + 15 * 1100 - 50
    change = only_change(look(whole[:start], whole[end:]))
    assert change["what"].startswith("not found")


def test_contig_break_in_a_gene_is_unclear() -> None:
    whole = chromosome()
    middle = 200 + 20 * 1100 + 450
    assert only_change(look(whole[:middle], whole[middle:]))["kind"] == "unclear"


def test_partial_or_foreign_genome_is_not_surveyed() -> None:
    assert look(chromosome()[:10_000])["problem"]
    assert look(dna(40_000))["problem"]


def test_label_name_points_to_its_gene_without_naming_the_allele() -> None:
    change = Change(genes=["fhuA"], kind="broken", what="IS2 inserted", product="")
    seen = Survey(
        problem="",
        warning="",
        surveyed=1,
        identical=0,
        silent=0,
        skipped=0,
        changes=[change],
        unchanged={},
        rna_surveyed=0,
        rna_identical=0,
        rna_unplaced=0,
    )
    found = match_label_genes(["fhuA2", "thi-1", "phoA", "fhuAB"], seen)
    assert [(g["name"], g["gene"]) for g in found] == [("fhuA2", "fhuA")]


def test_a_gene_inside_an_identical_gene_is_still_found() -> None:
    """locate jumps to the end of an identical gene, so it must not jump past this one."""
    big = GENES[20]
    inner = Gene("innX", big.start + 300, big.start + 600, "made-up", frozenset(), big.dna[300:600])
    # A real reference never uses a word it has twice, so big keeps only words outside inner.
    big = replace(big, repeats=frozenset(range(280, 600)))
    genes = [*GENES[:20], big, inner, *GENES[21:]]
    result = survey(genes, ELEMENTS, {"c0": chromosome()})
    assert result["changes"] == []
    assert result["unchanged"]["innX"] == "identical"


def test_every_gene_is_accounted_for() -> None:
    """Someone looking up a gene must get an answer, even if nothing happened to it."""
    result = look(chromosome({20: codon(100, "TAA")}))
    changed = {gene for c in result["changes"] for gene in c["genes"]}
    assert changed == {NAMES[20]}
    assert changed | result["unchanged"].keys() == set(NAMES)
    assert set(result["unchanged"].values()) == {"identical"}


def test_label_name_can_hold_more_than_one_gene() -> None:
    changes = [
        Change(genes=["argF", "betA"], kind="lost", what="deleted", product=""),
        Change(genes=["lacZ"], kind="altered", what="93 bp removed", product=""),
    ]
    seen = look(chromosome())
    seen["changes"] = changes
    found = match_label_genes(["Δ(argF-lacZ)U169", "Φ80Δ(lacZ)M15"], seen)
    assert [g["gene"] for g in found] == ["argF", "lacZ", "lacZ"]
