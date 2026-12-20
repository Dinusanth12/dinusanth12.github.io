"""Rebuild the portfolio's "Open-source tools" grid from GitHub.

Every public repo under the account shows up here on its own, so a new project needs no
hand-edited card: give the repo a description on GitHub and it appears on the next run.

Skipped: forks, archived or empty repos, repos without a description, the names in
SKIP below, and any repo that already has a hand-written featured card above the grid
(detected by its github.com link outside the generated block).

    python scripts/build_projects.py                 # fetch from the GitHub API, rewrite index.html
    python scripts/build_projects.py --check         # exit 1 if index.html is out of date
    python scripts/build_projects.py --from-json f   # render from a saved API response (tests)

Run nightly by .github/workflows/projects.yml, which commits index.html when it changed.
Standard library only.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

USER = "Dinusanth12"
ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "index.html"
START = "<!-- github-projects:start -->"
END = "<!-- github-projects:end -->"
SKIP = {"dinusanth12", "dinusanth12.github.io", "portfolio-website", "code-sync", "inbox-to-insights", "spotify"}
LANG_TAGS = {"Jupyter Notebook": "Python", "C++": "C++"}

GITHUB_SVG = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 .5C5.7.5.5 '
              '5.7.5 12c0 5.1 3.3 9.4 7.9 10.9.6.1.8-.2.8-.6v-2c-3.2.7-3.9-1.4-3.9-1.4-.5-1.3-1.3-1.7-1.3'
              '-1.7-1.1-.7.1-.7.1-.7 1.2.1 1.8 1.2 1.8 1.2 1 1.8 2.8 1.3 3.5 1 .1-.8.4-1.3.7-1.6-2.6-.3-5.3'
              '-1.3-5.3-5.8 0-1.3.5-2.3 1.2-3.1-.1-.3-.5-1.5.1-3.1 0 0 1-.3 3.3 1.2a11.5 11.5 0 0 1 6 0C17.3'
              ' 4.7 18.3 5 18.3 5c.6 1.6.2 2.8.1 3.1.7.8 1.2 1.8 1.2 3.1 0 4.5-2.7 5.5-5.3 5.8.4.4.8 1.1.8 '
              '2.2v3.3c0 .4.2.7.8.6 4.6-1.5 7.9-5.8 7.9-10.9C23.5 5.7 18.3.5 12 .5z"/></svg>')
ARROW_SVG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
             'aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>')


def fetch_repos(token: str | None) -> list[dict]:
    url = "https://api.github.com/users/" + USER + "/repos?per_page=100&type=owner&sort=pushed"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "portfolio-projects-build"}
    if token:
        headers["Authorization"] = "Bearer " + token
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def featured_names(page: str) -> set[str]:
    """Repos linked from hand-written cards, i.e. anywhere outside the generated block."""
    outside = page
    if START in page and END in page:
        outside = page[: page.index(START)] + page[page.index(END):]
    return {m.lower() for m in re.findall(r"github\.com/" + USER + r"/([A-Za-z0-9_.-]+)", outside, re.I)}


def pick(repos: list[dict], featured: set[str]) -> list[dict]:
    out = []
    for r in repos:
        name = str(r.get("name") or "")
        # GitHub fills in "size" lazily (hours, for a new repo), so a repo only counts as empty
        # when it is size 0 AND nothing was pushed after it was created.
        empty = not r.get("size") and str(r.get("pushed_at") or "") <= str(r.get("created_at") or "")
        if (r.get("fork") or r.get("archived") or r.get("private") or empty
                or not (r.get("description") or "").strip()
                or name.lower() in SKIP or name.lower() in featured):
            continue
        out.append(r)
    out.sort(key=lambda r: str(r.get("pushed_at") or ""), reverse=True)
    return out


def _title(name: str) -> str:
    words = re.split(r"[-_]+", name)
    return " ".join(w.upper() if len(w) <= 3 and w.isalpha() and w.lower() in {"api", "cli", "etf", "ai"}
                    else w[:1].upper() + w[1:] for w in words if w)


def card(r: dict) -> str:
    e = html.escape
    name = str(r["name"])
    date = ""
    try:
        date = datetime.strptime(str(r.get("pushed_at"))[:10], "%Y-%m-%d").strftime("Updated %b %Y")
    except ValueError:
        pass
    tags = []
    lang = r.get("language")
    if lang:
        tags.append(LANG_TAGS.get(lang, lang))
    for t in (r.get("topics") or [])[:4]:
        if t.lower() not in {x.lower() for x in tags} and t != "portfolio":
            tags.append(t)
    links = []
    home = str(r.get("homepage") or "").strip()
    if home.startswith("https://"):
        links.append('<a href="' + e(home) + '" target="_blank" rel="noopener noreferrer" class="card-link" '
                     'data-link data-cursor-text="Open" aria-label="Open ' + e(name) + '" '
                     'style="margin-right:20px">Live ' + ARROW_SVG + "</a>")
    if (ROOT / "projects" / name / "index.html").exists():
        links.append('<a href="projects/' + e(name) + '/" class="card-link" data-link data-cursor-text="Read" '
                     'aria-label="How ' + e(name) + ' works" style="margin-right:20px">How it works</a>')
    links.append('<a href="' + e(str(r["html_url"])) + '" target="_blank" rel="noopener noreferrer" '
                 'class="card-link" data-link data-cursor-text="Open" aria-label="' + e(name)
                 + ' on GitHub">' + GITHUB_SVG + " GitHub</a>")
    return "\n".join([
        '        <article class="card reveal" data-cursor-text="View">',
        '          <div class="card-top">',
        '            <h3 class="card-title">' + e(_title(name)) + "</h3>",
        '            <span class="card-date">' + e(date) + "</span>",
        "          </div>",
        '          <p class="card-desc">' + e(str(r["description"]).strip()) + "</p>",
        '          <div class="tags">' + "".join('<span class="tag">' + e(t) + "</span>" for t in tags) + "</div>",
        '          <div class="card-foot">' + "".join(links) + "</div>",
        "        </article>",
    ])


def block(repos: list[dict]) -> str:
    if not repos:
        return START + "\n" + END
    cards = "\n\n".join(card(r) for r in repos)
    return "\n".join([
        START,
        '      <div class="section-head reveal" style="margin-top:4.5rem">',
        '        <span class="eyebrow">Open source</span>',
        '        <h3 class="section-title" style="font-size:clamp(1.6rem,3vw,2.2rem)">Tools I use <em>every week</em>.</h3>',
        '        <p class="section-sub">Small utilities I built for myself and published. This list '
        "rebuilds itself from my GitHub every night.</p>",
        "      </div>",
        '      <div class="projects-grid" data-stagger>',
        cards,
        "      </div>",
        "      " + END,
    ])


def render(page: str, repos: list[dict]) -> str:
    if START not in page or END not in page:
        raise SystemExit("index.html is missing the " + START + " / " + END + " markers")
    chosen = pick(repos, featured_names(page))
    a, b = page.index(START), page.index(END) + len(END)
    return page[:a] + block(chosen) + page[b:]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--from-json", default="")
    a = ap.parse_args(argv)
    repos = (json.loads(Path(a.from_json).read_text(encoding="utf-8")) if a.from_json
             else fetch_repos(os.environ.get("GITHUB_TOKEN")))
    nl = "\r\n" if b"\r\n" in PAGE.read_bytes() else "\n"     # keep the checkout's line endings
    page = PAGE.read_text(encoding="utf-8")
    new = render(page, repos)
    if a.check:
        print("up to date" if new == page else "index.html is out of date")
        return 0 if new == page else 1
    if new != page:
        PAGE.write_text(new, encoding="utf-8", newline=nl)
        print("index.html updated:", len(pick(repos, featured_names(page))), "repos in the grid")
    else:
        print("no change")
    return 0


if __name__ == "__main__":
    sys.exit(main())
