"""Command line: `uv run genotype-check GENOME.fasta --label "recA1 endA1"`."""

import argparse
import sys
from pathlib import Path

from .alleles import check_table, load_alleles
from .evidence import check_allele, find_genes, protein_changes
from .report import Result, build_result, write_report
from .sequences import read_fasta, read_reference

ROOT = Path(__file__).resolve().parent.parent


def analyse(genome: Path, reference: Path, table: Path, label: str | None = None) -> Result:
    """Do the whole job: read files, check the table, gather evidence. Returns plain data."""
    all_genes, elements = read_reference(reference)
    alleles = load_alleles(table)
    check_table(alleles, all_genes, elements)
    genes = {a.gene: all_genes[a.gene] for a in alleles}
    strands, matches = find_genes(read_fasta(genome), genes)
    evidence = {a.name: check_allele(a, strands, matches, elements) for a in alleles}
    changes = {g: protein_changes(dna, strands, matches[g]) for g, dna in genes.items()}
    return build_result(alleles, evidence, changes, label)


def run(genome: Path, reference: Path, table: Path, label: str | None = None) -> str:
    """Analyse a genome and return the text report."""
    return write_report(analyse(genome, reference, table, label))


def main() -> None:
    """Read the command line, run, and turn expected problems into plain messages."""
    p = argparse.ArgumentParser(
        prog="genotype-check",
        description="Check an E. coli K-12 strain's genotype from its assembled genome.",
    )
    p.add_argument("genome", type=Path, help="assembled genome, FASTA")
    p.add_argument("--label", help="the genotype you were told, in quotes")
    p.add_argument(
        "--reference",
        type=Path,
        default=ROOT / "reference" / "MG1655_genes.gb",
        help="annotated reference, GenBank format",
    )
    p.add_argument("--alleles", type=Path, default=ROOT / "alleles.csv", help="allele table")
    a = p.parse_args()
    try:
        print(run(a.genome, a.reference, a.alleles, a.label))
    except (ValueError, OSError) as problem:
        sys.exit(f"Problem: {problem}")


if __name__ == "__main__":
    main()
