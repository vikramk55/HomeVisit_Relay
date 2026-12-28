"""Build the offline-friendly documentation site from its canonical Markdown/JSON sources."""

import argparse
import json
import os
import re
from collections import Counter
from dataclasses import dataclass
from html import escape
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit, urlunsplit

from markdown_it import MarkdownIt
from markdown_it.token import Token

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Guide:
    source: str
    output: str
    label: str


GUIDES = (
    Guide("README.md", "project-overview.html", "Project overview"),
    Guide("docs/BUSINESS_USE_CASE.md", "business-use-case.html", "Business use case"),
    Guide("docs/TECHNICAL_GUIDE.md", "technical-guide.html", "Technical guide"),
    Guide("docs/ENGINEERING_STANDARDS.md", "engineering-quality.html", "Engineering quality"),
    Guide("docs/VERIFICATION.md", "verification.html", "Verification"),
    Guide("docs/WALKTHROUGH.md", "live-walkthrough.html", "Operational workflow runbook"),
    Guide(
        "docs/workflow-demo/WORKFLOW_WALKTHROUGH.md", "workflow-evidence.html", "Screenshot report"
    ),
    Guide("docs/evaluation_results.json", "evaluation.html", "Evaluation results"),
    Guide("docs/workflow-demo/capture_manifest.json", "capture-manifest.html", "Capture manifest"),
    Guide("docs/DEPLOYMENT.md", "deployment.html", "Deployment"),
    Guide("SECURITY.md", "security.html", "Security boundaries"),
    Guide("docs/GITHUB_SETUP.md", "github-setup.html", "GitHub setup"),
)


def relative_url(target: Path, parent: Path) -> str:
    """Build file-system and project-site compatible relative links, including on Windows."""
    return quote(Path(os.path.relpath(target, parent)).as_posix(), safe="/.-_")


def slug(text: str) -> str:
    """Match conventional Markdown heading fragments; duplicate IDs get a numeric suffix."""
    return re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")


def inline_text(token: Token) -> str:
    return "".join(child.content for child in token.children or [] if child.type != "html_inline")


def headings(tokens: list[Token]) -> dict[str, str]:
    seen: Counter[str] = Counter()
    toc: dict[str, str] = {}
    for i, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        title = inline_text(tokens[i + 1])
        base = slug(title) or "section"
        suffix = seen[base]
        seen[base] += 1
        anchor = f"{base}-{suffix}" if suffix else base
        token.attrSet("id", anchor)
        if token.tag in {"h2", "h3"}:
            toc[anchor] = title
    return toc


class LinkResolver:
    """Resolve links from source locations to generated pages; reject missing local assets."""

    def __init__(self, root: Path, guides: tuple[Guide, ...]) -> None:
        self.root = root.resolve()
        self.docs = self.root / "docs"
        self.output = self.docs / "guides"
        self.targets = {
            (self.root / guide.source).resolve(): self.output / guide.output for guide in guides
        }

    def resolve(self, url: str, source: Path) -> str:
        parts = urlsplit(url)
        if parts.scheme or parts.netloc or not parts.path:
            return url
        target = (source.parent / unquote(parts.path)).resolve()
        if target in self.targets:
            destination = self.targets[target]
        elif target.is_relative_to(self.docs) and target.is_file():
            destination = target
        else:
            raise ValueError(f"{source.relative_to(self.root)}: unresolved local link {url!r}")
        path = relative_url(destination, self.output)
        return urlunsplit(("", "", path, parts.query, parts.fragment))

    def rewrite(self, tokens: list[Token], source: Path) -> None:
        for token in tokens:
            if token.type == "link_open" and token.attrGet("href"):
                token.attrSet("href", self.resolve(str(token.attrGet("href")), source))
            if token.type == "image" and token.attrGet("src"):
                token.attrSet("src", self.resolve(str(token.attrGet("src")), source))
            if token.children:
                self.rewrite(token.children, source)


def parser() -> MarkdownIt:
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    md.add_render_rule("table_open", open_table)
    md.add_render_rule("table_close", close_table)
    return md


def open_table(_renderer, *_args) -> str:
    return '<div class="table-scroll" tabindex="0" role="region" aria-label="Data table"><table>\n'


def close_table(_renderer, *_args) -> str:
    return "</table></div>\n"


def nav_html(active: Guide) -> str:
    links = []
    for guide in GUIDES:
        current = ' aria-current="page"' if guide == active else ""
        links.append(f'<li><a href="{guide.output}"{current}>{escape(guide.label)}</a></li>')
    return "".join(links)


def toc_html(toc: dict[str, str]) -> str:
    if not toc:
        return ""
    links = "".join(
        f'<li><a href="#{quote(anchor)}">{escape(title)}</a></li>' for anchor, title in toc.items()
    )
    return f'<nav class="toc" aria-label="On this page"><h2>On this page</h2><ul>{links}</ul></nav>'


def page_html(guide: Guide, body: str, toc: dict[str, str]) -> str:
    title = escape(guide.label)
    return f"""<!doctype html>
<!-- Generated by scripts/build_docs.py. Edit {escape(guide.source)} instead. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="HomeVisit Relay synthetic engineering documentation documentation">
<title>{title} | HomeVisit Relay</title>
<link rel="stylesheet" href="../assets/guide.css">
</head>
<body>
<a href="#content" class="skip">Skip to document</a>
<header><div class="topbar">
<a class="brand" href="../index.html">HomeVisit Relay</a>
<nav aria-label="Documentation"><a href="../index.html">Documentation home</a>
<a href="../workflow-demo/index.html">Workflow gallery</a></nav>
</div></header>
<div class="layout">
<aside><nav aria-label="Documentation"><h2>Documentation</h2><ul>{nav_html(guide)}</ul></nav>
{toc_html(toc)}</aside>
<main id="content"><article>{body}</article></main>
</div>
<footer>HomeVisit Relay · Synthetic operational demonstration · No clinical use</footer>
</body>
</html>
"""


def render_guide(root: Path, guide: Guide, resolver: LinkResolver) -> str:
    source = root / guide.source
    content = source.read_text(encoding="utf-8-sig")
    if source.suffix == ".json":
        formatted = json.dumps(json.loads(content), indent=2, ensure_ascii=False)
        body = (
            f"<h1>{escape(guide.label)}</h1>"
            "<p>Recorded synthetic verification data. This is data evidence, not a live API.</p>"
            f"<pre><code>{escape(formatted)}</code></pre>"
        )
        return page_html(guide, body, {})
    md = parser()
    tokens = md.parse(content)
    toc = headings(tokens)
    resolver.rewrite(tokens, source)
    body = md.renderer.render(tokens, md.options, {})
    return page_html(guide, body, toc)


def gallery_navigation(root: Path) -> tuple[Path, str]:
    """Retain screenshot gallery and evidence while replacing only its two raw-data links."""
    gallery = root / "docs/workflow-demo/index.html"
    text = gallery.read_text(encoding="utf-8-sig")
    text = text.replace('href="WORKFLOW_WALKTHROUGH.md"', 'href="../guides/workflow-evidence.html"')
    text = text.replace('href="capture_manifest.json"', 'href="../guides/capture-manifest.html"')
    text = text.replace(">Markdown evidence report</a>", ">Screenshot report</a>")
    report_link = '<a href="../guides/workflow-evidence.html">'
    if 'href="../index.html"' not in text and report_link in text:
        home = '<a href="../index.html">Documentation home</a> · '
        text = text.replace(report_link, home + report_link, 1)
    return gallery, text


def render_all(root: Path) -> dict[Path, str]:
    resolver = LinkResolver(root, GUIDES)
    rendered = {
        resolver.output / guide.output: render_guide(root, guide, resolver) for guide in GUIDES
    }
    gallery, content = gallery_navigation(root)
    rendered[gallery] = content
    return rendered


def publish(rendered: dict[Path, str], check: bool) -> None:
    stale = []
    for target, content in rendered.items():
        if target.is_file() and target.read_text(encoding="utf-8-sig") == content:
            continue
        if check:
            stale.append(str(target))
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", newline="\n")
    if stale:
        raise ValueError("Regenerate stale/missing documentation:\n" + "\n".join(stale))


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Fail if generated pages are stale.")
    args = cli.parse_args()
    try:
        publish(render_all(ROOT), args.check)
    except (OSError, ValueError) as exc:
        cli.exit(1, f"Documentation build failed: {exc}\n")
    action = "Verified" if args.check else "Generated"
    print(f"{action} {len(GUIDES)} documentation pages and gallery navigation.")
    print("Open docs/index.html. Markdown and screenshot sources are unchanged.")


if __name__ == "__main__":
    main()
