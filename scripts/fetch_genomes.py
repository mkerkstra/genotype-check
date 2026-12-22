"""Download the known-answer genomes from NCBI into data/ (needs internet)."""

from pathlib import Path
from urllib.request import urlopen

DATA = Path(__file__).resolve().parent.parent / "data"
URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=nuccore&id={}&rettype={}&retmode=text"
GENOMES = [  # file name, NCBI accession, format, words its first line must contain
    ("MG1655.gb", "NC_000913.3", "gbwithparts", "NC_000913"),
    ("MG1655.fasta", "NC_000913.3", "fasta", "MG1655"),
    ("NEB5alpha.fasta", "CP017100", "fasta", "5-alpha"),
    ("DH10B.fasta", "CP000948", "fasta", "DH10B"),
]


def fetch() -> None:
    """Download each file we don't have, and check it is the strain we meant."""
    for name, accession, kind, expected in GENOMES:
        path = DATA / name
        if path.exists():
            print(f"{name}: already here")
            continue
        with urlopen(URL.format(accession, kind), timeout=300) as reply:
            text = reply.read().decode()
        first = text.split("\n", 1)[0]
        if expected not in first:
            raise SystemExit(
                f"{accession} isn't what we expected. Its first line is: {first[:200]}"
            )
        path.write_text(text, encoding="utf-8")
        print(f"{name}: {len(text) / 1e6:.1f} MB  {first[:90]}")


if __name__ == "__main__":
    fetch()
