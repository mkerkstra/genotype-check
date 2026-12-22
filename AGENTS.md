# Teach me as we build
- I'm a biologist. I need to understand and maintain this code without you.
- Before editing: explain the plan in plain English, then wait for my OK.
- Work in small steps. Prefer simple, readable code over clever code.
- Every function gets type hints and a docstring saying what it does and why.
- Follow docs/PYTHON_PRACTICES.md. Explain any Python feature I may not have seen.
- After each step: walk me through the diff, then ask me one question to check I understood.
- Keep docs/HOW_IT_WORKS.md current. Log major choices in docs/DECISIONS.md.

# Rules for this project
- Code decides the genotype, never an AI model. Every effect shown comes from alleles.csv, with its source.
- Missing or unclear evidence is "can't tell", never "absent".
- Never edit alleles.csv from memory. Propose rows in candidates.csv, following docs/BUILDING_THE_TABLE.md.
- Never fill in `checked_by`. Only a person who has read the source does that.
- The survey describes changes. It never gives them an allele name.
- Whole-genome tests: write the expected answer from the label or paper before running the code.
- Codon numbers count the start Met as 1. Papers often don't.
- Don't bulk-copy a website or paper without checking its terms. Keep PDFs and genomes out of Git.
  The one exception is the web example, `web/NEB5alpha.fasta.gz`.
- Bug fix: add a failing test with a known answer first.
- Before saying you're done, run `uv run python scripts/check.py --fix` and show me the result.
- Never silence a check (`noqa`, `type: ignore`, skipped or deleted tests) without my OK.
- Ask before adding a dependency: say what it does, who maintains it, and what we'd write instead.
  Add it with `uv add`, never `pip install`.
- Work on a branch, not main.
- Leave commits and pushes to me unless I ask.
