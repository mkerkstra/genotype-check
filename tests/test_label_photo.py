"""Fixing misread labels must never turn one real allele into another."""

import pytest

from genotype_check.__main__ import ROOT
from genotype_check.alleles import load_alleles
from genotype_check.label_photo import tidy_label

NAMES = [a.name for a in load_alleles(ROOT / "alleles.csv")]


@pytest.mark.parametrize(
    ("read", "label", "fixes"),
    [
        ("recA1 endA1\ngyrA96", "recA1 endA1 gyrA96", []),
        ("recAl, endAI", "recA1, endA1", ["recAl → recA1", "endAI → endA1"]),
        ("gyrA96(NalR) hsdRl7(rK- mK+)", "gyrA96(NalR) hsdR17(rK- mK+)", ["hsdRl7 → hsdR17"]),
        ("— recA1 | ~", "recA1", []),
    ],
    ids=["already right", "look-alikes", "notes in brackets", "stray marks"],
)
def test_tidy(read: str, label: str, fixes: list[str]) -> None:
    assert tidy_label(read, NAMES) == (label, fixes)


@pytest.mark.parametrize("word", ["recA13", "recA", "recA7", "relA2", "thi-1", "lacI", "gyrA98"])
def test_other_names_are_left_alone(word: str) -> None:
    assert tidy_label(word, NAMES) == (word, [])
