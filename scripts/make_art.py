#!/usr/bin/env python3
"""Generates the OG share cards and the mark in the 0xV01D theme.

Run from the repo root:

    python scripts/make_art.py

Outputs:
    assets/mark.png, assets/apple-touch-icon.png
    assets/og/home.jpg        1200x630 share card for the index
    assets/og/<slug>.jpg      1200x630 share card per write-up
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG = (14, 19, 24)
SURFACE = (20, 27, 34)
LINE = (34, 48, 58)
GREEN = (23, 160, 95)
BLUE = (59, 130, 246)
TEXT = (233, 241, 243)
MUTED = (145, 163, 173)
FONTS = os.path.join(ROOT, "scripts", ".fonts")


def font(name, size, weight=400):
    path = os.path.join(FONTS, f"{name}.ttf")
    f = ImageFont.truetype(path, size)
    try:
        axes = f.get_variation_axes()
        vals = []
        for a in axes:
            n = a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
            if n == "Weight":
                vals.append(weight)
            elif n == "Width":
                vals.append(100)
            else:
                vals.append(a["default"])
        f.set_variation_by_axes(vals)
    except Exception:
        pass
    return f


def wrap(draw, text, fnt, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_mark(size):
    """The 0xV01D flag mark, drawn from the platform favicon geometry."""
    s = size / 64.0
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=13 * s, fill=(11, 17, 20, 255))
    d.line([(17 * s, 12 * s), (17 * s, 52 * s)], fill=(172, 203, 208, 255), width=max(2, round(3 * s)))
    d.polygon(
        [(20 * s, 16 * s), (51 * s, 16 * s), (43 * s, 26 * s), (51 * s, 36 * s), (20 * s, 36 * s)],
        fill=(233, 242, 241, 255),
    )
    d.line([(22 * s, 45 * s), (52 * s, 45 * s)], fill=(82, 113, 122, 255), width=max(1, round(2 * s)))
    d.line([(22 * s, 51 * s), (43 * s, 51 * s)], fill=(82, 113, 122, 255), width=max(1, round(2 * s)))
    return img


def og_card(path, kicker, title, sub, stat, stat_label, foot_left, foot_right, accent=GREEN):
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # top bar
    d.rectangle([0, 0, W, 118], fill=SURFACE)
    d.line([0, 118, W, 118], fill=LINE, width=2)
    mark = draw_mark(56)
    img.paste(mark, (56, 31), mark)
    d.text((128, 32), "0xV01D", font=font("jbmono", 34, 800), fill=TEXT)
    d.text((130, 78), "THE FINAL EXPLOIT 2026", font=font("jbmono", 16, 500), fill=MUTED)
    d.text((W - 56, 50), "write-ups by zham", font=font("jbmono", 18, 500), fill=MUTED, anchor="ra")

    # kicker
    d.rectangle([64, 176, 84, 182], fill=accent)
    d.text((96, 166), kicker, font=font("jbmono", 19, 600), fill=accent)

    # stat block on the right
    f_stat = font("jbmono", 88, 800)
    sw = d.textlength(stat, font=f_stat)
    d.text((1136 - sw, 214), stat, font=f_stat, fill=accent)
    f_lab = font("jbmono", 16, 600)
    lw = d.textlength(stat_label.upper(), font=f_lab)
    d.text((1136 - lw, 318), stat_label.upper(), font=f_lab, fill=MUTED)

    # title
    f_title = font("jbmono", 56, 800)
    lines = wrap(d, title, f_title, 760)
    y = 228
    for ln in lines[:3]:
        d.text((64, y), ln, font=f_title, fill=TEXT)
        y += 64
    if sub:
        f_sub = font("schibsted", 24, 400)
        y += 12
        for ln in wrap(d, sub, f_sub, 760)[:3]:
            d.text((64, y), ln, font=f_sub, fill=MUTED)
            y += 34

    # footer
    d.line([64, 548, 1136, 548], fill=LINE, width=2)
    d.text((64, 568), foot_left, font=font("jbmono", 17, 600), fill=accent)
    tw = d.textlength(foot_right, font=font("jbmono", 16, 400))
    d.text((1136 - tw, 570), foot_right, font=font("jbmono", 16, 400), fill=MUTED)
    img.save(path, "JPEG", quality=90, optimize=True, progressive=True)


def main():
    data = json.load(open(os.path.join(ROOT, "data", "challenges.json"), encoding="utf-8"))
    cats = {c["slug"]: c for c in data["categories"]}
    ev = data["event"]
    out = os.path.join(ROOT, "assets", "og")
    os.makedirs(out, exist_ok=True)

    draw_mark(512).save(os.path.join(ROOT, "assets", "mark.png"))
    draw_mark(180).save(os.path.join(ROOT, "assets", "apple-touch-icon.png"))

    og_card(
        os.path.join(out, "home.jpg"),
        "0xV01D CTF 2026 · SOLO ENTRY",
        "The Final Exploit, written up.",
        f"{ev['solved']} of {ev['total']} solved, {ev['points']:,} points, 15th solo, 83rd of {ev['teams']} teams.",
        f"{ev['solved']}/{ev['total']}",
        "challenges solved",
        "zham · 0xZen · solo",
        "0xv01d-ctf-2026-writeups.pages.dev",
    )

    seen = set()
    for c in sorted([x for x in data["challenges"] if x["writeup"]], key=lambda x: x["solved_at"], reverse=True):
        slug = c["writeup_slug"]
        if slug in seen:
            continue
        seen.add(slug)
        cat = cats[c["category"]]["name"]
        kicker = f"{cat.upper()} · {c['points']} PTS"
        stat = f"{c['points']} pts"
        stat_label = f"{c['solves']} solves" if c.get("solves") else "solved"
        hook = (c.get("hook") or "").replace("`", "")
        og_card(
            os.path.join(out, f"{slug}.jpg"),
            kicker,
            c["name"],
            hook[:170],
            stat,
            stat_label,
            "zham · 0xZen · solo",
            "0xV01D CTF 2026",
        )
    print(f"wrote mark + {len(seen) + 1} OG cards")


if __name__ == "__main__":
    main()
