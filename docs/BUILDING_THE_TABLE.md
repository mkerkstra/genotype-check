# Growing the allele table from papers

AI is good at pulling rows out of papers, and also good at inventing them. So:

1. **Collect.** Start from alleles your strains actually carry. Save each paper's text as
   `data/papers/NAME.txt` (not in Git). Use papers you may process, such as open-access ones.
2. **Extract.** AI writes rows to `candidates.csv`, using the prompt below.
3. **Check by machine.** `uv run python scripts/check_candidates.py` rejects a row if its quote
   isn't in the paper or its numbering doesn't fit the genome.
4. **Check by person.** Read the source. Does it tie *this allele name* to *this change*?
5. **Approve.** Copy the row to `alleles.csv`, put your initials in `checked_by`, run the tests.

ECGRC states the exact change in some record comments, so it's a good first stop. Ask them
(contact@ecgrc.net) about an export before collecting records in bulk.

## Prompt

> Read data/papers/NAME.txt. For each named E. coli allele whose exact change is stated, add
> a row to candidates.csv. Copy the sentence that states it into `quote`, word for word. Count
> codons with the start Met as 1; if the paper numbers differently, tell me. If the paper names
> an allele but not its exact change, list it separately and don't add a row. Never use your
> own knowledge to fill a gap. Then run scripts/check_candidates.py and explain the results.
