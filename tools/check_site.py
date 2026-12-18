"""Read-only semantic checks on VitePress output, using the rule source of truth."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from tools._common import REPO_ROOT, read_utf8_text
from tools._rules import CHAPTER_CATALOG, CHAPTER_FILES, load_all_rules
from tools.generate import generate_artifacts


@dataclass
class Field:
    text: str = ""
    links: list[str] = field(default_factory=list)


class Page(HTMLParser):
    """Read visible document fields, excluding the navigation and hydration scripts."""

    def __init__(self, html: str) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.rows: list[list[Field]] = []
        self.badges: list[str] = []
        self.paragraphs: list[Field] = []
        self.heading = ""
        self.in_main = False
        self.current: Field | None = None
        self.tag = ""
        self.feed(html)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if anchor := attributes.get("id"):
            self.ids.add(anchor)
        if tag == "main":
            self.in_main = True
        if tag == "a" and (href := attributes.get("href")):
            self.links.append(href)
            if self.current is not None:
                self.current.links.append(href)
        if not self.in_main:
            return
        if tag == "tr":
            self.rows.append([])
        if tag in ("td", "p", "h1") or (
            tag == "span" and "rule-badge" in (attributes.get("class") or "").split()
        ):
            self.current = Field()
            self.tag = tag

    def handle_data(self, data: str) -> None:
        if self.current is not None:
            self.current.text += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "main":
            self.in_main = False
        if self.current is None or self.tag != tag:
            return
        item = self.current
        item.text = item.text.replace("\u200b", "").strip()
        if tag == "td":
            self.rows[-1].append(item)
        elif tag == "p":
            self.paragraphs.append(item)
        elif tag == "span":
            self.badges.append(item.text)
        elif tag == "h1":
            self.heading = item.text
        self.current = None


def check_site(root: Path, base: str) -> tuple[int, int, int]:
    errors = generate_artifacts(root, check=True)
    if errors:
        raise ValueError(errors[0])
    rules = load_all_rules(root)
    dist = root / "target/site-dist"
    pages = {}
    for path in dist.rglob("*.html"):
        route = path.relative_to(dist).as_posix().removesuffix(".html")
        if path.name == "index.html":
            route = route.removesuffix("index")
        pages[base + route] = Page(read_utf8_text(path))
    adoption = {
        base + "adoption/" + part
        for part in ("", "configs", "ai", "skill", "tasks", "evaluation")
    }
    if {route for route in pages if route.startswith(base + "adoption/")} != adoption:
        raise ValueError("Missing or unexpected adoption page")
    for home in (base, base + "en/"):
        if not {base + path for path in ("guide/", "adoption/ai", "adoption/")} <= set(
            pages[home].links
        ):
            raise ValueError(f"Missing reader, AI or example entry on {home}")
    for lang in ("root", "en"):
        chunks = list((dist / "assets/chunks").glob(f"@localSearchIndex{lang}.*.js"))
        if len(chunks) != 1:
            raise ValueError(f"Expected a single search index for {lang}")
        content = read_utf8_text(chunks[0])
        if any(f"/adoption/{old}" in content for old in ("ide", "pycharm", "vscode")):
            raise ValueError("Retired entry in search index")
        targets = adoption | {base + "rules/" + r.rule_id for r in rules}
        expected = targets if lang == "root" else {base + "en/rules"}
        if any(f'"{route}#' not in content for route in expected):
            raise ValueError(f"Search index missing page for {lang}")
    index = pages[base + "rules/"]
    rows = [row for row in index.rows if row]
    if len(rows) != len(rules):
        raise ValueError("Unexpected rule index size")
    chapters = {n: base + "chapters/" + Path(p).stem for n, p in CHAPTER_FILES.items()}
    for number, route in chapters.items():
        page = pages[route]
        ids = [r.rule_id for r in rules if r.chapter_number == number]
        group = Field(
            "本章规则索引：" + (" · ".join(ids) or "—"),
            [base + "rules/" + i for i in ids],
        )
        if page.heading != CHAPTER_CATALOG[number][0] or [
            p for p in page.paragraphs if p.text.startswith("本章规则索引：")
        ] != [group]:
            raise ValueError(f"Wrong chapter heading or grouping: {number}")
    for rule, row in zip(rules, rows, strict=True):
        route = base + "rules/" + rule.rule_id
        title = rule.title_zh.replace("`", "")
        level = f"【{rule.level_zh}】"
        chapter = Field(f"第{rule.chapter_number}章", [chapters[rule.chapter_number]])
        if row != [
            Field(rule.rule_id, [route]),
            Field(level),
            chapter,
            Field(rule.python_scope),
            Field(rule.coverage),
            Field(title),
        ]:
            raise ValueError(f"Wrong directory row: {rule.rule_id}")
        detail = pages[route]
        if (
            detail.heading != f"{rule.rule_id} {title}"
            or detail.badges
            != [
                level + rule.level.upper(),
                rule.python_scope,
                f"Coverage: {rule.coverage}",
                f"来源核验：{rule.verified_date}",
            ]
            or Field("所属章节：" + chapter.text, chapter.links)
            not in detail.paragraphs
        ):
            raise ValueError(f"Wrong rule page: {rule.rule_id}")
    links = 0
    for route, page in pages.items():
        for href in page.links:
            url = urlsplit(urljoin(route, href))
            if url.scheme or url.netloc:
                continue
            target = pages.get(unquote(url.path))
            if target is None or (
                url.fragment and unquote(url.fragment) not in target.ids
            ):
                raise ValueError(f"Broken local link or anchor on {route}")
            links += 1
    return len(rules), len(pages), links


if __name__ == "__main__":
    prefix = os.environ.get("VITEPRESS_BASE") or "/modern-python-guidelines/"
    base = ("/" + prefix.strip().strip("/")).rstrip("/") + "/"
    count, pages_count, links_count = check_site(REPO_ROOT, base)
    print(
        f"OK: {count} rules, {len(CHAPTER_FILES)} chapters, {pages_count} HTML pages, {links_count} local links"
    )
