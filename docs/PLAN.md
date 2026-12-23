# Project plan

**This document governs the project.** If it disagrees with anything else, fix one of them.

| Owner | Last checked against the code | Read it again when |
|---|---|---|
| The biologist who maintains this. *Name to be added* | 2026-12-22 | A stage ends, an allele row is approved, or the lab answers an open question |

## In short

**Goal:** a biologist can find out whether a K-12 strain is what its tube says, and can trust and
maintain the tool that tells them.

**Where we are:** stage 2 of 4. The tool works and is [live](https://genotype-check.vercel.app).
What's missing is people: no one has checked the allele table against the original papers.

**Next step:** a biologist checks the five live rows and the three proposed ones.

## Stages (draft)

> **These stages are a draft.** An AI wrote them from the code and docs, after the first version was
> built. They aren't settled until the owner answers question 1.

```mermaid
flowchart LR
    S1["<b>1. MVP</b><br/>Check five named alleles<br/>in one genome<br/><i>Done</i>"]
    S2["<b>2. Trusted</b><br/>Every row checked by a person<br/>Tried on our own strains<br/><i>We are here</i>"]
    S3["<b>3. Useful to the lab</b><br/>The alleles our strains carry<br/>Several strains at once<br/><i>Not started</i>"]
    S4["<b>4. Full version</b><br/>Raw reads, plasmids<br/>A record of each check<br/><i>Ideas only</i>"]
    S1 --> S2 --> S3 --> S4
    classDef done fill:#d9f2e3,stroke:#1f7a4d,color:#10301f
    classDef now fill:#e7dcff,stroke:#5b2fb0,color:#24104f,stroke-width:3px
    classDef later fill:#f1f1f4,stroke:#77778a,color:#2b2b36
    class S1 done
    class S2 now
    class S3,S4 later
```

| Stage | It's finished when |
|---|---|
| 1. MVP | A label and a genome give a verdict for each named allele, with evidence. **Done**, along with four things from later: the survey of every gene, the web page, label photos and deletions |
| 2. Trusted | Every row in `alleles.csv` has initials in `checked_by`. Three of our own strains give the right answer, written down beforehand. Someone in the lab has used it on a phone |
| 3. Useful to the lab | It covers the named alleles on most of our labels. A person can check a batch in one go |
| 4. Full version | To be decided after stage 3, from what the lab asks for |

**Why this order:** more alleles or more strains would only spread wrong answers faster if the table
is wrong. So trust comes before size. Stage 3 waits for real use, because we'd otherwise be guessing
which alleles the lab needs.

Don't start a stage 3 feature while stage 2 is open, unless a person decides to.

## What's built

| Feature | State | Spec |
|---|---|---|
| Check the label's named alleles | Live | [001](specs/001-label-check.md) |
| Compare every gene with MG1655 | Live | [002](specs/002-gene-survey.md) |
| Named deletions | Built. Waiting for a person to approve the rows that use it | [003](specs/003-deletions.md) |
| Read a label from a photo | Live | None yet, see [Deferred](#deferred) |
| Start from raw reads | Draft. Nothing built | [004](specs/004-raw-reads.md) |
| Show this plan as a designed page | Live | [005](specs/005-plan-page.md) |

## Critical dependencies

What has to be true first. A solid arrow blocks; a dotted one only helps.

```mermaid
flowchart TD
    P["MISSING<br/>A person who reads the papers"] --> T["A trusted allele table"]
    O["Papers we're allowed to use"] --> T
    T --> V["Verdicts people can rely on"]
    G["MISSING<br/>Assembled genomes of our own strains"] --> V
    V --> L["The lab uses it"]
    N["MISSING<br/>How many people<br/>and strains?"] --> B["Batch checks: how big, and where results live"]
    B --> L
    E["ECGRC's OK to reuse records"] -.-> T
    classDef block fill:#ffe3dc,stroke:#b3402a,color:#4a160b
    classDef other fill:#f1f1f4,stroke:#77778a,color:#2b2b36
    class P,G,N block
    class O,T,V,L,B,E other
```

Only people can supply the ones marked MISSING.

| We depend on | If it goes wrong |
|---|---|
| A person to check rows | AI proposes rows faster than anyone can check them. The page says which are unchecked |
| MG1655 (NC_000913.3) as the reference | Every codon number is tied to this version. Changing it means rechecking every row |
| Pyodide and Tesseract, from jsDelivr | If it's down, the page can't check anything. The command line still works |
| Vercel's free plan | The repo must stay public for everyone's commits to publish |

## Decisions

### Open: a person needs to answer

| # | Question | Who | What it blocks |
|---|---|---|---|
| 1 | Are these the right stages, in the right order, with the right finish lines? | Owner | What we work on next |
| 2 | Are the five live rows right? | Biologist | Stage 2 |
| 3 | Is hsdR17 the same change in every strain, or only in XL1-Blue? | Biologist | Approving that row |
| 4 | Do all the listed spellings of M15 mean the same deletion? | Biologist | Approving that row |
| 5 | Is `Δ(argF-lacZ)U169` the same as the paper's `Δ(argF-lac)169`? | Biologist | Approving that row |
| 6 | One copy deleted, one whole: is "can't tell" right? It affects XL1-Blue | Biologist | Nothing. It's the safe answer for now |
| 7 | How many people will use this, on how many strains? | Lab | Stage 3 |
| 8 | Does the lab get assembled genomes, or raw reads? | Lab | [Spec 004](specs/004-raw-reads.md) |
| 9 | If a gene has a normal copy and a changed one, should "Every gene" show the change? Today it counts as identical | Biologist | Nothing |
| 10 | Can a row go live before a person has checked it, if it's clearly marked? The five live rows already did | Owner | How fast the table can grow |

### Proposed: covering more names with less reading

Two AI reviews in December 2026 suggested ways to grow the table faster. **None of this is agreed or
built.** It's in the order we'd do it.

| Idea | What it saves | The catch |
|---|---|---|
| **1. A review card for each proposed row:** the paper's own words, the codon check, and which published genomes have the change | A person answers yes or no, without hunting through the paper | A genome that has the change supports a row, but doesn't prove it. Published strains don't always match their labels: NEB 5-alpha lists relA1 and doesn't have it |
| **2. Say more about names we have no row for:** "phoA is changed" or "phoA is identical to MG1655" | Useful for most labels, with no table at all | It can't say which allele it is. RNA genes such as glnV aren't compared, and `thi-1` doesn't name one gene |
| **3. Compare more published K-12 genomes** to find which change goes with which name | Finds leads for [LEADS.md](LEADS.md) | Related strains share many changes by descent, so sharing isn't proof |
| **4. Search open papers in bulk** for new rows | More rows to review | Only worth it once reviewing is quick. People are the bottleneck |

We'd keep one rule: **a person approves what a name means.** Several AI models agreeing isn't
evidence, because they learned from the same papers. The number to improve is approved rows per hour
of a biologist's time.

### Who decides

People decide biology, sources, wording, design, privacy, data format, new dependencies and what
gets published. The agent decides how the code is built, inside a plan someone approved. The full
list is in [AGENTS.md](../AGENTS.md).

For example, this is the only way an allele gets into the table:

```mermaid
flowchart LR
    A["AI finds the exact change<br/>in an open paper"] --> B["candidates.csv,<br/>with the paper's own words"]
    B --> C{"Code: is the quote real,<br/>and do the numbers fit?"}
    C -- No --> X["Rejected"]
    C -- Yes --> D{"Person: does the paper tie<br/>this name to this change?"}
    D -- No --> X
    D -- Yes --> E["alleles.csv,<br/>with their initials"]
```

### Made

[DECISIONS.md](DECISIONS.md) lists each choice, why, and what we turned down.

## Deferred

Work we know about and chose not to do yet. **Nothing gets dropped without a line here.**

| What | Why it's waiting | What would unblock it |
|---|---|---|
| Testing on a real phone, in Safari, and with a screen reader | The agent can't. It only tested phone-sized windows | A person with a phone |
| Testing the "copy report" button, and how long a first visit takes to load | Not done yet | Someone trying it on an ordinary connection |
| Testing the "not K-12" warning on the web page | Only tested in code | A non-K-12 genome that's fine to use |
| A record in each report of the file, the table version, the tool version and the date | It changes what the report says, so it needs a spec and an OK | The owner's OK. Worth doing before the table changes |
| Automatic tests of the web page itself | It needs a new dependency that drives a browser | The owner's OK |
| fhuA2, phoA8, thi-1 and glnV44 | No open source with the exact change, or a kind the table can't hold | [LEADS.md](LEADS.md) has the state of each |
| Alleles MG1655 itself carries, such as rph-1 | The table assumes the reference is normal | A person deciding how to show it |
| Three genes where we disagree with the NEB 5-alpha paper | The paper may use another version of the reference | Someone to compare the versions |
| One *lacZ* change can show under two names, `Δ(argF-lacZ)U169` and `Φ80Δ(lacZ)M15` | Both names contain *lacZ*, and we can't tell which one it belongs to | Approving those two rows |
| A saved test of deletions on real genomes | The rows aren't approved, so it was run by hand | Approving the rows |
| Collecting ECGRC records in bulk | Its site shows no reuse terms | A reply from contact@ecgrc.net |
| Fixing misread photos of the other spellings in `other_names` | It only corrects main names | Approving a row that has them |
| A spec for label photos | Small and working | The next change to it |
| Raw reads, plasmids, F factor, and DNA between genes | Outside the first version | Stage 4 |

## Risks

| Risk | What we do about it |
|---|---|
| A wrong row gives a confident wrong answer | Machine check, then a person, then initials |
| "Can't tell" gets read as "absent" | The page explains it. Tests check that unclear evidence never says "absent" |
| The published genome isn't the tube in the freezer | Stage 2 needs our own strains |
| Nobody can maintain it without AI | Plain code, [HOW_IT_WORKS.md](HOW_IT_WORKS.md), and an agent told to teach |
| Someone puts unpublished DNA in this public repo | Git ignores genome files and PDFs, and a test stops new ones from being merged. DNA pasted into another kind of file would still get through |

## Keeping this current

Update this file in the same pull request as the work. `tests/test_docs.py` fails if a spec isn't
listed here, or a link between our docs is broken. It can't tell whether the words are still true.
So read it from top to bottom at the moments listed at the top, and update the date.

[The designed version](https://genotype-check.vercel.app/plan.html) is built from this file each time
the site is published. Edit this one, never that one.
