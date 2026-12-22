# 004: Start from raw reads

**Status:** Draft. Nothing is built. **Written:** before the code.

This one shows what a spec looks like *before* the work: mostly questions.

## Why
The tool needs an assembled genome. If the lab gets raw reads (FASTQ), someone has to assemble them
first, and short-read assemblies often break at insertions such as `relA1`.

## What it might do
- **In:** raw reads and a label.
- **Out:** the same verdicts as [001](001-label-check.md).

## What it won't do
- Change what a verdict means.
- Send reads to a server unless a person agrees to that first.

## How we'll know it works
Before any code, choose a strain that has both reads and a published genome. Write down its answers.
Both routes must agree, or say "can't tell".

## Decisions
All open, and all for a person:

| Question | Why it matters |
|---|---|
| Does the lab get raw reads at all? | If not, drop this spec |
| Short reads, long reads or both? | They need different tools |
| Use [breseq](https://github.com/barricklab/breseq), or assemble first and use what we have? | breseq is built for this, but it's one more thing to install and won't fit in the web page |
| Is the command line enough? | Read files are usually too big for a phone |

## Deferred
All of it, until the first question has an answer.
