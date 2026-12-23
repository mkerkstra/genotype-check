"""Compare the evidence with the label on the tube, and write it all out."""

import re
from typing import TypedDict

from .alleles import Allele, Confidence, checks, confidence, describe
from .evidence import Evidence, Status
from .survey import Survey


class Check(TypedDict):
    """One thing we have, or haven't, checked about a row of the table."""

    done: bool
    what: str


class AlleleResult(TypedDict):
    """Everything we report about one allele."""

    name: str
    written: str  # how the label writes it, or "" if it isn't on the label
    gene: str
    status: str
    verdict: str
    claimed: bool
    why: str
    effect: str
    source: str
    url: str
    checked_by: str
    definition: str  # the change we think this name means
    confidence: str  # how sure we are of that, from alleles.confidence
    solid: bool  # sure enough to say the label is wrong
    checks: list[Check]


class LabelGene(TypedDict):
    """A label name we can't check, and what the survey saw in the gene it names."""

    name: str
    gene: str
    what: str


class Result(TypedDict):
    """The whole answer for one strain, ready for text or the web page."""

    found: list[str]
    alleles: list[AlleleResult]
    changes: dict[str, list[str]]
    not_checked: list[str]
    label_genes: list[LabelGene]
    survey: Survey | None


def parse_label(label: str) -> list[str]:
    """Split a written genotype into names: "recA1 gyrA96(NalR)" -> ["recA1", "gyrA96"].

    Notes in brackets, such as (rK- mK+), are dropped from the END of a name only,
    so that names like Δ(argF-lac)169 stay in one piece.
    """
    parts, depth, word = [], 0, ""
    for c in label:
        depth += (c in "([") - (c in ")]")
        if depth <= 0 and (c.isspace() or c in ",;"):
            parts.append(word)
            word = ""
        else:
            word += c
    names = [re.sub(r"(?<=\w)[(\[][^()\[\]]*[)\]]$", "", p) for p in [*parts, word]]
    return [n for n in names if n]


# Characters that labels use for the same thing: several deltas, phis and hyphens.
_SAME = str.maketrans({"∆": "Δ", "φ": "Φ", "ϕ": "Φ", "‐": "-", "‑": "-", "–": "-"})


def match_label(names: list[str], alleles: list[Allele]) -> dict[str, str]:
    """Find our alleles on a label. Returns {allele name: how the label writes it}."""
    written = {n.translate(_SAME): n for n in names}
    found: dict[str, str] = {}
    for a in alleles:
        for n in (a.name, *a.other_names):
            if n.translate(_SAME) in written:
                found.setdefault(a.name, written[n.translate(_SAME)])
    return found


SOLID = (Confidence.PERSON, Confidence.MACHINE)


def verdict(status: Status, claimed: bool | None, solid: bool = True) -> str:
    """Combine what we saw with what the label says. claimed is None with no label.

    If we aren't sure what the name means (solid is False), a change we didn't see may be our
    mistake, so we don't say that the label is wrong.
    """
    if status == Status.CANT_TELL:
        return "CAN'T TELL"
    if claimed is None:
        return "FOUND" if status == Status.PRESENT else "not present"
    if claimed:
        if status == Status.PRESENT:
            return "FOUND, ON LABEL"
        return "CLAIMED, NOT FOUND" if solid else "EXPECTED CHANGE NOT SEEN"
    return "FOUND, NOT ON LABEL" if status == Status.PRESENT else "not present"


def build_result(
    alleles: list[Allele],
    evidence: dict[str, Evidence],
    changes: dict[str, list[str]],
    label: str | None = None,
) -> Result:
    """Collect everything we found into plain data, for the text report or the web page.

    The survey of every other gene is added later, by add_survey.

    evidence: {allele name: Evidence}; changes: {gene: list of protein differences}
    """
    claimed = None if label is None else parse_label(label)
    on_label = match_label(claimed or [], alleles)
    ours = {n.translate(_SAME) for a in alleles for n in (a.name, *a.other_names)}
    not_checked = [n for n in claimed or [] if n.translate(_SAME) not in ours]
    return {
        "found": sorted(
            (a.name for a in alleles if evidence[a.name].status == Status.PRESENT), key=str.lower
        ),
        "alleles": [
            {
                "name": a.name,
                "written": on_label.get(a.name, ""),
                "gene": a.gene,
                "status": evidence[a.name].status,
                "verdict": verdict(
                    evidence[a.name].status,
                    None if claimed is None else a.name in on_label,
                    confidence(a) in SOLID,
                ),
                "claimed": a.name in on_label,
                "why": evidence[a.name].reason,
                "effect": a.effect,
                "source": a.source,
                "url": a.url,
                "checked_by": a.checked_by,
                "definition": describe(a),
                "confidence": confidence(a),
                "solid": confidence(a) in SOLID,
                "checks": [Check(done=done, what=what) for done, what in checks(a)],
            }
            for a in alleles
        ],
        "changes": changes,
        "not_checked": not_checked,
        "label_genes": [],
        "survey": None,
    }


def add_survey(result: Result, survey: Survey) -> Result:
    """Return a copy of the result with the survey in it, and what it saw in the label's genes."""
    return {
        **result,
        "label_genes": match_label_genes(result["not_checked"], survey),
        "survey": survey,
    }


def match_label_genes(names: list[str], survey: Survey | None) -> list[LabelGene]:
    """For label names outside our table, say what the survey saw in that gene.

    fhuA2 names the gene fhuA, so a change there is worth showing. It isn't proof that
    the change is fhuA2, because only a sourced table row can say what fhuA2 means.
    A name can hold more than one gene: Δ(argF-lacZ)U169 gives argF and lacZ.
    """
    if survey is None or survey["problem"]:
        return []
    changed = {gene: c for c in survey["changes"] for gene in c["genes"]}
    found: list[LabelGene] = []
    for name in names:
        for gene in re.findall(r"(?<![A-Za-z])[a-z]{3}[A-Z](?![A-Za-z])", name):
            if gene in changed:
                found.append(LabelGene(name=name, gene=gene, what=changed[gene]["what"]))
    return found


def name_genes(genes: list[str]) -> str:
    """Write a run of genes briefly: "argF to lacZ (75 genes)"."""
    return genes[0] if len(genes) == 1 else f"{genes[0]} to {genes[-1]} ({len(genes)} genes)"


def _write_survey(survey: Survey) -> list[str]:
    """Turn the survey into text, with the changes most likely to matter first."""
    lines = ["", "Every other gene:"]
    if survey["problem"]:
        return [*lines, "  " + survey["problem"]]
    if survey["warning"]:
        lines.append("  WARNING: " + survey["warning"])
    lines.append(
        f"  {survey['surveyed']:,} genes compared with MG1655: {survey['identical']:,} identical, "
        f"{survey['silent']:,} changed without affecting the protein. "
        f"{survey['skipped']:,} repeated genes can't be told apart."
    )
    if survey["rna_surveyed"]:
        lines.append(
            f"  {survey['rna_surveyed']:,} RNA genes: {survey['rna_identical']:,} identical, "
            f"{survey['rna_unplaced']:,} we couldn't place."
        )
    titles = {
        "lost": "Lost",
        "broken": "Probably broken",
        "unclear": "Can't tell",
        "altered": "Altered protein (effect unknown)",
        "rna": "Altered RNA (effect unknown)",
    }
    for kind, title in titles.items():
        changes = [c for c in survey["changes"] if c["kind"] == kind]
        if changes:
            lines += ["", f"  {title}:"]
            lines += [f"    {name_genes(c['genes'])}: {c['what']}" for c in changes]
    return lines


def write_report(result: Result) -> str:
    """Turn a result into text."""
    lines = ["Genotype (checked alleles only): " + (" ".join(result["found"]) or "none found"), ""]
    for a in result["alleles"]:
        lines += [f"{a['written'] or a['name']:8} {a['verdict']}", f"         why:    {a['why']}"]
        if a["status"] != Status.ABSENT:
            lines.append(f"         effect: {a['effect']}")
        lines.append(f"         our definition: {a['definition']}")
        lines.append(f"         how sure we are of it: {a['confidence']}")
        lines += [f"           {'yes' if c['done'] else 'NO '} {c['what']}" for c in a["checks"]]
        lines += [f"         source: {a['source'] or 'none'}  {a['url']}".rstrip(), ""]
    lines.append("All protein differences from the reference in these genes:")
    lines += [
        f"  {gene}: {'; '.join(notes) or 'none'}" for gene, notes in result["changes"].items()
    ]
    if result["not_checked"]:
        lines += [
            "",
            "On the label but NOT CHECKED (not in alleles.csv): "
            + ", ".join(result["not_checked"]),
        ]
    if result["label_genes"]:
        lines += [
            "",
            "Changes in genes those names refer to (not proof that it's the same allele):",
        ]
        lines += [f"  {g['name']}: {g['gene']} {g['what']}" for g in result["label_genes"]]
    if result["survey"]:
        lines += _write_survey(result["survey"])
    else:
        lines += ["", "Every other gene: NOT COMPARED in this report."]
    lines += ["", "How sure we are of what each name means:"]
    for level in Confidence:
        names = [a["name"] for a in result["alleles"] if a["confidence"] == level]
        lines.append(f"  {level}: {', '.join(names) or 'none'}")
    return "\n".join(lines)
