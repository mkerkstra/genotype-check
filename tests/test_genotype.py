"""Known-answer tests: we know what each genome contains, so we know the right report."""

import gzip
from collections.abc import Callable
from pathlib import Path

import pytest

from genotype_check.__main__ import ALL_GENES, ROOT, analyse, run, survey_genome
from genotype_check.evidence import find_genes
from genotype_check.report import Result, parse_label, write_report
from genotype_check.sequences import read_fasta, reverse_complement, translate
from tests.fake_genome import GENES, IS2, genbank, genome, insert, random_dna, swap

TABLE = ROOT / "tests" / "table.csv"  # a fixed copy, so approving a row breaks no test
SMALL_REFERENCE = ROOT / "reference" / "MG1655_genes.gb"
type Check = Callable[..., Result]


@pytest.fixture
def check(tmp_path: Path) -> Check:
    """Give each test a function that runs the real program on made-up contigs."""
    reference = tmp_path / "ref.gb"
    reference.write_text(genbank())

    def _check(*contigs: str, label: str | None = None, table: Path = TABLE) -> Result:
        fasta = tmp_path / "genome.fasta"
        fasta.write_text("".join(f">c{n}\n{dna}\n" for n, dna in enumerate(contigs)))
        return analyse(fasta, reference, table, label)

    return _check


def verdict(result: Result, name: str) -> str:
    return next(a["verdict"] for a in result["alleles"] if a["name"] == name)


def why(result: Result, name: str) -> str:
    return next(a["why"] for a in result["alleles"] if a["name"] == name)


def test_reference_against_itself_has_no_mutations(check: Check) -> None:
    result = check(genome())
    assert result["found"] == []
    assert result["changes"] == {gene: [] for gene in GENES}
    for name in ("recA1", "endA1", "gyrA96", "relA1"):
        assert verdict(result, name) == "not present"


@pytest.mark.parametrize("flip", [False, True], ids=["forward", "reversed"])
def test_finds_all_four_on_either_strand(check: Check, flip: bool) -> None:
    mutant = genome(
        recA=swap("recA", 161, "GAT"),
        endA=swap("endA", 208, "AAA"),
        gyrA=swap("gyrA", 87, "AAC"),
        relA=insert("relA", 85, IS2),
    )
    result = check(reverse_complement(mutant) if flip else mutant)
    assert result["found"] == ["endA1", "gyrA96", "recA1", "relA1"]


def test_other_change_at_the_same_codon_is_not_the_allele(check: Check) -> None:
    result = check(genome(gyrA=swap("gyrA", 87, "TAC")))
    assert verdict(result, "gyrA96") == "not present"
    assert result["changes"]["gyrA"] == ["D87Y"]


def test_new_mutation_is_reported_but_not_named(check: Check) -> None:
    old = translate(GENES["recA"])[199]
    codon, new = ("GCT", "A") if old == "W" else ("TGG", "W")
    result = check(genome(recA=swap("recA", 200, codon)))
    assert verdict(result, "recA1") == "not present"
    assert result["changes"]["recA"] == [f"{old}200{new}"]


@pytest.mark.parametrize("copied", [0, 3, 5, 9])
@pytest.mark.parametrize("piece", [IS2, reverse_complement(IS2)], ids=["forward", "reversed"])
def test_relA1_is_found_however_IS2_went_in(check: Check, copied: int, piece: str) -> None:
    result = check(genome(relA=insert("relA", 85, piece, copied)))
    assert verdict(result, "relA1") == "FOUND"


def test_wrong_insertion_is_not_relA1(check: Check) -> None:
    result = check(genome(relA=insert("relA", 85, random_dna(1331))))
    assert verdict(result, "relA1") == "not present"
    assert "isn't a full IS2" in why(result, "relA1")


def test_label_is_compared_with_the_genome(check: Check) -> None:
    result = check(genome(endA=swap("endA", 208, "AAA")), label="recA1 thi-1")
    assert verdict(result, "recA1") == "EXPECTED CHANGE NOT SEEN"
    assert verdict(result, "endA1") == "FOUND, NOT ON LABEL"
    assert result["not_checked"] == ["thi-1"]

    result = check(genome(recA=swap("recA", 161, "GAT")), label="recA1")
    assert verdict(result, "recA1") == "FOUND, ON LABEL"


# Missing evidence must never be reported as "not present". Each case hides gyrA codon 87.
FULL = genome()
SITE = FULL.index(GENES["gyrA"]) + 86 * 3


@pytest.mark.parametrize(
    "contigs",
    [
        pytest.param([FULL[:SITE] + "NNN" + FULL[SITE + 3 :]], id="unreadable bases"),
        pytest.param([FULL[:SITE], FULL[SITE:]], id="contig break"),
        pytest.param([FULL.replace(GENES["gyrA"], "")], id="gene missing"),
        pytest.param([FULL, swap("gyrA", 87, "AAC")], id="copies disagree"),
    ],
)
def test_missing_evidence_is_cant_tell(check: Check, contigs: list[str]) -> None:
    assert verdict(check(*contigs), "gyrA96") == "CAN'T TELL"


def test_insertion_split_across_contigs_is_cant_tell(check: Check) -> None:
    full = genome(relA=insert("relA", 85, IS2))
    middle = full.index(GENES["relA"][:255]) + 700
    assert verdict(check(full[:middle], full[middle:]), "relA1") == "CAN'T TELL"


RELA1 = insert("relA", 85, IS2)
GAP = random_dna(3000)
RELA_NORMAL = GENES["relA"]


@pytest.mark.parametrize("flip", [False, True], ids=["forward", "reversed"])
@pytest.mark.parametrize(
    ("extra", "expected"),
    [
        pytest.param(RELA1, "FOUND", id="two copies with IS2"),
        pytest.param(RELA_NORMAL, "CAN'T TELL", id="IS2 copy, then a normal one"),
    ],
)
def test_two_copies_on_one_contig(check: Check, flip: bool, extra: str, expected: str) -> None:
    both = genome(relA=RELA1) + GAP + extra
    assert verdict(check(reverse_complement(both) if flip else both), "relA1") == expected


@pytest.mark.parametrize(
    "gene",
    [
        pytest.param(insert("relA", 85, "N" * 1331), id="all of the extra DNA"),
        pytest.param(insert("relA", 85, IS2[:300] + "N" * 731 + IS2[1031:]), id="part of it"),
        pytest.param(insert("relA", 85, "N" * 100), id="a gap of unknown size"),
        pytest.param(RELA_NORMAL[:250] + "N" * 10 + RELA_NORMAL[260:], id="the spot itself"),
    ],
)
def test_unreadable_insertion_is_cant_tell(check: Check, gene: str) -> None:
    result = check(genome(relA=gene))
    assert verdict(result, "relA1") == "CAN'T TELL"
    assert "unreadable" in why(result, "relA1")


def test_an_amino_acid_change_beside_an_insertion_is_listed(check: Check) -> None:
    """Three extra letters keep the reading frame, so the rest of the protein is comparable."""
    gene = insert("relA", 85, "GGG", copied=0)
    at = 402 * 3  # codon 403 here, which is codon 402 of the normal gene
    old = translate(gene[at : at + 3])
    codon, new = ("GCT", "A") if old == "W" else ("TGG", "W")
    result = check(genome(relA=gene[:at] + codon + gene[at + 3 :]))
    assert f"{old}402{new}" in result["changes"]["relA"]


@pytest.mark.parametrize(
    ("checked", "expected"),
    [("AB", "CLAIMED, NOT FOUND"), ("", "EXPECTED CHANGE NOT SEEN")],
    ids=["a person checked the row", "nobody did"],
)
def test_the_label_is_only_called_wrong_if_we_trust_the_row(
    check: Check, tmp_path: Path, checked: str, expected: str
) -> None:
    table = tmp_path / "table.csv"
    rows = TABLE.read_text(encoding="utf-8").splitlines()
    table.write_text("\n".join([rows[0], rows[1] + checked]) + "\n", encoding="utf-8")
    assert verdict(check(genome(), label="recA1", table=table), "recA1") == expected


def test_a_report_without_the_survey_says_so(check: Check) -> None:
    """The web page can copy the report before the survey is done."""
    assert "Every other gene: NOT COMPARED" in write_report(check(genome()))


def test_hsdR17_is_always_cant_tell(check: Check) -> None:
    assert verdict(check(genome()), "hsdR17") == "CAN'T TELL"


@pytest.mark.parametrize("flip", [False, True], ids=["forward", "reversed"])
def test_short_chance_match_is_ignored(check: Check, flip: bool) -> None:
    # Real MG1655 has a 22-letter piece of hsdR elsewhere. That isn't a second copy.
    piece = GENES["hsdR"][747:769]
    stray = reverse_complement(piece) if flip else piece
    assert check(genome() + stray + random_dna(200))["changes"]["hsdR"] == []


def test_off_by_one_table_is_refused(check: Check, tmp_path: Path) -> None:
    assert translate(GENES["gyrA"])[87] != "D", "pick another seed: codon 88 must not be D"
    bad = tmp_path / "bad.csv"
    text = TABLE.read_text(encoding="utf-8")
    bad.write_text(text.replace("substitution,D,87,N", "substitution,D,88,N"), encoding="utf-8")
    with pytest.raises(ValueError, match="Check the numbering"):
        check(genome(), table=bad)


@pytest.mark.parametrize(
    ("text", "message"),
    [("@r1\nACGT\n+\nIIII\n", "raw reads"), (">p\nMKLEF\n", "aren't DNA"), ("", "no sequence")],
    ids=["raw reads", "protein", "empty"],
)
def test_wrong_files_are_refused(tmp_path: Path, text: str, message: str) -> None:
    path = tmp_path / "wrong.fasta"
    path.write_text(text)
    with pytest.raises(ValueError, match=message):
        read_fasta(path)


@pytest.mark.parametrize("before", range(10))
def test_a_short_matching_piece_is_found_wherever_it_starts(before: int) -> None:
    """The scan reads every 10th word, so a piece of 10 words must be caught at any position."""
    gene = random_dna(300)
    piece = "N" * before + gene[60:90] + "N" * 40
    _, matches = find_genes({"c": piece}, {"geneX": gene})
    assert matches["geneX"] == {("c", "+"): {before - 60: list(range(60, 70))}}
    _, matches = find_genes({"c": piece.replace(gene[60:90], gene[60:89])}, {"geneX": gene})
    assert matches["geneX"] == {}


def test_label_parsing() -> None:
    label = "F- Δ(argF-lac)169, hsdR17(rK- mK+) gyrA96(NalR)"
    assert parse_label(label) == ["F-", "Δ(argF-lac)169", "hsdR17", "gyrA96"]


# Real DNA from here on.


def test_real_neb_5_alpha_genes() -> None:
    """The supplier lists relA1, but this published genome carries the normal relA gene."""
    result = analyse(ROOT / "web" / "example.fasta", SMALL_REFERENCE, TABLE, "relA1")
    assert result["found"] == ["endA1", "gyrA96", "recA1"]
    assert verdict(result, "relA1") == "EXPECTED CHANGE NOT SEEN"
    assert result["changes"] == {
        "recA": ["G161D"],
        "endA": ["E208K"],
        "gyrA": ["D87N"],
        "relA": [],
        "hsdR": ["W363*"],
    }


def test_the_web_example_from_end_to_end(tmp_path: Path) -> None:
    """The same two steps as the web page: the label answer first, then every gene."""
    genome = tmp_path / "genome.fasta"
    genome.write_bytes(gzip.decompress((ROOT / "web" / "NEB5alpha.fasta.gz").read_bytes()))
    label = analyse(genome, SMALL_REFERENCE, TABLE, "fhuA2 gyrA96 recA1 relA1 endA1")
    assert label["survey"] is None
    assert verdict(label, "relA1") == "EXPECTED CHANGE NOT SEEN"

    whole = survey_genome(label, genome, ALL_GENES)
    assert whole["alleles"] == label["alleles"]
    assert [g["gene"] for g in whole["label_genes"]] == ["fhuA"]
    assert whole["survey"] is not None
    assert "relA" in whole["survey"]["unchanged"]
    assert any("lacZ" in c["genes"] for c in whole["survey"]["changes"])


DATA = ROOT / "data"
needs_genomes = pytest.mark.skipif(
    not all((DATA / f).exists() for f in ("MG1655.gb", "MG1655.fasta", "NEB5alpha.fasta")),
    reason="whole genomes not downloaded; run scripts/fetch_genomes.py",
)


@needs_genomes
def test_whole_mg1655_has_no_mutations() -> None:
    result = analyse(DATA / "MG1655.fasta", DATA / "MG1655.gb", TABLE)
    assert result["found"] == []
    assert result["changes"] == {gene: [] for gene in GENES}


@needs_genomes
def test_short_cuts_give_the_same_answer_as_whole_files() -> None:
    whole = run(DATA / "NEB5alpha.fasta", DATA / "MG1655.gb", TABLE)
    assert run(DATA / "NEB5alpha.fasta", SMALL_REFERENCE, TABLE) == whole
    assert run(ROOT / "web" / "example.fasta", SMALL_REFERENCE, TABLE) == whole
