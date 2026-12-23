# 001: Check the label's named alleles

**Status:** Built. **Written:** after the code, from what it does today.

## Why
A tube says `recA1 endA1 gyrA96`. Strains get swapped, mislabeled or copied from old lists, and
checking by hand means knowing which base to look at in each gene.

## What it does
- **In:** an assembled genome (FASTA) and, if you have it, the label.
- **Out:** one verdict for each allele in `alleles.csv`, with what we saw in the DNA and the source.

| | In the genome | Not in the genome | Unclear |
|---|---|---|---|
| **On the label** | FOUND, ON LABEL | CLAIMED, NOT FOUND, or EXPECTED CHANGE NOT SEEN if we [aren't sure](006-how-sure-we-are.md) what the name means | CAN'T TELL |
| **Not on the label** | FOUND, NOT ON LABEL | Not shown as a problem | CAN'T TELL |

- Another change at the same spot doesn't count as the allele.
- Copies that disagree, gaps and contig breaks give "can't tell". That holds for two copies on one
  contig, and for unreadable bases inside extra DNA.
- The tool stops if the table doesn't fit MG1655, which catches papers that number codons differently.

## What it doesn't do
- Name a mutation that isn't in the table.
- Read raw reads.
- Prove that the tube matches. It only knows the genome file it was given.

## How we'll know it works

| Known answer | From | Test |
|---|---|---|
| MG1655 has none of them | It's the reference | `test_whole_mg1655_has_no_mutations` |
| The genes from published NEB 5-alpha have recA1, endA1 and gyrA96, but a normal *relA* | Its published genome | `test_real_neb_5_alpha_genes` |
| Missing DNA is never "absent" | Our rule | `test_missing_evidence_is_cant_tell` |
| Two copies on one contig that disagree are "can't tell" | Our rule | `test_two_copies_on_one_contig` |
| Unreadable extra DNA is never "absent" | Our rule | `test_unreadable_insertion_is_cant_tell` |
| A table that's off by one is refused | Our rule | `test_off_by_one_table_is_refused` |

## Decisions
- **Made:** names come only from the table. A row without a source is marked as an AI guess.
- **Open:** are the rows right? A biologist needs to check each one against its paper.

## Deferred
See [the plan](../PLAN.md#deferred).
