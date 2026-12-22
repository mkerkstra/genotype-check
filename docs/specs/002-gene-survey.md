# 002: Compare every gene with MG1655

**Status:** Built. **Written:** after the code, from what it does today.

## Why
The table covers five alleles. A strain can differ in many other genes, and labels list names we
have no source for. People still want to see what changed.

## What it does
- **In:** the same genome.
- **Out:** a line for each changed gene: deleted, cut short, interrupted, or an amino acid changed.
- Covers 4,235 genes. For a label name we can't check, it shows any change in that gene.

## What it doesn't do
- **Give a change an allele name.** It says "fhuA has extra DNA", never "this is fhuA2".
- Cover RNA genes, pseudogenes, DNA between genes, or 54 repeated genes that can't be told apart.
- Survey a genome that isn't K-12 or is mostly missing.

## How we'll know it works

| Known answer | From | Test |
|---|---|---|
| MG1655 against itself: no changes | It's the reference | `test_mg1655_matches_itself` |
| NEB 5-alpha: 97.2 kb gone from *mmuP*, and five more changes | Its genome paper | `test_neb_5_alpha_matches_its_genome_paper` |
| A gap between contigs isn't called a deletion | Our rule | `test_missing_between_contigs_is_not_called_deleted` |

The whole-genome tests need `scripts/fetch_genomes.py` first, so GitHub skips most of them.

## Decisions
- **Made:** "deleted" needs the genes on both sides, on one contig and closer together. Otherwise "not found".
- **Made:** "probably broken" means under 90% of the normal length. That's a rule of thumb.
- **Open:** three genes where we disagree with the NEB 5-alpha paper. See [LEADS.md](../LEADS.md).

## Deferred
See [the plan](../PLAN.md#deferred).
