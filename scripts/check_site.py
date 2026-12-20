"""Pre-deploy check for the static site: every local file a page points at exists, and every
in-page #anchor has a matching id. Run by CI on each push and Dependabot PR; GitHub Pages deploys main once CI passes.

    python scripts/check_site.py        # exit 1 and list each broken reference
"""
from __future__ import annotations

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "node_modules", ".vercel", ".github"}
EXTERNAL = ("http://", "https://", "//", "mailto:", "tel:", "data:", "javascript:", "sms:")


class Refs(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[tuple[int, str]] = []
        self.ids: set[str] = set()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if not value:
                continue
            if name in ("id", "name"):
                self.ids.add(value)
            elif name in ("href", "src", "poster") or (name == "content" and value.startswith("/")):
                self.refs.append((self.getpos()[0], value.strip()))
            elif name == "srcset":
                for part in value.split(","):
                    if part.strip():
                        self.refs.append((self.getpos()[0], part.strip().split()[0]))


def check_page(page: Path) -> list[str]:
    parser = Refs()
    parser.feed(page.read_text(encoding="utf-8"))
    problems = []
    rel = page.relative_to(ROOT)
    for line, ref in parser.refs:
        if ref.startswith(EXTERNAL) or "{" in ref:
            continue
        if ref.startswith("#"):
            if len(ref) > 1 and unquote(ref[1:]) not in parser.ids:
                problems.append(f"{rel}:{line}: no element with id {ref!r}")
            continue
        path = unquote(urlsplit(ref).path)
        if not path:
            continue
        target = (ROOT / path.lstrip("/")) if path.startswith("/") else (page.parent / path)
        if target.is_dir():
            target = target / "index.html"
        if not target.exists():
            problems.append(f"{rel}:{line}: missing file {ref!r}")
    return problems


def main() -> int:
    pages = [p for p in ROOT.rglob("*.html") if not SKIP_DIRS & set(p.relative_to(ROOT).parts)]
    problems = [msg for page in sorted(pages) for msg in check_page(page)]
    for msg in problems:
        print(msg)
    print(f"{len(pages)} pages checked, {len(problems)} broken references")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
