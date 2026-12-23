"""RNA genes on a made-up chromosome, including two that are identical twins."""

import pytest

from genotype_check.alleles import read_row
from genotype_check.evidence import Status
from genotype_check.rna import ANCHOR, RnaGene, check_rna, check_rna_row, read_rna_genes
from genotype_check.sequences import reverse_complement
from tests.fake_genome import random_dna

TWIN, SINGLE = random_dna(34) + "GC" + random_dna(39), random_dna(200)
GAPS = [random_dna(300) for _ in range(4)]
WHOLE = GAPS[0] + TWIN + GAPS[1] + TWIN + GAPS[2] + SINGLE + GAPS[3]


def _gene(name: str, start: int, size: int) -> RnaGene:
    """Take a gene with 200 letters each side, and two anchors on each side."""
    left, right = (200 - ANCHOR, 200 - 2 * ANCHOR), (200 + size, 200 + size + ANCHOR)
    dna = WHOLE[start - 200 : start + size + 200]
    return RnaGene(name, "made-up RNA", dna, 200, 200 + size, left, right)


GENES = [_gene("glnX", 300, 75), _gene("glnV", 675, 75), _gene("ffs", 1050, 200)]
CELLS = {
    **dict.fromkeys(["other_names", "element", "end_codon", "end_gene", "size_bp"], ""),
    **dict.fromkeys(["effect", "source", "source_url"], ""),
    "allele": "glnV44",
    "gene": "glnV",
    "kind": "RNA substitution",
    "ref_aa": "G",
    "codon": "35",
    "alt_aa": "A",
}
ROW = read_row(CELLS)


def strands(*contigs: str) -> dict[tuple[str, str], str]:
    both = {(f"c{n}", "+"): dna for n, dna in enumerate(contigs)}
    return both | {(name, "-"): reverse_complement(dna) for (name, _), dna in both.items()}


def change(at: int, new: str, removed: int = 1) -> str:
    return WHOLE[:at] + new + WHOLE[at + removed :]


def states(*contigs: str) -> dict[str, str]:
    return {name: r.state for name, r in read_rna_genes(GENES, strands(*contigs)).items()}


@pytest.mark.parametrize("flip", [False, True], ids=["forward", "reversed"])
def test_a_change_is_put_in_the_right_twin(flip: bool) -> None:
    mutant = change(300 + 34, "A")
    found = read_rna_genes(GENES, strands(reverse_complement(mutant) if flip else mutant))
    assert found["glnX"].what == "letter 35 is A, normally G"
    assert found["glnV"].state == found["ffs"].state == "identical"


def test_reference_has_no_rna_changes() -> None:
    assert set(states(WHOLE).values()) == {"identical"}


def test_a_changed_anchor_is_replaced_by_the_next_one() -> None:
    assert states(change(290, "A" if WHOLE[290] != "A" else "C"))["glnX"] == "identical"


def test_dna_added_beside_a_gene_is_not_a_change_in_it() -> None:
    assert states(change(300 + 75 + 5, random_dna(50), 0))["glnX"] == "identical"


def test_dna_missing_from_a_gene_is_a_change() -> None:
    found = read_rna_genes(GENES, strands(change(1100, "", 20)))["ffs"]
    assert (found.state, found.what) == ("altered", "20 bp removed in or near it")


@pytest.mark.parametrize(
    ("contigs", "state"),
    [
        ([change(300 + 30, "N" * 10, 10)], "unclear"),
        ([change(300 + 30, "N" * 25, 10)], "unclear"),
        ([WHOLE[:330], WHOLE[330:]], "unplaced"),
        ([WHOLE[600:]], "unplaced"),
    ],
    ids=["unreadable", "gap of another size", "contig break", "missing"],
)
def test_unclear_evidence_is_never_a_change(contigs: list[str], state: str) -> None:
    assert states(*contigs)["glnX"] == state


def test_the_named_change_counts_in_either_twin() -> None:
    for start in (300, 675):
        assert check_rna(ROW, GENES, strands(change(start + 34, "A"))).status == Status.PRESENT
    assert check_rna(ROW, GENES, strands(WHOLE)).status == Status.ABSENT
    assert check_rna(ROW, GENES, strands(change(334, "C"))).status == Status.ABSENT


def test_a_twin_we_cannot_read_is_cant_tell() -> None:
    """The other twin is normal, but the change could be in this one."""
    assert check_rna(ROW, GENES, strands(WHOLE[600:])).status == Status.CANT_TELL
    assert check_rna(ROW, GENES, strands(change(330, "N" * 9, 9))).status == Status.CANT_TELL


@pytest.mark.parametrize("wrong", [{"codon": "36"}, {"codon": "0"}, {"gene": "x"}, {"alt_aa": "K"}])
def test_an_rna_row_that_does_not_fit_is_refused(wrong: dict[str, str]) -> None:
    with pytest.raises(ValueError, match="reference"):
        check_rna_row(read_row({**CELLS, **wrong}), GENES)
