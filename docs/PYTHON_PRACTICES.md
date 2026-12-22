# Python practices in this repo

What we do, why, and where to see it. One command checks all of it:

    uv run python scripts/check.py --fix

GitHub runs the same checks on every push, using `.github/workflows/checks.yml`.

## The tools

| Tool | What it does | Why bother |
|---|---|---|
| **uv** | Installs Python and packages for this project only | Same versions on your computer, mine and GitHub |
| **Ruff** | Formats code and spots common mistakes | No time spent on style; catches typos early |
| **mypy** | Checks that types fit together | Finds "that was text, not a number" before you run it |
| **pytest** | Runs the tests | Proves the answers are still right after a change |

`pyproject.toml` holds all the settings. `uv.lock` records exact versions: commit it, never edit
it by hand. Use `uv add NAME` for a package the tool needs and `uv add --dev NAME` for one only
developers need. Don't use `pip install`: it changes your computer without recording it here.

## Habits, with an example of each

**Say what goes in and what comes out.** The type hints below tell you it takes DNA text and
gives back text. See `sequences.py`.

```python
def reverse_complement(dna: str) -> str:
    """Return the sequence of the opposite DNA strand, read in its own direction."""
```

**Give structured things a name.** `allele.codon` is clearer than `row[4]`. See the `Allele`
dataclass in `alleles.py`. `frozen=True` means it can't be changed by accident.

**Limit the possible answers.** `Status` in `evidence.py` allows three values, so mypy catches
a typo like `Status.PRESNT`.

**Keep reading, deciding and printing apart.** `sequences.py` reads, `evidence.py` decides,
`report.py` words it. That's why the web page and command line can share one brain.

**Stop loudly.** Bad input raises an error saying what to fix. Never write `except: pass`: a
hidden error in research code becomes a wrong result.

**Open text files with `encoding="utf-8"`.** Otherwise Δ can break on Windows. Use `Path`, not
glued-together strings, for file names.

**Test known answers.** Decide the right answer yourself before running the code. If you copy
whatever the code printed into the test, you've only proved it agrees with itself.

```python
def test_other_change_at_the_same_codon_is_not_the_allele(check: Check) -> None:
    result = check(genome(gyrA=swap("gyrA", 87, "TAC")))  # we put in a different change
    assert verdict(result, "gyrA96") == "not present"  # so this must not be gyrA96
```

`@pytest.mark.parametrize` runs one test on several cases. `@pytest.fixture` does shared setup.

**Never commit secrets, patient data or unpublished genomes.** Git keeps them even after you
delete the file. `data/` is ignored for this reason.

## Making a change

1. `git switch main`, `git pull`, then `git switch -c short-name`.
2. Write a test that fails because the feature or fix isn't there yet.
3. Change the code until it passes. Read every line, and ask about any you can't explain.
4. Run the check command above.
5. Commit with a message saying what changed and why. Push, and open a pull request.
6. Merge when the checks are green and someone has read it.

## Try it

1. In `evidence.py`, change `Status.ABSENT` to `Status.ABSNT` once. Which tool notices?
2. Set `MIN_RUN = 1` in `evidence.py`. Which test fails, and what real problem does it guard?
3. Remove a `-> str` from any function. What does the check say?

Undo each with `git restore genotype_check`.
