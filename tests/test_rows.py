"""Rows must not claim checks that fail, and nobody can type in how sure we are."""

from pathlib import Path

import pytest

from genotype_check.alleles import Confidence, checks, confidence, read_row
from scripts.check_rows import problems
from tests.fake_genome import GENES, genbank

GOOD = {
    "allele": "gyrA96",
    "gene": "gyrA",
    "kind": "substitution",
    "ref_aa": "D",
    "codon": "87",
    "alt_aa": "N",
    "element": "",
    "end_codon": "",
    "end_gene": "",
    "size_bp": "",
    "other_names": "",
    "effect": "",
    "source": "Someone 1984",
    "source_url": "",
    "text_file": "paper.txt",
    "quote": "GAC to AAC at codon 87",
}


@pytest.fixture
def papers(tmp_path: Path) -> Path:
    text = "We found that GAC to AAC\nat codon 87 of gyrA is responsible."
    (tmp_path / "paper.txt").write_text(text)
    (tmp_path / "ref.gb").write_text(genbank())
    return tmp_path


def test_good_row_passes(papers: Path) -> None:
    assert problems(GOOD, papers, GENES, {}, papers / "ref.gb") == []


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"quote": "Asp87 becomes Asn in gyrA96"}, "isn't in the paper"),
        ({"quote": "GAC"}, "too short"),
        ({"text_file": "missing.txt"}, "not found"),
        ({"ref_aa": "W"}, "Check the numbering"),
        (
            {"kind": "deletion", "codon": "11", "end_codon": "43", "size_bp": "96"},
            "removes 93 bp, but the table says 96",
        ),
        ({"kind": "region deletion", "end_gene": "nope", "size_bp": "9"}, "no DNA around"),
        ({"kind": "region deletion"}, "needs its last gene"),
        ({"source": ""}, "a quote but no source"),
    ],
    ids=[
        "invented quote",
        "short quote",
        "no paper",
        "wrong numbering",
        "wrong size",
        "unknown last gene",
        "no last gene",
        "no source",
    ],
)
def test_bad_row_is_rejected(papers: Path, change: dict[str, str], message: str) -> None:
    assert message in "; ".join(problems({**GOOD, **change}, papers, GENES, {}, papers / "ref.gb"))


def test_a_row_without_a_quote_is_allowed(papers: Path) -> None:
    row = {**GOOD, "text_file": "", "quote": ""}
    assert problems(row, papers, GENES, {}, papers / "ref.gb") == []


@pytest.mark.parametrize(
    ("change", "level"),
    [
        ({"seen_in": "DH10B", "checked_by": "AB"}, Confidence.PERSON),
        ({"seen_in": "DH10B"}, Confidence.MACHINE),
        ({"seen_in": ""}, Confidence.SOURCE),
        ({"seen_in": "DH10B", "quote": ""}, Confidence.SOURCE),
        ({"seen_in": "DH10B", "quote": "", "source": ""}, Confidence.GUESS),
    ],
    ids=["person", "machine", "not seen", "no quote", "no source"],
)
def test_how_sure_we_are_depends_on_what_was_checked(change: dict[str, str], level: str) -> None:
    assert confidence(read_row({**GOOD, **change})) == level


def test_what_was_not_checked_is_said_too() -> None:
    done = {what: done for done, what in checks(read_row(GOOD))}
    assert done["The source's own words are on file"] is True
    assert done["A person has read the source"] is False
