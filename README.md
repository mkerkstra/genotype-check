<p align="center"><a href="https://genotype-check.vercel.app"><img src="docs/images/banner.svg" width="900" alt="Does your strain match its label? A tube labeled recA1 endA1 relA1 is checked against its genome. recA1 and endA1 are found; the change expected for relA1 is not seen."></a></p>

# Genotype check

[![Checks](https://github.com/mkerkstra/genotype-check/actions/workflows/checks.yml/badge.svg)](https://github.com/mkerkstra/genotype-check/actions/workflows/checks.yml)

Check whether an *E. coli* K-12 lab strain really has the mutations on its label. Give it an assembled
genome; it reports the genotype, the evidence, and what it can't tell.

**[Try it in your browser](https://genotype-check.vercel.app)**. Your genome is never uploaded.

- **See where this is going:** [the project plan](https://genotype-check.vercel.app/plan.html), built from [this file](docs/PLAN.md)
- **Copy this setup for your own AI-assisted project:** [the agent setup guide](docs/AGENT_SETUP.md)
- **Understand the code:** [how it works](docs/HOW_IT_WORKS.md)
- **Check or add an allele:** [building the table](docs/BUILDING_THE_TABLE.md)

## What you get

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/result-dark.jpg">
  <img src="docs/images/result-light.jpg" alt="The result for NEB 5-alpha: the change expected for relA1 wasn't seen. The other seven names were found, each with how sure we are of it.">
</picture>

This is the published genome of NEB 5-alpha, a common lab strain. Its supplier lists `relA1`, but the
genome has a normal *relA*.

- **Named alleles**, such as `recA1`, come from `alleles.csv`. Each says how sure we are of what it means:
  checked by a person, machine-checked, from a source but not validated, or an AI guess.
- **Every other gene** is compared with MG1655 and described: deleted, cut short, interrupted by
  IS5, one amino acid changed, or a letter changed in an RNA gene. These have no allele name, because DNA alone can't tell you one.
  See [docs/LEADS.md](docs/LEADS.md) for names we may be able to add.

## How it decides

```mermaid
flowchart TD
    A["Find the gene in the genome"] --> B{"Can we read that spot clearly?"}
    B -- No --> T["CAN'T TELL"]
    B -- Yes --> C{"Is the exact change there?"}
    C -- Yes --> D{"Is it on the label?"}
    C -- No --> E{"Is it on the label?"}
    D -- Yes --> OK["FOUND, ON LABEL"]
    D -- No --> X["FOUND, NOT ON LABEL"]
    E -- Yes --> S{"Are we sure what the name means?"}
    S -- Yes --> N["CLAIMED, NOT FOUND"]
    S -- No --> U["EXPECTED CHANGE NOT SEEN"]
    E -- No --> Z["not present"]
    classDef good fill:#e7dcff,stroke:#5b2fb0,color:#24104f
    classDef bad fill:#fdeaf2,stroke:#c2185b,color:#5a0d2c
    classDef unsure fill:#f1f1f4,stroke:#77778a,color:#2b2b36
    class OK good
    class N,X bad
    class T,Z,U unsure
```

CAN'T TELL does **not** mean "no mutation". The genome file may have a gap or a break there, the gene
may be missing, or copies of it may disagree.

EXPECTED CHANGE NOT SEEN means that we looked in the right place and it wasn't there, but our idea of
what the name means isn't validated. So it could be our mistake. Don't throw out a strain over it.

**Think an entry is wrong?** [Tell us the right answer](https://github.com/mkerkstra/genotype-check/issues/new).
We'd rather be corrected than leave a name out.

## Tested on three published genomes

| Genome | Named alleles found | Label doesn't match |
|---|---|---|
| MG1655 (the reference) | None, and no other changes | |
| NEB 5-alpha (CP017100) | recA1, endA1, gyrA96, hsdR17, Δ(lacZ)M15, Δ(argF-lac)169, glnV44 | `relA1`: this genome has a normal *relA* |
| DH10B (CP000948) | recA1, endA1, relA1, Δ(lacZ)M15 | `galU`: the coding part of *galU* is identical to MG1655 |

These describe the published genomes, not every tube. For NEB 5-alpha, the survey agrees with
its [genome paper](https://europepmc.org/article/PMC/PMC5105096) on two deletions, two frameshifts
and three amino acid changes. It disagrees on three genes, listed in [docs/LEADS.md](docs/LEADS.md).

## Run it on your computer

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then in this folder:

    uv sync                                       # sets up the right Python and tools
    uv run genotype-check web/example.fasta       # try it on real NEB 5-alpha genes
    uv run genotype-check my_strain.fasta --label "recA1 endA1 gyrA96(NalR)"

`uv run python scripts/fetch_genomes.py` downloads three whole genomes to test with.

## Limits

- Eight named alleles so far. No person has checked any of them against its source yet. For other label names, it shows any change in the gene they refer to.
- Harmless K-12 lab strains only. Other strains get a warning or no survey.
- 54 repeated protein genes can't be told apart, and pseudogenes aren't surveyed.
- Needs an assembled genome, not raw reads. Short-read assemblies often break at
  insertions, so `relA1` may come back as CAN'T TELL.
- Not checked: plasmids, F factor, phages, and DNA between genes.

Every paper, genome and tool we use is credited in [docs/SOURCES.md](docs/SOURCES.md) and on the
web page. Allele facts are written in our own words, with a link to each source. ECGRC's site
shows no reuse terms, so ask them before copying records in bulk.

## Working on it

<details>
<summary><b>Change the code</b></summary>

Read [docs/PYTHON_PRACTICES.md](docs/PYTHON_PRACTICES.md) first. The short version:

    git switch -c my-change                       # work on a branch
    uv run python scripts/check.py --fix          # style, types and tests in one go
    # commit, push, open a pull request; GitHub runs the same checks

</details>

<details>
<summary><b>The web page, and how it's published</b></summary>

The same Python runs inside the visitor's browser, so a genome is never uploaded.

It shows the label answer first, then fills in every other gene. **Try NEB 5-alpha** checks that
strain's whole published genome, [CP017100.1](https://www.ncbi.nlm.nih.gov/nuccore/CP017100.1),
from `web/NEB5alpha.fasta.gz`. NCBI puts no limits on reusing GenBank records, but says that
submitters may hold rights. If they object, remove that file and the button.

    uv run python -m scripts.build_web               # collects everything into public/
    uv run python -m http.server -d public 8000      # then open http://localhost:8000

On a phone, **Take a photo of the label** reads the tube label into the label box, also without
uploading anything. It suits printed labels. Handwriting usually has to be typed in, and anything
it reads should be checked against the photo.

**`main` is the live site.** Vercel publishes https://genotype-check.vercel.app each time `main`
changes, and builds a preview for other branches. So use a pull request, and wait for the
checks to pass before merging: publishing doesn't wait for them.

Keep this repo public: on Vercel's free plan, a private one publishes only its owner's commits.
Never commit unpublished sequences or anything else private, because anyone can read it.

</details>

## License

Our code and docs are under the [MIT license](LICENSE): use them for anything, but keep the
notice. It doesn't cover other people's work in this repo, such as the genomes and the short
quotes from papers. [docs/SOURCES.md](docs/SOURCES.md) lists the terms for those.
