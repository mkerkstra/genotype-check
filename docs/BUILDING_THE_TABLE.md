# Growing the allele table from papers

AI is good at pulling rows out of papers, and also good at inventing them. So:

1. **Collect.** `uv run python scripts/fetch_papers.py` downloads the open papers that
   `candidates.csv` names. It refuses any that isn't CC BY; read those yourself instead.
   Start from alleles your strains actually carry. The text goes in
   `data/papers/`, which isn't in Git. Credit each new source in [SOURCES.md](SOURCES.md).
2. **Extract.** AI writes rows to `candidates.csv`, using the prompt below.
3. **Check by machine.** `uv run python scripts/check_candidates.py` rejects a row if its quote
   isn't in the paper or its numbering doesn't fit the genome.
4. **Check by person.** Read the source. Does it tie *this allele name* to *this change*?
5. **Approve.** Only a person does this:
   - Move the row to `alleles.csv`, replacing any old row with that name, and match up the columns.
   - Put your initials in `checked_by`.
   - Run `uv run python scripts/fetch_genomes.py`, then `scripts/build_reference.py`, so the web
     page gets the new DNA.
   - Update the lists of names in `web/index.html`, under "What it can and can't tell you" and
     "Sources and credits".
   - Run `uv run python scripts/check.py`.

## Which columns each kind needs

| `kind` | Means | Fill in |
|---|---|---|
| `substitution` | One amino acid changed. `*` is a stop | `ref_aa`, `codon`, `alt_aa` |
| `insertion` | A mobile element went in | `codon` just before it, `element` |
| `deletion` | Part of one gene is gone | `codon` just before the gap, `end_codon` just after, `size_bp` |
| `region deletion` | A run of genes is gone | `gene` and `end_gene`, the first and last genes it touches, in MG1655 order; `size_bp` |
| `unknown` | We have no exact change | Nothing. The answer is always "can't tell" |

`other_names` holds other spellings of the same allele, with `;` between them. Only list one if
you're sure it means exactly the same change.

ECGRC states the exact change in some record comments, so it's a good first stop. Ask them
(contact@ecgrc.net) about an export before collecting records in bulk.

## Prompt

> Read data/papers/NAME.txt. For each named E. coli allele whose exact change is stated, add
> a row to candidates.csv. Copy the sentence that states it into `quote`, word for word. Count
> codons with the start Met as 1; if the paper numbers differently, tell me. If the paper names
> an allele but not its exact change, list it separately and don't add a row. Never use your
> own knowledge to fill a gap. Then run scripts/check_candidates.py and explain the results.
