# Dinusanth Surendran: portfolio

[![ci](https://github.com/Dinusanth12/dinusanth12.github.io/actions/workflows/ci.yml/badge.svg)](https://github.com/Dinusanth12/dinusanth12.github.io/actions/workflows/ci.yml)

My personal site: who I am, where I've worked, what I've built, and the freelance work I take on. It is plain HTML, CSS and a little JavaScript, with no framework and no build step for the main page.

**Live:** https://dinusanth12.github.io/

## What's here

```
index.html                  the whole main page, styles and scripts inline
projects/                   a short "how it works" walkthrough for each project (generated)
tools/clean/                a free spreadsheet cleanup tool that runs in the browser
scripts/tutorials.json      the walkthrough content, one entry per project
scripts/build_tutorials.py  writes projects/ and sitemap.xml from that file
scripts/build_projects.py   rebuilds the "Open-source tools" grid from my public GitHub repos
scripts/check_site.py       fails if any local link, asset or #anchor is broken
```

## How it updates itself

- **Every push to main** runs CI: a lint pass on the scripts, the link checker, and a check that the walkthrough pages match their data. When CI passes, the pages workflow deploys that exact commit to GitHub Pages.
- **Every night** a workflow reads my public repos. A repo with a description and no card yet gets one in the "Open-source tools" grid, with a "How it works" link if it has a walkthrough. A change is committed and deployed the same way.
- **A new walkthrough** is an entry in `scripts/tutorials.json`, then `python scripts/build_tutorials.py`. An entry marked `"public": false` stays hidden until its repo is live.

## Why GitHub Pages

The site used to live on Vercel. Some company networks block `*.vercel.app`, so a recruiter on a work laptop could not open it. GitHub Pages is reachable almost everywhere, and the site now sits next to the code it describes.

## Run it locally

```
python -m http.server 8000
```

then open http://localhost:8000. The checks CI runs:

```
python scripts/check_site.py
python scripts/build_tutorials.py --check
```

## History

| Date | Change |
| --- | --- |
| 2026-12-20 | Moved to GitHub Pages. Added a walkthrough page for every project and a "How it works" link on each card |
| 2026-12-19 | Free spreadsheet cleanup tool at tools/clean, freelance section, nightly open-source grid |
| 2026-12-04 | Rewrote the site around one story, systems that run themselves; added Market Events Lab |
| 2026-11-06 | Experience and résumé brought up to date |
| 2026-07-10 | Second motion pass: word-by-word title reveals, parallax orbs, staggered tag pop-ins, all off under reduced motion |
| 2026-07-07 | Animated hero, scroll-drawn timeline with count-up metrics, tilting project cards, mobile menu |
| 2026-06-24 | Version 2: ink and emerald design, updated résumé |
