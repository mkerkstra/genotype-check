"""Command line: `uv run genotype-check GENOME.fasta --label "recA1 endA1"`."""

import argparse
import sys
from pathlib import Path

from .alleles import IN_ONE_GENE, check_table, load_alleles
from .evidence import check_allele, find_genes, protein_changes
from .report import Result, add_survey, build_result, write_report
from .rna import check_rna, check_rna_row, load_rna_genes
from .sequences import read_fasta, read_flanks, read_reference
from .survey import load_genes, survey

ROOT = Path(__file__).resolve().parent.parent
ALL_GENES = ROOT / "reference" / "MG1655_all_genes.tsv.gz"
RNA_GENES = ROOT / "reference" / "MG1655_rna_genes.tsv.gz"


def analyse(
    genome: Path,
    reference: Path,
    table: Path,
    label: str | None = None,
    all_genes_file: Path | None = None,
    rna_file: Path = RNA_GENES,
) -> Result:
    """Do the whole job: read files, check the table, gather evidence. Returns plain data.

    Give all_genes_file to survey every other gene too.
    """
    all_genes, elements = read_reference(reference)
    alleles = load_alleles(table)
    check_table(alleles, all_genes, elements)
    regions = [a for a in alleles if a.kind == "region deletion"]
    flanks = {a.name: read_flanks(reference, a.name, a.gene, a.end_gene) for a in regions}
    genes = {a.gene: all_genes[a.gene] for a in alleles if a.kind in IN_ONE_GENE}
    rna_alleles = [a for a in alleles if a.kind == "RNA substitution"]
    rna_genes = load_rna_genes(rna_file) if rna_alleles else []
    for a in rna_alleles:
        check_rna_row(a, rna_genes)
    contigs = read_fasta(genome)
    # Flanks are looked for like a gene, under the allele's name.
    wanted = genes | {name: f.dna for name, f in flanks.items()}
    strands, matches = find_genes(contigs, wanted)
    evidence = {
        a.name: check_rna(a, rna_genes, strands)
        if a in rna_alleles
        else check_allele(a, strands, matches, elements, flanks, genes)
        for a in alleles
    }
    changes = {g: protein_changes(dna, strands, matches[g]) for g, dna in genes.items()}
    result = build_result(alleles, evidence, changes, label)
    if all_genes_file:
        return survey_genome(result, genome, all_genes_file, rna_file)
    return result


def survey_genome(
    result: Result, genome: Path, all_genes_file: Path, rna_file: Path = RNA_GENES
) -> Result:
    """Add the survey of every gene to a result.

    It's a separate step because it's the slow part: the web page shows the label answer
    first, then calls this.
    """
    genes, elements = load_genes(all_genes_file)
    rna_genes = load_rna_genes(rna_file)
    return add_survey(result, survey(genes, elements, read_fasta(genome), rna_genes))


def run(
    genome: Path,
    reference: Path,
    table: Path,
    label: str | None = None,
    all_genes_file: Path | None = None,
) -> str:
    """Analyse a genome and return the text report."""
    return write_report(analyse(genome, reference, table, label, all_genes_file))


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
    p.add_argument("--quick", action="store_true", help="only check the alleles in the table")
    a = p.parse_args()
    try:
        print(run(a.genome, a.reference, a.alleles, a.label, None if a.quick else ALL_GENES))
    except (ValueError, OSError) as problem:
        sys.exit(f"Problem: {problem}")


if __name__ == "__main__":
    main()
