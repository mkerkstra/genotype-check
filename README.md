# Genotype check

Check whether an *E. coli* K-12 lab strain really has the mutations on its label.
Give it an assembled genome; it reports the genotype, the evidence, and what it can't tell.

**Status: first version. Tested on made-up genomes only, not on a real strain yet.**

## Run

Needs Python 3.8+ and nothing else.

    python3 -m unittest                     # tests, no download needed
    python3 scripts/fetch_genomes.py        # get the reference and a DH5α relative from NCBI
    python3 -m genotype_check data/MG1655.fasta
    python3 -m genotype_check my_strain.fasta --label "recA1 endA1 gyrA96(NalR)"

## Reading the verdicts

| Verdict | Meaning |
|---|---|
| CONFIRMED | On the label, and in the genome |
| CLAIMED, NOT FOUND | On the label, but the genome doesn't have that change |
| FOUND, NOT ON LABEL | In the genome, missing from the label |
| CAN'T TELL | Not enough evidence. This does **not** mean "no mutation" |

## Limits

- Five alleles so far. Label names outside `alleles.csv` are listed as not checked.
- `hsdR17` is always CAN'T TELL: no source we found gives its exact change.
- Needs an assembled genome, not raw reads. Short-read assemblies often break at
  insertions, so `relA1` may come back as CAN'T TELL.
- Not checked: plasmids, F factor, phages, and changes outside these genes.

Allele facts are written in our own words, with a link to each source. ECGRC's site
shows no reuse terms, so ask them before copying records in bulk.
