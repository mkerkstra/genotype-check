"""Known-answer tests on a small made-up genome, where we know every mutation.

The made-up genes have the real alleles' amino acids at the real positions, so
the shipped alleles.csv is what gets tested.
"""
import random
import tempfile
import unittest
from pathlib import Path

from genotype_check.__main__ import ROOT, run
from genotype_check.report import parse_label
from genotype_check.sequences import CODONS, read_fasta, reverse_complement, translate
from scripts.check_candidates import problems

TABLE = ROOT / "alleles.csv"
R = random.Random(1)


def dna(n):
    """Random DNA of length n."""
    return "".join(R.choice("ACGT") for _ in range(n))


def gene(codons, fixed=()):
    """A random gene with chosen codons at chosen positions (counting the start as 1)."""
    out = ["ATG"] + [R.choice([c for c in CODONS if CODONS[c] != "*"]) for _ in range(codons - 2)] + ["TAA"]
    for position, codon in fixed:
        out[position - 1] = codon
    return "".join(out)


GENES = {"recA": gene(353, [(161, "GGT")]), "endA": gene(235, [(208, "GAA")]),
         "gyrA": gene(875, [(87, "GAC")]), "relA": gene(744), "hsdR": gene(1170)}
IS2 = dna(1331)


def genome(**changed):
    """Lay the genes out with spacers. recA goes on the reverse strand. IS2 has its own copy."""
    rng = random.Random(2)
    spacer = lambda: "".join(rng.choice("ACGT") for _ in range(500))
    parts = [spacer()]
    for name, seq in {**GENES, **changed}.items():
        parts += [reverse_complement(seq) if name == "recA" else seq, spacer()]
    return "".join(parts + [IS2, spacer()])


def genbank(dna_text):
    """Write the reference in GenBank layout."""
    lines = ["LOCUS       TEST", "FEATURES             Location/Qualifiers"]
    for name, seq in GENES.items():
        flipped = name == "recA"
        at = dna_text.index(reverse_complement(seq) if flipped else seq)
        where = f"{at + 1}..{at + len(seq)}"
        lines += [f"     CDS             {f'complement({where})' if flipped else where}",
                  f'                     /gene="{name}"']
    at = dna_text.index(IS2)
    lines += [f"     mobile_element  {at + 1}..{at + len(IS2)}",
              '                     /mobile_element_type="insertion sequence:IS2A"', "ORIGIN"]
    lines += [f"{i + 1:9} {dna_text[i:i + 60].lower()}" for i in range(0, len(dna_text), 60)]
    return "\n".join(lines + ["//", ""])


def swap(name, codon, new):
    """Return a gene with one codon replaced."""
    i = (codon - 1) * 3
    return GENES[name][:i] + new + GENES[name][i + 3:]


def insert(name, codon, piece, copied=5):
    """Insert DNA after a codon, copying a few bases at the join as real elements do."""
    i = codon * 3
    return GENES[name][:i + copied] + piece + GENES[name][i:]


class GenotypeTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        (self.dir / "ref.gb").write_text(genbank(genome()))

    def report(self, *contigs, label=None, table=TABLE):
        """Write the contigs as FASTA and run the real program on them."""
        path = self.dir / "g.fasta"
        path.write_text("".join(f">c{n}\n{c}\n" for n, c in enumerate(contigs)))
        return run(path, self.dir / "ref.gb", table, label)

    def verdict(self, text, allele):
        """Pull one allele's verdict out of the report."""
        return next(l.split(maxsplit=1)[1] for l in text.splitlines() if l.startswith(allele + " "))

    def test_reference_against_itself_has_no_mutations(self):
        text = self.report(genome())
        self.assertIn("none found", text)
        for a in ("recA1", "endA1", "gyrA96", "relA1"):
            self.assertEqual(self.verdict(text, a), "not present")
        for g in GENES:
            self.assertIn(f"  {g}: none", text)

    def mutant(self):
        return genome(recA=swap("recA", 161, "GAT"), endA=swap("endA", 208, "AAA"),
                      gyrA=swap("gyrA", 87, "AAC"), relA=insert("relA", 85, IS2))

    def test_finds_all_four_on_either_strand(self):
        for dna_text in (self.mutant(), reverse_complement(self.mutant())):
            self.assertIn("alleles only): endA1 gyrA96 recA1 relA1\n", self.report(dna_text))

    def test_insertion_works_with_or_without_copied_bases_and_backwards(self):
        for copied in (0, 3, 5, 9):
            for piece in (IS2, reverse_complement(IS2)):
                text = self.report(genome(relA=insert("relA", 85, piece, copied)))
                self.assertEqual(self.verdict(text, "relA1"), "FOUND", copied)

    def test_other_change_at_the_same_codon_is_not_the_allele(self):
        text = self.report(genome(gyrA=swap("gyrA", 87, "TAC")))
        self.assertEqual(self.verdict(text, "gyrA96"), "not present")
        self.assertIn("gyrA: D87Y", text)

    def test_wrong_insertion_is_not_called_relA1(self):
        text = self.report(genome(relA=insert("relA", 85, dna(1331))))
        self.assertEqual(self.verdict(text, "relA1"), "not present")
        self.assertIn("isn't a full IS2", text)

    def test_label_is_compared(self):
        text = self.report(genome(endA=swap("endA", 208, "AAA")), label="recA1 thi-1")
        self.assertEqual(self.verdict(text, "recA1"), "CLAIMED, NOT FOUND")
        self.assertEqual(self.verdict(text, "endA1"), "FOUND, NOT ON LABEL")
        self.assertIn("NOT CHECKED (not in alleles.csv): thi-1", text)
        text = self.report(genome(recA=swap("recA", 161, "GAT")), label="recA1")
        self.assertEqual(self.verdict(text, "recA1"), "CONFIRMED")

    def test_new_mutation_is_reported_but_not_named(self):
        text = self.report(genome(recA=swap("recA", 200, "TGG" if translate(GENES["recA"])[199] != "W" else "GCT")))
        self.assertEqual(self.verdict(text, "recA1"), "not present")
        self.assertRegex(text, r"recA: [A-Z]200[A-Z]")

    def test_missing_evidence_is_never_called_absent(self):
        full = genome()
        at = full.index(GENES["gyrA"]) + 86 * 3
        cases = {"unreadable bases": [full[:at] + "NNN" + full[at + 3:]],
                 "contig break": [full[:at], full[at:]],
                 "gene missing": [full.replace(GENES["gyrA"], "")]}
        for why, contigs in cases.items():
            self.assertEqual(self.verdict(self.report(*contigs), "gyrA96"), "CAN'T TELL", why)

    def test_split_insertion_is_cant_tell(self):
        full = genome(relA=insert("relA", 85, IS2))
        at = full.index(GENES["relA"][:255]) + 700
        self.assertEqual(self.verdict(self.report(full[:at], full[at:]), "relA1"), "CAN'T TELL")

    def test_disagreeing_copies_are_cant_tell(self):
        self.assertEqual(self.verdict(self.report(genome(), swap("gyrA", 87, "AAC")), "gyrA96"), "CAN'T TELL")

    def test_short_chance_match_is_ignored(self):
        # Real MG1655 has a 22-letter piece of hsdR elsewhere. That isn't a second copy.
        piece = GENES["hsdR"][747:769]
        for stray in (piece, reverse_complement(piece)):
            self.assertIn("  hsdR: none", self.report(genome() + stray + dna(200)))

    def test_hsdR17_is_always_cant_tell(self):
        self.assertEqual(self.verdict(self.report(genome()), "hsdR17"), "CAN'T TELL")

    def test_off_by_one_table_is_refused(self):
        table = self.dir / "bad.csv"
        table.write_text(TABLE.read_text().replace("substitution,D,87,N", "substitution,D,88,N"))
        if translate(GENES["gyrA"])[87] == "D":
            self.skipTest("random gene happens to have D there")
        with self.assertRaisesRegex(ValueError, "Check the numbering"):
            self.report(genome(), table=table)

    def test_raw_reads_and_protein_are_refused(self):
        for text, words in (("@r1\nACGT\n+\nIIII\n", "raw reads"), (">p\nMKLEF\n", "aren't DNA")):
            path = self.dir / "x"
            path.write_text(text)
            with self.assertRaisesRegex(ValueError, words):
                read_fasta(path)

    def test_label_parsing(self):
        self.assertEqual(parse_label("F- Δ(argF-lac)169, hsdR17(rK- mK+) gyrA96(NalR)"),
                         ["F-", "Δ(argF-lac)169", "hsdR17", "gyrA96"])

    def test_candidates_need_a_real_quote_and_right_numbering(self):
        (self.dir / "p.txt").write_text("We found that GAC to AAC\nat codon 87 of gyrA is responsible.")
        row = dict(allele="gyrA96", gene="gyrA", kind="substitution", ref_aa="D", codon="87", alt_aa="N", element="",
                   effect="", source="", source_url="", text_file="p.txt", quote="GAC to AAC at codon 87")
        genes = GENES
        self.assertEqual(problems(row, self.dir, genes, {}), [])
        self.assertTrue(problems({**row, "quote": "Asp87 becomes Asn in gyrA96"}, self.dir, genes, {}))
        self.assertTrue(problems({**row, "ref_aa": "W"}, self.dir, genes, {}))


REAL = ROOT / "data"


@unittest.skipUnless((REAL / "NEB5alpha.fasta").exists() and (REAL / "MG1655.gb").exists(),
                     "run scripts/fetch_genomes.py to include the real-genome tests")
class RealGenomeTest(unittest.TestCase):
    def test_small_reference_gives_the_same_answers(self):
        for g in ("MG1655.fasta", "NEB5alpha.fasta"):
            self.assertEqual(run(REAL / g, REAL / "MG1655.gb", TABLE),
                             run(REAL / g, ROOT / "reference" / "MG1655_genes.gb", TABLE))

    def test_web_example_matches_the_full_genome(self):
        self.assertEqual(run(ROOT / "web" / "example.fasta", REAL / "MG1655.gb", TABLE),
                         run(REAL / "NEB5alpha.fasta", REAL / "MG1655.gb", TABLE))

    def test_mg1655_has_none(self):
        text = run(REAL / "MG1655.fasta", REAL / "MG1655.gb", TABLE)
        self.assertIn("none found", text)
        for g in GENES:
            self.assertIn(f"  {g}: none", text)

    def test_neb_5_alpha(self):
        """Its supplier lists relA1, but this genome carries the normal relA gene."""
        text = run(REAL / "NEB5alpha.fasta", REAL / "MG1655.gb", TABLE)
        self.assertIn("alleles only): endA1 gyrA96 recA1\n", text)
        self.assertIn("  relA: none", text)
        self.assertIn("  hsdR: W363*\n", text)


if __name__ == "__main__":
    unittest.main()
