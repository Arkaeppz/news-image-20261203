#!/usr/bin/env python3
"""draw.py — the renderer that draws entry.png: Thursday 3 December 2026.

Build-time only (needs Pillow); the graded entrypoint is main.py, which
copies the PNG this script produces. Every string drawn here is data from
the day's reporting, checked against the analysis inventory; the layout
engine asserts that no headline, fact line or chip overflows its box in
the fonts actually loaded below (Liberation Sans, with DejaVu Sans only
for the rupee sign, which Liberation does not carry).

Layout, top to bottom: masthead naming the day, the Ukraine hero, two
co-leads (Kim in Beijing, the UN Lebanon report), a five-column region
grid of 41 cards, and a bottom band with the UTC timeline, the
date-check box and markets. 44 stories, 10 regions, 17 fields.
"""

import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANSB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
DEJA = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
DEJAB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

W = H = 1024
MX = 14
CW = W - 2 * MX

PAPER = (247, 243, 234)
CARD = (255, 255, 255)
BORDER = (213, 206, 193)
INK = (26, 26, 32)
MUT = (100, 97, 90)
RED = (166, 32, 28)
NAVY = (28, 52, 96)
TEAL = (14, 94, 84)
GOLD = (172, 118, 20)
PLUM = (98, 44, 94)
GREEN = (42, 100, 50)
BROWN = (128, 78, 32)
SLATE = (60, 72, 88)
SKY = (52, 66, 110)


def F(path, size):
    return ImageFont.truetype(path, size)


f_kick = F(SANSB, 12)
f_date = F(SANSB, 38)
f_stand = F(SANS, 13)
f_count = F(SANSB, 12)
f_hk = F(SANSB, 11)
f_hero = F(SANSB, 27)
f_chip = F(SANSB, 11)
f_body = F(SANS, 11)
f_src = F(SANS, 9)
f_co = F(SANSB, 15)
f_cofact = F(SANS, 11)
f_sect = F(SANSB, 11)
f_card = F(SANSB, 10)
f_fact = F(SANS, 10)
f_tl = F(SANS, 10)
f_tlb = F(SANSB, 10)
f_boxt = F(SANSB, 11)
f_box = F(SANS, 10)
f_foot = F(SANS, 9)

_DEJA_CACHE = {}


def _deja(size, bold):
    key = (size, bold)
    if key not in _DEJA_CACHE:
        _DEJA_CACHE[key] = F(DEJAB if bold else DEJA, size)
    return _DEJA_CACHE[key]


def tw(d, s, font, bold=False):
    """Width of s in font, with the rupee sign measured in DejaVu."""
    w = 0.0
    parts = s.split("₹")
    for i, part in enumerate(parts):
        if part:
            w += d.textlength(part, font=font)
        if i < len(parts) - 1:
            w += d.textlength("₹", font=_deja(font.size, bold))
    return w


def text(d, xy, s, font, fill, bold=False):
    """Draw s (rupee sign via DejaVu); return the x just past its end."""
    x, y = xy
    parts = s.split("₹")
    for i, part in enumerate(parts):
        if part:
            d.text((x, y), part, font=font, fill=fill)
            x += d.textlength(part, font=font)
        if i < len(parts) - 1:
            df = _deja(font.size, bold)
            d.text((x, y), "₹", font=df, fill=fill)
            x += d.textlength("₹", font=df)
    return x


def wrap(d, s, font, maxw, max_lines, bold=False):
    """Greedy word wrap; asserts the result fits max_lines lines."""
    lines, cur = [], ""
    for word in s.split():
        trial = word if not cur else cur + " " + word
        if tw(d, trial, font, bold) <= maxw:
            cur = trial
        else:
            assert cur, f"word too wide for {maxw}: {word!r}"
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    assert len(lines) <= max_lines, f"{s!r} needs {len(lines)} lines > {max_lines}"
    return lines


def fit(d, s, font, maxw, bold=False):
    """Assert s fits on one line of maxw in font."""
    assert tw(d, s, font, bold) <= maxw, f"one-liner too wide ({maxw}): {s!r}"


# ---------------------------------------------------------------- icons
# Each icon draws inside the box (x, y, s, s) in colour c, line width 2.


def i_drone(d, x, y, s, c):
    d.rectangle([x + s * 0.38, y + s * 0.4, x + s * 0.62, y + s * 0.6], outline=c, width=2)
    for cx, cy in [(0.16, 0.2), (0.84, 0.2), (0.16, 0.8), (0.84, 0.8)]:
        ex, ey = x + s * cx, y + s * cy
        d.line([x + s * 0.5, y + s * 0.5, ex, ey], fill=c, width=2)
        d.ellipse([ex - 4, ey - 2, ex + 4, ey + 2], outline=c, width=2)


def i_satellite(d, x, y, s, c):
    d.rectangle([x + s * 0.4, y + s * 0.38, x + s * 0.6, y + s * 0.62], outline=c, width=2)
    d.rectangle([x + s * 0.05, y + s * 0.3, x + s * 0.34, y + s * 0.7], outline=c, width=2)
    d.rectangle([x + s * 0.66, y + s * 0.3, x + s * 0.95, y + s * 0.7], outline=c, width=2)
    d.line([x + s * 0.5, y + s * 0.62, x + s * 0.5, y + s * 0.85], fill=c, width=2)


def i_shield(d, x, y, s, c):
    d.polygon([(x + s * 0.5, y + s * 0.05), (x + s * 0.88, y + s * 0.18), (x + s * 0.88, y + s * 0.5),
               (x + s * 0.5, y + s * 0.95), (x + s * 0.12, y + s * 0.5), (x + s * 0.12, y + s * 0.18)], outline=c, width=2)
    d.line([x + s * 0.32, y + s * 0.5, x + s * 0.46, y + s * 0.64, x + s * 0.7, y + s * 0.34], fill=c, width=2)


def i_plane(d, x, y, s, c):
    d.polygon([(x + s * 0.5, y + s * 0.04), (x + s * 0.58, y + s * 0.42), (x + s * 0.96, y + s * 0.66),
               (x + s * 0.96, y + s * 0.78), (x + s * 0.58, y + s * 0.66), (x + s * 0.56, y + s * 0.86),
               (x + s * 0.72, y + s * 0.96), (x + s * 0.5, y + s * 0.9), (x + s * 0.28, y + s * 0.96),
               (x + s * 0.44, y + s * 0.86), (x + s * 0.42, y + s * 0.66), (x + s * 0.04, y + s * 0.78),
               (x + s * 0.04, y + s * 0.66), (x + s * 0.42, y + s * 0.42)], fill=c)


def i_ship(d, x, y, s, c):
    d.polygon([(x + s * 0.06, y + s * 0.62), (x + s * 0.94, y + s * 0.62), (x + s * 0.82, y + s * 0.84),
               (x + s * 0.2, y + s * 0.84)], outline=c, width=2)
    d.rectangle([x + s * 0.3, y + s * 0.42, x + s * 0.52, y + s * 0.62], outline=c, width=2)
    d.rectangle([x + s * 0.56, y + s * 0.3, x + s * 0.74, y + s * 0.62], outline=c, width=2)


def i_eye(d, x, y, s, c):
    d.arc([x + s * 0.05, y + s * 0.22, x + s * 0.95, y + s * 0.78], 0, 360, fill=c, width=2)
    d.ellipse([x + s * 0.38, y + s * 0.36, x + s * 0.62, y + s * 0.64], outline=c, width=2)
    d.ellipse([x + s * 0.46, y + s * 0.44, x + s * 0.54, y + s * 0.56], fill=c)


def i_medal(d, x, y, s, c):
    d.polygon([(x + s * 0.32, y + s * 0.04), (x + s * 0.46, y + s * 0.04), (x + s * 0.5, y + s * 0.34),
               (x + s * 0.54, y + s * 0.04), (x + s * 0.68, y + s * 0.04), (x + s * 0.6, y + s * 0.4),
               (x + s * 0.4, y + s * 0.4)], outline=c, width=2)
    d.ellipse([x + s * 0.24, y + s * 0.4, x + s * 0.76, y + s * 0.94], outline=c, width=2)


def i_dome(d, x, y, s, c):
    d.arc([x + s * 0.22, y + s * 0.08, x + s * 0.78, y + s * 0.62], 180, 360, fill=c, width=2)
    d.line([x + s * 0.5, y + s * 0.02, x + s * 0.5, y + s * 0.14], fill=c, width=2)
    for fx in (0.2, 0.38, 0.56, 0.74):
        d.line([x + s * fx, y + s * 0.5, x + s * fx, y + s * 0.82], fill=c, width=2)
    d.line([x + s * 0.1, y + s * 0.86, x + s * 0.9, y + s * 0.86], fill=c, width=2)


def i_chip(d, x, y, s, c):
    d.rectangle([x + s * 0.26, y + s * 0.26, x + s * 0.74, y + s * 0.74], outline=c, width=2)
    d.rectangle([x + s * 0.42, y + s * 0.42, x + s * 0.58, y + s * 0.58], outline=c, width=2)
    for t in (0.34, 0.5, 0.66):
        d.line([x + s * t, y + s * 0.1, x + s * t, y + s * 0.26], fill=c, width=2)
        d.line([x + s * t, y + s * 0.74, x + s * t, y + s * 0.9], fill=c, width=2)
        d.line([x + s * 0.1, y + s * t, x + s * 0.26, y + s * t], fill=c, width=2)
        d.line([x + s * 0.74, y + s * t, x + s * 0.9, y + s * t], fill=c, width=2)


def i_people(d, x, y, s, c):
    d.ellipse([x + s * 0.14, y + s * 0.12, x + s * 0.4, y + s * 0.38], outline=c, width=2)
    d.arc([x + s * 0.06, y + s * 0.42, x + s * 0.48, y + s * 0.92], 180, 360, fill=c, width=2)
    d.ellipse([x + s * 0.58, y + s * 0.12, x + s * 0.84, y + s * 0.38], outline=c, width=2)
    d.arc([x + s * 0.5, y + s * 0.42, x + s * 0.92, y + s * 0.92], 180, 360, fill=c, width=2)


def i_village(d, x, y, s, c):
    for bx, bw, bh in [(0.06, 0.3, 0.34), (0.42, 0.26, 0.26), (0.72, 0.24, 0.3)]:
        d.polygon([(x + s * bx, y + s * 0.88), (x + s * bx, y + s * (0.88 - bh)),
                   (x + s * (bx + bw / 2), y + s * (0.88 - bh - 0.16)), (x + s * (bx + bw), y + s * (0.88 - bh)),
                   (x + s * (bx + bw), y + s * 0.88)], outline=c, width=2)
    d.line([x + s * 0.02, y + s * 0.9, x + s * 0.98, y + s * 0.9], fill=c, width=2)


def i_missile(d, x, y, s, c):
    d.polygon([(x + s * 0.62, y + s * 0.06), (x + s * 0.8, y + s * 0.14), (x + s * 0.44, y + s * 0.56),
               (x + s * 0.3, y + s * 0.42)], outline=c, width=2)
    d.polygon([(x + s * 0.3, y + s * 0.42), (x + s * 0.16, y + s * 0.62), (x + s * 0.36, y + s * 0.6)], outline=c, width=2)
    d.polygon([(x + s * 0.44, y + s * 0.56), (x + s * 0.62, y + s * 0.68), (x + s * 0.4, y + s * 0.76)], outline=c, width=2)
    d.polygon([(x + s * 0.28, y + s * 0.62), (x + s * 0.1, y + s * 0.9), (x + s * 0.38, y + s * 0.82)], fill=c)


def i_globe(d, x, y, s, c):
    d.ellipse([x + s * 0.08, y + s * 0.08, x + s * 0.92, y + s * 0.92], outline=c, width=2)
    d.ellipse([x + s * 0.32, y + s * 0.08, x + s * 0.68, y + s * 0.92], outline=c, width=2)
    d.line([x + s * 0.08, y + s * 0.5, x + s * 0.92, y + s * 0.5], fill=c, width=2)


def i_gavel(d, x, y, s, c):
    d.rectangle([x + s * 0.3, y + s * 0.1, x + s * 0.62, y + s * 0.3], outline=c, width=2)
    d.line([x + s * 0.46, y + s * 0.3, x + s * 0.78, y + s * 0.72], fill=c, width=3)
    d.line([x + s * 0.14, y + s * 0.86, x + s * 0.86, y + s * 0.86], fill=c, width=2)


def i_ballot(d, x, y, s, c):
    d.rectangle([x + s * 0.14, y + s * 0.48, x + s * 0.86, y + s * 0.9], outline=c, width=2)
    d.rectangle([x + s * 0.3, y + s * 0.06, x + s * 0.7, y + s * 0.52], outline=c, width=2)
    d.line([x + s * 0.3, y + s * 0.58, x + s * 0.7, y + s * 0.58], fill=c, width=3)


def i_chart_down(d, x, y, s, c):
    d.line([x + s * 0.1, y + s * 0.08, x + s * 0.1, y + s * 0.9, x + s * 0.94, y + s * 0.9], fill=c, width=2)
    d.line([x + s * 0.14, y + s * 0.24, x + s * 0.4, y + s * 0.42, x + s * 0.58, y + s * 0.34, x + s * 0.84, y + s * 0.66], fill=c, width=2)
    d.polygon([(x + s * 0.84, y + s * 0.52), (x + s * 0.86, y + s * 0.72), (x + s * 0.68, y + s * 0.64)], fill=c)


def i_chart_up(d, x, y, s, c):
    d.line([x + s * 0.1, y + s * 0.08, x + s * 0.1, y + s * 0.9, x + s * 0.94, y + s * 0.9], fill=c, width=2)
    d.line([x + s * 0.14, y + s * 0.72, x + s * 0.4, y + s * 0.54, x + s * 0.58, y + s * 0.62, x + s * 0.84, y + s * 0.3], fill=c, width=2)
    d.polygon([(x + s * 0.84, y + s * 0.16), (x + s * 0.86, y + s * 0.36), (x + s * 0.68, y + s * 0.32)], fill=c)


def i_leaf(d, x, y, s, c):
    d.polygon([(x + s * 0.2, y + s * 0.8), (x + s * 0.24, y + s * 0.34), (x + s * 0.52, y + s * 0.14),
               (x + s * 0.86, y + s * 0.18), (x + s * 0.8, y + s * 0.52), (x + s * 0.52, y + s * 0.76)], outline=c, width=2)
    d.line([x + s * 0.24, y + s * 0.8, x + s * 0.72, y + s * 0.28], fill=c, width=2)


def i_ingot(d, x, y, s, c):
    d.polygon([(x + s * 0.32, y + s * 0.16), (x + s * 0.68, y + s * 0.16), (x + s * 0.78, y + s * 0.38),
               (x + s * 0.22, y + s * 0.38)], outline=c, width=2)
    d.polygon([(x + s * 0.18, y + s * 0.44), (x + s * 0.46, y + s * 0.44), (x + s * 0.56, y + s * 0.66),
               (x + s * 0.08, y + s * 0.66)], outline=c, width=2)
    d.polygon([(x + s * 0.54, y + s * 0.44), (x + s * 0.82, y + s * 0.44), (x + s * 0.92, y + s * 0.66),
               (x + s * 0.44, y + s * 0.66)], outline=c, width=2)
    d.line([x + s * 0.04, y + s * 0.82, x + s * 0.96, y + s * 0.82], fill=c, width=2)


def i_factory(d, x, y, s, c):
    d.rectangle([x + s * 0.08, y + s * 0.48, x + s * 0.92, y + s * 0.88], outline=c, width=2)
    d.rectangle([x + s * 0.66, y + s * 0.18, x + s * 0.8, y + s * 0.48], outline=c, width=2)
    d.ellipse([x + s * 0.6, y + s * 0.04, x + s * 0.76, y + s * 0.18], outline=c, width=2)
    d.ellipse([x + s * 0.76, y + s * 0.02, x + s * 0.9, y + s * 0.14], outline=c, width=2)


def i_sun(d, x, y, s, c):
    d.ellipse([x + s * 0.3, y + s * 0.3, x + s * 0.7, y + s * 0.7], outline=c, width=2)
    for a in range(0, 360, 45):
        import math

        cx, cy = x + s * 0.5, y + s * 0.5
        d.line([cx + s * 0.28 * math.cos(math.radians(a)), cy + s * 0.28 * math.sin(math.radians(a)),
                cx + s * 0.44 * math.cos(math.radians(a)), cy + s * 0.44 * math.sin(math.radians(a))], fill=c, width=2)


def i_wolf(d, x, y, s, c):
    d.polygon([(x + s * 0.2, y + s * 0.08), (x + s * 0.36, y + s * 0.3), (x + s * 0.62, y + s * 0.3),
               (x + s * 0.78, y + s * 0.08), (x + s * 0.84, y + s * 0.44), (x + s * 0.66, y + s * 0.72),
               (x + s * 0.6, y + s * 0.94), (x + s * 0.4, y + s * 0.94), (x + s * 0.34, y + s * 0.72),
               (x + s * 0.16, y + s * 0.44)], fill=c)
    d.ellipse([x + s * 0.32, y + s * 0.46, x + s * 0.42, y + s * 0.56], fill=(255, 255, 255))
    d.ellipse([x + s * 0.58, y + s * 0.46, x + s * 0.68, y + s * 0.56], fill=(255, 255, 255))


def i_shirt(d, x, y, s, c):
    d.polygon([(x + s * 0.34, y + s * 0.1), (x + s * 0.12, y + s * 0.24), (x + s * 0.24, y + s * 0.46),
               (x + s * 0.32, y + s * 0.4), (x + s * 0.32, y + s * 0.9), (x + s * 0.68, y + s * 0.9),
               (x + s * 0.68, y + s * 0.4), (x + s * 0.76, y + s * 0.46), (x + s * 0.88, y + s * 0.24),
               (x + s * 0.66, y + s * 0.1), (x + s * 0.5, y + s * 0.2)], outline=c, width=2)


def i_cricket(d, x, y, s, c):
    d.ellipse([x + s * 0.3, y + s * 0.16, x + s * 0.78, y + s * 0.66], outline=c, width=2)
    d.arc([x + s * 0.38, y + s * 0.16, x + s * 0.7, y + s * 0.66], 270, 90, fill=c, width=2)
    d.rectangle([x + s * 0.14, y + s * 0.6, x + s * 0.26, y + s * 0.94], outline=c, width=2)


def i_football(d, x, y, s, c):
    d.ellipse([x + s * 0.1, y + s * 0.1, x + s * 0.9, y + s * 0.9], outline=c, width=2)
    d.polygon([(x + s * 0.5, y + s * 0.34), (x + s * 0.66, y + s * 0.46), (x + s * 0.6, y + s * 0.64),
               (x + s * 0.4, y + s * 0.64), (x + s * 0.34, y + s * 0.46)], fill=c)


def i_shuttle(d, x, y, s, c):
    d.polygon([(x + s * 0.34, y + s * 0.56), (x + s * 0.66, y + s * 0.56), (x + s * 0.6, y + s * 0.88),
               (x + s * 0.4, y + s * 0.88)], outline=c, width=2)
    for fx in (0.2, 0.38, 0.56, 0.74):
        d.line([x + s * fx, y + s * 0.08, x + s * (0.34 + (fx - 0.2) * 0.55), y + s * 0.56], fill=c, width=2)
    d.line([x + s * 0.14, y + s * 0.12, x + s * 0.86, y + s * 0.12], fill=c, width=2)


ICONS = {
    "drone": i_drone, "satellite": i_satellite, "shield": i_shield, "plane": i_plane,
    "ship": i_ship, "eye": i_eye, "medal": i_medal, "dome": i_dome, "chip": i_chip,
    "people": i_people, "village": i_village, "missile": i_missile, "globe": i_globe,
    "gavel": i_gavel, "ballot": i_ballot, "chart_down": i_chart_down, "chart_up": i_chart_up,
    "leaf": i_leaf, "ingot": i_ingot, "factory": i_factory, "sun": i_sun, "wolf": i_wolf,
    "shirt": i_shirt, "cricket": i_cricket, "football": i_football, "shuttle": i_shuttle,
}


# ---------------------------------------------------------------- scenes


def hero_scene(x, y, w, h):
    """Kyiv at dusk: opera dome, an embassy block, jet drones, searchlights."""
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for i in range(h):
        t = i / h
        top = (26, 34, 70)
        mid = (122, 74, 84)
        bot = (214, 122, 62)
        if t < 0.72:
            k = t / 0.72
            col = tuple(int(top[j] + (mid[j] - top[j]) * k) for j in range(3))
        else:
            k = (t - 0.72) / 0.28
            col = tuple(int(mid[j] + (bot[j] - mid[j]) * k) for j in range(3))
        d.line([(0, i), (w, i)], fill=col)
    sil = (14, 16, 30)
    gy = h - 26
    # skyline blocks
    for bx, bw, bh in [(0, 52, 60), (58, 34, 84), (300, 44, 66), (352, 60, 96), (416, 30, 54)]:
        d.rectangle([bx, gy - bh, bx + bw, gy], fill=sil)
    # National Opera: wide block, dome, columns
    ox, ow = 108, 118
    d.rectangle([ox, gy - 58, ox + ow, gy], fill=sil)
    d.pieslice([ox + 24, gy - 108, ox + ow - 24, gy - 38], 180, 360, fill=sil)
    d.line([ox + ow / 2, gy - 106, ox + ow / 2, gy - 118], fill=sil, width=3)
    for cx in range(ox + 12, ox + ow - 6, 18):
        d.line([cx, gy - 44, cx, gy - 6], fill=(214, 122, 62), width=2)
    # embassy block with a German flag
    ex, ew = 238, 56
    d.rectangle([ex, gy - 74, ex + ew, gy], fill=sil)
    d.rectangle([ex + ew - 20, gy - 68, ex + ew - 4, gy - 58], fill=(10, 10, 10))
    d.rectangle([ex + ew - 20, gy - 64, ex + ew - 4, gy - 61], fill=(196, 30, 30))
    d.rectangle([ex + ew - 20, gy - 61, ex + ew - 4, gy - 58], fill=(232, 184, 32))
    d.rectangle([0, gy, w, h], fill=(10, 11, 18))
    # jet drones (dark wedges with rotor ticks and a red eye)
    for dx, dy, s in [(70, 34, 30), (196, 22, 22), (330, 44, 26)]:
        d.polygon([(dx, dy + s * 0.5), (dx + s * 0.4, dy + s * 0.2), (dx + s, dy + s * 0.42),
                   (dx + s * 0.55, dy + s * 0.62), (dx + s * 0.72, dy + s), (dx + s * 0.3, dy + s * 0.78)], fill=(8, 8, 14))
        d.ellipse([dx + s * 0.44, dy + s * 0.4, dx + s * 0.56, dy + s * 0.52], fill=(230, 60, 40))
    # searchlight beams + a strike glow, on an alpha overlay
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for bx, tx in [(40, 190), (392, 262)]:
        od.polygon([(bx, gy), (bx + 7, gy), (tx + 8, 6), (tx - 8, 6)], fill=(255, 240, 200, 20))
    od.ellipse([ex + 10, gy - 60, ex + 40, gy - 32], fill=(255, 150, 50, 75))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    return img


def kim_scene(x, y, w, h):
    """Beijing: a colonnaded hall behind an armoured train."""
    img = Image.new("RGB", (w, h), (196, 205, 224))
    d = ImageDraw.Draw(img)
    d.rectangle([0, h - 10, w, h], fill=(70, 76, 92))
    # Great Hall, right of the train: roof, entablature, columns
    hx, hw = w * 0.65, w * 0.32
    d.polygon([(hx - 8, 12), (hx + hw + 8, 12), (hx + hw - 6, 4), (hx + 6, 4)], fill=(120, 44, 40))
    d.rectangle([hx, 12, hx + hw, 18], fill=(120, 44, 40))
    for i in range(5):
        cx = hx + 8 + i * (hw - 16) / 4
        d.rectangle([cx - 2, 18, cx + 2, h - 10], fill=(238, 234, 224))
    # armoured train
    ty = h - 30
    d.rectangle([6, ty, w * 0.60, ty + 18], fill=(38, 54, 44))
    d.rectangle([6, ty, w * 0.60, ty + 5], fill=(24, 34, 28))
    for i in range(6):
        wx = 16 + i * 34
        d.rectangle([wx, ty + 7, wx + 20, ty + 13], fill=(214, 224, 200))
    for i in range(5):
        wx = 22 + i * 44
        d.ellipse([wx, ty + 16, wx + 9, ty + 25], fill=(16, 16, 16))
    return img


def un_scene(x, y, w, h):
    """Geneva report over a razed-village strip."""
    img = Image.new("RGB", (w, h), (214, 208, 192))
    d = ImageDraw.Draw(img)
    # report document
    d.rectangle([10, 4, 66, h - 6], fill=(250, 249, 245), outline=(90, 90, 90))
    d.rectangle([10, 4, 66, 13], fill=(46, 84, 150))
    for i in range(4):
        ly = 19 + i * 6
        d.line([15, ly, 61 - (i % 2) * 12, ly], fill=(120, 120, 120), width=2)
    # broken houses
    gy = h - 8
    for bx, bw, bh, broken in [(92, 54, 24, False), (158, 46, 18, True), (216, 58, 26, False),
                               (288, 44, 16, True), (344, 56, 22, False), (412, 48, 18, True)]:
        if broken:
            d.line([bx, gy, bx, gy - bh * 0.5], fill=(70, 62, 54), width=3)
            d.line([bx, gy - bh * 0.5, bx + bw * 0.5, gy - bh], fill=(70, 62, 54), width=3)
            d.line([bx + bw, gy, bx + bw, gy - bh * 0.4], fill=(70, 62, 54), width=3)
            d.line([bx + bw * 0.5, gy - bh, bx + bw, gy - bh * 0.4], fill=(70, 62, 54), width=3)
        else:
            d.rectangle([bx, gy - bh, bx + bw, gy], outline=(70, 62, 54), width=3)
            d.polygon([(bx - 3, gy - bh), (bx + bw / 2, gy - bh - 9), (bx + bw + 3, gy - bh)], outline=(70, 62, 54), width=3)
    for rx in range(96, w - 8, 26):
        d.ellipse([rx, gy - 3, rx + 5, gy], fill=(96, 88, 78))
    return img


# ---------------------------------------------------------------- the cards
# (icon, headline, fact, source) — fact and source are drawn on one line,
# the source in muted grey after a middle dot.

EUROPE = (("EUROPE", NAVY), [
    ("drone", "RUSSIAN STRIKE KILLS 6 AT KHARKIV BUS STATION", "34 hurt at central station", "Reuters"),
    ("satellite", "GERMANY PLANS €6.7BN SPACE-DEFENCE PACKAGE", "Bill goes to parliament", "Reuters"),
    ("shield", "BERLIN ADDS €33M DEFENCE SUPPLIES FOR UKRAINE", "Pledged via NATO", "News reports"),
    ("plane", "ZELENSKYY, SWEDEN SET GRIPEN JET PRIORITIES", "Jets for Ukraine talks", "News reports"),
    ("ship", "RUSSIA SUMMONS ALBANIAN AND LIBYAN ENVOYS", "Benghazi vessel claims", "Reuters"),
    ("eye", "TUSK: PREDECESSORS SPIED ON ME VIA PEGASUS", "His phone was tapped", "News reports"),
    ("medal", "NOBEL PEACE CHIEF WILL NOT SERVE A NEW TERM", "Days before the ceremony", "Reuters"),
    ("dome", "KYIV OPERA SUSPENDS SHOWS AFTER DRONE STRIKE", "Bassist Melnyk, 80, dead", "Kyiv Post"),
])

EAST_ASIA = (("EAST ASIA", RED), [
    ("satellite", "PENTAGON: CHINA TESTED A SPACE WEAPON IN ORBIT", "October test, low orbit", "Reuters"),
    ("chip", "DUTCH PM: US CHIP-EXPORT LIMITS 'VERY UNWISE'", "Curbs on China sales", "News reports"),
])

MIDDLE_EAST = (("MIDDLE EAST", TEAL), [
    ("people", "HEZBOLLAH BACKERS PROTEST, BEIRUT 2ND NIGHT", "Explosives case protest", "Reuters"),
    ("village", "ISRAEL DEMOLISHES SIX SETTLER OUTPOSTS", "Rare West Bank crackdown", "Reuters"),
    ("missile", "ARROW-4 INTERCEPTOR PASSES FIRST TEST FLIGHT", "Israel's missile shield", "News reports"),
    ("globe", "TRUMP CLEARS SYRIA FOR US MILITARY ASSISTANCE", "Latest normalisation", "Reuters"),
    ("gavel", "EX-ASSAD ADVISER EXTRADITED TO FRANCE", "2013 sarin case", "News reports"),
    ("globe", "UAE PULLS OUT OF SUDAN PEACE GROUP", "War efforts falter", "Reuters"),
    ("people", "REPORT: EISENKOT NEAR AN ISRAELI COALITION", "Netanyahu targeted", "News reports"),
])

SOUTH_ASIA = (("SOUTH ASIA", GOLD), [
    ("ballot", "LOK SABHA PASSES WOMEN'S QUOTA, DELIMITATION", "363 votes, seats→850", "Indian media"),
    ("chart_down", "SENSEX FALLS 852 POINTS TO 83,630", "Nifty at 25,670", "Indian media"),
    ("plane", "TATA SONS PUTS ₹11,500 CRORE INTO AIR INDIA", "After ₹22,238 cr loss", "Indian media"),
    ("leaf", "KASHMIR PROTESTS INDIA'S GLACIAL-LAKE ROAD", "Himalayan lake rally", "News reports"),
])

SOUTHEAST_ASIA = (("SOUTHEAST ASIA", GREEN), [
    ("ballot", "MPR CHAIR NAMES TWO INDONESIA VP CANDIDATES", "Amran Sulaiman, Sugiono", "Kompas"),
    ("people", "FOUR MIGRANT RESIDENTS KILLED IN NDUGA, PAPUA", "Prabowo responds", "CNN Indonesia"),
    ("gavel", "KPK ARRESTS THREE IN TELKOM GROUP CASE", "Fictitious procurement", "Antara"),
    ("ingot", "INDONESIA LAUNCHES BULLION ASSOCIATION", "To build gold ecosystem", "Antara"),
    ("chart_up", "INDONESIA CPO EXPORTS UP 13.59%, SURPLUS HOLDS", "Trade surplus continues", "Tajuk"),
    ("factory", "DANANTARA CEO RESIGNS FROM INVESTMENT FUND", "Fund chief steps down", "News reports"),
])

NORTH_AMERICA = (("NORTH AMERICA", SLATE), [
    ("chip", "NVIDIA'S HUANG GRILLED ON CAPITOL HILL", "AI chips to China probed", "Reuters"),
    ("gavel", "JUDGE APPROVES EPSTEIN ESTATE'S $35M SETTLEMENT", "Deal with accusers", "Reuters"),
])

AFRICA = (("AFRICA", BROWN), [
    ("ingot", "DR CONGO HALTS COBALT EXPORTS TO LIFT PRICES", "Top cobalt producer", "News reports"),
    ("ingot", "AFRICAN NATIONS SEEK A STAKE IN DE BEERS", "Diamond wealth bid", "News reports"),
    ("ship", "SENEGAL ASKS TIKTOK TO PULL MIGRANT-BOAT POSTS", "Deaths at sea surge", "Reuters"),
    ("people", "UGANDA MOURNS SINGER CHAMELEONE, DEAD AT 47", "Before farewell show", "News reports"),
])

OCEANIA = (("OCEANIA", TEAL), [
    ("sun", "EXTREME HEATWAVE GRIPS EASTERN AUSTRALIA", "Sydney 35°C, west 40°C+", "BOM"),
])

SCIENCE = (("SCIENCE & SPACE", PLUM), [
    ("globe", "EUROPA CLIPPER SWINGS BY EARTH AT 20:14 UTC", "3,200 km up; Jupiter 2030", "NASA"),
    ("wolf", "DIRE-WOLF PACK GROWS TO FIVE AT COLOSSAL", "New pups Baer, Ghost", "Colossal"),
])

SPORT = (("SPORT & CULTURE", GREEN), [
    ("shirt", "PERSIB BEAT VIETTEL, END ACL TWO GROUP PERFECT", "100% group win record", "Tajuk"),
    ("cricket", "RAHUL NAMED PLAYER OF SERIES AS TEST DRAWN", "India–NZ 2nd Test", "Indian media"),
    ("football", "HAALAND'S RECORD TREBLE AS CITY BEAT LEEDS", "Premier League", "Sports desks"),
    ("football", "NEWCASTLE BEAT MAN UTD, POCHETTINO'S 3RD LOSS", "Premier League", "Sports desks"),
    ("shuttle", "CHEAH URGES JOINT REJECT OF THOMAS CUP FORMAT", "Thomas Cup format row", "News reports"),
])

COLUMNS = [
    [EUROPE],
    [MIDDLE_EAST, OCEANIA],
    [SOUTHEAST_ASIA, NORTH_AMERICA],
    [SOUTH_ASIA, AFRICA],
    [SPORT, SCIENCE, EAST_ASIA],
]


# ---------------------------------------------------------------- layout


def draw_card(d, x, y, w, card, accent):
    icon, headline, fact, source = card
    h = 44
    total = tw(d, fact, f_fact) + tw(d, " · ", f_fact) + tw(d, source, f_fact)
    assert total <= w - 14, f"fact line too wide: {fact!r} / {source!r}"
    d.rectangle([x, y, x + w, y + h], fill=CARD, outline=BORDER)
    d.rectangle([x, y, x + 3, y + h], fill=accent)
    ICONS[icon](d, x + 7, y + 9, 24, accent)
    ly = y + 4
    for ln in wrap(d, headline, f_card, w - 42, 2, bold=True):
        text(d, (x + 37, ly), ln, f_card, INK, bold=True)
        ly += 12
    fx = text(d, (x + 8, y + 31), fact, f_fact, INK)
    fx = text(d, (fx, y + 31), " · ", f_fact, MUT)
    text(d, (fx, y + 31), source, f_fact, MUT)


def compose():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # --- masthead ------------------------------------------------------
    text(d, (MX, 8), "THE WORLD IN ONE DAY — A DRAWN FRONT PAGE", f_kick, RED, bold=True)
    r = "ALL EVENTS OF ONE DAY · ANY TIME ZONE"
    fit(d, r, f_kick, 420, bold=True)
    text(d, (W - MX - tw(d, r, f_kick, True), 8), r, f_kick, MUT, bold=True)
    text(d, (MX, 24), "THURSDAY 3 DECEMBER 2026", f_date, INK, bold=True)
    i_globe(d, W - MX - 54, 18, 54, NAVY)
    stand = ("Russia's jet-drone wave kills at least 24 across Ukraine · Kim ends historic "
             "Beijing visit · UN finds war crimes in Lebanon · Clipper swings by Earth")
    fit(d, stand, f_stand, CW)
    text(d, (MX, 68), stand, f_stand, MUT)
    d.rectangle([MX, 88, MX + CW, 110], fill=INK)
    band = ("44 STORIES · 10 REGIONS · 17 FIELDS · EVERY EVENT OF THURSDAY 3 DECEMBER 2026, "
            "AS REPORTED THAT DAY IN SOME TIME ZONE")
    fit(d, band, f_count, CW - 16, bold=True)
    text(d, (MX + 8, 93), band, f_count, (255, 255, 255), bold=True)

    # --- hero ----------------------------------------------------------
    hy = 116
    d.rectangle([MX, hy, MX + CW, hy + 196], fill=CARD, outline=BORDER)
    img.paste(hero_scene(0, 0, 428, 194), (MX + 1, hy + 1))
    tx = MX + 444
    text(d, (tx, hy + 10), "THE DAY'S LEAD — UKRAINE AT WAR", f_hk, RED, bold=True)
    ly = hy + 28
    for ln in wrap(d, "RUSSIA'S JET-DRONE WAVE KILLS AT LEAST 24 ACROSS UKRAINE", f_hero, 552, 2, bold=True):
        text(d, (tx, ly), ln, f_hero, INK, bold=True)
        ly += 31
    chips = ["10 DEAD IN KYIV", "6 AT KHARKIV BUS STATION",
             "GERMAN EMBASSY + NATIONAL OPERA HIT", "~35 GERAN-5 JET DRONES"]
    cx, cy = tx, ly + 4
    for chip in chips:
        wch = tw(d, chip, f_chip, True) + 16
        if cx + wch > MX + CW - 8:
            cx, cy = tx, cy + 26
        d.rectangle([cx, cy, cx + wch, cy + 20], fill=(250, 234, 220), outline=RED)
        text(d, (cx + 8, cy + 4), chip, f_chip, RED, bold=True)
        cx += wch + 8
    body = ("A daytime wave across 14 regions. Kyiv's toll rose from 8 to 10 as rescuers "
            "worked; Interior Minister Vyhivskyi confirmed at least 24 dead nationwide. "
            "The National Opera suspended performances.")
    by = cy + 30
    for ln in wrap(d, body, f_body, 552, 2):
        text(d, (tx, by), ln, f_body, INK)
        by += 14
    text(d, (tx, by + 3), "Ukraine Interior Ministry · Reuters · Kyiv Post", f_src, MUT)
    assert by + 14 <= hy + 196

    # --- co-leads --------------------------------------------------------
    cy0 = 318
    leads = [
        (kim_scene, "KIM ENDS FIRST CHINA STATE VISIT SINCE 1982",
         ["Ties with China his 'first strategic task' — KCNA readout",
          "Joint defence of sovereignty pledged · home via Tianjin, expected"],
         "KCNA · Xinhua"),
        (un_scene, "UN: WAR CRIMES IN LEBANON BY BOTH SIDES",
         ["3,798 killed in Lebanon in the report window (Mar–Jun)",
          "60 villages and 23,000 homes destroyed · Hezbollah cited too"],
         "OHCHR report · Volker Türk"),
    ]
    for i, (fn, head, facts, src) in enumerate(leads):
        x = MX + i * 501
        w = 495
        d.rectangle([x, cy0, x + w, cy0 + 106], fill=CARD, outline=BORDER)
        img.paste(fn(0, 0, w - 2, 38), (x + 1, cy0 + 1))
        fit(d, head, f_co, w - 16, bold=True)
        text(d, (x + 8, cy0 + 44), head, f_co, INK, bold=True)
        fy = cy0 + 66
        for fline in facts:
            fit(d, fline, f_cofact, w - 16)
            text(d, (x + 8, fy), fline, f_cofact, INK)
            fy += 14
        text(d, (x + 8, fy + 1), src, f_src, MUT)

    # --- region grid -----------------------------------------------------
    gy0 = 430
    col_w = 196
    for ci, sections in enumerate(COLUMNS):
        x = MX + ci * (col_w + 4)
        y = gy0
        for (title, accent), cards in sections:
            d.rectangle([x, y, x + col_w, y + 18], fill=accent)
            text(d, (x + 6, y + 3), title, f_sect, (255, 255, 255), bold=True)
            y += 20
            for card in cards:
                draw_card(d, x, y, col_w, card, accent)
                y += 46
            y += 2
        assert y <= 912, f"grid column {ci} overflows: ends {y}"

    # --- bottom band -----------------------------------------------------
    by0 = 912
    d.rectangle([MX, by0, 500, by0 + 84], fill=CARD, outline=BORDER)
    text(d, (MX + 8, by0 + 6), "THE DAY IN UTC — FIVE MOMENTS", f_boxt, NAVY, bold=True)
    timeline = [
        ("23:17 · 2 DEC", "Interior Ministry toll of 24 printed — already 3 Dec, UTC+1 to +14"),
        ("01:00", "KCNA publishes the Kim–Xi readout: ties are the 'first strategic task'"),
        ("04:00", "Sydney's heat peaks: 35°C in the city, 40°C+ in western suburbs"),
        ("10:00", "Sensex closes down 852 at 83,630 — a second straight down day"),
        ("20:14", "Europa Clipper's closest approach to Earth, 3,200 km up (NASA)"),
    ]
    ty = by0 + 24
    for t, s in timeline:
        assert tw(d, t + "  ", f_tlb, True) + tw(d, s, f_tl) <= 472, f"timeline too wide: {s!r}"
        x2 = text(d, (MX + 8, ty), t + "  ", f_tlb, RED, bold=True)
        text(d, (x2, ty), s, f_tl, INK)
        ty += 12

    dx = 506
    d.rectangle([dx, by0, 800, by0 + 84], fill=(252, 244, 224), outline=GOLD)
    text(d, (dx + 8, by0 + 6), "DATE-CHECK — ONLY 3 DECEMBER HERE", f_boxt, BROWN, bold=True)
    datecheck = [
        "NOT THIS DAY: BUFFETT DIED 1 DEC, AGED 96",
        "MICHAEL CAINE DIED 1 DEC, AGED 93",
        "GAIA DR4 WAS UNVEILED 2 DEC",
        "THE MIAMI G20 OPENS 14 DEC — NOT YET",
    ]
    ty = by0 + 24
    for s in datecheck:
        fit(d, s, f_box, 280)
        text(d, (dx + 8, ty), s, f_box, INK)
        ty += 13

    mx2 = 806
    d.rectangle([mx2, by0, 1010, by0 + 84], fill=CARD, outline=BORDER)
    text(d, (mx2 + 8, by0 + 6), "MARKETS & METALS", f_boxt, GOLD, bold=True)
    markets = ["SENSEX 83,630 ▼ 852", "NIFTY 25,670 ▼",
               "COBALT: DR CONGO HALTS EXPORTS", "AIR INDIA: TATA ADDS ₹11,500 CR"]
    ty = by0 + 24
    for s in markets:
        fit(d, s, f_box, 190)
        text(d, (mx2 + 8, ty), s, f_box, INK)
        ty += 13

    # --- footer ----------------------------------------------------------
    foot = ("SOURCES: REUTERS · AP · OHCHR · NASA · BOM (AUSTRALIA) · KCNA · XINHUA · "
            "KYIV POST · KOMPAS · ANTARA — FIGURES AS REPORTED BY THE SOURCE NAMED ON EACH CARD")
    fit(d, foot, f_foot, CW)
    text(d, (MX + (CW - tw(d, foot, f_foot)) / 2, 1002), foot, f_foot, MUT)
    return img


def main():
    img = compose()
    out = os.path.join(HERE, "entry.png")
    img.save(out, optimize=True)
    size = os.path.getsize(out)
    if size > 400_000:
        img.quantize(colors=256).save(out, optimize=True)
        size = os.path.getsize(out)
    assert img.size == (1024, 1024)
    assert size <= 1_048_576, f"entry.png too big: {size}"
    print(f"entry.png: {img.size[0]}x{img.size[1]}, {size:,} bytes")


if __name__ == "__main__":
    main()
