# Genotype check
Checks whether an *E. coli* K-12 strain's genome matches the genotype on its label. Plain Python,
which also runs in the browser at https://genotype-check.vercel.app.

# Start here
- Read `docs/PLAN.md` before you plan anything. It governs this project: where we are, what's next,
  what's blocked, what's deferred.
- For work on a feature, also read its spec in `docs/specs/`.
- How the code works: `docs/HOW_IT_WORKS.md`. Why it's like that: `docs/DECISIONS.md`.

# Teach me as we build
- I'm a biologist. I need to understand and maintain this code without you.
- Before editing: explain the plan in plain English, then wait for my OK.
- Work in small steps. Prefer simple, readable code over clever code.
- Every function gets type hints and a docstring saying what it does and why.
- Follow `docs/PYTHON_PRACTICES.md`. Explain any Python feature I may not have seen.
- After each step: walk me through the diff, then ask me one question to check I understood.

# Who decides what
**Ask me first, every time:**
- Biology: what an allele means, what counts as proof, or anything that changes a verdict.
- Sources: using a paper, website or dataset whose terms are missing or unclear.
- Words people read: the page, the report, the verdicts.
- Design: what the page shows first, or how you move around it.
- Privacy: anything that would send a genome or photo off the user's computer.
- Data format: the columns of `alleles.csv`.
- A new dependency: say what it does, who maintains it, and what we'd write instead.
  Add it with `uv add`, never `pip install`.
- Commits, pushes and merges. `main` is the live site.

When you ask, tell me: what you found, what's blocking you, the options with your pick, and one
specific question. Also stop and ask if you've tried three times and it still doesn't work.

**You decide.** Once I've OK'd the plan, don't stop to ask about these:
- Names, file layout and structure inside the code, and which tests to add.
- Fixing a bug you caused, style fixes, and speedups that give identical results.
- Updating the docs to match what we did.

# Keep the plan true
- If the work changes status, scope, a dependency or a decision, update `docs/PLAN.md` in the same
  branch. Log major choices in `docs/DECISIONS.md`, and keep `docs/HOW_IT_WORKS.md` current.
- New feature or milestone: write a spec from `docs/specs/TEMPLATE.md` and get my OK before coding.
- If the code and its spec disagree, tell me. Don't quietly change either one to match.
- **Never drop work silently.** If you skip, shorten, fake or put off anything, add it to "Deferred"
  in `docs/PLAN.md`, and end that message with a **Deferred** list: what, why, and what would
  unblock it. If nothing was deferred, say "Deferred: nothing".
  Waiting for my answer isn't deferring.

# Rules for this project
- Code decides the genotype, never an AI model. Every effect shown comes from `alleles.csv`, with
  its source, or marked as an AI guess.
- Missing or unclear evidence is "can't tell", never "absent".
- Rows may go live before a person checks them, but never look surer than they are. Follow
  `docs/BUILDING_THE_TABLE.md`. If you wrote a row from what you know, leave `source` empty: that
  makes it an "AI guess". Never add a source you didn't read.
- Unclear DNA is never a guess. Guessing is for what a name means, not for what the genome shows.
- Never fill in `checked_by`. Only a person who has read the source does that.
- The survey describes changes. It never gives them an allele name.
- Codon numbers count the start Met as 1. Papers often don't.
- Harmless K-12 lab strains only.
- Don't bulk-copy a website or paper. Credit every source in `docs/SOURCES.md`.
- Keep PDFs and genomes out of Git. The one exception is the web example, `web/NEB5alpha.fasta.gz`.

# Before you say you're done
- Bug fix: add a failing test with a known answer first.
- Whole-genome tests: write the expected answer from the label or paper before running the code.
- Run `uv run python scripts/check.py --fix` and show me the result.
- Never silence a check (`noqa`, `type: ignore`, skipped or deleted tests) without my OK.
- Work on a branch, not `main`.
