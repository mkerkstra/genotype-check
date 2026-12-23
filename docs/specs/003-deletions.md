# 003: Named deletions

**Status:** Built. Two rows use it, machine-checked but not checked by a person. **Written:** after the code, from what it does today.

## Why
Common labels include `Δ(argF-lacZ)U169` and `Φ80Δ(lacZ)M15`. The table could only hold one changed
amino acid or one insertion, so these always came back as "not checked".

## What it does
- **Part of a gene is gone:** the size and the protein across the join must both match.
- **A run of genes is gone:** measures the DNA between the two sides, allowing 1% for rounding.
- **A gap of unreadable bases** in the stretch that matters gives "can't tell".
- **Other spellings:** a row lists them, and the result shows the label's own spelling.

## What it doesn't do
- Check *where* a copy sits. It can't say that M15 is on the Φ80 prophage.
- Confirm a deletion if another copy of the gene is whole. That's "can't tell".

## How we'll know it works
With the three rows that were proposed together:

| Genome | hsdR17 | M15 | 169 |
|---|---|---|---|
| NEB 5-alpha | Found | Found | Found |
| MG1655 | Not there | Not there | Not there |
| DH10B | Can't tell: the gene is missing | Found | Can't tell: the two sides aren't on one contig |

`scripts/check_rows.py` checks what's found. `tests/test_deletions.py` covers the same rules on a made-up genome.

hsdR17 is a stop codon, not a deletion. It's here because its row was proposed at the same time.

## Decisions
- **Made:** compare protein across the join, not DNA. The real M15 cut falls inside codon 11.
- **Open:** questions 3 to 6 in [the plan](../PLAN.md#decisions).

## Deferred
See [the plan](../PLAN.md#deferred).
