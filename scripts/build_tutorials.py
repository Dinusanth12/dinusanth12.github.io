"""Build the "How it works" pages from scripts/tutorials.json, plus the NexLane page.

One page per project at projects/<slug>/index.html, an index at projects/index.html,
nexlane/index.html from scripts/nexlane.json, and sitemap.xml for the whole site.
Pages share the portfolio's colours and type.

    python scripts/build_tutorials.py           # write the pages
    python scripts/build_tutorials.py --check   # exit 1 if any page is out of date (CI)

An entry with "public": false is skipped until its repo is live, and a page left over
from a removed or hidden entry is deleted, so the folder always matches the data.
A renamed entry lists its earlier addresses in "old_slugs"; each becomes a redirect page.
Standard library only.
"""
from __future__ import annotations

import argparse
import html
import json
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(__file__).resolve().parent / "tutorials.json"
OUT = ROOT / "projects"
NEXLANE = Path(__file__).resolve().parent / "nexlane.json"
CONTACT = "surendrd@mcmaster.ca"
SITE = "https://dinusanth12.github.io/"       # the one place the live address is written
STATSBOMB_LOGO = ("https://raw.githubusercontent.com/statsbomb/open-data/master/img/"
                  "SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png")
FONTS = ("https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600"
         "&family=Inter:wght@400;450;500;600&display=swap")
E = html.escape

CSS = """
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{--bg:#0C0E12;--surface:#14171C;--surface-2:#181C22;--ink:#ECEFF3;--muted:#9aa3ad;--faint:#6b7079;
--line:rgba(236,239,243,.09);--line-2:rgba(236,239,243,.14);--accent:#34D39A;--accent-soft:rgba(52,211,154,.14);
--serif:'Fraunces',Georgia,serif;--sans:'Inter',system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
--mono:ui-monospace,SFMono-Regular,Consolas,monospace}
html{-webkit-text-size-adjust:100%}
body{background:var(--bg);color:var(--ink);font-family:var(--sans);font-weight:450;line-height:1.65;
-webkit-font-smoothing:antialiased}
a{color:inherit}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px;border-radius:4px}
.wrap{max-width:860px;margin:0 auto;padding:0 clamp(1.25rem,5vw,2.5rem)}
header.top{border-bottom:1px solid var(--line)}
header.top .wrap{display:flex;align-items:center;justify-content:space-between;gap:1rem;height:64px}
.brand{display:flex;align-items:center;gap:.6rem;text-decoration:none;font-weight:600;letter-spacing:-.01em}
.brand i{width:14px;height:14px;border-radius:4px;background:var(--accent);display:block}
.top nav a{color:var(--muted);text-decoration:none;font-size:.92rem;margin-left:1.2rem}
.top nav a:hover{color:var(--ink)}
.hero{padding:clamp(2.5rem,7vw,4.5rem) 0 2rem}
.eyebrow{display:inline-block;font-size:.76rem;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);
font-weight:600;margin-bottom:.9rem}
h1{font-family:var(--serif);font-weight:500;font-size:clamp(2.1rem,6vw,3.2rem);line-height:1.08;letter-spacing:-.02em}
.tagline{color:var(--muted);font-size:clamp(1.05rem,2.2vw,1.2rem);margin-top:1rem;max-width:40em}
.links{display:flex;flex-wrap:wrap;gap:.7rem;margin-top:1.6rem}
.btn{display:inline-flex;align-items:center;gap:.45rem;padding:.6rem 1.05rem;border-radius:999px;font-size:.92rem;
font-weight:500;text-decoration:none;border:1px solid var(--line-2);color:var(--ink)}
.btn:hover{border-color:var(--accent);color:var(--accent)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:#06281b}
.btn.primary:hover{background:#4fe0ab;color:#06281b}
.private{color:var(--faint);font-size:.92rem;margin-top:1.4rem}
.stack{display:flex;flex-wrap:wrap;gap:.45rem;margin-top:1.4rem}
.stack span{font-size:.78rem;color:var(--muted);border:1px solid var(--line);border-radius:6px;padding:.2rem .55rem}
section{padding:2.2rem 0;border-top:1px solid var(--line)}
h2{font-family:var(--serif);font-weight:500;font-size:clamp(1.45rem,3.4vw,1.85rem);letter-spacing:-.01em;margin-bottom:1rem}
p.lead{font-size:1.06rem;max-width:42em}
ol.flow{list-style:none;display:grid;gap:.8rem;counter-reset:step}
ol.flow li{counter-increment:step;position:relative;background:var(--surface);border:1px solid var(--line);
border-radius:12px;padding:1rem 1.1rem 1rem 3.4rem}
ol.flow li::before{content:counter(step);position:absolute;left:1rem;top:1rem;width:1.6rem;height:1.6rem;border-radius:50%;
background:var(--accent-soft);color:var(--accent);font-weight:600;font-size:.85rem;display:grid;place-items:center}
ol.flow li:not(:last-child)::after{content:"";position:absolute;left:1.78rem;bottom:-.85rem;width:2px;height:.85rem;
background:var(--line-2)}
ol.flow b,.idea b{display:block;font-weight:600;margin-bottom:.15rem}
ol.flow span,.idea span{color:var(--muted)}
.ideas{display:grid;gap:.8rem;grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}
.idea{border:1px solid var(--line);border-radius:12px;padding:1.05rem 1.1rem;background:linear-gradient(180deg,var(--surface-2),var(--surface))}
.try{list-style:none;display:grid;gap:1.1rem}
.try p{margin-bottom:.5rem}
.code{position:relative}
pre{background:#090B0E;border:1px solid var(--line);border-radius:10px;padding:.9rem 1rem;overflow-x:auto;
font-family:var(--mono);font-size:.86rem;line-height:1.55;color:#d7dde4}
.copy{position:absolute;top:.5rem;right:.5rem;background:var(--surface-2);color:var(--muted);border:1px solid var(--line-2);
border-radius:6px;font:500 .74rem var(--sans);padding:.25rem .55rem;cursor:pointer}
.copy:hover{color:var(--ink)}
table{width:100%;border-collapse:collapse;font-size:.94rem}
td{padding:.55rem .2rem;border-bottom:1px solid var(--line);vertical-align:top}
td:first-child{font-family:var(--mono);font-size:.84rem;color:var(--accent);white-space:nowrap;padding-right:1.2rem}
td:last-child{color:var(--muted)}
.note{color:var(--faint);font-size:.9rem;margin-top:1rem}
.sb{margin-top:1rem;display:inline-block;background:#fff;border-radius:8px;padding:.5rem .7rem}
.sb img{display:block;height:34px;width:auto}
.next{display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap}
.next a{text-decoration:none;color:var(--muted);font-size:.95rem}
.next a:hover{color:var(--accent)}
footer{padding:2.5rem 0 3rem;color:var(--faint);font-size:.85rem;border-top:1px solid var(--line)}
.grid{display:grid;gap:.9rem;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));padding-bottom:3rem}
.tile{display:block;text-decoration:none;border:1px solid var(--line);border-radius:14px;padding:1.15rem 1.2rem;
background:var(--surface);transition:border-color .2s}
.tile:hover{border-color:var(--accent)}
.tile h3{font-family:var(--serif);font-weight:500;font-size:1.25rem;margin-bottom:.35rem}
.tile p{color:var(--muted);font-size:.93rem}
.tile small{display:block;margin-top:.7rem;color:var(--faint);font-size:.78rem}
.wide{max-width:1080px}
.samples{display:grid;gap:1.1rem;grid-template-columns:repeat(auto-fit,minmax(280px,1fr))}
.sample{display:block;text-decoration:none;border:1px solid var(--line);border-radius:14px;overflow:hidden;
background:var(--surface);transition:border-color .2s,transform .2s}
.sample:hover{border-color:var(--accent);transform:translateY(-2px)}
.sample img{display:block;width:100%;height:auto;aspect-ratio:16/10;object-fit:cover;border-bottom:1px solid var(--line)}
.sample div{padding:.85rem 1rem}
.sample b{display:block;font-weight:600}
.sample span{color:var(--muted);font-size:.9rem}
ul.plain{list-style:none;display:grid;gap:.55rem}
ul.plain li{padding-left:1.4rem;position:relative;color:var(--muted)}
.page-wide header.top .wrap,.page-wide footer .wrap{max-width:1080px}
.wide .ideas{grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}
ul.plain li::before{content:"";position:absolute;left:0;top:.62em;width:.5rem;height:.5rem;border-radius:2px;background:var(--accent)}
ol.flow li,.try li,.idea,.tile{min-width:0}
pre{max-width:100%}
@media (max-width:560px){td:first-child{white-space:normal;padding-right:.8rem}.top nav a:first-child,.top nav a:last-child{display:none}
.brand{font-size:.95rem}td{display:block;padding:.15rem 0}tr{display:block;padding:.5rem 0;border-bottom:1px solid var(--line)}td{border:0}}
"""

COPY_JS = """
document.querySelectorAll('.code').forEach(function(box){
  var b=box.querySelector('.copy'),pre=box.querySelector('pre');
  if(!b||!navigator.clipboard){if(b)b.remove();return;}
  b.addEventListener('click',function(){navigator.clipboard.writeText(pre.innerText).then(function(){
    b.textContent='Copied';setTimeout(function(){b.textContent='Copy';},1400);});});
});
"""


def head(title: str, desc: str, path: str) -> str:
    url = SITE + path
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}" />
<meta name="author" content="Dinusanth Surendran" />
<meta name="theme-color" content="#0C0E12" />
<link rel="canonical" href="{E(url)}" />
<meta property="og:type" content="article" />
<meta property="og:title" content="{E(title)}" />
<meta property="og:description" content="{E(desc)}" />
<meta property="og:url" content="{E(url)}" />
<meta property="og:image" content="{SITE}og.png" />
<meta name="twitter:card" content="summary_large_image" />
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Crect width='100' height='100' rx='26' fill='%2334D39A'/%3E%3C/svg%3E" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="{FONTS}" rel="stylesheet" />
<style>{CSS}</style>
</head>
"""


def topbar(up: str) -> str:
    return f"""<header class="top"><div class="wrap">
  <a class="brand" href="{up}"><i aria-hidden="true"></i>Dinusanth Surendran</a>
  <nav><a href="{up}#projects">Projects</a><a href="{up}projects/">How it works</a><a href="{up}#contact">Contact</a></nav>
</div></header>
"""


def footer() -> str:
    return (f'<footer><div class="wrap">Built and hosted on GitHub Pages. '
            f'Written by Dinusanth Surendran, {date.today().year}.</div></footer>\n')


def code_block(code: str) -> str:
    return ('<div class="code"><button class="copy" type="button">Copy</button><pre><code>'
            + E(code) + "</code></pre></div>")


def page(t: dict, prev: dict | None, nxt: dict | None) -> str:
    up = "../../"
    links = []
    if t.get("live"):
        links.append(f'<a class="btn primary" href="{E(t["live"])}" target="_blank" rel="noopener noreferrer">Open the live page</a>')
    if t.get("repo"):
        links.append(f'<a class="btn" href="{E(t["repo"])}" target="_blank" rel="noopener noreferrer">Read the code on GitHub</a>')
    links.append(f'<a class="btn" href="{up}#projects">All projects</a>')
    private = f'<p class="private">{E(t["private_note"])}</p>' if t.get("private_note") else ""
    stack = "".join(f"<span>{E(s)}</span>" for s in t.get("stack", []))

    tries = []
    for step in t.get("try", []):
        item = f"<li><p>{E(step['text'])}</p>"
        if step.get("code"):
            item += code_block(step["code"])
        tries.append(item + "</li>")
    flow = "".join(f"<li><b>{E(s['name'])}</b><span>{E(s['text'])}</span></li>" for s in t["flow"])
    ideas = "".join(f'<div class="idea"><b>{E(s["name"])}</b><span>{E(s["text"])}</span></div>' for s in t["ideas"])
    files = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td></tr>" for a, b in t["files"])
    note = f'<p class="note">{E(t["note"])}</p>' if t.get("note") else ""
    sb = (f'<a class="sb" href="https://github.com/statsbomb/open-data" target="_blank" rel="noopener noreferrer">'
          f'<img src="{STATSBOMB_LOGO}" alt="StatsBomb" loading="lazy" /></a>') if t.get("statsbomb") else ""
    nav = ['<div class="next">']
    nav.append(f'<a href="../{E(prev["slug"])}/">Previous: {E(prev["title"])}</a>' if prev else "<span></span>")
    nav.append(f'<a href="../{E(nxt["slug"])}/">Next: {E(nxt["title"])}</a>' if nxt else "<span></span>")
    nav.append("</div>")

    title = f"How {t['title']} works | Dinusanth Surendran"
    return (head(title, t["tagline"], f"projects/{t['slug']}/") + "<body>\n" + topbar(up) + f"""<main>
<div class="wrap">
  <div class="hero">
    <span class="eyebrow">How it works</span>
    <h1>{E(t['title'])}</h1>
    <p class="tagline">{E(t['tagline'])}</p>
    <div class="links">{''.join(links)}</div>
    {private}
    <div class="stack">{stack}</div>
  </div>
  <section><h2>In one minute</h2><p class="lead">{E(t['minute'])}</p></section>
  <section><h2>Try it</h2><ol class="try">{''.join(tries)}</ol></section>
  <section><h2>What happens, step by step</h2><ol class="flow">{flow}</ol></section>
  <section><h2>The interesting parts</h2><div class="ideas">{ideas}</div></section>
  <section><h2>Where things live</h2><table>{files}</table></section>
  <section><h2>How it's tested</h2><p>{E(t['tests'])}</p>{note}{sb}</section>
  <section>{''.join(nav)}</section>
</div>
</main>
""" + footer() + f"<script>{COPY_JS}</script>\n</body>\n</html>\n")


def index(items: list[dict]) -> str:
    up = "../"
    tiles = []
    for t in items:
        where = "Live page and code" if t.get("live") and t.get("repo") else (
            "Code on GitHub" if t.get("repo") else "Private repo, walkthrough only")
        tiles.append(f'<a class="tile" href="{E(t["slug"])}/"><h3>{E(t["title"])}</h3>'
                     f'<p>{E(t["tagline"])}</p><small>{where}</small></a>')
    return (head("How my projects work | Dinusanth Surendran",
                 "Short walkthroughs of each project: what it does, how to try it, and how the code fits together.",
                 "projects/") + "<body>\n" + topbar(up) + f"""<main>
<div class="wrap">
  <div class="hero">
    <span class="eyebrow">Walkthroughs</span>
    <h1>How each project works</h1>
    <p class="tagline">A short tour of every project: what it does, how to try it in a minute, what happens under the hood, and where the code lives.</p>
  </div>
  <div class="grid">{''.join(tiles)}</div>
</div>
</main>
""" + footer() + "</body>\n</html>\n")


def nexlane_page(n: dict) -> str:
    up = "../"
    mail = f"mailto:{CONTACT}?subject=" + n["email_subject"].replace(" ", "%20")
    samples = "".join(
        f'<a class="sample" href="sites/{E(x["slug"])}/"><img src="img/{E(x["slug"])}.jpg" '
        f'alt="Home page of the {E(x["name"])} sample site" loading="lazy" width="960" height="600">'
        f'<div><b>{E(x["name"])}</b><span>{E(x["kind"])}, made-up business</span></div></a>'
        for x in n["samples"])
    live_cards = "".join(
        f'<a class="sample" href="{E(x["live"])}" target="_blank" rel="noopener noreferrer">'
        f'<img src="img/{E(x["slug"])}.jpg" alt="Home page of the {E(x["name"])} site" '
        f'loading="lazy" width="960" height="600">'
        f'<div><b>{E(x["name"])}</b><span>{E(x["kind"])} &middot; live</span></div></a>'
        for x in n.get("live_work", []))
    live_section = (f"""  <section id="live-work">
    <h2>Live work</h2>
    <p class="lead">Real clients, built and running by NexLane. Click through to a site that's live today.</p>
    <div class="samples" style="margin-top:1.2rem">{live_cards}</div>
  </section>
""" if live_cards else "")
    included = "".join(f'<div class="idea"><b>{E(i["name"])}</b><span>{E(i["text"])}</span></div>'
                       for i in n["included"])
    steps = "".join(f'<li><b>{E(i["name"])}</b><span>{E(i["text"])}</span></li>' for i in n["steps"])
    engine = "".join(f"<li>{E(x)}</li>" for x in n["engine"])
    return (head(n["title"] + " | Dinusanth Surendran", n["tagline"], "nexlane/") + '<body class="page-wide">\n' + topbar(up)
            + f"""<main>
<div class="wrap wide">
  <div class="hero">
    <span class="eyebrow">Freelance &middot; NexLane</span>
    <h1>Websites for local businesses, built first.</h1>
    <p class="tagline">{E(n["tagline"])}</p>
    <div class="links">
      <a class="btn primary" href="{E(mail)}">Ask for a draft of your site</a>
      <a class="btn" href="#samples">See sample sites</a>
    </div>
  </div>
{live_section}  <section id="samples">
    <h2>Sample sites</h2>
    <p class="lead">Three sites made by NexLane's generator for made-up businesses, exactly as it builds them. Phone numbers and addresses are fake. Click through; every page works.</p>
    <div class="samples" style="margin-top:1.2rem">{samples}</div>
  </section>
  <section>
    <h2>What you get</h2>
    <div class="ideas">{included}</div>
  </section>
  <section>
    <h2>How it works</h2>
    <ol class="flow">{steps}</ol>
  </section>
  <section>
    <h2>Under the hood</h2>
    <p class="lead">NexLane is software I wrote: it turns a few details about a business into a finished site.</p>
    <ul class="plain" style="margin-top:1rem">{engine}</ul>
    <p class="note">The app's code is private. The sample sites above are its real output.</p>
  </section>
  <section>
    <h2>Start with a draft</h2>
    <p class="lead">Email the name of your business and what you do. You'll get a working draft to look at, and a fixed price before anything goes live.</p>
    <div class="links"><a class="btn primary" href="{E(mail)}">Email {E(CONTACT)}</a><a class="btn" href="{up}#projects">See my other work</a></div>
  </section>
</div>
</main>
""" + footer() + "</body>\n</html>\n")


def sitemap(items: list[dict]) -> str:
    today = date.today().isoformat()
    paths = ["", "nexlane/", "tools/clean/", "projects/"] + [f"projects/{t['slug']}/" for t in items]
    rows = "\n".join(f"  <url><loc>{SITE}{p}</loc><lastmod>{today}</lastmod></url>" for p in paths)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + rows + "\n</urlset>\n")


def redirect(t: dict) -> str:
    to = f"{SITE}projects/{t['slug']}/"
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>{E(t["title"])} has moved</title>\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<meta name="robots" content="noindex">\n'
            f'<link rel="canonical" href="{E(to)}">\n<meta http-equiv="refresh" content="0; url=../{E(t["slug"])}/">\n'
            f'</head>\n<body>\n<p>This page moved to <a href="../{E(t["slug"])}/">{E(t["title"])}</a>.</p>\n</body>\n</html>\n')


def outputs() -> dict[Path, str]:
    items = [t for t in json.loads(DATA.read_text(encoding="utf-8")) if t.get("public", True)]
    out: dict[Path, str] = {OUT / "index.html": index(items), ROOT / "sitemap.xml": sitemap(items),
                            ROOT / "nexlane" / "index.html": nexlane_page(json.loads(NEXLANE.read_text(encoding="utf-8")))}
    for i, t in enumerate(items):
        prev = items[i - 1] if i > 0 else None
        nxt = items[i + 1] if i + 1 < len(items) else None
        out[OUT / t["slug"] / "index.html"] = page(t, prev, nxt)
        for old in t.get("old_slugs", []):
            out[OUT / old / "index.html"] = redirect(t)
    return out


def strip_dates(s: str) -> str:
    """Dates change daily; --check compares everything else."""
    import re
    return re.sub(r"<lastmod>[\d-]+</lastmod>|Dinusanth Surendran, \d{4}\.", "", s)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    want = outputs()
    keep = {p.parent for p in want if p.parent != OUT and p.parent.parent == OUT}
    stale = [d for d in OUT.iterdir() if d.is_dir() and d not in keep] if OUT.exists() else []
    if a.check:
        bad = [str(p.relative_to(ROOT)) for p, s in want.items()
               if not p.exists() or strip_dates(p.read_text(encoding="utf-8")) != strip_dates(s)]
        bad += [str(d.relative_to(ROOT)) + "/ (stale)" for d in stale]
        print("up to date" if not bad else "out of date: " + ", ".join(bad))
        return 1 if bad else 0
    for d in stale:
        shutil.rmtree(d)
    for p, s in want.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(s, encoding="utf-8", newline="\n")
    print(f"wrote {len(want) - 3} walkthrough and redirect pages, the index, the NexLane page and sitemap.xml; removed {len(stale)} stale")
    return 0


if __name__ == "__main__":
    sys.exit(main())
