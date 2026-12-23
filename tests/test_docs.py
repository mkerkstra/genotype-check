"""Keep the plan, the specs and the links between our docs in step."""

import re
import subprocess
from pathlib import Path

import pytest

from genotype_check.__main__ import ROOT
from genotype_check.alleles import load_alleles

DOCS = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]
SPECS = sorted((ROOT / "docs" / "specs").glob("[0-9]*.md"))


@pytest.mark.parametrize("doc", DOCS, ids=lambda d: d.relative_to(ROOT).as_posix())
def test_links_between_our_files_work(doc: Path) -> None:
    text = doc.read_text(encoding="utf-8")
    links = re.findall(r"\]\(([^)#:\s]+)(?:#[^)]*)?\)", text)
    links += re.findall(r'(?:src|srcset)="([^":]+)"', text)  # pictures
    assert [link for link in links if not (doc.parent / link).exists()] == []


@pytest.mark.parametrize("spec", SPECS, ids=lambda s: s.stem)
def test_plan_lists_every_spec(spec: Path) -> None:
    assert f"specs/{spec.name}" in (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")


def test_the_page_may_load_only_the_pyodide_it_uses() -> None:
    worker = (ROOT / "web" / "worker.js").read_text(encoding="utf-8")
    settings = (ROOT / "vercel.json").read_text(encoding="utf-8")
    used = re.search(r"pyodide/(v[\d.]+)/", worker)
    assert used
    assert set(re.findall(r"net/pyodide/([^/ ]*)", settings)) == {used[1]}


def test_the_page_may_load_only_the_photo_reader_it_uses() -> None:
    photo = (ROOT / "web" / "photo.js").read_text(encoding="utf-8")
    settings = (ROOT / "vercel.json").read_text(encoding="utf-8")
    used = set(re.findall(r"\$\{CDN\}([^/`]+(?:/eng)?@[\d.]+)", photo))
    assert len(used) == 3
    assert set(re.findall(r"net/npm/([^ ]+?)/[ ;]", settings)) == used


PUBLIC_GENOMES = {  # published sequences we mean to share; docs/SOURCES.md credits each one
    "reference/MG1655_all_genes.tsv.gz",
    "reference/MG1655_genes.gb",
    "reference/MG1655_rna_genes.tsv.gz",
    "web/NEB5alpha.fasta.gz",
    "web/example.fasta",
}


def test_no_other_genome_or_paper_is_in_git() -> None:
    """Everything in Git is public. This stops an unpublished strain from being merged."""
    kinds = r"\.(fa|fna|fasta|fastq|fq|gb|gbk|gbff|ab1|gz|zip|pdf)$"
    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True, encoding="utf-8"
    )
    files = {f for f in listed.stdout.split("\0") if re.search(kinds, f, re.IGNORECASE)}
    assert files == PUBLIC_GENOMES


def test_the_page_lists_every_name_in_the_table() -> None:
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    named = page.split("<dt>By name</dt><dd>")[1].split("</dd>")[0]
    assert [a.name for a in load_alleles(ROOT / "alleles.csv") if a.name not in named] == []


def test_specs_name_real_tests() -> None:
    tests = "".join(f.read_text(encoding="utf-8") for f in (ROOT / "tests").glob("*.py"))
    named = {n for s in SPECS for n in re.findall(r"`(test_\w+)`", s.read_text(encoding="utf-8"))}
    assert {n for n in named if f"def {n}(" not in tests} == set()


def test_files_named_in_agents_md_exist() -> None:
    names = re.findall(r"`([\w./-]+\.(?:md|csv|py|gz))`", (ROOT / "AGENTS.md").read_text("utf-8"))
    assert [n for n in names if not (ROOT / n).exists()] == []
