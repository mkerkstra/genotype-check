# Growing the allele table

We'd rather show our best answer, clearly labeled, and be corrected than leave a name out. So a row
can go live before a person checks it. What it can't do is look surer than it is.

## How sure we are

Code works this out from the row. Nobody types it in.

| What people see | What the row needs |
|---|---|
| **Checked by a person** | Initials in `checked_by`, from someone who read the source |
| **Machine-checked** | A `source`, its own words in `quote`, and a published genome in `seen_in` |
| **From a source, not validated** | A `source`, but no quote or no genome |
| **AI guess** | No `source`. An AI worked it out |

Only the first two may say that a label is wrong.

## Adding a row

1. **Find it.** Start from alleles your strains carry, and from [LEADS.md](LEADS.md). Use the prompt
   below for papers.
2. **Write the row** in `alleles.csv`. Leave `checked_by` empty. If there's no source you've read,
   leave `source` empty too.
3. **Get the papers and genomes:** `uv run python scripts/fetch_papers.py` and
   `uv run python scripts/fetch_genomes.py`. The first refuses any paper that isn't CC BY. Read those
   yourself, and don't copy a quote. Credit each new source in [SOURCES.md](SOURCES.md).
4. **Rebuild the reference:** `uv run python -m scripts.build_reference`.
5. **Prove it:** `uv run python -m scripts.check_rows`. It fails if a quote isn't in its paper, if the
   numbering doesn't fit MG1655, or if `seen_in` isn't exactly the genomes where our code finds it.
6. **Add the name** to "What it can and can't tell you" in `web/index.html`, then run
   `uv run python scripts/check.py`.

**Later, a person** reads the source and asks: does it tie *this name* to *this change*? If so, they
put their initials in `checked_by`. If not, fix the row or remove it.

`seen_in` supports a row, but doesn't prove it. If an AI worked a change out from a genome, finding
it in that same genome says nothing new.

## Which columns each kind needs

| `kind` | Means | Fill in |
|---|---|---|
| `substitution` | One amino acid changed. `*` is a stop | `ref_aa`, `codon`, `alt_aa` |
| `RNA substitution` | One letter changed in an RNA gene, or in a copy identical to it | The same three, but `codon` counts letters, and the other two are DNA letters |
| `insertion` | A mobile element went in | `codon` just before it, `element` |
| `deletion` | Part of one gene is gone | `codon` just before the gap, `end_codon` just after, `size_bp` |
| `region deletion` | A run of genes is gone | `gene` and `end_gene`, the first and last genes it touches, in MG1655 order; `size_bp` |
| `unknown` | We have no exact change | Nothing. The answer is always "can't tell" |

`other_names` holds other spellings of the same allele, with `;` between them.

ECGRC states the exact change in some record comments, so it's a good first stop. Ask them
(contact@ecgrc.net) about an export before collecting records in bulk.

## Prompt

> Read data/papers/NAME.txt. For each named E. coli allele whose exact change is stated, add
> a row to alleles.csv. Copy the sentence that states it into `quote`, word for word. Count
> codons with the start Met as 1; if the paper numbers differently, tell me. If the paper names
> an allele but not its exact change, list it separately and don't add a row. Never use your
> own knowledge to fill a gap. Then run scripts/check_rows.py and explain the results.
