# Decisions

| Choice | Why | Instead of |
|---|---|---|
| Match known alleles from a table | Allele names are historical, so they can't be worked out from sequence | Naming any *recA* mutation `recA1` |
| Take an assembled genome first | That was the stated need, and it runs with no installs | breseq on raw reads: more sensitive, and the likely next step |
| Look only at the genes in the table. *Changed later: see the survey, below* | Small enough to read and check by hand | Comparing the whole genome |
| Check every row against MG1655 | Papers number codons differently; catches off-by-one | Trusting the table |
| Keep `hsdR17` with no definition | Honest about the gap, and still shows any *hsdR* change | Leaving it out, or guessing |
| AI proposes rows, a person approves. *Changed later: see provisional rows, below* | One wrong row gives confident wrong answers | Letting AI fill in the table |
| Let rows go live before a person checks them, and say how sure we are of each | A visible guess gets corrected; a missing name gets silence. People were the bottleneck | Waiting for a person, or showing every row as equally true |
| Work out how sure we are from what was checked | Nobody can type in a better label than the row has earned | A column someone fills in, or a percentage we have no data for |
| Don't call a label wrong over a definition we haven't validated | Someone could throw out a good strain because of our mistake | One wording for every missing change |
| Find an RNA gene by the DNA on both sides of it | Most tRNAs have identical copies, so the gene alone can't tell you which one you found | Leaving RNA genes out, as we did at first |
| Count a named RNA change in any identical copy | The copies do the same job, and NEB 5-alpha's change is in glnX, not glnV | Looking only in the gene the name mentions |
| Run the check in the browser | Unpublished genomes stay on the user's computer, and there's no server to run | Uploading to a server |
| Load Pyodide from a public CDN (jsDelivr) | Nothing extra to host; version is pinned | Bundling it. Downside: the page needs that CDN to be up |
| uv, Ruff, mypy and pytest for development | Widely used, and one command runs them all | More tools, or none. The tool itself still needs only Python |
| Python 3.14 for development, 3.12 or newer to run it | 3.14 is what the web page's Pyodide uses | Whatever each computer happens to have |
| Read label photos on the phone with Tesseract | Free, and the photo stays private | An AI vision service: likely better with handwriting, but it needs an account, costs money and uploads the photo |
| Survey every gene, but never name what it finds | Works without a table of names, and a name needs a source | Guessing the allele from its gene |
| Work out repeated words once, when building the reference | Repeats caused false changes in genes that were fine | Checking for repeats on every run |
| Show the label answer first, and every gene in a second tab | "Is this the right strain?" is the question on the bench; 200 changes would bury it | One long page, or a list with a separate detail screen |
| Keep one whole genome in Git, for the web example | The real check on a real genome, and the tests can run it on GitHub | Five cut-out genes, which can't show the survey; or downloading it from NCBI on every build |
| Skip what's already explained: jump past identical genes, and read every 10th word for the label check | Several times faster in plain Python, with the same answers on every genome we tried | NumPy or a compiled aligner: faster still, but a big download and harder to follow |
| Measure big deletions from the DNA on both sides | Works even when a prophage brought some of the genes back, as in NEB 5-alpha | Asking whether each gene is missing |
| If one copy of a gene has a deletion and another is whole, say "can't tell" | Safe. It means XL1-Blue's M15, on its F plasmid beside a damaged *lacZ*, won't be confirmed | Counting any one copy as proof |
| Call a stretch missing at the ends of a file "not found", not "deleted" | A file that stops early looks the same as a circle cut open at a deletion | Assuming one long contig is the whole circle |
| Credit every source in one file, and on the page | Open licenses require it, and it lets people check us | Links in the table alone |
| Keep one plan that governs the project, in Markdown, and build the designed page from it | A pull request shows exactly what changed, and the page can't fall behind | Designing the page by hand: a second copy that goes stale |
| Write the small converter for that page ourselves | It only handles what the plan uses, and stops on anything else, so there's no new dependency | A Markdown package plus Mermaid, which our security settings would block |
| Read papers through Europe PMC, and only CC BY ones | It's built for programs, and the license allows reuse | Getting around a publisher's block |
