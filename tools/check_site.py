"""Read-only semantic checks on VitePress output, using the rule source of truth."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from tools._common import REPO_ROOT, iter_project_files, read_utf8_text
from tools._rules import CHAPTER_CATALOG, CHAPTER_FILES, load_all_rules
from tools._version import UNRELEASED, read_handbook_version
from tools.generate import generate_artifacts

_REPOSITORY = "https://github.com/zhanglx-kiko/modern-python-guidelines"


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
        self.assets: list[str] = []
        self.icons: list[str] = []
        self.versions: list[str | None] = []
        self.text_nodes: list[str] = []
        self.hero = ""
        self.in_hero = False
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
        if tag == "meta" and attributes.get("name") == "handbook-version":
            self.versions.append(attributes.get("content"))
        if tag in {"img", "script"} and (src := attributes.get("src")):
            self.assets.append(src)
        relations = (attributes.get("rel") or "").lower().split()
        if tag == "link" and {"modulepreload", "preload", "stylesheet"}.intersection(
            relations
        ):
            self.assets.append(attributes.get("href") or "")
        if tag == "link" and "icon" in relations:
            self.icons.append(attributes.get("href") or "")
        if tag == "span" and attributes.get("class") == "text":
            self.in_hero = True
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
        if self.in_hero and ("凌霄版（" in data or "Lingxiao Edition (" in data):
            self.hero = data.strip()
        if self.in_main and data.strip():
            self.text_nodes.append(data.strip())
        if self.current is not None:
            self.current.text += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "span":
            self.in_hero = False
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


def _check_page(
    page: Page, route: str, base: str, version: str, assets: set[str]
) -> None:
    if page.versions != [version]:
        raise ValueError(f"Wrong handbook version metadata on {route}")
    icon = base + "favicon.svg"
    if page.icons != [icon] or icon not in assets:
        raise ValueError(f"Expected one nonempty project favicon on {route}")
    path = route.removeprefix(base)
    hero = {"": f"凌霄版（{version}）", "en/": f"Lingxiao Edition ({version})"}
    if path in hero and page.hero != hero[path]:
        raise ValueError(f"Wrong homepage version on {route}")
    labels = {
        "guide/": ["手册版本"],
        "versioning": ["手册版本"],
        "adoption/skill": ["Handbook version"],
        "en/rules": ["Status", ":"],
    }
    if path in labels:
        # VitePress renders tight Markdown lists without paragraph wrappers.
        expected = [*labels[path], version]
        if not any(
            page.text_nodes[i : i + len(expected)] == expected
            for i in range(len(page.text_nodes))
        ):
            raise ValueError(f"Wrong displayed handbook version on {route}")
    suffixes = set()
    for href in page.assets:
        url = urlsplit(urljoin(route, href))
        if url.scheme == "data":
            continue
        target = unquote(url.path)
        if url.scheme or url.netloc or target not in assets:
            raise ValueError(f"Broken static resource or base path on {route}")
        suffixes.add(Path(target).suffix)
    if not {".css", ".js"} <= suffixes:
        raise ValueError(f"Missing style or script on {route}")


def _check_source_links(root: Path, pages: dict[str, Page], ref: str) -> None:
    """Check versioned links against the candidate, even before the tag exists."""
    targets = set()
    for path in iter_project_files(root):
        relative = path.relative_to(root)
        targets.add(f"{_REPOSITORY}/blob/{ref}/{relative.as_posix()}")
        for parent in relative.parents:
            if parent.parts:
                targets.add(f"{_REPOSITORY}/tree/{ref}/{parent.as_posix()}/")
    prefixes = (f"{_REPOSITORY}/blob/", f"{_REPOSITORY}/tree/")
    for route, page in pages.items():
        for href in page.links:
            if href.startswith(prefixes) and unquote(href.split("#")[0]) not in targets:
                raise ValueError(f"Missing or stale repository source on {route}")


def check_site(root: Path, base: str) -> tuple[int, int, int]:
    errors = generate_artifacts(root, check=True)
    if errors:
        raise ValueError(errors[0])
    rules = load_all_rules(root)
    version = read_handbook_version(root)
    dist = root / "target/site-dist"
    assets = {
        base + file.relative_to(dist).as_posix()
        for file in dist.rglob("*")
        if file.is_file() and file.suffix != ".html" and file.stat().st_size
    }
    pages = {}
    for path in dist.rglob("*.html"):
        route = path.relative_to(dist).as_posix().removesuffix(".html")
        if path.name == "index.html":
            route = route.removesuffix("index")
        pages[base + route] = Page(read_utf8_text(path))
        _check_page(pages[base + route], base + route, base, version, assets)
    if (dist / "favicon.svg").read_bytes() != (
        root / "site/.vitepress/public/favicon.svg"
    ).read_bytes():
        raise ValueError("Stale favicon asset")
    adoption = {
        base + "adoption/" + part
        for part in (
            "",
            "configs",
            "integrations",
            "ai",
            "skill",
            "tasks",
            "evaluation",
        )
    }
    if {route for route in pages if route.startswith(base + "adoption/")} != adoption:
        raise ValueError("Missing or unexpected adoption page")
    if base + "changelog" not in pages[base + "versioning"].links:
        raise ValueError("Missing changelog entry")
    ref = "main" if version == UNRELEASED else f"v{version}"
    _check_source_links(root, pages, ref)
    source = f"{_REPOSITORY}/blob/{ref}/ai/"
    for template in (
        "AGENTS.md",
        "CLAUDE.md",
        ".github/copilot-instructions.md",
        ".cursor/rules/lingxiao-python.mdc",
    ):
        if source + template not in pages[base + "adoption/ai"].links:
            raise ValueError("Missing or stale AI template source")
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
        targets.update({base + "versioning", base + "changelog"})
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
