"""The designed plan page must say what docs/PLAN.md says, and stop on anything it can't show."""

import re
from html.parser import HTMLParser

import pytest

from genotype_check.__main__ import ROOT
from scripts.plan_page import blocks, build_page, inline, read_diagram, slug

PLAN = (ROOT / "docs" / "PLAN.md").read_text(encoding="utf-8")
PAGE = build_page(ROOT)


class Reader(HTMLParser):
    """Collects the words, links and ids of a page, and checks that tags close in order."""

    def __init__(self) -> None:
        super().__init__()
        self.words: list[str] = []
        self.links: list[str] = []
        self.ids: list[str] = []
        self.open: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        found = dict(attrs)
        assert "style" not in found, "our security settings block inline styles"
        self.links += [found["href"] or ""] if tag == "a" else []
        self.ids += [found["id"] or ""] if "id" in found else []
        if tag not in ("meta", "link"):
            self.open.append(tag)

    def handle_endtag(self, tag: str) -> None:
        assert self.open.pop() == tag

    def handle_data(self, data: str) -> None:
        self.words += data.split()


@pytest.fixture(scope="module")
def page() -> Reader:
    reader = Reader()
    reader.feed(PAGE)
    assert reader.open == []
    return reader


def test_every_sentence_of_the_plan_is_on_the_page(page: Reader) -> None:
    text = re.sub(r"```mermaid.*?```|^\|[-|]+$", "", PLAN, flags=re.DOTALL | re.MULTILINE)
    text = re.sub(r"\]\([^)\s]+\)", "", text)  # leave the words of a link, not its address
    shown = re.sub(r"\W+", " ", " ".join(page.words))
    for part in re.split(r"[|\n]", text):
        words = re.sub(r"\W+", " ", part).strip()
        assert words in shown or words == "In short"


def test_links_inside_the_page_lead_somewhere(page: Reader) -> None:
    inside = [link[1:] for link in page.links if link.startswith("#")]
    assert inside
    assert set(inside) <= set(page.ids)


def test_links_to_our_files_go_to_real_ones() -> None:
    files = re.findall(r"genotype-check/blob/main/([^\"#]+)", PAGE)
    assert files
    assert [f for f in files if not (ROOT / f).exists()] == []


def test_diagram_is_read() -> None:
    d = read_diagram(['A["One"] --> B{"Two?"}', "B -- No --> C", 'C["Three"]', "B -.-> A"])
    assert d.boxes == {"A": "One", "B": "Two?", "C": "Three"}
    assert d.questions == {"B"}
    assert d.arrows == [("A", "B", "", False), ("B", "C", "No", False), ("B", "A", "", True)]


def test_text_is_escaped_and_code_is_left_alone() -> None:
    assert inline("**a** <b> `*c*`") == "<strong>a</strong> &lt;b&gt; <code>*c*</code>"
    assert '"onclick' not in inline('[a](https://x.org/"onclick="b)')
    assert slug("What's built?") == "whats-built"


@pytest.mark.parametrize("line", ["- a list", "1. a list", "![picture](x.png)", "<b>", "```python"])
def test_markdown_it_cannot_show_is_refused(line: str) -> None:
    with pytest.raises(ValueError, match=r"PLAN\.md"):
        blocks([line, "```"], ROOT)
