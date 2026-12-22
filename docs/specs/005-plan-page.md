# 005: Designed plan page

**Status:** Built. **Written:** after the code, from what it does today.

## Why
People read a plan more readily when it's laid out for them. Agents, and anyone reviewing a change,
need plain text. Two hand-kept copies would drift apart.

## What it does
- Turns `docs/PLAN.md` into `plan.html` each time the site is built.
- Draws the stages as tubes: full is done, part full is now, empty is later. Words say the same.
- Counts the rows a person has checked, from `alleles.csv` and `candidates.csv`.
- Draws the plan's diagrams itself, and moves only once, unless the reader asked for less motion.

## What it doesn't do
- Handle all of Markdown. On anything the plan doesn't use yet, the build stops and names it.
- Let anyone edit the plan on the page. It links to the file instead.

## How we'll know it works
`tests/test_plan_page.py` checks that every sentence of the plan is on the page, that its links lead
somewhere, and that Markdown it can't show is refused. How it looks was checked by eye, at phone and
desktop widths, in light and dark.

## Decisions
- **Made:** `docs/PLAN.md` is the only copy anyone edits. Why is in [DECISIONS.md](../DECISIONS.md).
- **Open:** none.

## Deferred
- Safari, a real phone and a screen reader, with the rest of the site.
