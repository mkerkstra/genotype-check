# Sources and credits

Everything this project takes from someone else, and on what terms. The
[MIT license](../LICENSE) covers our own work, not what is listed here. Add a line here in the same
pull request that adds a source. None of these authors or organizations made or endorsed this tool.

## Genomes

| What | Where it's used | Credit | Terms |
|---|---|---|---|
| *E. coli* K-12 MG1655, [NC_000913.3](https://www.ncbi.nlm.nih.gov/nuccore/NC_000913.3) | `reference/` holds genes, RNA genes with the DNA beside them, and mobile elements cut out of it by `scripts/build_reference.py` | Sequence: Blattner FR et al. 1997. The complete genome sequence of *Escherichia coli* K-12. *Science* 277:1453-1462. [doi](https://doi.org/10.1126/science.277.5331.1453). Annotation: Riley M et al. 2006. *Escherichia coli* K-12: a cooperatively developed annotation snapshot, 2005. *Nucleic Acids Res* 34:1-9. [doi](https://doi.org/10.1093/nar/gkj405) | [NCBI](https://www.ncbi.nlm.nih.gov/home/about/policies/) puts no limits on use, but submitters may hold rights |
| NEB 5-alpha, [CP017100.1](https://www.ncbi.nlm.nih.gov/nuccore/CP017100.1) | `web/NEB5alpha.fasta.gz`, unchanged except for zipping, and five pieces in `web/example.fasta` | Anton & Raleigh 2016, below | As above |
| DH10B, [CP000948](https://www.ncbi.nlm.nih.gov/nuccore/CP000948) | Tests only. Not in this repo | Durfee et al. 2008, below | As above |

## Papers we may reuse, with credit (CC BY)

| Paper | What we take from it | License |
|---|---|---|
| Achatz S, Skerra A. 2024. Comparative genome analysis of three classical *E. coli* cloning strains designed for blue/white selection: JM83, JM109 and XL1-Blue. *FEBS Open Bio* 14:888-905. [doi](https://doi.org/10.1002/2211-5463.13812) | Facts for hsdR17 and Δ(lacZ)M15, and a short quote for each in `alleles.csv` | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Anton BP, Raleigh EA. 2016. Complete genome sequence of NEB 5-alpha, a derivative of *Escherichia coli* K-12 DH5α. *Genome Announc* 4:e01245-16. [doi](https://doi.org/10.1128/genomeA.01245-16) | Facts for Δ(argF-lac)169 and a short quote in `alleles.csv`; answers to test against | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Schwarzhans JP, Wibberg D, Winkler A, Kalinowski J, Friehs K. 2017. Complete draft genome sequence of *Escherichia coli* KRX. *Genome Announc* 5:e00933-17. [doi](https://doi.org/10.1128/genomeA.00933-17) | Facts in `docs/LEADS.md` | CC BY, as listed by [Europe PMC](https://europepmc.org/article/PMC/PMC5624749) |
| Grenier F, Matteau D, Baby V, Rodrigue S. 2014. Complete genome sequence of *Escherichia coli* BW25113. *Genome Announc* 2:e01038-14. [doi](https://doi.org/10.1128/genomeA.01038-14) | Facts in `docs/LEADS.md` | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |

glnV44 has no source yet. It's marked as an AI guess wherever it's shown.

Quotes are copied word for word. Everything else is in our own words.

## Cited for facts only

These aren't openly licensed, so we state facts in our own words, link, and copy no text.

- Metzger S, Schreiber G, Aizenman E, Cashel M, Glaser G. 1989. Characterization of the relA1
  mutation and a comparison of relA1 with new relA null alleles in *Escherichia coli*. *J Biol Chem*
  264:21146-21152. [doi](https://doi.org/10.1016/S0021-9258(19)30059-6). Used for relA1.
- [*E. coli* Genetic Resource Center](https://ecgrc.net) records, for recA1, endA1 and
  gyrA96. Its site shows no reuse terms. The records cite the next two papers.
- Kawashima H, Horii T, Ogawa T, Ogawa H. 1984. Functional domains of *Escherichia coli* recA protein
  deduced from the mutational sites in the gene. *Mol Gen Genet* 193:288-292.
  [doi](https://doi.org/10.1007/BF00330682). Cited by the recA1 record.
- Durfee T et al. 2008. The complete genome sequence of *Escherichia coli* DH10B: insights into the
  biology of a laboratory workhorse. *J Bacteriol* 190:2597-2606.
  [doi](https://doi.org/10.1128/JB.01695-07). Cited by the endA1 record.

## Software and services

| What | Used for | License |
|---|---|---|
| [Pyodide](https://pyodide.org) | Runs our Python in the browser | MPL 2.0 |
| [Tesseract.js](https://github.com/naptha/tesseract.js) and its core | Reads label photos | Apache 2.0 |
| [@tesseract.js-data/eng](https://www.npmjs.com/package/@tesseract.js-data/eng) | English text data for it | MIT, as its package states |
| [Europe PMC](https://europepmc.org) | Finding and downloading open papers | Each paper has its own license |

The browser loads the first three from jsDelivr. We don't keep copies.
