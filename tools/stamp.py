#!/usr/bin/env python3
"""Stamp the shared head, rail and footer into every page.

The site has no build step: every .html file is a complete page you can open.
This script only keeps the repeated parts identical. Edit RAIL / FOOT / HEAD
below, then run   python3 tools/stamp.py   from the site root.

A page needs three things of its own: a <title>, optionally a
<meta name="description">, and its content inside <main>...</main>.
Put data-mode="m,n" on <body> to choose the page's plate pattern.
"""
import re, sys, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"counter", "tools", ".git", "node_modules"}
VERSION = "19"

NAV = [("Writing", "/writing.html"), ("Work", "/work.html"), ("Ideas", "/ideas.html"), ("About", "/cv.html"),
       ("Reading", "/reading.html"), ("Puzzles", "/puzzles.html"),
       ("Quotes", "/quotes.html"), ("Contact", "/contact.html")]

SECTION = {  # which nav entry lights up for which file or folder
    "writing.html": "Writing", "posts": "Writing", "notes": "Writing", "poems": "Writing",
    "work.html": "Work", "ideas.html": "Ideas", "cv.html": "About", "reading.html": "Reading",
    "puzzles.html": "Puzzles", "quotes.html": "Quotes", "contact.html": "Contact",
}
MODES = {"index.html": "3,5", "writing.html": "2,5", "work.html": "4,7", "ideas.html": "2,7", "cv.html": "1,4",
         "reading.html": "2,3", "puzzles.html": "5,8", "quotes.html": "1,6",
         "contact.html": "3,4", "404.html": "7,8", "1729.html": "1,7"}

SITE = "https://jainojas.com"
PAGES_SEEN = []
PERSON = """<script type="application/ld+json">{"@context":"https://schema.org","@type":"Person","name":"Ojas Jain","url":"https://jainojas.com/","alumniOf":"Indian Institute of Technology Bombay","jobTitle":"Founder, Comsync","sameAs":["https://github.com/MaximusStupidus","https://x.com/ozzajj","https://www.linkedin.com/in/ojas-jain-iit"]}</script>
"""

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
{desc}<meta name="author" content="Ojas Jain">
{robots}{seo}<link rel="icon" href="/favicon.svg?v=3" type="image/svg+xml">
<link rel="alternate icon" href="/favicon.ico?v=3" sizes="48x48">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=3">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Montserrat:ital,wght@0,400;0,500;0,600;0,700;1,400;1,500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css?v={v}">
<script>(function(){{try{{var t=localStorage.getItem("theme");if(!t&&window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches)t="dark";if(t)document.documentElement.setAttribute("data-theme",t);}}catch(e){{}}}})();</script>
</head>
<body data-mode="{mode}">
<!--
  Hello, source reader. This site is hand-written HTML, one stylesheet and
  about two hundred lines of JavaScript. Nothing is minified, so read away.
  There are a few things here that the navigation does not mention.
  The browser console has the first clue.
-->
<canvas class="sand" aria-hidden="true"></canvas>
<div class="page">
"""

RAIL = """<header class="rail">
  <a class="name" href="/">Ojas Jain</a>
  <nav aria-label="Sections">
{links}
  </nav>
  <div class="tools">
    <button class="note" type="button" aria-label="Change the sand pattern" title="Sand on a vibrating plate. Click for another pattern."><canvas width="60" height="60" aria-hidden="true"></canvas></button>
    <button class="lamp" type="button" aria-label="Switch between light and dark"><svg class="sun" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/></svg><svg class="moon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg></button>
  </div>
</header>
"""

FOOT = """<footer>
  <span class="links"><a class="mail" href="/contact.html" aria-label="Email" title="Email"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 7l8.5 6.5L20.5 7"/></svg></a><a href="https://github.com/MaximusStupidus" aria-label="GitHub" title="GitHub"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" class="solid"><path d="M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.7c-2.78.6-3.37-1.34-3.37-1.34-.46-1.16-1.11-1.47-1.11-1.47-.9-.62.07-.6.07-.6 1 .07 1.53 1.03 1.53 1.03.89 1.52 2.34 1.08 2.91.83.09-.65.35-1.09.63-1.34-2.22-.25-4.56-1.11-4.56-4.94 0-1.09.39-1.98 1.03-2.68-.1-.25-.45-1.27.1-2.65 0 0 .84-.27 2.75 1.02a9.6 9.6 0 0 1 5 0c1.91-1.29 2.75-1.02 2.75-1.02.55 1.38.2 2.4.1 2.65.64.7 1.03 1.59 1.03 2.68 0 3.84-2.34 4.68-4.57 4.93.36.31.68.92.68 1.85v2.74c0 .27.18.58.69.48A10 10 0 0 0 12 2z"/></svg></a><a href="https://x.com/ozzajj" aria-label="X" title="X"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" class="solid"><path d="M17.75 3h3.07l-6.7 7.66L22 21h-6.17l-4.83-6.32L5.47 21H2.4l7.17-8.2L2 3h6.33l4.37 5.78L17.75 3zm-1.08 16.17h1.7L7.4 4.74H5.57l11.1 14.43z"/></svg></a><a href="https://www.linkedin.com/in/ojas-jain-iit" aria-label="LinkedIn" title="LinkedIn"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" class="solid"><path d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9.75h4v11.25H3V9.75zm6.5 0h3.8v1.54h.05c.53-1 1.82-1.9 3.75-1.9 4 0 4.9 2.45 4.9 5.9V21h-4v-5.1c0-1.3-.03-2.9-1.9-2.9s-2.1 1.37-2.1 2.8V21h-4V9.75z"/></svg></a></span>
  <span class="visits" hidden></span>
  <a class="trap" href="https://ojas-visit-counter.ojas-lucifer.workers.dev/trap" rel="nofollow noopener" tabindex="-1" aria-hidden="true">A link for crawlers. People should not follow it.</a>
</footer>
</div>
<script src="/site.js?v={v}" defer></script>
<script src="/counter.js?v={v}" defer></script>
</body>
</html>
"""


def clean_legacy(html):
    """One-time tidy of pages written for the old layout."""
    html = html.replace(" — ", " - ").replace("—", "-")
    html = re.sub(r'(<p class="post-date">[^<]*?) · ', r"\1, ", html)
    html = re.sub(r'(src|href)="\.\./', r'\1="/', html)
    html = re.sub(r'<p><a href="[^"]*">← Back to [^<]*</a></p>\n?', "", html)
    return html


def stamp(path):
    rel = path.relative_to(ROOT)
    src = path.read_text(encoding="utf-8")
    if 'http-equiv="refresh"' in src:
        return False
    m = re.search(r"<title>(.*?)</title>", src, re.S)
    title = (m.group(1).strip() if m else "Ojas Jain").replace(" — ", " - ")
    d = re.search(r'<meta name="description" content="([^"]*)"', src)
    desc = f'<meta name="description" content="{d.group(1)}">\n' if d else ""
    robots = '<meta name="robots" content="noindex">\n' if 'name="robots"' in src else ""

    mm = re.search(r"<main>(.*)</main>", src, re.S)
    if mm:
        main = mm.group(1).strip("\n")
    else:  # legacy page: everything between the old nav (or <body>) and the footer
        body = src.split("<body>", 1)[1] if "<body>" in src else src
        if "</nav>" in body:
            body = body.split("</nav>", 1)[1]
        body = body.split("<footer>", 1)[0]
        main = clean_legacy(body).strip("\n")

    top = rel.parts[0]
    current = SECTION.get(top)
    links = "\n".join(
        f'    <a href="{href}"' + (' aria-current="page"' if name == current else "") + f">{name}</a>"
        for name, href in NAV)

    bm = re.search(r'<body[^>]*data-mode="([^"]+)"', src)
    mode = MODES.get(str(rel)) or (bm.group(1) if bm and mm and str(rel) not in MODES else None)
    if not mode:  # essays and notes each get their own pattern, fixed by their name
        h = zlib.crc32(str(rel).encode())
        a, b = 1 + h % 8, 1 + (h // 8) % 8
        if a == b:
            b = b % 8 + 1
        mode = f"{a},{b}"

    url = SITE + ("/" if str(rel) == "index.html" else "/" + rel.as_posix())
    seo = ""
    if not robots:
        kind = "article" if top in ("posts", "notes", "poems") else "website"
        seo = (f'<link rel="canonical" href="{url}">\n'
               f'<meta property="og:title" content="{title.replace(" - Ojas Jain", "")}">\n'
               + (f'<meta property="og:description" content="{d.group(1)}">\n' if d else "")
               + f'<meta property="og:url" content="{url}">\n<meta property="og:type" content="{kind}">\n'
               '<meta property="og:site_name" content="Ojas Jain">\n<meta name="twitter:card" content="summary">\n'
               '<meta name="twitter:creator" content="@ozzajj">\n')
        if str(rel) == "index.html":
            seo += PERSON
        PAGES_SEEN.append(url)
    out = (HEAD.format(title=title, desc=desc, robots=robots, seo=seo, v=VERSION, mode=mode)
           + RAIL.format(links=links) + "<main>\n" + main + "\n</main>\n" + FOOT.format(v=VERSION))
    if out != src:
        path.write_text(out, encoding="utf-8")
        return True
    return False


def main():
    changed = 0
    for p in sorted(ROOT.rglob("*.html")):
        if any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts) or p.name.startswith(("_", "google")):
            continue
        if stamp(p):
            changed += 1
            print("stamped", p.relative_to(ROOT))
    skip = ("/404.html", "/1729.html")
    urls = sorted(u for u in PAGES_SEEN if not u.endswith(skip))
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print(changed, "file(s) changed")


if __name__ == "__main__":
    sys.exit(main())
