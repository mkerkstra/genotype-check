"""The gate for AI-proposed rows must reject invented quotes and wrong numbering."""

from pathlib import Path

import pytest

from scripts.check_candidates import problems
from tests.fake_genome import GENES

GOOD = {
    "allele": "gyrA96",
    "gene": "gyrA",
    "kind": "substitution",
    "ref_aa": "D",
    "codon": "87",
    "alt_aa": "N",
    "element": "",
    "effect": "",
    "source": "",
    "source_url": "",
    "text_file": "paper.txt",
    "quote": "GAC to AAC at codon 87",
}


@pytest.fixture
def papers(tmp_path: Path) -> Path:
    text = "We found that GAC to AAC\nat codon 87 of gyrA is responsible."
    (tmp_path / "paper.txt").write_text(text)
    return tmp_path


def test_good_row_passes(papers: Path) -> None:
    assert problems(GOOD, papers, GENES, {}) == []


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"quote": "Asp87 becomes Asn in gyrA96"}, "isn't in the paper"),
        ({"quote": "GAC"}, "too short"),
        ({"text_file": "missing.txt"}, "not found"),
        ({"ref_aa": "W"}, "Check the numbering"),
    ],
    ids=["invented quote", "short quote", "no paper", "wrong numbering"],
)
def test_bad_row_is_rejected(papers: Path, change: dict[str, str], message: str) -> None:
    assert message in "; ".join(problems({**GOOD, **change}, papers, GENES, {}))
