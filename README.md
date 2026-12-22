# Genotype check

Check whether an *E. coli* K-12 lab strain really has the mutations on its label.
Give it an assembled genome; it reports the genotype, the evidence, and what it can't tell.

**Status: first version, tested on two real genomes.**

| Genome | Result |
|---|---|
| MG1655 (the reference itself) | No mutations, as expected |
| NEB 5-alpha (CP017100, a DH5α derivative) | `recA1`, `endA1` and `gyrA96` found. **`relA1` not found**, although the supplier lists it |

The normal *relA* gene is in that NEB 5-alpha genome letter for letter. ECGRC's DH5α record
doesn't list `relA1` either, and a [2017 paper](https://journals.asm.org/doi/10.1128/genomea.00933-17)
reports normal *relA* in the related strain DH1. This describes the published genome, not every tube.

Not yet shown: that the tool finds `relA1` in a real strain that has it.

## Run

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then in this folder:

    uv sync                                       # sets up the right Python and tools
    uv run genotype-check web/example.fasta       # try it on real NEB 5-alpha genes
    uv run genotype-check my_strain.fasta --label "recA1 endA1 gyrA96(NalR)"

`uv run python scripts/fetch_genomes.py` downloads two whole genomes to test with.

## Change the code

Read [docs/PYTHON_PRACTICES.md](docs/PYTHON_PRACTICES.md) first. The short version:

    git switch -c my-change                       # work on a branch
    uv run python scripts/check.py --fix          # style, types and tests in one go
    # commit, push, open a pull request; GitHub runs the same checks

## The web page

The same Python runs inside the visitor's browser, so a genome is never uploaded.

    uv run python scripts/build_web.py               # collects everything into public/
    uv run python -m http.server -d public 8000      # then open http://localhost:8000

On a phone, **Take a photo of the label** reads the tube label into the label box, also without
uploading anything. It suits printed labels. Handwriting usually has to be typed in, and anything
it reads should be checked against the photo.

**`main` is the live site.** Vercel publishes https://genotype-check.vercel.app each time `main`
changes, and builds a preview for other branches. So use a pull request, and wait for the
checks to pass before merging: publishing doesn't wait for them.

Keep this repo public: on Vercel's free plan, a private one publishes only its owner's commits.
Never commit unpublished sequences or anything else private, because anyone can read it.

## Reading the verdicts

| Verdict | Meaning |
|---|---|
| CONFIRMED | On the label, and in the genome |
| CLAIMED, NOT FOUND | On the label, but the genome doesn't have that change |
| FOUND, NOT ON LABEL | In the genome, missing from the label |
| CAN'T TELL | Not enough evidence. This does **not** mean "no mutation" |

## Limits

- Five alleles so far. Label names outside `alleles.csv` are listed as not checked.
- `hsdR17` is always CAN'T TELL: no source we found gives its exact change. NEB 5-alpha has an
  early stop in *hsdR* (W363*), a good lead, but no source ties it to that name yet.
- Needs an assembled genome, not raw reads. Short-read assemblies often break at
  insertions, so `relA1` may come back as CAN'T TELL.
- Not checked: plasmids, F factor, phages, and changes outside these genes.

Allele facts are written in our own words, with a link to each source. ECGRC's site
shows no reuse terms, so ask them before copying records in bulk.
