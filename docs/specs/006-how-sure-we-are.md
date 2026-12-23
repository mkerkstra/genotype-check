# 006: Say how sure we are of each name

**Status:** Built. **Written:** with the code, from what was asked for.

## Why
Names waited for a person to check them, and nobody had time. So a label full of real names came
back as "not checked". A best answer that people can see and correct is worth more, as long as
nobody mistakes it for a fact.

## What it does
- Every named allele shows one of four labels: checked by a person, machine-checked, from a source
  but not validated, or AI guess. It also lists which checks were done and which weren't.
- The label is worked out from what was checked. Nobody can type in a better one.
- A link opens a public form to correct an entry. It's filled in with our entry only.
- "Confirmed" is never used. We say "found".

## What it doesn't do
- **Guess what the DNA shows.** Gaps, unreadable bases and copies that disagree are still "can't tell".
- **Call a label wrong over a definition we haven't validated.** It says "expected change not seen".
- Give a percentage. We have nothing to base one on.
- Send the genome or label anywhere.

## How we'll know it works

| Known answer | Test |
|---|---|
| Each label needs exactly the checks it claims | `test_how_sure_we_are_depends_on_what_was_checked` |
| An invented quote is caught | `test_bad_row_is_rejected` |
| Every genome in `seen_in` really has the change | `test_every_row_says_truthfully_which_genomes_have_it` |
| A label is only called wrong if we trust the row | `test_the_label_is_only_called_wrong_if_we_trust_the_row` |

## Decisions
- **Made:** one table. A separate file of candidates only hid them.
- **Made:** several AI models agreeing doesn't raise the label. They learned from the same papers.
- **Open:** questions 2 to 5 and 10 in [the plan](../PLAN.md#decisions).

## Deferred
See [the plan](../PLAN.md#deferred).
