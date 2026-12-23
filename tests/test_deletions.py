"""Deletions inside a gene, and big ones that take out a run of genes."""

from collections.abc import Callable
from pathlib import Path

import pytest

from genotype_check.__main__ import ROOT, analyse
from genotype_check.alleles import load_alleles
from genotype_check.report import AlleleResult, match_label
from genotype_check.sequences import (
    CODONS,
    read_flanks,
    read_reference,
    reverse_complement,
    translate,
)
from scripts.build_reference import small_reference
from scripts.fetch_papers import is_cc_by
from tests.fake_genome import GENES, genbank, genome, random_dna

FULL = genome()
START, END = FULL.index(GENES["endA"]), FULL.index(GENES["gyrA"]) + len(GENES["gyrA"])
SIZE = END - START - 300  # the made-up deletion starts and ends partway into its two genes
CUT = FULL[: START + 100] + FULL[END - 200 :]
HEADER = "allele,other_names,gene,kind,ref_aa,codon,alt_aa,element,end_codon,end_gene,size_bp"
TABLE = f"""{HEADER},effect,source,source_url,checked_by
Δ(hsdR)1,hsdRΔ1; Φ80Δ(hsdR)1,hsdR,deletion,,11,,,43,,93,,,,
Δ(endA-gyrA)2,,endA,region deletion,,,,,,gyrA,{SIZE},,,,
hsdR9,,hsdR,substitution,{translate(GENES["hsdR"])[362]},363,*,,,,,,,,
"""
type Look = Callable[..., list[AlleleResult]]


@pytest.fixture
def look(tmp_path: Path) -> Look:
    """Give each test a function that returns the results for the three rows above."""
    (tmp_path / "ref.gb").write_text(genbank())
    (tmp_path / "table.csv").write_text(TABLE, encoding="utf-8")

    def _look(*contigs: str, label: str | None = None) -> list[AlleleResult]:
        text = "".join(f">c{n}\n{dna}\n" for n, dna in enumerate(contigs))
        (tmp_path / "genome.fasta").write_text(text)
        fasta, reference, table = (tmp_path / n for n in ("genome.fasta", "ref.gb", "table.csv"))
        return analyse(fasta, reference, table, label)["alleles"]

    return _look


def without_codons(first: int, last: int) -> str:
    """The genome with codons first to last of hsdR removed."""
    gene = GENES["hsdR"]
    return genome(hsdR=gene[: (first - 1) * 3] + gene[last * 3 :])


def test_nothing_is_deleted_in_the_reference(look: Look) -> None:
    assert [a["status"] for a in look(FULL)] == ["absent"] * 3


@pytest.mark.parametrize("flip", [False, True], ids=["forward", "reversed"])
def test_deletion_inside_a_gene(look: Look, flip: bool) -> None:
    mutant = without_codons(12, 42)
    small, big, _ = look(reverse_complement(mutant) if flip else mutant)
    assert small["status"] == "present"
    assert small["why"] == "93 bp of hsdR are gone, joining codon 11 to 43"
    assert big["status"] == "absent"


def test_a_different_deletion_is_not_the_allele(look: Look) -> None:
    assert look(without_codons(12, 41))[0]["status"] == "absent"
    assert look(without_codons(12, 60))[0]["status"] != "present"


def test_the_same_size_deletion_elsewhere_is_not_the_allele(look: Look) -> None:
    assert look(without_codons(200, 230))[0]["status"] == "absent"
    for shift in (1, 2, 5):
        assert look(without_codons(12 + shift, 42 + shift))[0]["status"] != "present"


def test_deletion_can_start_inside_a_codon_if_the_protein_is_the_same(look: Look) -> None:
    """The real lacZ M15 deletion does this."""
    mutant = without_codons(12, 42)
    at = mutant.index(GENES["hsdR"][:33]) + 30
    old = mutant[at : at + 3]
    twin = next(
        c for c, aa in CODONS.items() if aa == CODONS[old] and c[:2] == old[:2] and c != old
    )
    assert look(mutant[:at] + twin + mutant[at + 3 :])[0]["status"] == "present"


def test_deletion_split_across_contigs_is_cant_tell(look: Look) -> None:
    mutant = without_codons(12, 42)
    middle = mutant.index(GENES["hsdR"][:33]) + 33
    assert look(mutant[:middle], mutant[middle:])[0]["status"] == "can't tell"


@pytest.mark.parametrize("flip", [False, True], ids=["forward", "reversed"])
def test_region_deletion(look: Look, flip: bool) -> None:
    big = look(reverse_complement(CUT) if flip else CUT)[1]
    assert (big["status"], big["why"]) == ("present", f"{SIZE:,} bp are gone from endA to gyrA")


def test_region_deletion_when_some_genes_came_back_elsewhere(look: Look) -> None:
    back = CUT + random_dna(300) + FULL[START + 50 : END - 50]
    assert look(back)[1]["status"] == "present"


def test_region_deletion_of_another_size_is_not_the_allele(look: Look) -> None:
    assert look(FULL[: START + 100] + FULL[END - 700 :])[1]["status"] == "absent"


@pytest.mark.parametrize(
    "contigs",
    [
        pytest.param([CUT[: START + 100], CUT[START + 100 :]], id="contig break"),
        pytest.param([FULL[: START - 990] + FULL[END:]], id="one side gone"),
        pytest.param([FULL, CUT], id="copies disagree"),
    ],
)
def test_region_without_clear_evidence_is_cant_tell(look: Look, contigs: list[str]) -> None:
    assert look(*contigs)[1]["status"] == "can't tell"


def test_a_stop_is_called_a_stop(look: Look) -> None:
    gene = GENES["hsdR"]
    stop = look(genome(hsdR=gene[: 362 * 3] + "TAG" + gene[363 * 3 :]))[2]
    assert stop["why"] == "hsdR codon 363 is a stop, the hsdR9 change"


@pytest.mark.parametrize("label", ["∆(hsdR)1", "hsdRΔ1", "ϕ80∆(hsdR)1"])
def test_other_spellings_on_a_label_count(look: Look, label: str) -> None:
    small = look(without_codons(12, 42), label=label)[0]
    assert (small["verdict"], small["written"]) == ("FOUND, ON LABEL", label)


def test_shipped_table_has_no_name_twice() -> None:
    alleles = load_alleles(ROOT / "alleles.csv")
    names = [n for a in alleles for n in (a.name, *a.other_names)]
    assert len(match_label(names, alleles)) == len(alleles)
    assert len(set(names)) == len(names)


def test_a_whole_copy_beside_a_deleted_one_is_cant_tell(look: Look) -> None:
    """XL1-Blue is like this: its F plasmid carries M15, and its chromosome has another lacZ."""
    small = look(FULL, without_codons(12, 42))[0]
    assert (small["status"], small["why"]) == ("can't tell", "copies of hsdR disagree")


def test_two_copies_with_the_same_deletion_agree(look: Look) -> None:
    mutant = without_codons(12, 42)
    assert look(mutant + random_dna(3000) + mutant)[0]["status"] == "present"


def test_a_whole_copy_and_a_deleted_one_on_one_contig_is_cant_tell(look: Look) -> None:
    assert look(FULL + random_dna(3000) + without_codons(12, 42))[0]["status"] == "can't tell"


@pytest.mark.parametrize("size", [93, 100, 40])
def test_unreadable_bases_where_the_deletion_would_be_is_cant_tell(look: Look, size: int) -> None:
    gene = GENES["hsdR"]
    hidden = genome(hsdR=gene[:33] + "N" * size + gene[42 * 3 :])
    assert look(hidden)[0]["status"] == "can't tell"


def test_a_gap_of_unknown_size_in_a_region_is_cant_tell(look: Look) -> None:
    """Assemblers write a row of Ns where they don't know how much is missing."""
    whole = FULL[: START + 400] + "N" * 100 + FULL[START + 500 :]
    cut = CUT[: START + 100] + "N" * 100 + CUT[START + 100 :]
    assert look(whole)[1]["status"] == "can't tell"
    assert look(cut)[1]["status"] == "can't tell"


def test_short_reference_keeps_the_edges_of_a_big_deletion(tmp_path: Path) -> None:
    full, short = tmp_path / "full.gb", tmp_path / "short.gb"
    full.write_text(genbank())
    genes, _ = read_reference(full)
    flanks = read_flanks(full, "Δ(endA-gyrA)2", "endA", "gyrA")
    text = small_reference({"hsdR": genes["hsdR"]}, {}, {"Δ(endA-gyrA)2": flanks})
    short.write_text(text, encoding="utf-8")
    assert read_flanks(short, "Δ(endA-gyrA)2", "endA", "gyrA") == flanks


def test_shipped_table_and_reference_fit_together() -> None:
    """Fails if someone adds a row but doesn't run scripts/build_reference.py."""
    small = ROOT / "reference" / "MG1655_genes.gb"
    result = analyse(ROOT / "web" / "example.fasta", small, ROOT / "alleles.csv")
    assert len(result["alleles"]) == len(load_alleles(ROOT / "alleles.csv"))


def test_only_the_papers_own_license_counts() -> None:
    cc_by = "<license><p>https://creativecommons.org/licenses/by/4.0/</p></license>"
    no_ads = cc_by.replace("/by/", "/by-nc/")
    assert is_cc_by(f"<front>{cc_by}</front><body/>")
    assert not is_cc_by(f"<front>{no_ads}</front><body>{cc_by}</body>")
