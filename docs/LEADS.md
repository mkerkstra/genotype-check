# Leads for the allele table

Alleles worth adding next, and what is still missing. The first three rows are already live and
labeled with how sure we are. The rest aren't in `alleles.csv` yet.

"Seen in" is what our survey found in a published genome. That shows what the strain has,
not that the old name means that change.

| Allele | Seen in | What a source says | Still needed |
|---|---|---|---|
| hsdR17 | NEB 5-alpha: *hsdR* stops at codon 363 | NEB paper lists hsdR17. KRX paper reports normal *hsdR* in KRX and DH1. Achatz & Skerra 2024 tie the name to a stop at codon 363, in XL1-Blue | Live, machine-checked. A person to check it |
| phoA8 | NEB 5-alpha: 723 bp removed from *phoA* | NEB paper: a 723 bp in-frame deletion inside the gene | Its exact position |
| ΔlacZ58(M15) | NEB 5-alpha and DH10B: 93 bp removed near codon 11 | NEB paper places it on the Φ80 prophage. Achatz & Skerra 2024: codon 11 joined to codon 43 | Live, machine-checked. A person to check it, and that all its spellings mean the same change |
| glnV44 (supE44) | NEB 5-alpha: letter 35 of *glnX* is A, normally G. *glnX* is identical to *glnV* | Nothing read yet. An AI worked it out: the change makes the tRNA read UAG stops, which is what an amber suppressor does | Live as an AI guess. An open source, and whether the name covers either copy |
| fhuA2 | NEB 5-alpha: 1,338 bp added near codon 432 | NEB paper says IS2. The DNA matches no MG1655 mobile element, IS2 included | Someone to resolve the conflict |
| rfbD1 (was rfbC1) | NEB 5-alpha: 1 bp removed from *rfbD* | NEB paper: a frameshift in *rfbD* | The exact base |
| luxS11 | NEB 5-alpha: 1 bp removed from *luxS* | NEB paper lists it as defective | The exact base |
| rph-1 | MG1655 itself has it | NEB paper lists rph as wild type, and we see 1 extra bp | A table that allows "the reference is the mutant" |
| rpsL (StrR) | DH10B: K43R | Nothing read yet | An open source |
| galK | DH10B: IS2 near codon 54 | Nothing read yet | An open source |

**Labels that don't match the published genome**

- NEB 5-alpha: `relA1` is on the supplier's list. The genome has a normal *relA*, and the genome
  paper's own genotype leaves relA1 out.
- DH10B: `galU` is on common labels. In the published genome the coding part of *galU* is
  identical to MG1655. We don't check the DNA around it. Another gal gene, *galE*, has
  S123F.
- KRX: its paper reports Leu232Pro in *recA* instead of the recA1 change.

**Where our survey and the NEB 5-alpha paper disagree**

- *abgR* and *yicJ*: the paper calls both wild type. We see R277W and S362N compared with MG1655.
- *ylbE*: the paper reports a frameshift. We see no change from MG1655.
- *crl* and *insH20*: the paper reports changes, but the survey doesn't cover them.

The paper may be comparing with a different version of the reference. Nobody has checked yet.

**Sources** (full credits in [SOURCES.md](SOURCES.md)), all open access under CC BY, read through Europe PMC's public API:

- NEB 5-alpha: Anton & Raleigh 2016, [PMC5105096](https://europepmc.org/article/PMC/PMC5105096)
- JM83, JM109 and XL1-Blue: Achatz & Skerra 2024, [PMC11148124](https://europepmc.org/article/PMC/PMC11148124)
- KRX: Schwarzhans et al. 2017, [PMC5624749](https://europepmc.org/article/PMC/PMC5624749)
- BW25113: Grenier et al. 2014, [PMC4200154](https://europepmc.org/article/PMC/PMC4200154), not
  used yet. Lists hsdR514, rph-1 and three deletions.

The DH10B paper (Durfee et al. 2008) isn't open for reuse, so we haven't copied from it.
