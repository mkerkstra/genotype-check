# How it works

    genome.fasta ──> sequences.py ──> evidence.py ──> report.py ──> text report
                                          ^                ^
                 MG1655_genes.gb ─────────┤                └── the label on the tube
                       alleles.csv ───────┘ (alleles.py checks it first)

| File | Job |
|---|---|
| `alleles.csv` | The biology: which change defines each allele, what it does, who says so |
| `sequences.py` | Reads genome files, translates DNA |
| `alleles.py` | Loads the table, stops if it disagrees with the reference, and works out how sure we are of each row |
| `evidence.py` | Finds each gene in the assembly and reads the spot that matters |
| `rna.py` | Compares RNA genes, using the DNA on both sides to tell identical copies apart |
| `survey.py` | Compares every other gene with MG1655 and describes what changed |
| `report.py` | Compares the evidence with the label |
| `__main__.py` | The command line; joins the steps |

## The survey of every gene

`evidence.py` asks one question about five genes. `survey.py` asks "what's different?" about all
4,235 it can tell apart.

1. **Find.** Take a 21-letter word every 25 letters of each gene and look for them all in one pass.
   When a word matches, check the whole gene. If it's identical, jump straight to its end. Most
   genes are, so most of the genome never has to be read word by word.
2. **Compare.** Most genes are identical, so they're done.
3. **Read the rest.** Translate the changed gene from its start to its first stop. A protein less
   than 90% of its normal length is called "probably broken". That's a rule of thumb, not proof.

"Deleted" is only used when genes on both sides are on one contig and closer together than in
MG1655. A stretch missing at the very ends of a file doesn't count. Otherwise it says "not found", because the assembly may just have a gap.

## RNA genes

They make no protein, so `rna.py` compares their DNA letter by letter. Most tRNAs have identical
copies: *glnV* and *glnX* are the same, so finding one doesn't tell you which it is. Instead, we
look for the DNA on both sides, in pieces that occur only once in MG1655. If we can't find both
sides, the gene "couldn't be placed", and that's never shown as a change.

## How sure we are

Two different things can be unclear, and we keep them apart:

- **What the DNA shows.** Unclear DNA is always "can't tell". We never guess here.
- **What a name means.** Here we show our best answer and label it: checked by a person,
  machine-checked, from a source but not validated, or an AI guess.

`confidence` in `alleles.py` works the label out from the row. `scripts/check_rows.py` proves that
the row tells the truth. For the last two labels, a missing change could be our mistake, so the
report says "expected change not seen" and doesn't call the label wrong.

## The web page

`web/app.js` takes the file and label and shows the answer. `web/worker.js` loads Pyodide
(Python built to run in a browser) and calls the same `analyse` function as the command line.
So a fix in `genotype_check/` fixes both. JavaScript never makes a biology decision.

The page gets two answers. `analyse` checks the label, which is quick, so that shows first.
`survey_genome` then compares every gene and adds to the same result. Each check has a number,
so if you change the file or label halfway, the page ignores the old answer when it arrives.

`web/photo.js` handles a photo of the label. Tesseract, a free text reader, turns it into words.
Then `label_photo.py` fixes look-alikes such as `recAl` → `recA1`, but only for names in our
table. An unclear read leaves the box empty: a misread label would give a wrong verdict.

`reference/MG1655_genes.gb` holds just the genes we check, cut from the full genome. After
adding an allele in a new gene, run `uv run python scripts/build_reference.py`, or the tool will stop.

`plan.html` is separate. `scripts/plan_page.py` turns `docs/PLAN.md` into that page each time the
site is built, and counts the checked rows straight from the tables. It draws the diagrams itself.
If the plan uses Markdown it doesn't know, the build stops and says which line.

## The one idea to understand: offsets

Cut the reference gene into overlapping 21-letter words and look for each in the genome.
For every match, subtract: position in genome − position in gene. That's the offset.

- **Same offset on both sides of a codon:** the gene lines up, so we can read that codon.
- **Offset jumps by about 1,336 partway through:** that much extra DNA is in the gene.
  If it matches IS2, that's `relA1`. (IS2 is 1,331 letters, plus a few copied at the join.)
- **Only a few words in a row match somewhere:** ignored. Short pieces turn up by chance.
- **Offset drops by 93 partway through:** that much DNA is gone. If the protein across the join
  is right too, that's the M15 deletion.
- **Big deletions** use the same trick on the DNA either side of the missing genes. If those two
  pieces are 97,240 bp closer together than in MG1655, that much is gone.
- **Two copies of a gene:** each copy's left side goes with its own right side. If the copies give
  different answers, we can't tell.
- **A row of Ns:** the assembler didn't know what was there, or how much. We can't tell either.
- **No match on one side:** the assembly breaks there, so we can't tell.

## Check yourself

1. Why is `recA1` at codon 161 here, when its source says Gly 160?
2. A strain has a new stop codon in *recA*. What will the report say, and why not `recA1`?
3. Change `WORD` to 5 in `evidence.py`. What do you expect to happen? Try it, then undo it.
