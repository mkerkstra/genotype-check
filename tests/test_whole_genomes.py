"""Survey whole real genomes.

Expected answers come from each strain's label or genome paper. They were written down
before the survey was first run on that genome, so the tests can't just agree with the code.

Three things were added or changed after a first run, and say so where it matters: the NEB
5-alpha genome paper test, and DH10B's galU and lacI (both predictions were wrong; cynR took
lacI's place in the list of deleted genes).
"""

from functools import cache

import pytest

from genotype_check.__main__ import ROOT, analyse
from genotype_check.alleles import load_alleles
from genotype_check.rna import load_rna_genes
from genotype_check.sequences import read_fasta
from genotype_check.survey import Change, Survey, load_genes, survey
from scripts.check_rows import seen_in

DATA = ROOT / "data"
pytestmark = pytest.mark.skipif(
    not all((DATA / f).exists() for f in ("MG1655.fasta", "NEB5alpha.fasta", "DH10B.fasta")),
    reason="whole genomes not downloaded; run scripts/fetch_genomes.py",
)


@cache
def surveyed(name: str) -> Survey:
    genes, elements = load_genes(ROOT / "reference" / "MG1655_all_genes.tsv.gz")
    rna_genes = load_rna_genes(ROOT / "reference" / "MG1655_rna_genes.tsv.gz")
    return survey(genes, elements, read_fasta(DATA / name), rna_genes)


def change(result: Survey, gene: str) -> Change:
    return next(c for c in result["changes"] if gene in c["genes"])


def test_mg1655_matches_itself() -> None:
    result = surveyed("MG1655.fasta")
    assert result["changes"] == []
    assert result["identical"] == result["surveyed"]
    assert result["rna_identical"] == result["rna_surveyed"] == 215


@pytest.mark.parametrize("gene", ["fhuA", "phoA", "thiE", "recA", "endA", "gyrA", "hsdR"])
def test_neb_5_alpha_label_genes_are_changed(gene: str) -> None:
    assert change(surveyed("NEB5alpha.fasta"), gene)


def test_neb_5_alpha_known_changes() -> None:
    result = surveyed("NEB5alpha.fasta")
    assert change(result, "recA")["what"] == "G161D"
    assert change(result, "endA")["what"] == "E208K"
    assert change(result, "gyrA")["what"] == "D87N"
    assert change(result, "hsdR")["kind"] == "broken"


def test_neb_5_alpha_argF_lac_deletion() -> None:
    """Δ(argF-lac)U169 should take out a run of neighbours that starts by argF."""
    lost = change(surveyed("NEB5alpha.fasta"), "argF")
    assert lost["what"].startswith("deleted")
    assert {"betA", "codA", "cynR"} <= set(lost["genes"])


def test_neb_5_alpha_relA_is_normal() -> None:
    assert all("relA" not in c["genes"] for c in surveyed("NEB5alpha.fasta")["changes"])


def test_neb_5_alpha_matches_its_genome_paper() -> None:
    """Changes stated in Anton & Raleigh 2016 (PMC5105096), read after the survey first ran."""
    result = surveyed("NEB5alpha.fasta")
    assert change(result, "argF")["genes"][0] == "mmuP"
    assert "97.2 kb" in change(result, "argF")["what"]  # the paper says 97,240 bp
    assert "723 bp removed" in change(result, "phoA")["what"]
    assert change(result, "flgJ")["what"] == "P254S"
    assert change(result, "ppsA")["what"] == "A50T"
    assert change(result, "lpxM")["what"] == "M33I"  # the paper uses its old name, msbB
    assert "1 bp removed" in change(result, "luxS")["what"]
    assert "1 bp removed" in change(result, "rfbD")["what"]


# DH10B: F- mcrA Δ(mrr-hsdRMS-mcrBC) Φ80lacZΔM15 ΔlacX74 recA1 endA1 araD139
# Δ(ara,leu)7697 galU galK rpsL nupG. Its genome paper is Durfee et al. 2008.


def test_dh10b_really_has_relA1() -> None:
    """The only real strain here that should carry relA1, so the only real test of finding it."""
    small, table = ROOT / "reference" / "MG1655_genes.gb", ROOT / "alleles.csv"
    result = analyse(DATA / "DH10B.fasta", small, table)
    assert result["found"] == ["endA1", "recA1", "relA1", "Δ(lacZ)M15"]


@pytest.mark.parametrize("gene", ["mrr", "hsdR", "hsdM", "hsdS", "mcrB", "araB", "leuA", "cynR"])
def test_dh10b_deleted_genes(gene: str) -> None:
    assert change(surveyed("DH10B.fasta"), gene)["what"].startswith("deleted")


@pytest.mark.parametrize("gene", ["galK", "rpsL", "nupG", "rph", "relA", "spoT"])
def test_dh10b_changed_genes(gene: str) -> None:
    assert change(surveyed("DH10B.fasta"), gene)["kind"] in ("altered", "broken")


def test_dh10b_labels_that_do_not_match() -> None:
    """Two predictions that turned out wrong, checked by hand in the sequence.

    The label says galU, but this published genome has the normal galU, letter for letter.
    lacI sits inside the lac deletion, but a second copy came back on the Φ80 prophage.
    """
    changed = {gene for c in surveyed("DH10B.fasta")["changes"] for gene in c["genes"]}
    assert "galU" not in changed
    assert "lacI" not in changed


def test_dh10b_rpsL_is_K43R() -> None:
    assert change(surveyed("DH10B.fasta"), "rpsL")["what"] == "K43R"


def test_neb_5_alpha_changed_glutamine_trna() -> None:
    """The label says glnV44. The changed glutamine tRNA is glnX, glnV's identical twin.

    Written after we first saw the change, so it guards the answer but doesn't prove it.
    """
    changes = {g: c["what"] for c in surveyed("NEB5alpha.fasta")["changes"] for g in c["genes"]}
    assert changes["glnX"] == "letter 35 is A, normally G"
    assert "glnV" not in changes


def test_every_row_says_truthfully_which_genomes_have_it() -> None:
    table = load_alleles(ROOT / "alleles.csv")
    assert {a.name: a.seen_in for a in table} == seen_in()
