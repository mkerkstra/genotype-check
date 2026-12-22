"""Compare the evidence with the label on the tube, and write it all out."""
import re

from .evidence import ABSENT, CANT_TELL, PRESENT


def parse_label(label):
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
    names = [re.sub(r"(?<=\w)[(\[][^()\[\]]*[)\]]$", "", p) for p in parts + [word]]
    return [n for n in names if n]


def verdict(status, claimed):
    """Combine what we saw with what the label says. claimed is None with no label."""
    if status == CANT_TELL:
        return "CAN'T TELL"
    if claimed is None:
        return "FOUND" if status == PRESENT else "not present"
    if claimed:
        return "CONFIRMED" if status == PRESENT else "CLAIMED, NOT FOUND"
    return "FOUND, NOT ON LABEL" if status == PRESENT else "not present"


def build_result(alleles, evidence, changes, label=None):
    """Collect everything we found into plain data, for the text report or the web page.

    evidence: {allele name: Evidence}; changes: {gene: list of protein differences}
    """
    claimed = None if label is None else parse_label(label)
    return {
        "found": sorted((a.name for a in alleles if evidence[a.name].status == PRESENT), key=str.lower),
        "alleles": [{"name": a.name, "gene": a.gene, "status": evidence[a.name].status,
                     "verdict": verdict(evidence[a.name].status, None if claimed is None else a.name in claimed),
                     "claimed": claimed is not None and a.name in claimed,
                     "why": evidence[a.name].reason, "effect": a.effect, "source": a.source, "url": a.url,
                     "checked_by": a.checked_by} for a in alleles],
        "changes": changes,
        "not_checked": [n for n in claimed or [] if n not in evidence],
    }


def write_report(result):
    """Turn a result into text."""
    lines = ["Genotype (checked alleles only): " + (" ".join(result["found"]) or "none found"), ""]
    for a in result["alleles"]:
        lines += [f"{a['name']:8} {a['verdict']}", f"         why:    {a['why']}"]
        if a["status"] != ABSENT:
            lines.append(f"         effect: {a['effect']}")
        lines += [f"         source: {a['source']}  {a['url']}", ""]
    lines.append("All protein differences from the reference in these genes:")
    lines += [f"  {gene}: {'; '.join(notes) or 'none'}" for gene, notes in result["changes"].items()]
    if result["not_checked"]:
        lines += ["", "On the label but NOT CHECKED (not in alleles.csv): " + ", ".join(result["not_checked"])]
    unchecked = [a["name"] for a in result["alleles"] if not a["checked_by"]]
    if unchecked:
        lines += ["", "Table rows no person has checked against the paper yet: " + ", ".join(unchecked)]
    return "\n".join(lines)
