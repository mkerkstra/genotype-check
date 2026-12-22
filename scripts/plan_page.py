"""Turn docs/PLAN.md into the designed page at /plan.html.

PLAN.md stays the only copy anyone edits. scripts/build_web.py runs this each time the site is
built, so the page can't fall behind. It understands the parts of Markdown and Mermaid that
PLAN.md uses, and stops with a message if it meets something else.
"""

import csv
import html
import re
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

GITHUB = "https://github.com/mkerkstra/genotype-check/blob/main/"
FOLDED = ("What's built", "Risks", "Keeping this current")  # closed until clicked

# Sizes in the diagrams, in SVG units. Three boxes across still read well on a phone.
BOX, GAP, LINE, DROP = 152, 18, 21, 54


@dataclass
class Diagram:
    """The boxes and arrows of one Mermaid flowchart."""

    boxes: dict[str, str] = field(default_factory=dict)  # name -> label
    questions: set[str] = field(default_factory=set)  # boxes drawn with { }
    kinds: dict[str, str] = field(default_factory=dict)  # name -> class, such as "done"
    arrows: list[tuple[str, str, str, bool]] = field(default_factory=list)  # from, to, word, dotted


def read_diagram(lines: list[str]) -> Diagram:
    """Read a Mermaid flowchart."""
    d = Diagram()

    def remember(box: re.Match[str]) -> str:
        """Keep a box's label, and leave just its name in the line."""
        d.boxes[box[1]] = box[3]
        if box[2] == "{":
            d.questions.add(box[1])
        return box[1]

    for line in (raw.strip() for raw in lines):
        if not line or line.startswith(("flowchart ", "classDef ")):
            continue
        if line.startswith("class "):
            _, names, kind = line.split()
            d.kinds |= dict.fromkeys(names.split(","), kind)
            continue
        rest = re.sub(r'(\w+)([\[{])"([^"]*)"[\]}]', remember, line)
        # Splitting on the arrows leaves: box, arrow, box, arrow, box...
        parts = re.split(r"\s+(-->|-\.->|-- \w+ -->)\s+", rest)
        if not all(re.fullmatch(r"\w+", name) for name in parts[::2]):
            raise ValueError(f"PLAN.md: can't draw this diagram line: {line}")
        for i in range(1, len(parts), 2):
            word = parts[i].strip("-> .")
            d.arrows.append((parts[i - 1], parts[i + 1], word, parts[i] == "-.->"))
    return d


def inline(text: str) -> str:
    """Turn bold, italics, code and links into HTML. Everything else is escaped."""
    codes: list[str] = []

    def keep(m: re.Match[str]) -> str:
        """Set code aside, so nothing inside it is treated as Markdown."""
        codes.append(f"<code>{m[1]}</code>")
        return f"\0{len(codes) - 1}\0"

    def link(m: re.Match[str]) -> str:
        """Point links between our files at GitHub, where people can read them."""
        to = m[2]
        if not to.startswith(("https://", "#")):
            to = GITHUB + (to.removeprefix("../") if to.startswith("../") else f"docs/{to}")
        return f'<a href="{to}">{m[1]}</a>'

    text = re.sub(r"`([^`]+)`", keep, html.escape(text, quote=False))
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    return re.sub(r"\0(\d+)\0", lambda m: codes[int(m[1])], text)


def slug(heading: str) -> str:
    """Make the same link name for a heading that GitHub does."""
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def table(lines: list[str]) -> str:
    """Draw a table. One with a single row reads better as a short list of facts."""
    rows = [[inline(c.strip()) for c in line.strip().strip("|").split("|")] for line in lines]
    head, body = rows[0], rows[2:]  # rows[1] is the |---| line
    if len(body) == 1:
        pairs = zip(head, body[0], strict=True)
        facts = "".join(f"<div><dt>{h}</dt><dd>{c}</dd></div>" for h, c in pairs)
        return f'<dl class="facts">{facts}</dl>'
    top = "".join(f'<th scope="col" role="columnheader">{h}</th>' for h in head)
    out = [f'<table role="table"><thead role="rowgroup"><tr role="row">{top}</tr></thead>']
    out.append('<tbody role="rowgroup">')
    for row in body:
        cells = [
            f'<td role="cell" data-head="{html.escape(re.sub("<[^>]+>", "", h))}">{c}</td>'
            for h, c in zip(head, row, strict=True)
        ]
        out.append(f'<tr role="row">{"".join(cells)}</tr>')
    return "".join([*out, "</tbody></table>"])


def rack(d: Diagram) -> str:
    """Draw the stages as tubes in a rack: full when done, part full for the one we're on."""
    items = []
    for name, label in d.boxes.items():
        title, *notes, status = [re.sub("<[^>]+>", "", s) for s in label.split("<br/>")]
        kind = d.kinds.get(name, "later")
        items.append(
            f'<li class="{kind}"><svg viewBox="0 0 64 150" aria-hidden="true">'
            '<path class="glass" d="M12 26h40v90a20 20 0 0 1-40 0z"/>'
            '<path class="liquid" d="M15 32h34v84a17 17 0 0 1-34 0z"/>'
            '<rect class="cap" x="7" y="6" width="50" height="22" rx="5"/></svg>'
            f'<div><h3>{html.escape(title)}</h3><p class="status">{html.escape(status)}</p>'
            f"<p>{html.escape('. '.join(sentences(notes)))}.</p></div></li>"
        )
    return f'<ol class="rack">{"".join(items)}</ol>'


def sentences(lines: list[str]) -> list[str]:
    """Join lines that only wrap: a new sentence starts with a capital."""
    out: list[str] = []
    for line in lines:
        if out and line[:1].islower():
            out[-1] += f" {line}"
        else:
            out.append(line)
    return out


def flow(d: Diagram) -> str:
    """Draw boxes and arrows from top to bottom, as SVG."""
    # A box goes one row above the highest thing it points to.
    below = {b: [to for start, to, _, _ in d.arrows if start == b] for b in d.boxes}

    def height(box: str) -> int:
        """Count the steps from this box to the end."""
        return 1 + max(map(height, below[box])) if below[box] else 0

    tallest = max(map(height, d.boxes))
    rows = [[b for b in d.boxes if height(b) == h] for h in range(tallest, -1, -1)]
    text = {b: wrap(label) for b, label in d.boxes.items()}
    width = max(map(len, rows)) * (BOX + GAP) - GAP + 6
    at: dict[str, tuple[float, float, float]] = {}  # box -> middle, top, bottom
    top = 6.0
    for row in rows:
        tall = max(len(text[b]) for b in row) * LINE + 24
        for i, b in enumerate(row):
            at[b] = (width / 2 + (i - (len(row) - 1) / 2) * (BOX + GAP), top, top + tall)
        top += tall + DROP

    drawn = []
    for start, to, word, dotted in d.arrows:
        (x1, y1, bottom), (x2, y2, _) = at[start], at[to]
        if height(start) - height(to) > 1:  # go round the side, not through the boxes between
            side = 1 if x2 > x1 else -1
            edge, y = x1 + side * BOX / 2, (y1 + bottom) / 2
            path = f"M{edge:g} {y:g}H{x2 - side * 12:g}Q{x2:g} {y:g} {x2:g} {y + 12:g}V{y2 - 8:g}"
            spot = (edge + side * 16, y - 8)
        else:
            mid = (bottom + y2) / 2
            path = f"M{x1:g} {bottom:g}C{x1:g} {mid:g} {x2:g} {mid:g} {x2:g} {y2 - 8:g}"
            out = 1 if x2 >= x1 else -1
            spot = ((x1 + x2) / 2 + out * 22, mid - 4)
        kind = "maybe" if dotted else "arrow"
        drawn.append(f'<path class="{kind}" pathLength="1" d="{path}"/>')
        drawn.append(f'<path class="tip" d="M{x2 - 6:g} {y2 - 10:g}h12l-6 9z"/>')
        if word:
            drawn.append(f'<text class="word" x="{spot[0]:g}" y="{spot[1]:g}">{word}</text>')
    for b, (x, y1, y2) in at.items():
        kind = "question" if b in d.questions else d.kinds.get(b, "other")
        drawn.append(
            f'<rect class="{kind}" x="{x - BOX / 2:g}" y="{y1:g}" width="{BOX}" '
            f'height="{y2 - y1:g}" rx="{26 if b in d.questions else 10}"/>'
        )
        first = (y1 + y2) / 2 - (len(text[b]) - 1) * LINE / 2 + 5
        for i, line in enumerate(text[b]):
            loud = ' class="missing"' if line == "MISSING" else ""
            words = html.escape(line.capitalize() if loud else line)
            drawn.append(f'<text{loud} x="{x:g}" y="{first + i * LINE:g}">{words}</text>')
    said = ". ".join(
        f"{plain(d.boxes[a])} {'helps' if dotted else 'leads to'} {plain(d.boxes[b])}"
        + (f" if {word.lower()}" if word else "")
        for a, b, word, dotted in d.arrows
    )
    return (
        f'<svg class="flow" role="img" width="{width * 1.15:g}" '
        f'viewBox="0 0 {width} {top - DROP + 6:g}" '
        f'aria-label="{html.escape(said)}">{"".join(drawn)}</svg>'
    )


def plain(label: str) -> str:
    """A diagram label as one line of text."""
    return re.sub(r"\s*<br/>\s*", " ", label).replace("MISSING ", "Missing: ")


def wrap(label: str) -> list[str]:
    """Break a label into lines that fit a box."""
    first, _, rest = label.partition("<br/>") if label.startswith("MISSING") else ("", "", label)
    return [first] * bool(first) + textwrap.wrap(rest.replace("<br/>", " "), 16)


def checked_rows(root: Path) -> str:
    """Show which rows a person has checked, straight from the tables."""
    with (root / "alleles.csv").open(newline="", encoding="utf-8") as f:
        live = {r["allele"]: bool(r["checked_by"].strip()) for r in csv.DictReader(f)}
    with (root / "candidates.csv").open(newline="", encoding="utf-8") as f:
        waiting = [r["allele"] for r in csv.DictReader(f)]
    wells = [
        f'<li class="{"yes" if done else "no"}"><b>{html.escape(name)}</b> '
        f"{'Checked' if done else 'Not checked'}"
        f"{', change proposed' if name in waiting else ''}</li>"
        for name, done in live.items()
    ]
    wells += [
        f'<li class="new"><b>{html.escape(name)}</b> Proposed</li>'
        for name in waiting
        if name not in live
    ]
    return (
        f'<div class="checked"><h3>{sum(live.values())} of {len(live)} live rows checked by a '
        f'person</h3><ul class="wells">{"".join(wells)}</ul></div>'
    )


def blocks(lines: list[str], root: Path) -> str:
    """Turn the lines of one section into HTML."""
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        end = i + 1
        if line.startswith("```"):
            if line.strip() != "```mermaid":
                raise ValueError(f"PLAN.md: the page can't show this kind of block: {line}")
            end = lines.index("```", i + 1)
            d = read_diagram(lines[i + 1 : end])
            stages = "now" in d.kinds.values()
            out.append(rack(d) + checked_rows(root) if stages else flow(d))
            i = end + 1
            continue
        if line.startswith("### "):
            out.append(f'<h3 id="{slug(line[4:])}">{inline(line[4:])}</h3>')
            i += 1
            continue
        if re.match(r"([-*+] |\d+\. |!\[|<|#)", line):
            raise ValueError(f"PLAN.md: teach scripts/plan_page.py to show this first: {line}")
        # A paragraph, table or quote runs until its lines stop looking alike.
        while end < len(lines) and lines[end].strip() and lines[end][0] not in "`#":
            if (lines[end][0] in "|>" or line[0] in "|>") and lines[end][0] != line[0]:
                break
            end += 1
        if line.startswith("|"):
            out.append(table(lines[i:end]))
        elif line.startswith(">"):
            quote = " ".join(x[1:].strip() for x in lines[i:end])
            out.append(f'<p class="draft">{inline(quote)}</p>')
        else:
            out.append(f"<p>{inline(' '.join(x.strip() for x in lines[i:end]))}</p>")
        i = end
    return "\n".join(out)


def section(heading: str, lines: list[str], root: Path) -> str:
    """One section of the plan. Reference sections start closed, and say how much is in them."""
    body = blocks(lines, root)
    title = f'<h2 id="{slug(heading)}">{inline(heading)}</h2>'
    if heading not in FOLDED:
        return f"<section>{title}{body}</section>"
    count = body.count("<tr ") - body.count("<thead")
    sub = f'<span class="sub">{count} items</span>' if count > 0 else ""
    return (
        f'<details class="row"><summary>{title}{sub}</summary>'
        f'<div class="body">{body}</div></details>'
    )


def build_page(root: Path) -> str:
    """Return the whole page."""
    plan = (root / "docs" / "PLAN.md").read_text(encoding="utf-8")
    intro, *parts = re.split(r"^## ", plan, flags=re.MULTILINE)
    title, *intro_lines = intro.splitlines()
    sections = {p.splitlines()[0]: p.splitlines()[1:] for p in parts}
    short = blocks(sections.pop("In short"), root)
    rest = "\n".join(section(h, lines, root) for h, lines in sections.items())
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title.removeprefix("# ")}: strain label check</title>
<meta name="description" content="Where this project is, and what it's waiting for.">
<link rel="stylesheet" href="style.css">
<link rel="stylesheet" href="plan.css">
</head>
<body class="plan">
<header><div class="wrap">
<nav><a href="./">Check a strain</a>
<a href="{GITHUB}docs/PLAN.md">Edit this plan on GitHub</a></nav>
<h1>{title.removeprefix("# ")}</h1>
{short}
</div></header>
<main class="wrap">
{rest}
<section class="about-plan">{blocks(intro_lines, root)}</section>
</main>
</body>
</html>
"""
