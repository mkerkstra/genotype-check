# Decisions

| Choice | Why | Instead of |
|---|---|---|
| Match known alleles from a table | Allele names are historical, so they can't be worked out from sequence | Naming any *recA* mutation `recA1` |
| Take an assembled genome first | That was the stated need, and it runs with no installs | breseq on raw reads: more sensitive, and the likely next step |
| Look only at the genes in the table | Small enough to read and check by hand | Comparing the whole genome |
| Check every row against MG1655 | Papers number codons differently; catches off-by-one | Trusting the table |
| Keep `hsdR17` with no definition | Honest about the gap, and still shows any *hsdR* change | Leaving it out, or guessing |
| AI proposes rows, a person approves | One wrong row gives confident wrong answers | Letting AI fill in the table |
