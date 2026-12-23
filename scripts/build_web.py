"""Collect the web page and the Python it runs into public/, ready to host.

Run: uv run python -m scripts.build_web
"""

import json
import shutil
from pathlib import Path

from scripts.plan_page import build_page

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "public"


def build() -> None:
    """Start fresh each time, so nothing old is left behind."""
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "web", OUT, ignore=shutil.ignore_patterns("example.fasta"))
    (OUT / "genotype_check").mkdir()
    modules = sorted((ROOT / "genotype_check").glob("*.py"))
    for m in modules:
        shutil.copy(m, OUT / "genotype_check" / m.name)
    (OUT / "modules.json").write_text(json.dumps([m.name for m in modules]), encoding="utf-8")
    shutil.copy(ROOT / "alleles.csv", OUT)
    shutil.copy(ROOT / "reference" / "MG1655_genes.gb", OUT / "reference.gb")
    shutil.copy(ROOT / "reference" / "MG1655_all_genes.tsv.gz", OUT)
    shutil.copy(ROOT / "reference" / "MG1655_rna_genes.tsv.gz", OUT)
    (OUT / "plan.html").write_text(build_page(ROOT), encoding="utf-8")
    print(f"Built {OUT.name}/ with {sum(f.is_file() for f in OUT.rglob('*'))} files")


if __name__ == "__main__":
    build()
