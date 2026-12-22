"""Tidy up label text that was read from a photo.

Text readers mix up letters and digits that look alike, such as recA1 and recAl.
We only fix a word when it could be nothing but an allele from our own table. We
never guess at anything else, because a wrong "fix" would change the label.
"""

import re

# Characters that look alike on a small tube label, all turned into one of the group.
_LOOKALIKES = str.maketrans({"l": "1", "I": "1", "|": "1", "!": "1", "i": "1", "O": "0", "o": "0"})


def _shape(word: str) -> str:
    """Return what a word looks like once look-alike characters are treated as the same."""
    return word.translate(_LOOKALIKES).lower()


def tidy_label(text: str, names: list[str]) -> tuple[str, list[str]]:
    """Clean up text read from a label photo.

    Returns the label on one line, and a note for each fix, such as "recAl → recA1",
    so that the person can check it against the photo.
    """
    by_shape = {_shape(name): name for name in names}
    words, fixes = [], []
    for raw in text.split():
        if not re.search(r"\w", raw) and raw not in ("+", "-"):
            continue  # stray marks from the edge of the label
        # Split off brackets and commas, so gyrA96(NalR) and "recAl," still match.
        word = re.split(r"[(\[,;.]", raw, maxsplit=1)[0]
        rest = raw[len(word) :]
        name = by_shape.get(_shape(word))
        if name and name != word:
            fixes.append(f"{word} → {name}")
            word = name
        words.append(word + rest)
    return " ".join(words), fixes
