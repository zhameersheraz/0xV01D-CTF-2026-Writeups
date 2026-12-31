#!/usr/bin/env python3
"""Builds the static 0xV01D CTF 2026 write-ups site.

Run from the repo root:

    python scripts/build.py

Reads data/challenges.json and writeups/<slug>/writeup.md, writes index.html,
writeups/<slug>/index.html, optimised WebP images under assets/<slug>/,
sitemap.xml, robots.txt, 404.html, _headers and assets/code.css.
"""
import html
import json
import os
import re
from datetime import datetime

import markdown
from bs4 import BeautifulSoup
from PIL import Image
from pygments import highlight as pyg_highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name
from pygments.util import ClassNotFound

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://0xv01d-ctf-2026-writeups.pages.dev"
REPO = "https://github.com/zhameersheraz/0xV01D-CTF-2026-Writeups"

DATA = json.load(open(os.path.join(ROOT, "data", "challenges.json"), encoding="utf-8"))
EV = DATA["event"]
CATS = {c["slug"]: c for c in DATA["categories"]}
CHALLENGES = DATA["challenges"]
BY_WRITEUP = {}
for c in CHALLENGES:
    if c["writeup"]:
        BY_WRITEUP.setdefault(c["writeup_slug"], c)
WRITTEN = [BY_WRITEUP[c["writeup_slug"]] for c in sorted(
    [x for x in CHALLENGES if x["writeup"]], key=lambda x: x["solved_at"], reverse=True
) if c["writeup_slug"] == BY_WRITEUP[c["writeup_slug"]]["writeup_slug"]]
# de-duplicate, keep newest first
_seen = set()
WRITTEN = []
for c in sorted([x for x in CHALLENGES if x["writeup"]], key=lambda x: x["solved_at"], reverse=True):
    if c["writeup_slug"] in _seen:
        continue
    _seen.add(c["writeup_slug"])
    WRITTEN.append(BY_WRITEUP[c["writeup_slug"]])
RECEIPT = sorted([c for c in CHALLENGES if c["solved"]], key=lambda c: c["solved_at"], reverse=True)
CAT_LABEL = {c["slug"]: c["name"] for c in DATA["categories"]}

ICON = {
    "arrow-ur": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17 17 7M9 7h8v8"/></svg>',
    "arrow-r": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    "arrow-l": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5M11 18l-6-6 6-6"/></svg>',
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>',
    "github": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 .5C5.65.5.5 5.65.5 12a11.5 11.5 0 0 0 7.86 10.92c.58.1.79-.25.79-.56v-2c-3.2.7-3.88-1.37-3.88-1.37-.53-1.34-1.29-1.7-1.29-1.7-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.2 1.77 1.2 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.7 0-1.26.45-2.29 1.19-3.1-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.18 1.18a11 11 0 0 1 5.79 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.12 3.05.74.81 1.18 1.84 1.18 3.1 0 4.43-2.69 5.4-5.25 5.69.41.36.78 1.06.78 2.14v3.17c0 .31.2.67.8.56A11.5 11.5 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5Z"/></svg>',
    "copy": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>',
    "key": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="8" cy="15" r="4"/><path d="m11 12 8-8M15 8l3 3M18 5l2 2"/></svg>',
    "doc": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/></svg>',
    "sun": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
    "moon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z"/></svg>',
    "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
    "chevron": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>',
}

MARK = '<img class="mark" src="/assets/mark.png" alt="" width="32" height="32">'


def esc(s):
    return html.escape(str(s), quote=True)


def fmt_short(iso):
    d = datetime.fromisoformat(iso)
    h = d.hour % 12 or 12
    ampm = "AM" if d.hour < 12 else "PM"
    return f"{d.strftime('%b')} {d.day}, {d.year} · {h}:{d.minute:02d} {ampm}"


def fmt_receipt(iso):
    d = datetime.fromisoformat(iso)
    h = d.hour % 12 or 12
    ampm = "AM" if d.hour < 12 else "PM"
    return f"{d.strftime('%B')} {d.day}, {d.year} at {h}:{d.minute:02d} {ampm}"


def head(title, desc, canonical, og_image, body_class="", og_type="website", extra=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
<meta name="theme-color" content="#0e1318">
<meta name="color-scheme" content="dark light">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="0xV01D CTF 2026 write-ups">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(og_image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(og_image)}">
<link rel="icon" href="/assets/mark.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<script>(function(){{try{{var t=localStorage.getItem("v01d-theme");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t);}}catch(e){{}}}})();</script>
<link rel="stylesheet" href="/assets/site.css?v=1">
{extra}<script src="/assets/site.js?v=1" defer></script>
</head>
<body class="{body_class}">
<a class="skip" href="#main">Skip to content</a>
"""


def topbar(active=""):
    links = [("board", "/#board", "Board"), ("log", "/#log", "Solve log"), ("rank", "/#rank", "Rank"), ("about", "/#about", "About")]
    nav = "".join(
        f'<a href="{href}"{" class=\"is-on\"" if key == active else ""}>{label}</a>' for key, href, label in links
    )
    return f"""<header class="topbar">
  <div class="wrap">
    <div class="topbar-inner">
      <a class="brand" href="/" aria-label="0xV01D CTF 2026 write-ups, home">
        {MARK}
        <span class="brand-text"><b>0xV01D</b><small>THE FINAL EXPLOIT 2026</small></span>
      </a>
      <nav class="pillnav" id="pillnav" aria-label="Main">{nav}</nav>
      <div class="topbar-actions">
        <button class="ghost-btn theme-btn" type="button" data-theme-toggle aria-label="Switch to light theme" title="Switch theme"><span class="theme-ico ico-sun">{ICON['sun']}</span><span class="theme-ico ico-moon">{ICON['moon']}</span></button>
        <a class="ghost-btn" href="{REPO}" target="_blank" rel="noopener">{ICON['github']}<span>GitHub</span></a>
        <button class="menu-btn" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="pillnav">{ICON['menu']}</button>
      </div>
    </div>
  </div>
</header>
"""


def footer():
    return f"""<footer class="site-foot">
  <div class="wrap foot-inner">
    <span class="foot-brand">{MARK} zham · 0xZen · solo entry</span>
    <nav class="foot-links" aria-label="Elsewhere">
      <a href="{REPO}" target="_blank" rel="noopener">GitHub repo</a>
      <a href="{SITE}/">0xv01d-ctf-2026-writeups.pages.dev</a>
      <a href="{EV['portfolio']}">Portfolio</a>
    </nav>
    <p class="foot-note">0xV01D CTF 2026 write-ups by zham. Static site, built from markdown. Challenge names and points belong to 0xV01D and its authors.</p>
  </div>
</footer>
"""


def banner(eyebrow, title, sub="", back=False):
    crumb = f'<a class="crumb" href="/#board">{ICON["arrow-l"]} All write-ups</a>' if back else ""
    sub_html = f'<p class="banner-sub">{sub}</p>' if sub else ""
    cls = "banner wu-banner" if back else "banner"
    return f"""<section class="{cls}">
  <div class="wrap banner-inner">
    {crumb}
    <p class="banner-eyebrow">{eyebrow}</p>
    <h1>{title}</h1>
    {sub_html}
  </div>
</section>"""


def flag_spoiler(flag):
    f = esc(flag)
    return f"""<details class="flag-spoiler">
  <summary>
    <span class="fs-icon">{ICON['key']}</span>
    <span class="fs-text"><span class="fs-closed">Reveal flag</span><span class="fs-open">Flag revealed</span></span>
    <span class="fs-hint">spoiler</span>
  </summary>
  <div class="flag-body">
    <code title="Click to copy" data-copy="{f}">{f}</code>
    <button class="copy-btn" type="button" data-copy="{f}">{ICON['copy']}<span class="copy-label">Copy</span></button>
  </div>
</details>"""


_IMG_CACHE = {}


def optimize_image(slug, rel_src):
    key = (slug, rel_src)
    if key in _IMG_CACHE:
        return _IMG_CACHE[key]
    src = os.path.join(ROOT, "writeups", slug, rel_src)
    if not os.path.exists(src):
        raise FileNotFoundError(src)
    stem = os.path.splitext(os.path.basename(src))[0]
    out_dir = os.path.join(ROOT, "assets", slug)
    os.makedirs(out_dir, exist_ok=True)
    full = os.path.join(out_dir, f"{stem}.webp")
    small = os.path.join(out_dir, f"{stem}-720.webp")
    im = Image.open(src)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
    else:
        im = im.convert("RGB")
    w, h = im.size
    full_w = min(w, 1600)
    full_im = im.resize((full_w, round(h * full_w / w)), Image.LANCZOS) if full_w != w else im
    full_h = full_im.height
    if not os.path.exists(full) or os.path.getmtime(full) < os.path.getmtime(src):
        full_im.save(full, "WEBP", quality=90, method=6)
    has_small = w > 860
    small_w = 720
    small_h = round(h * small_w / w)
    if has_small and (not os.path.exists(small) or os.path.getmtime(small) < os.path.getmtime(src)):
        im.resize((small_w, small_h), Image.LANCZOS).save(small, "WEBP", quality=84, method=6)
    info = {
        "url": f"/assets/{slug}/{stem}.webp",
        "small": f"/assets/{slug}/{stem}-720.webp" if has_small else None,
        "w": full_w, "h": full_h,
        "sw": small_w if has_small else None, "sh": small_h if has_small else None,
    }
    _IMG_CACHE[key] = info
    return info


FENCE_RE = re.compile(r"^```([A-Za-z0-9_+-]*)[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)
LANG_LABEL = {
    "console": "terminal", "sh": "shell", "js": "javascript", "cpp": "c++", "asm": "asm",
    "text": "text", "python": "python", "html": "html", "json": "json", "bash": "bash",
}


def render_code(lang, code):
    lang = (lang or "text").lower()
    code = code.rstrip("\n")
    try:
        lexer = get_lexer_by_name(lang, stripnl=False, ensurenl=False)
    except ClassNotFound:
        lexer = TextLexer(stripnl=False, ensurenl=False)
    inner = pyg_highlight(code, lexer, HtmlFormatter(nowrap=True, style="one-dark"))
    label = LANG_LABEL.get(lang, lang)
    return (
        '<div class="code-block">'
        f'<div class="code-head"><span class="code-lang">{esc(label)}</span>'
        f'<button class="code-copy" type="button" data-copy-code aria-label="Copy code">{ICON["copy"]}<span class="copy-label">Copy</span></button></div>'
        f'<pre><code class="language-{esc(lang)}">{inner}</code></pre>'
        "</div>"
    )


def md_to_html(md_text, slug):
    md_text = re.sub(r"^# .+\n", "", md_text, count=1, flags=re.M)
    md_text = re.sub(r"^\*\*(?:Category|Difficulty|Author or team|Tools|Points):\*\*[^\n]*\n", "", md_text, flags=re.M)
    md_text = re.sub(r"^\*\*(?:Flag|Result):\*\*[^\n]*\n(?:\s*```[^\n]*\n.*?\n```\s*\n)?", "", md_text, count=1, flags=re.M | re.S)
    md_text = re.sub(r"^\s*---\s*\n", "", md_text, count=1)
    # the banner already prints the hook; drop the same paragraph from the body
    first, _, rest = md_text.lstrip("\n").partition("\n\n")
    if first and not first.lstrip().startswith("#"):
        md_text = rest

    blocks = []

    def fence_sub(m):
        blocks.append((m.group(1), m.group(2)))
        return f"\n\nZCODEBLOCK{len(blocks) - 1}Z\n\n"

    md_text = FENCE_RE.sub(fence_sub, md_text)
    html_text = markdown.markdown(md_text, extensions=["extra", "toc", "sane_lists"],
                                  extension_configs={"toc": {"permalink": False}})
    for i, (lang, code) in enumerate(blocks):
        html_text = html_text.replace(f"<p>ZCODEBLOCK{i}Z</p>", render_code(lang, code))

    soup = BeautifulSoup(html_text, "html.parser")
    for hr in soup.find_all("hr"):
        hr.decompose()
    for tbl in soup.find_all("table"):
        wrap = soup.new_tag("div", attrs={"class": "table-wrap"})
        tbl.wrap(wrap)
    for img in soup.find_all("img"):
        src = img.get("src", "")
        info = optimize_image(slug, src)
        img["src"] = info["url"]
        if info["small"]:
            img["srcset"] = f"{info['small']} {info['sw']}w, {info['url']} {info['w']}w"
            img["sizes"] = "(max-width: 860px) calc(100vw - 40px), 760px"
        img["width"] = str(info["w"])
        img["height"] = str(info["h"])
        img["loading"] = "lazy"
        img["decoding"] = "async"
        p = img.parent
        if p and p.name == "p" and len(p.get_text(strip=True)) == 0:
            fig = soup.new_tag("figure", attrs={"class": "shot"})
            p.replace_with(fig)
            fig.append(img.extract())
    for a in soup.find_all("a", href=True):
        if a["href"].startswith("http"):
            a["target"] = "_blank"
            a["rel"] = "noopener noreferrer"
    for h2 in soup.find_all("h2"):
        if re.match(r"^(?:\d+\.\s*)?(?:Flag|Result)\s*$", h2.get_text(strip=True)):
            sib = h2.find_next_sibling()
            while sib is not None and sib.name != "h2":
                nxt = sib.find_next_sibling()
                classes = sib.get("class") or []
                if sib.name == "div" and "code-block" in classes:
                    flag_text = sib.find("pre").get_text().strip()
                    new = BeautifulSoup(f'<div class="flag-end">{flag_spoiler(flag_text)}</div>', "html.parser").find("div")
                    sib.replace_with(new)
                elif sib.name == "p" and (
                    sib.get_text(strip=True).startswith("Solver:") or sib.get_text(strip=True).startswith("No solver")
                ):
                    sib["class"] = ["file-note"]
                sib = nxt
            break
    toc = []
    for h in soup.find_all(["h2", "h3"]):
        if not h.get("id"):
            h["id"] = re.sub(r"[^a-z0-9]+", "-", h.get_text().lower()).strip("-")
        toc.append((h.name, h["id"], h.get_text(" ", strip=True)))
    return str(soup), toc


def toc_html(toc, mobile=False):
    items = []
    for tag, hid, label in toc:
        items.append(f'<li class="toc-{tag}"><a href="#{hid}">{esc(label)}</a></li>')
    if mobile:
        return ('<details class="toc-mobile"><summary>On this page' + ICON["chevron"] + "</summary><ol>"
                + "".join(items) + "</ol></details>")
    return ('<aside class="toc" aria-label="On this page"><p class="toc-title">On this page</p><ol>'
            + "".join(items) + "</ol></aside>")


def card_html(c, cat_slug):
    if c["solved"]:
        pts = f'{c["points"]} pts' if c["points"] is not None else "solved"
        extra = f' · {c["solves"]} solves' if c.get("solves") else ""
        label = f'{pts}{extra}'
        return (
            f'<a class="card is-solved" data-cat="{cat_slug}" href="/writeups/{c["writeup_slug"]}/">'
            f'<span class="card-top"><span class="card-name">{esc(c["name"])}</span><span class="card-check" aria-hidden="true">✓</span></span>'
            f'<span class="card-foot"><span class="pts">{label}</span></span>'
            "</a>"
        )
    return (
        f'<div class="card is-unsolved" data-cat="{cat_slug}">'
        f'<span class="card-top"><span class="card-name">{esc(c["name"])}</span></span>'
        f'<span class="card-foot"><span class="pts">not solved</span></span>'
        "</div>"
    )


def build_home():
    solved_pts = sum(c["points"] or 0 for c in CHALLENGES if c["solved"])
    assert solved_pts == EV["points"], f"points mismatch: {solved_pts}"

    cats_html = []
    for cat in DATA["categories"]:
        cs = [c for c in CHALLENGES if c["category"] == cat["slug"]]
        solved_n = sum(1 for c in cs if c["solved"])
        total_n = len(cs)
        cards = "".join(card_html(c, cat["slug"]) for c in cs)
        cats_html.append(
            f'<section class="cat" data-cat="{cat["slug"]}" data-name="{esc(cat["name"])}" data-solved="{solved_n}" data-total="{total_n}">'
            f'<header class="cat-head"><h3 class="cat-name">{esc(cat["name"].lower())}</h3><span class="cat-count">{solved_n} of {total_n} solved</span></header>'
            f'<div class="cards">{cards}</div>'
            "</section>"
        )

    chips = (
        '<button class="chip is-on" type="button" data-mode="all" aria-pressed="true">All <span class="n">103</span></button>'
        '<button class="chip" type="button" data-mode="solved" aria-pressed="false">Solved <span class="n">85</span></button>'
        '<button class="chip" type="button" data-mode="unsolved" aria-pressed="false">Unsolved <span class="n">18</span></button>'
        + "".join(
            f'<button class="chip" type="button" data-cat="{c["slug"]}" aria-pressed="false">{esc(c["name"])} <span class="n">{sum(1 for x in CHALLENGES if x["category"] == c["slug"] and x["solved"])}</span></button>'
            for c in DATA["categories"]
        )
    )

    rows = []
    for c in RECEIPT:
        link = f'/writeups/{c["writeup_slug"]}/' if c["writeup"] else None
        inner = (
            f'<span class="r-top"><span class="r-name">{esc(c["name"])}</span><span class="r-leader" aria-hidden="true"></span><span class="r-pts">{c["points"]}</span></span>'
            f'<span class="r-meta">{esc(CAT_LABEL[c["category"]])} · {fmt_receipt(c["solved_at"])}</span>'
        )
        rows.append(f'<a class="r-row" href="{link}">{inner}</a>' if link else f'<div class="r-row is-plain">{inner}</div>')

    desc = (
        f"0xV01D CTF 2026 write-ups by zham: {EV['solved']} of {EV['total']} challenges solved solo, "
        f"{EV['points']:,} points, 15th solo, 83rd of 1,800+ teams. Every solve written up with the commands and the output."
    )
    html_out = head("0xV01D CTF 2026 write-ups · zham", desc, f"{SITE}/", f"{SITE}/assets/og/home.jpg", "page-home")
    html_out += topbar("board")
    html_out += banner(
        "0xV01D // THE FINAL EXPLOIT 2026 · QUALIFIERS",
        "The Final Exploit, written up.",
        f"Solo entry as <strong>zham</strong> (team <strong>0xZen</strong>): <strong>{EV['solved']} of {EV['total']} solved</strong>, "
        f"<strong>{EV['points']:,} points</strong>, <strong>15th solo</strong> and <strong>83rd of {EV['teams']} teams</strong>.",
    )
    html_out += f"""<div class="wrap">
  <section class="stats" aria-label="Results">
    <div class="stat stat-green"><span class="stat-num">{EV['solved']} <span class="stat-of">/ {EV['total']}</span></span><span class="stat-label">challenges solved</span></div>
    <div class="stat"><span class="stat-num">{EV['points']:,}</span><span class="stat-label">points from {EV['scored']} scoring solves</span></div>
    <div class="stat"><span class="stat-num">#{EV['rank']}</span><span class="stat-label">solo, of {EV['solo_entries']:,} players</span></div>
    <div class="stat"><span class="stat-num">#{EV['rank_team']}</span><span class="stat-label">team, of {EV['teams_exact']:,} teams</span></div>
    <div class="stat"><span class="stat-num">#{EV['rank_division']}</span><span class="stat-label">international division</span></div>
  </section>
  <p class="score-note">All {EV['scored']} scoring challenges paid 49 points at the close. The 85th solve is <a href="/writeups/rate-the-ctf/">rate the ctf</a>, the 0-point feedback challenge.</p>
</div>

<section class="section wrap" id="board">
  <div class="section-head">
    <div><p class="eyebrow">the board</p><h2>Challenges</h2></div>
    <p>All {EV['total']} challenges the way the platform listed them, category by category. {EV['solved']} are green and link to the write-up. {EV['total'] - EV['solved']} stayed open.</p>
  </div>
  <div class="board-bar">
    <div class="filters" role="group" aria-label="Filter challenges">{chips}</div>
    <p class="board-count" id="board-count" aria-live="polite">{EV['solved']} of {EV['total']} solved</p>
  </div>
  <div class="board-grid" id="board-grid" data-mode="all" data-cat="all">
    {''.join(cats_html)}
  </div>
  <p class="board-empty" id="board-empty">Nothing in this corner.</p>
</section>

<section class="section wrap" id="rank">
  <div class="section-head">
    <div><p class="eyebrow">the receipt</p><h2>Where the numbers come from</h2></div>
    <p>Profile, team page and scoreboard, captured at the close on 31 December 2026. The board API agrees: 1,808 teams, 3,536 solo players, 20,758 solves.</p>
  </div>
  <div class="rank-grid">
    <figure class="rank-card">
      <img src="/assets/rank/profile.webp" alt="zham profile: 15th place, 4,116 points, 85 solves" width="1200" height="248" loading="lazy">
      <figcaption><b>Individual</b><span>#15 of 3,536 solo players, 4,116 points.</span></figcaption>
    </figure>
    <figure class="rank-card">
      <img src="/assets/rank/team.webp" alt="0xZen team page: 83rd place, 4,116 points, one member" width="1200" height="571" loading="lazy">
      <figcaption><b>Team 0xZen</b><span>#83 overall, one member: zham. Solo all the way.</span></figcaption>
    </figure>
    <figure class="rank-card">
      <img src="/assets/rank/scoreboard.webp" alt="international scoreboard: 0xZen 66th with 84 solves and 4,116 points" width="1200" height="565" loading="lazy">
      <figcaption><b>International</b><span>#66 in the international division.</span></figcaption>
    </figure>
    <figure class="rank-card">
      <img src="/assets/rank/users.webp" alt="users page: 3,536 users, zham 4,116 points" width="1200" height="1174" loading="lazy">
      <figcaption><b>The field</b><span>3,536 solo users and 1,808 teams on the board.</span></figcaption>
    </figure>
  </div>
</section>

<section class="section wrap" id="log">
  <div class="section-head">
    <div><p class="eyebrow">newest first</p><h2>Solve log</h2></div>
    <p>Every accepted flag from the profile's solve list, newest first. Times are local (GMT+8).</p>
  </div>
  <div class="log-grid">
    <div class="log-card">
      <div class="log-head"><span><b>zham</b> · 0xV01D CTF 2026</span><span>{EV['solved']} solves</span></div>
      <div class="r-rows" tabindex="0" aria-label="Solve log, newest first">
      {''.join(rows)}
      </div>
      <div class="log-total"><span>Total</span><span>{EV['points']:,}</span></div>
    </div>
    <aside class="log-aside">
      <h2>Eighty-five lines in three days.</h2>
      <p>Welcome to 0xV01D went in at 22:12 on the 29th, a few minutes after the board opened. Mailroom closed the run at 21:59:50 on the 31st, 10 seconds before the close, with rate the ctf four minutes earlier. Malware Analysis carried the event with 15 solves, then forensics and crypto with 14 each. The last hour belonged to the eight-part Night Shift, Kernel Mirage and The Last Choir.</p>
      <p>The event ran on a dynamic scoreboard that decayed every challenge to 49 points by the close, so the log adds up to 4,116 exactly.</p>
    </aside>
  </div>
</section>

<section class="section wrap" id="about">
  <div class="section-head">
    <div><p class="eyebrow">about</p><h2>Every solve, written down properly.</h2></div>
    <p>What is in each write-up, and where the files live.</p>
  </div>
  <div class="about-grid">
    <div class="about-copy">
      <p>Every write-up starts with the challenge as it was handed out, then the path that actually worked: the commands, the output, the screenshots and the dead ends. If a step took three wrong turns, the write-up says so.</p>
      <p>I played 0xV01D, The Final Exploit 2026, solo as zham (team 0xZen). The flags are real, the log is the profile's own solve list, and the solver for each challenge lives in the repository next to the notes it came from. The 81 write-ups cover all 85 solves: the Quiet Lateral chain is one write-up for four parts, and the loom was solved twice, before and after the re-release.</p>
    </div>
    <ul class="about-list">
      <li><b>The challenge</b><span>Description, handout, and the final points and solve count as they stood when the board closed.</span></li>
      <li><b>The solve</b><span>Numbered sections that follow the actual path, with terminal screenshots and analysis figures generated from the real artifacts.</span></li>
      <li><b>The files</b><span><code>writeup.md</code>, the figures and the solver scripts for all {EV['writeups']} write-ups are in the repository.</span></li>
      <li><b>The certificate</b><span>0xV01D certificate {EV['certificate']}, team rank #83, rank in team #01, 84 of 107 at issue. The board itself shows 85 of 103 solved after the 0-point feedback challenge.</span></li>
    </ul>
  </div>
</section>

<section class="cta-band">
  <div class="wrap cta-inner">
    <div>
      <h2>Read one, then do the next one yourself.</h2>
      <p>All {EV['writeups']} write-ups, the solvers and the figures are open source.</p>
    </div>
    <div class="cta-actions">
      <a class="btn btn-primary" href="{REPO}" target="_blank" rel="noopener">{ICON['github']} Browse the repo</a>
      <a class="btn btn-ghost" href="{EV['portfolio']}" target="_blank" rel="noopener">Portfolio {ICON['arrow-ur']}</a>
    </div>
  </div>
</section>
{footer()}
</body>
</html>
"""
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8", newline="\n").write(html_out)


def build_writeup(idx, ch):
    slug = ch["writeup_slug"]
    cat = CATS[ch["category"]]
    md_text = open(os.path.join(ROOT, "writeups", slug, "writeup.md"), encoding="utf-8").read()
    body, toc = md_to_html(md_text, slug)

    solve_dir = os.path.join(ROOT, "solve", slug)
    scripts = sorted(f for f in os.listdir(solve_dir)) if os.path.isdir(solve_dir) else []
    file_links = []
    if scripts:
        main = "solve.py" if "solve.py" in scripts else scripts[0]
        file_links.append(
            f'<a class="file-link" href="{REPO}/blob/main/solve/{slug}/{main}" target="_blank" rel="noopener">{ICON["doc"]} {esc(main)}</a>'
        )
        others = [s for s in scripts if s != main]
        if others:
            file_links.append(
                f'<a class="file-link" href="{REPO}/tree/main/solve/{slug}" target="_blank" rel="noopener">{ICON["doc"]} {len(others)} helper script{"s" if len(others) != 1 else ""}</a>'
            )
    file_links.append(
        f'<a class="file-link" href="{REPO}/blob/main/writeups/{slug}/writeup.md" target="_blank" rel="noopener">{ICON["doc"]} markdown source</a>'
    )
    forum_title = f'[{cat["name"]}] {ch["name"]} - 0xZen'
    file_links.insert(
        0,
        f'<button class="file-link forum-title" type="button" data-copy="{esc(forum_title)}" title="Copy the forum post title">{ICON["copy"]} {esc(forum_title)}</button>',
    )

    older = WRITTEN[idx + 1] if idx + 1 < len(WRITTEN) else None
    newer = WRITTEN[idx - 1] if idx - 1 >= 0 else None
    nav_cards = []
    if older:
        nav_cards.append(
            f'<a class="next-card" href="/writeups/{older["writeup_slug"]}/">'
            f'<span class="next-dir">Older solve</span><span class="next-title">{esc(older["name"])}</span>'
            f'<span class="next-meta">{esc(CAT_LABEL[older["category"]])} · {older["points"]} pts</span></a>'
        )
    if newer:
        nav_cards.append(
            f'<a class="next-card is-next" href="/writeups/{newer["writeup_slug"]}/">'
            f'<span class="next-dir">Newer solve</span><span class="next-title">{esc(newer["name"])}</span>'
            f'<span class="next-meta">{esc(CAT_LABEL[newer["category"]])} · {newer["points"]} pts</span></a>'
        )

    title = f'{ch["name"]} · 0xV01D CTF 2026 write-ups'
    desc = f'{ch["hook"]} {cat["name"]}, {ch["points"]} pts at 0xV01D CTF 2026.'
    canonical = f"{SITE}/writeups/{slug}/"
    og = f"{SITE}/assets/og/{slug}.jpg"
    meta_bits = [cat["name"], f'{ch["points"]} pts']
    if ch.get("solves"):
        meta_bits.append(f'{ch["solves"]} solves')
    if ch.get("author"):
        meta_bits.append(ch["author"])
    meta_bits.append(fmt_short(ch["solved_at"]))
    if ch["name"] == "the loom":
        meta_bits.append("solved twice")
    out = head(title, desc, canonical, og, "page-writeup", "article", '<link rel="stylesheet" href="/assets/code.css?v=1">\n')
    out += topbar("")
    out += banner(" · ".join(esc(x) for x in meta_bits), esc(ch["name"]), esc(ch["hook"]), back=True)
    out += f"""<div class="wrap">
  <div class="wu-layout">
    {toc_html(toc)}
    <div>
      {toc_html(toc, mobile=True)}
      <article class="prose">
{body}
      </article>
      <div class="wu-files"><span class="wu-files-label">Solver and sources</span>{''.join(file_links)}</div>
      <nav class="wu-next" aria-label="More write-ups">{''.join(nav_cards)}</nav>
    </div>
  </div>
</div>
{footer()}
<dialog id="lightbox" class="lightbox" aria-label="Image viewer">
  <div class="lightbox-inner">
    <button class="lb-close" type="button" aria-label="Close image viewer">×</button>
    <img src="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==" alt="">
  </div>
</dialog>
</body>
</html>
"""
    d = os.path.join(ROOT, "writeups", slug)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="\n").write(out)


def build_extras():
    html_out = head("404 · 0xV01D CTF 2026 write-ups", "This page is not on the board.",
                    f"{SITE}/404.html", f"{SITE}/assets/og/home.jpg", "page-home")
    html_out += topbar("")
    html_out += banner("404", "Not on the board.", "This page does not exist. The write-ups are back on the main page.")
    html_out += f"""<div class="wrap">
  <section class="cta-band">
    <div class="cta-inner">
      <div><h2>Back to the write-ups.</h2><p>All {EV['solved']} solves are listed by category.</p></div>
      <div class="cta-actions"><a class="btn btn-primary" href="/">Back to the board {ICON['arrow-r']}</a></div>
    </div>
  </section>
</div>
{footer()}
</body>
</html>
"""
    open(os.path.join(ROOT, "404.html"), "w", encoding="utf-8", newline="\n").write(html_out)

    os.makedirs(os.path.join(ROOT, "writeups"), exist_ok=True)
    open(os.path.join(ROOT, "writeups", "index.html"), "w", encoding="utf-8", newline="\n").write(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta http-equiv="refresh" content="0; url=/#board">'
        '<link rel="canonical" href="/#board"><title>Write-ups · 0xV01D CTF 2026</title></head>'
        '<body><p><a href="/#board">All write-ups</a></p></body></html>\n'
    )

    urls = [(f"{SITE}/", "1.0")]
    for c in WRITTEN:
        urls.append((f"{SITE}/writeups/{c['writeup_slug']}/", "0.8"))
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, pri in urls:
        sm.append(f"  <url><loc>{loc}</loc><priority>{pri}</priority></url>")
    sm.append("</urlset>")
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8", newline="\n").write("\n".join(sm) + "\n")

    open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8", newline="\n").write(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n"
    )
    open(os.path.join(ROOT, "_headers"), "w", encoding="utf-8", newline="\n").write(
        "/*\n"
        "  X-Content-Type-Options: nosniff\n"
        "  X-Frame-Options: DENY\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
        "  Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'\n"
        "  Cache-Control: public, max-age=0, must-revalidate\n"
        "\n"
        "/assets/*\n"
        "  Cache-Control: public, max-age=86400\n"
    )

    fmt = HtmlFormatter(style="one-dark")
    css_lines = fmt.get_style_defs(".code-block").splitlines()
    kept = []
    for ln in css_lines:
        if not ln.startswith(".code-block"):
            continue
        if ln.startswith(".code-block {"):
            ln = ".code-block { background: #0e141b; color: #e8eef0 }"
        ln = ln.replace("#7F848E", "#93a4ad").replace("#5C6370", "#93a4ad")
        kept.append(ln)
    open(os.path.join(ROOT, "assets", "code.css"), "w", encoding="utf-8", newline="\n").write(
        "/* generated by scripts/build.py from pygments one-dark, scoped and contrast-tuned */\n" + "\n".join(kept) + "\n"
    )


def build_readme():
    rows = []
    for cat in DATA["categories"]:
        for c in [x for x in CHALLENGES if x["category"] == cat["slug"]]:
            if c["writeup"]:
                wu = f"[{c['name']}]({SITE}/writeups/{c['writeup_slug']}/)"
            else:
                wu = c["name"]
            pts = c["points"] if c["points"] is not None else "-"
            rows.append(f"| {cat['name']} | {wu} | {pts} | {'solved' if c['solved'] else 'not solved'} |")
    table = "\n".join(rows)
    md = f"""<p align="center">
  <img src="assets/mark.png" alt="0xV01D" width="96">
</p>

<h1 align="center">0xV01D CTF 2026 Write-ups</h1>

Solo entry at **0xV01D: The Final Exploit 2026 (Qualifiers)** as **zham** (team 0xZen).

**{EV['solved']} of {EV['total']} challenges solved, {EV['points']:,} points, 15th solo of {EV['solo_entries']:,} players, 66th in the international division, 83rd of {EV['teams_exact']:,} teams.**

Live site: **{SITE}** (source here, built with `scripts/build.py`).

![zham profile: 15th place, 4,116 points, 85 solves](assets/rank/profile.png)

![0xZen team page: 83rd place, 4,116 points, one member](assets/rank/team.png)

![international scoreboard: 0xZen 66th, 84 solves, 4,116 points](assets/rank/scoreboard.png)

| Rank | Points | Solved | Entry | Dates |
|---|---|---|---|---|
| 15th solo / 83rd team / 66th international | {EV['points']:,} | {EV['solved']} of {EV['total']} | Solo (0xZen) | {EV['dates']} |

The board API at the close reports 1,808 teams, 3,536 solo players and 20,758 solves. All {EV['scored']} scoring challenges paid 49 points at the close; the 85th solve is the 0-point feedback challenge, [rate the ctf]({SITE}/writeups/rate-the-ctf/).

Certificate **{EV['certificate']}** reads team rank #83, rank in team #01, 84/107 at issue.

## The receipt

Newest solve first, exactly as the profile's solve list printed it.

| Challenge | Category | Points | Solved at | Write-up |
|---|---|---|---|---|
""" + "\n".join(
        f"| {c['name']} | {CAT_LABEL[c['category']]} | {c['points']} | {fmt_receipt(c['solved_at'])} | [{c['writeup_slug']}]({SITE}/writeups/{c['writeup_slug']}/) |"
        for c in RECEIPT
    ) + f"""
| **Total** | | **{EV['points']:,}** | | **{EV['solved']} solves, {EV['writeups']} write-ups** |

## Every challenge on the board

All {EV['total']} challenges as the platform listed them.

| Category | Challenge | Points | Status |
|---|---|---|---|
{table}

## Layout

```
writeups/<slug>/    writeup.md and the figures for each challenge
solve/<slug>/       solver script for each challenge (where one was used)
data/               challenges.json (points, solves, timestamps, flags)
scripts/            build.py, make_art.py, deploy.py
assets/             built CSS, fonts, WebP images, OG cards, rank proof
```

Rebuild with `python scripts/build.py`; deploy with `python scripts/deploy.py` (Cloudflare Pages, project `0xv01d-ctf-2026-writeups`).

## Credits

Challenge names, points and solve counts belong to 0xV01D and its authors. The write-ups, solvers and figures are mine. MIT, see [LICENSE](LICENSE).
"""
    open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8", newline="\n").write(md)


def main():
    build_home()
    for i, ch in enumerate(WRITTEN):
        build_writeup(i, ch)
    build_extras()
    build_readme()
    print(f"built home + {len(WRITTEN)} write-ups")


if __name__ == "__main__":
    main()
