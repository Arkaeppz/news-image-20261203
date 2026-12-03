#!/usr/bin/env python3
"""draw.py — the renderer that draws entry.png: Thursday 3 December 2026.

Build-time only (needs Pillow); the graded entrypoint is main.py, which
copies the PNG this script produces. Every string drawn here is data from
the day's reporting, checked against the analysis inventory; the layout
engine asserts that no headline, fact line or chip overflows its box in
the fonts actually loaded below (Liberation Sans, with DejaVu Sans only
for the rupee sign, which Liberation does not carry).

v2 layout, top to bottom: masthead naming the day; a hero TRIPTYCH
(Ukraine toll / Mauritania boat / Kim heads home) with status badges;
a BY THE NUMBERS ribbon; nine more drawn stories with scenes, status
badges and why-lines; a numbered ALSO list carrying the rest of the day
beside a pin map ("WHERE IT HAPPENED", pins 1-12 match the drawn
stories); and a bottom band with the UTC timeline and the date-check
box. Story, region and field counts are computed from the story data
below and printed from those same numbers, so the masthead, the lists
and the footer cannot disagree.
"""

import math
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


def F(path, size):
    return ImageFont.truetype(path, size)


f_kick = F(SANSB, 12)
f_date = F(SANSB, 38)
f_stand = F(SANS, 13)
f_count = F(SANSB, 12)
f_kick2 = F(SANSB, 10)
f_tri = F(SANSB, 16)
f_fig = F(SANSB, 12)
f_body = F(SANS, 10)
f_why = F(SANS, 9)
f_badge = F(SANSB, 8)
f_sect = F(SANSB, 11)
f_drawn = F(SANSB, 13)
f_fact = F(SANS, 10)
f_num = F(SANSB, 15)
f_numlab = F(SANS, 8)
f_also = F(SANSB, 9)
f_also_f = F(SANS, 9)
f_map = F(SANSB, 9)
f_mapt = F(SANSB, 11)
f_pin = F(SANSB, 8)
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


BADGE_COL = {"OFFICIAL": NAVY, "CONFIRMED": TEAL, "REPORTED": GOLD, "CLAIM": RED}


def badge(d, x, y, label):
    """Status chip, top-left aligned at (x, y); returns its width."""
    w = tw(d, label, f_badge, True) + 10
    d.rectangle([x, y, x + w, y + 13], fill=BADGE_COL[label])
    text(d, (x + 5, y + 2), label, f_badge, (255, 255, 255), bold=True)
    return w


def num_disc(d, cx, cy, n):
    """Red disc with the story number, centred at (cx, cy)."""
    d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=RED, outline=(255, 255, 255), width=2)
    s = str(n)
    w = tw(d, s, f_pin, True)
    text(d, (cx - w / 2, cy - 5), s, f_pin, (255, 255, 255), bold=True)


# ---------------------------------------------------------------- scenes
# Every scene draws into its own (w, h) image with fractional coordinates,
# so it can be pasted at any card size. Bold shapes, high contrast: the
# scenes have to read as pictures at 300 px, not as decoration.


def kyiv_scene(w, h):
    """Kyiv at dusk, brighter than v1: opera dome, embassy, drones, beams."""
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for i in range(h):
        t = i / h
        top = (58, 70, 122)
        mid = (168, 106, 104)
        bot = (238, 164, 92)
        if t < 0.7:
            k = t / 0.7
            col = tuple(int(top[j] + (mid[j] - top[j]) * k) for j in range(3))
        else:
            k = (t - 0.7) / 0.3
            col = tuple(int(mid[j] + (bot[j] - mid[j]) * k) for j in range(3))
        d.line([(0, i), (w, i)], fill=col)
    sil = (26, 28, 48)
    gy = h - 8
    for fx, fw, fh in [(0.0, 0.13, 0.55), (0.62, 0.11, 0.62), (0.76, 0.15, 0.85), (0.93, 0.07, 0.5)]:
        d.rectangle([w * fx, gy - h * fh, w * (fx + fw), gy], fill=sil)
    # National Opera: block, dome, lit columns
    ox, ow = w * 0.17, w * 0.30
    d.rectangle([ox, gy - h * 0.52, ox + ow, gy], fill=sil)
    d.pieslice([ox + ow * 0.2, gy - h * 0.98, ox + ow * 0.8, gy - h * 0.34], 180, 360, fill=sil)
    d.line([ox + ow / 2, gy - h * 0.96, ox + ow / 2, gy - h * 1.02], fill=sil, width=2)
    for i in range(5):
        cx = ox + ow * (0.12 + 0.19 * i)
        d.line([cx, gy - h * 0.38, cx, gy - h * 0.05], fill=(246, 178, 96), width=2)
    # embassy block with a German flag
    ex, ew = w * 0.50, w * 0.10
    d.rectangle([ex, gy - h * 0.68, ex + ew, gy], fill=sil)
    fx0, fy0 = ex + ew * 0.45, gy - h * 0.62
    d.rectangle([fx0, fy0, fx0 + ew * 0.5, fy0 + h * 0.10], fill=(12, 12, 12))
    d.rectangle([fx0, fy0 + h * 0.035, fx0 + ew * 0.5, fy0 + h * 0.065], fill=(206, 40, 40))
    d.rectangle([fx0, fy0 + h * 0.065, fx0 + ew * 0.5, fy0 + h * 0.10], fill=(240, 192, 40))
    d.rectangle([0, gy, w, h], fill=(16, 17, 28))
    # jet drones with red eyes
    for fx, fy, fs in [(0.10, 0.10, 0.10), (0.55, 0.05, 0.075), (0.84, 0.16, 0.09)]:
        dx, dy, s = w * fx, h * fy, w * fs
        d.polygon([(dx, dy + s * 0.5), (dx + s * 0.4, dy + s * 0.2), (dx + s, dy + s * 0.42),
                   (dx + s * 0.55, dy + s * 0.62), (dx + s * 0.72, dy + s), (dx + s * 0.3, dy + s * 0.78)],
                  fill=(10, 10, 18))
        d.ellipse([dx + s * 0.44, dy + s * 0.4, dx + s * 0.56, dy + s * 0.52], fill=(236, 70, 44))
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for fx, tx in [(0.06, 0.42), (0.94, 0.62)]:
        od.polygon([(w * fx, gy), (w * fx + 6, gy), (w * tx + 7, 2), (w * tx - 7, 2)],
                   fill=(255, 242, 205, 26))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    return img


def boat_scene(w, h):
    """A migrant boat capsizing off Mauritania; a rescue boat approaching."""
    img = Image.new("RGB", (w, h), (196, 208, 214))
    d = ImageDraw.Draw(img)
    # sea
    d.rectangle([0, h * 0.34, w, h], fill=(26, 92, 110))
    d.rectangle([0, h * 0.34, w, h * 0.40], fill=(44, 122, 140))
    for i in range(9):
        x0 = (i * 47) % w
        y0 = h * (0.52 + 0.09 * (i % 3))
        d.arc([x0, y0, x0 + w * 0.09, y0 + h * 0.10], 180, 360, fill=(210, 232, 236), width=2)
    # capsizing boat: tilted hull, mast down, figures as dots along the rail
    cx, cy = w * 0.40, h * 0.52
    hull = [(-0.20, 0.02), (0.20, -0.10), (0.15, 0.10), (-0.13, 0.16)]
    pts = [(cx + w * px, cy + h * py) for px, py in hull]
    d.polygon(pts, fill=(120, 52, 34))
    d.line([cx - w * 0.02, cy - h * 0.02, cx + w * 0.16, cy + h * 0.22], fill=(60, 44, 30), width=3)
    for i in range(6):
        fx = cx - w * 0.15 + i * w * 0.055
        fy = cy - h * 0.03 - i * h * 0.016
        d.ellipse([fx - 2.5, fy - 2.5, fx + 2.5, fy + 2.5], fill=(24, 24, 28))
    # rescue boat, right
    rx, ry = w * 0.80, h * 0.60
    d.polygon([(rx - w * 0.11, ry), (rx + w * 0.11, ry), (rx + w * 0.08, ry + h * 0.13),
               (rx - w * 0.08, ry + h * 0.13)], fill=(238, 240, 242), outline=(150, 40, 36), width=2)
    d.rectangle([rx - w * 0.04, ry - h * 0.11, rx + w * 0.04, ry], fill=(238, 240, 242), outline=(150, 40, 36))
    d.rectangle([rx - w * 0.11, ry, rx + w * 0.11, ry + h * 0.035], fill=(196, 44, 38))
    return img


def kim_scene(w, h):
    """Beijing: a colonnaded hall behind Kim's armoured train."""
    img = Image.new("RGB", (w, h), (188, 199, 220))
    d = ImageDraw.Draw(img)
    d.rectangle([0, h * 0.88, w, h], fill=(66, 72, 90))
    # Great Hall, right: roof, entablature, columns
    hx, hw = w * 0.64, w * 0.34
    d.polygon([(hx - 6, h * 0.16), (hx + hw + 6, h * 0.16), (hx + hw - 5, h * 0.05), (hx + 5, h * 0.05)],
              fill=(128, 46, 42))
    d.rectangle([hx, h * 0.16, hx + hw, h * 0.24], fill=(128, 46, 42))
    for i in range(5):
        cx = hx + hw * (0.10 + 0.20 * i)
        d.rectangle([cx - 2, h * 0.24, cx + 2, h * 0.88], fill=(240, 236, 226))
    # armoured train, left, taller than v1's strip so it reads
    ty = h * 0.60
    d.rectangle([4, ty, w * 0.60, ty + h * 0.26], fill=(36, 54, 42))
    d.rectangle([4, ty, w * 0.60, ty + h * 0.07], fill=(22, 34, 27))
    for i in range(5):
        wx = 14 + i * (w * 0.60 - 30) / 4
        d.rectangle([wx, ty + h * 0.10, wx + (w * 0.60 - 30) / 6, ty + h * 0.18], fill=(216, 226, 202))
    for i in range(4):
        wx = 20 + i * (w * 0.60 - 36) / 3.2
        d.ellipse([wx, ty + h * 0.235, wx + 8, ty + h * 0.235 + 8], fill=(14, 14, 14))
    # a red flag over the hall
    d.rectangle([hx + hw * 0.44, h * 0.0, hx + hw * 0.46, h * 0.06], fill=(60, 60, 60))
    d.rectangle([hx + hw * 0.46, h * 0.0, hx + hw * 0.62, h * 0.045], fill=(206, 40, 40))
    return img


def un_scene(w, h):
    """The UN report over a strip of razed Lebanese houses."""
    img = Image.new("RGB", (w, h), (216, 209, 193))
    d = ImageDraw.Draw(img)
    # report document, left
    d.rectangle([w * 0.03, h * 0.06, w * 0.20, h * 0.94], fill=(250, 249, 245), outline=(90, 90, 90))
    d.rectangle([w * 0.03, h * 0.06, w * 0.20, h * 0.20], fill=(46, 84, 150))
    for i in range(4):
        ly = h * (0.30 + 0.15 * i)
        d.line([w * 0.055, ly, w * (0.175 - 0.03 * (i % 2)), ly], fill=(120, 120, 120), width=2)
    # broken and standing houses
    gy = h * 0.94
    houses = [(0.26, 0.13, 0.42, False), (0.42, 0.11, 0.30, True), (0.56, 0.14, 0.46, False),
              (0.73, 0.11, 0.28, True), (0.87, 0.12, 0.38, False)]
    for fx, fw, fh, broken in houses:
        bx, bw, bh = w * fx, w * fw, h * fh
        if broken:
            d.line([bx, gy, bx, gy - bh * 0.5], fill=(70, 62, 54), width=3)
            d.line([bx, gy - bh * 0.5, bx + bw * 0.5, gy - bh], fill=(70, 62, 54), width=3)
            d.line([bx + bw, gy, bx + bw, gy - bh * 0.4], fill=(70, 62, 54), width=3)
            d.line([bx + bw * 0.5, gy - bh, bx + bw, gy - bh * 0.4], fill=(70, 62, 54), width=3)
        else:
            d.rectangle([bx, gy - bh, bx + bw, gy], outline=(70, 62, 54), width=3)
            d.polygon([(bx - 3, gy - bh), (bx + bw / 2, gy - bh - h * 0.14), (bx + bw + 3, gy - bh)],
                      outline=(70, 62, 54), width=3)
    for i in range(14):
        rx = w * (0.27 + 0.05 * i)
        d.ellipse([rx, gy - 3, rx + 5, gy], fill=(96, 88, 78))
    return img


def temp_scene(w, h):
    """Monthly temperature anomalies climbing past a dashed 2C line."""
    img = Image.new("RGB", (w, h), (38, 44, 58))
    d = ImageDraw.Draw(img)
    base = h * 0.88
    d.line([w * 0.06, base, w * 0.96, base], fill=(170, 176, 190), width=2)
    vals = [0.42, 0.55, 0.48, 0.66, 0.74, 0.71, 0.85, 0.93, 1.02]
    bw = w * 0.075
    for i, v in enumerate(vals):
        x0 = w * (0.09 + 0.095 * i)
        top = base - (base - h * 0.10) * v
        col = (232, 120, 40) if i == len(vals) - 1 else (110, 150, 200)
        d.rectangle([x0, top, x0 + bw, base], fill=col)
    # the 2C threshold sits just above the tallest bar's scaled height:
    # November's bar pokes through it
    ly = base - (base - h * 0.10) * 0.94
    for x0 in range(int(w * 0.05), int(w * 0.97), 12):
        d.line([x0, ly, x0 + 7, ly], fill=(236, 70, 44), width=3)
    return img


def clipper_scene(w, h):
    """Europa Clipper on its golden slingshot arc past Earth."""
    img = Image.new("RGB", (w, h), (12, 16, 34))
    d = ImageDraw.Draw(img)
    for i in range(26):
        sx = (i * 83) % w
        sy = (i * 37) % int(h * 0.9)
        d.ellipse([sx, sy, sx + 2, sy + 2], fill=(210, 216, 235))
    # Earth, lower left
    er = h * 0.52
    ecx, ecy = w * 0.16, h * 1.02
    d.ellipse([ecx - er, ecy - er, ecx + er, ecy + er], fill=(52, 102, 178))
    d.ellipse([ecx - er * 0.55, ecy - er * 0.75, ecx + er * 0.05, ecy - er * 0.25], fill=(74, 148, 96))
    d.ellipse([ecx + er * 0.1, ecy - er * 0.55, ecx + er * 0.6, ecy - er * 0.15], fill=(226, 230, 236))
    # trajectory arc
    pts = []
    for i in range(41):
        t = i / 40
        x = w * (0.10 + 0.82 * t)
        y = h * (0.92 - 0.95 * t + 0.35 * t * t)
        pts.append((x, y))
    d.line(pts, fill=(240, 192, 60), width=3)
    # the craft at the arc's high point
    cx, cy = pts[26]
    d.rectangle([cx - 7, cy - 5, cx + 7, cy + 5], fill=(232, 234, 238), outline=(150, 154, 164))
    d.rectangle([cx - 24, cy - 8, cx - 10, cy + 8], fill=(64, 92, 178))
    d.rectangle([cx + 10, cy - 8, cx + 24, cy + 8], fill=(64, 92, 178))
    d.ellipse([cx - 3, cy - 14, cx + 3, cy - 8], outline=(232, 234, 238), width=2)
    return img


def heat_scene(w, h):
    """Eastern Australia under a heat dome: sun, shimmer, cracked ground."""
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for i in range(h):
        t = i / h
        top = (250, 196, 84)
        bot = (214, 84, 36)
        col = tuple(int(top[j] + (bot[j] - top[j]) * t) for j in range(3))
        d.line([(0, i), (w, i)], fill=col)
    # sun
    sx, sy, sr = w * 0.80, h * 0.30, h * 0.20
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(252, 226, 120), outline=(240, 160, 40), width=3)
    for a in range(0, 360, 30):
        x1 = sx + (sr + 3) * math.cos(math.radians(a))
        y1 = sy + (sr + 3) * math.sin(math.radians(a))
        x2 = sx + (sr + 10) * math.cos(math.radians(a))
        y2 = sy + (sr + 10) * math.sin(math.radians(a))
        d.line([x1, y1, x2, y2], fill=(240, 160, 40), width=3)
    # heat shimmer over a town strip
    gy = h * 0.82
    for i in range(6):
        x0 = w * (0.06 + 0.11 * i)
        d.arc([x0, gy - h * 0.30, x0 + w * 0.06, gy - h * 0.05], 270, 90, fill=(252, 240, 200), width=2)
        d.arc([x0, gy - h * 0.30, x0 + w * 0.06, gy - h * 0.05], 90, 270, fill=(252, 240, 200), width=2)
    for fx, fw, fh in [(0.04, 0.10, 0.20), (0.17, 0.08, 0.14), (0.55, 0.12, 0.22), (0.70, 0.09, 0.16)]:
        d.rectangle([w * fx, gy - h * fh, w * (fx + fw), gy], fill=(120, 52, 30))
    # cracked ground
    d.rectangle([0, gy, w, h], fill=(146, 74, 34))
    for i in range(7):
        x0 = (i * 53) % w
        d.line([x0, gy + 3, x0 + 14, gy + h * 0.09, x0 + 6, gy + h * 0.15], fill=(96, 44, 20), width=2)
    return img


def orbit_scene(w, h):
    """Earth's limb, a satellite, and a strike beam to a second satellite."""
    img = Image.new("RGB", (w, h), (10, 14, 30))
    d = ImageDraw.Draw(img)
    for i in range(22):
        sx = (i * 71) % w
        sy = (i * 41) % int(h * 0.8)
        d.ellipse([sx, sy, sx + 2, sy + 2], fill=(200, 208, 228))
    # Earth limb across the bottom
    d.pieslice([-w * 0.3, h * 0.45, w * 1.3, h * 2.1], 180, 360, fill=(44, 92, 168))
    d.arc([-w * 0.3, h * 0.45, w * 1.3, h * 2.1], 180, 360, fill=(140, 190, 240), width=3)
    # hunter satellite, left
    hx, hy = w * 0.30, h * 0.34
    d.rectangle([hx - 9, hy - 7, hx + 9, hy + 7], fill=(226, 228, 234), outline=(140, 144, 156))
    d.rectangle([hx - 34, hy - 11, hx - 13, hy + 11], fill=(58, 88, 176))
    d.rectangle([hx + 13, hy - 11, hx + 34, hy + 11], fill=(58, 88, 176))
    # target satellite, right
    tx, ty = w * 0.76, h * 0.26
    d.rectangle([tx - 7, ty - 6, tx + 7, ty + 6], fill=(200, 202, 210), outline=(130, 134, 146))
    d.rectangle([tx - 27, ty - 9, tx - 10, ty + 9], fill=(90, 70, 150))
    d.rectangle([tx + 10, ty - 9, tx + 27, ty + 9], fill=(90, 70, 150))
    # the beam
    for off in (-2, 0, 2):
        d.line([hx + 10, hy + off, tx - 8, ty + off], fill=(236, 70, 44), width=1)
    d.ellipse([tx - 12, ty - 5, tx - 4, ty + 3], fill=(250, 190, 80))
    return img


def chamber_scene(w, h):
    """A parliament chamber: tiered seat arcs under a dome."""
    img = Image.new("RGB", (w, h), (226, 218, 200))
    d = ImageDraw.Draw(img)
    cx = w * 0.5
    d.pieslice([cx - w * 0.13, h * 0.02, cx + w * 0.13, h * 0.40], 180, 360, fill=(150, 116, 60))
    d.rectangle([cx - w * 0.16, h * 0.20, cx + w * 0.16, h * 0.27], fill=(150, 116, 60))
    for r in (0.42, 0.56, 0.70, 0.84):
        d.arc([cx - w * r / 2, h * (0.98 - r * 0.62), cx + w * r / 2, h * (0.98 + r * 0.30)],
              180, 360, fill=(120, 74, 40), width=4)
        for i in range(9):
            a = math.radians(195 + 15 * i)
            px = cx + (w * r / 2) * math.cos(a)
            py = h * (0.98 - r * 0.005) + (h * r * 0.46) * math.sin(a)
            d.ellipse([px - 2.5, py - 2.5, px + 2.5, py + 2.5], fill=(52, 84, 140))
    d.rectangle([cx - w * 0.05, h * 0.86, cx + w * 0.05, h * 0.97], fill=(120, 74, 40))
    return img


def swarm_scene(w, h):
    """A swarm of small drones over rooftops at dusk (Ukraine's answer)."""
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for i in range(h):
        t = i / h
        top = (40, 48, 92)
        bot = (196, 110, 70)
        col = tuple(int(top[j] + (bot[j] - top[j]) * t) for j in range(3))
        d.line([(0, i), (w, i)], fill=col)
    gy = h * 0.86
    for fx, fw, fh in [(0.0, 0.16, 0.30), (0.18, 0.12, 0.22), (0.34, 0.18, 0.36),
                       (0.56, 0.13, 0.26), (0.72, 0.16, 0.33), (0.90, 0.10, 0.24)]:
        d.rectangle([w * fx, gy - h * fh, w * (fx + fw), gy], fill=(20, 22, 36))
    d.rectangle([0, gy, w, h], fill=(12, 13, 22))
    for i in range(13):
        dx = w * (0.05 + 0.072 * i)
        dy = h * (0.10 + 0.13 * ((i * 7) % 3) / 2)
        s = w * 0.028
        d.polygon([(dx, dy + s * 0.5), (dx + s * 0.4, dy + s * 0.2), (dx + s, dy + s * 0.42),
                   (dx + s * 0.55, dy + s * 0.62), (dx + s * 0.72, dy + s), (dx + s * 0.3, dy + s * 0.78)],
                  fill=(8, 8, 14))
        d.ellipse([dx + s * 0.44, dy + s * 0.4, dx + s * 0.56, dy + s * 0.52], fill=(236, 70, 44))
    return img


def scotus_scene(w, h):
    """A courthouse portico: pediment, four columns, steps."""
    img = Image.new("RGB", (w, h), (172, 184, 200))
    d = ImageDraw.Draw(img)
    cx = w * 0.5
    d.polygon([(cx - w * 0.30, h * 0.26), (cx + w * 0.30, h * 0.26), (cx, h * 0.05)], fill=(238, 236, 230),
              outline=(110, 112, 118))
    d.rectangle([cx - w * 0.30, h * 0.26, cx + w * 0.30, h * 0.33], fill=(238, 236, 230))
    d.ellipse([cx - 5, h * 0.13, cx + 5, h * 0.13 + 10], outline=(110, 112, 118), width=2)
    for i in range(4):
        x0 = cx - w * 0.24 + i * w * 0.135
        d.rectangle([x0, h * 0.33, x0 + w * 0.055, h * 0.80], fill=(242, 240, 234), outline=(110, 112, 118))
    d.rectangle([cx - w * 0.32, h * 0.80, cx + w * 0.32, h * 0.86], fill=(226, 224, 218))
    d.rectangle([cx - w * 0.36, h * 0.86, cx + w * 0.36, h * 0.93], fill=(210, 208, 202))
    d.rectangle([0, h * 0.93, w, h], fill=(120, 128, 140))
    return img


def vp_scene(w, h):
    """A ballot paper sliding into a box, red-and-white ribbon behind."""
    img = Image.new("RGB", (w, h), (240, 236, 226))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, h * 0.20], fill=(206, 40, 40))
    d.rectangle([0, h * 0.20, w, h * 0.40], fill=(246, 244, 240))
    # ballot paper
    px, py, pw, ph = w * 0.40, h * 0.16, w * 0.20, h * 0.52
    d.rectangle([px, py, px + pw, py + ph], fill=(252, 251, 247), outline=(90, 90, 96))
    for i in range(3):
        ly = py + ph * (0.18 + 0.24 * i)
        d.rectangle([px + pw * 0.12, ly, px + pw * 0.26, ly + ph * 0.13], outline=(90, 90, 96))
        d.line([px + pw * 0.36, ly + ph * 0.06, px + pw * 0.86, ly + ph * 0.06], fill=(150, 150, 156), width=2)
    d.line([px + pw * 0.13, py + ph * 0.19, px + pw * 0.24, py + ph * 0.30], fill=(206, 40, 40), width=3)
    d.line([px + pw * 0.24, py + ph * 0.19, px + pw * 0.13, py + ph * 0.30], fill=(206, 40, 40), width=3)
    # the box
    bx, by = w * 0.28, h * 0.72
    d.polygon([(bx, by), (bx + w * 0.44, by), (bx + w * 0.40, h * 0.97), (bx + w * 0.04, h * 0.97)],
              fill=(52, 84, 140))
    d.rectangle([bx + w * 0.10, by - 3, bx + w * 0.34, by + 2], fill=(16, 16, 20))
    return img


# ---------------------------------------------------------------- the map

_LAND = (219, 210, 192)
_SEA = (203, 218, 228)

CONTINENTS = [
    [(-168, 65), (-150, 70), (-135, 69), (-125, 71), (-115, 68), (-100, 69), (-90, 69),
     (-82, 66), (-80, 62), (-78, 58), (-70, 50), (-66, 45), (-70, 42), (-74, 39),
     (-76, 35), (-80, 31), (-81, 25), (-84, 22), (-87, 21), (-90, 20), (-94, 17),
     (-97, 16), (-102, 18), (-106, 22), (-110, 24), (-114, 29), (-120, 34), (-123, 40),
     (-124, 47), (-130, 53), (-140, 59), (-155, 59), (-165, 60)],
    [(-79, 9), (-75, 11), (-68, 11), (-61, 9), (-55, 6), (-50, 0), (-44, -3), (-35, -8),
     (-37, -13), (-39, -17), (-41, -22), (-48, -26), (-53, -33), (-58, -38), (-62, -41),
     (-65, -45), (-67, -50), (-68, -54), (-71, -54), (-74, -50), (-74, -44), (-73, -37),
     (-71, -30), (-70, -22), (-70, -18), (-75, -15), (-77, -12), (-80, -5), (-81, 0), (-80, 4)],
    [(-10, 36), (-7, 37), (-9, 43), (-2, 44), (-1, 47), (-4, 49), (1, 51), (4, 53),
     (7, 54), (8, 57), (11, 58), (18, 56), (21, 54), (26, 56), (30, 60), (32, 65),
     (29, 70), (20, 70), (14, 67), (8, 63), (5, 60), (3, 56), (-1, 52), (-4, 48),
     (-6, 44), (-9, 38)],
    [(-5, 50), (-2, 52), (-3, 54), (-5, 57), (-7, 58), (-8, 55), (-6, 52)],
    [(-17, 15), (-16, 21), (-13, 28), (-9, 31), (-6, 35), (0, 36), (10, 37), (11, 34),
     (20, 32), (27, 31), (32, 31), (34, 28), (36, 24), (38, 21), (40, 15), (43, 12),
     (48, 11), (51, 12), (44, 5), (41, -2), (40, -10), (39, -18), (37, -22), (35, -27),
     (32, -29), (28, -33), (20, -35), (18, -33), (17, -28), (15, -22), (13, -15),
     (12, -10), (13, -5), (9, -1), (9, 4), (4, 6), (-3, 5), (-8, 4), (-13, 8)],
    [(44, -12), (47, -15), (50, -18), (48, -22), (45, -25), (44, -20), (43, -16)],
    [(26, 40), (30, 36), (36, 36), (40, 33), (44, 29), (48, 29), (50, 26), (54, 26),
     (58, 23), (60, 25), (63, 25), (66, 25), (70, 23), (72, 20), (74, 17), (76, 10),
     (77, 8), (80, 13), (84, 19), (88, 22), (91, 22), (92, 16), (94, 17), (97, 16),
     (99, 10), (100, 6), (103, 2), (105, 3), (107, 9), (109, 13), (106, 17), (108, 20),
     (110, 20), (114, 22), (118, 25), (121, 28), (122, 31), (120, 34), (122, 37),
     (124, 39), (126, 40), (129, 38), (132, 35), (135, 34), (138, 36), (140, 38),
     (141, 40), (140, 43), (142, 46), (142, 50), (146, 50), (150, 52), (155, 55),
     (158, 58), (162, 60), (166, 62), (172, 64), (178, 65), (178, 67), (170, 68),
     (160, 70), (150, 71), (140, 72), (130, 72), (120, 73), (110, 73), (100, 72),
     (90, 72), (80, 71), (70, 70), (60, 69), (50, 68), (42, 67), (36, 65), (32, 64),
     (30, 60), (28, 55), (28, 48)],
    [(113, -22), (113, -27), (115, -32), (118, -35), (122, -34), (126, -32), (130, -32),
     (132, -32), (134, -33), (136, -35), (138, -35), (139, -37), (141, -38), (144, -38),
     (147, -38), (150, -37), (152, -33), (153, -28), (153, -24), (151, -20), (148, -19),
     (146, -19), (143, -15), (142, -11), (141, -13), (140, -18), (139, -20), (136, -15),
     (135, -12), (132, -11), (129, -14), (126, -14), (122, -17), (119, -20), (116, -21)],
    [(173, -35), (176, -38), (174, -41), (172, -43), (169, -46), (167, -45), (170, -43), (172, -40)],
]

ISLANDS = [(102, -1), (110, -2), (115, -1), (120, -1), (125, -2), (131, -3),
           (122, 13), (127, 15), (138, 36), (141, 40), (100, 46), (-19, 64), (-42, 62)]

# pin number -> (lon, lat) of the drawn story it matches
PINS = {
    1: (30.5, 50.4), 2: (-17.0, 20.9), 3: (116.4, 39.9), 4: (35.9, 33.8),
    5: (-155.0, 2.0), 6: (-22.0, 12.0), 7: (151.2, -33.9), 8: (100.0, 45.0),
    9: (77.2, 28.6), 10: (37.6, 55.8), 11: (-77.0, 38.9), 12: (106.8, -6.2),
}


def world_map(w, h):
    """Schematic world map with the numbered pins of the drawn stories."""
    img = Image.new("RGB", (w, h), _SEA)
    d = ImageDraw.Draw(img)

    def proj(lon, lat):
        return ((lon + 170) / 360 * w, (82 - lat) / 142 * h)

    for poly in CONTINENTS:
        d.polygon([proj(lon, lat) for lon, lat in poly], fill=_LAND, outline=(168, 158, 138))
    for lon, lat in ISLANDS:
        x, y = proj(lon, lat)
        d.ellipse([x - 3, y - 2, x + 3, y + 2], fill=_LAND, outline=(168, 158, 138))
    for n, (lon, lat) in PINS.items():
        x, y = proj(lon, lat)
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=RED, outline=(255, 255, 255), width=2)
        s = str(n)
        tw_ = d.textlength(s, font=f_pin)
        d.text((x - tw_ / 2, y - 5), s, font=f_pin, fill=(255, 255, 255))
    return img


# ---------------------------------------------------------------- the data
# (num, badge, headline, figure line, fact, why + source line, scene,
#  region, field) — figures verified against the day's reporting.

HERO = [
    (1, "OFFICIAL", "RUSSIA'S JET-DRONE WAVE KILLS AT LEAST 25 ACROSS UKRAINE",
     "10 DEAD IN KYIV · 6 IN KHARKIV · 90+ HURT",
     "Kyiv's count rose from 8 to 10 as rescuers worked; the Interior Minister "
     "confirmed 24 dead, officials later 25.",
     "The war's deadliest day in months · Interior Ministry · BBC",
     kyiv_scene, "Europe", "War"),
    (2, "REPORTED", "BOAT SINKS OFF MAURITANIA: 100+ DEAD, 224 FEARED LOST",
     "395 ABOARD · ONLY 171 SURVIVED",
     "A Senegal-to-Europe boat capsized near Nouadhibou; an official put the "
     "feared toll at 224.",
     "The Atlantic route's deadliest wreck of 2026 · Reuters · BBC",
     boat_scene, "Africa", "Migration"),
    (3, "OFFICIAL", "KIM ENDS FIRST CHINA STATE VISIT SINCE 1982",
     "FIRST SUCH VISIT IN 44 YEARS",
     "The readout said both leaders would jointly defend sovereignty and "
     "security; Kim due home today (expected).",
     "Ties with China his 'first strategic task' · KCNA · Xinhua",
     kim_scene, "East Asia", "Diplomacy"),
]

DRAWN = [
    (4, "OFFICIAL", "UN: WAR CRIMES IN LEBANON BY BOTH SIDES",
     "3,798 killed; 60 villages, 23,000 homes razed",
     "The UN's gravest finding yet on the 2026 war · OHCHR",
     un_scene, "Middle East", "Law & rights"),
    (5, "REPORTED", "NOVEMBER IS THE FIRST MONTH PAST 2°C OF WARMING",
     "2.05°C over pre-industrial; peak day 2.3°C",
     "El Niño atop fossil warming drove the spike · Copernicus",
     temp_scene, "World", "Climate"),
    (6, "OFFICIAL", "EUROPA CLIPPER SWINGS BY EARTH AT 20:14 UTC",
     "3,200 km up, west of Africa; Jupiter in 2030",
     "A gravity assist bends the craft to Jupiter · NASA",
     clipper_scene, "Space", "Science & space"),
    (7, "OFFICIAL", "EXTREME HEATWAVE GRIPS EASTERN AUSTRALIA",
     "Sydney 35°C, ~37°C Fri; 40°C+ in the west",
     "Record El Niño fuels a scorching summer start · BOM",
     heat_scene, "Oceania", "Weather"),
    (8, "REPORTED", "PENTAGON: CHINA TESTED A SPACE WEAPON IN ORBIT",
     "An October test in low Earth orbit",
     "First alleged orbital strike-weapon test · Reuters",
     orbit_scene, "East Asia", "Defence"),
    (9, "CONFIRMED", "LOK SABHA PASSES WOMEN'S QUOTA + DELIMITATION",
     "363 votes; seats 790 → 850; 33% for women",
     "Reshapes the world's largest electorate · Indian media",
     chamber_scene, "South Asia", "Politics"),
    (10, "CLAIM", "UKRAINE ANSWERS WITH A MASS DRONE SWARM",
     "Russia says 918 drones downed overnight",
     "Kyiv's reply to Russia's deadliest wave · Russian MoD",
     swarm_scene, "Europe", "War"),
    (11, "REPORTED", "SUPREME COURT SKEPTICAL OF AR-15 BANS",
     "Connecticut + Cook County bans challenged",
     "Could void assault-weapon bans in 11 states · CNN",
     scotus_scene, "North America", "Law & rights"),
    (12, "CONFIRMED", "MPR CHAIR NAMES TWO INDONESIA VP CANDIDATES",
     "Amran Sulaiman + Sugiono; plenary 11 Dec",
     "Three of eight factions already back Sugiono · Kompas",
     vp_scene, "Southeast Asia", "Politics"),
]

# (headline with its key figure, source, region, field) — numbered from 13.
ALSO = [
    ("GERMANY PLANS €6.7BN SPACE-DEFENCE PACKAGE", "Reuters", "Europe", "Defence"),
    ("BERLIN ADDS €33M OF DEFENCE SUPPLIES FOR UKRAINE", "News reports", "Europe", "Diplomacy"),
    ("RUSSIA SUMMONS ALBANIAN AND LIBYAN ENVOYS", "Reuters", "Europe", "Diplomacy"),
    ("TUSK: PREDECESSORS SPIED ON ME VIA PEGASUS", "News reports", "Europe", "Politics"),
    ("NOBEL PEACE CHIEF WILL NOT SERVE A NEW TERM", "Reuters", "Europe", "Politics"),
    ("EISENKOT SEALS COALITION DEALS IN ISRAEL", "News reports", "Middle East", "Politics"),
    ("ISRAEL CLEARS SIX SETTLER OUTPOSTS; POPE CONDEMNS", "Reuters", "Middle East", "War"),
    ("MISSILE DEBRIS HITS RIYADH TOWER, FOUR HURT", "Al Jazeera", "Middle East", "War"),
    ("HEZBOLLAH BACKERS PROTEST IN BEIRUT, 2ND NIGHT", "Reuters", "Middle East", "Politics"),
    ("TRUMP CLEARS SYRIA FOR US MILITARY ASSISTANCE", "Reuters", "Middle East", "Diplomacy"),
    ("LEBANON EXTRADITES EX-ASSAD ADVISER TO FRANCE", "News reports", "Middle East", "Law & rights"),
    ("UAE PULLS OUT OF SUDAN PEACE GROUP", "Reuters", "Middle East", "Diplomacy"),
    ("KIM KEON HEE'S 5-YEAR TERM MADE FINAL", "Reuters", "East Asia", "Law & rights"),
    ("DUTCH PM: US CHIP-EXPORT LIMITS 'VERY UNWISE'", "News reports", "East Asia", "Trade"),
    ("SENSEX FALLS 852 POINTS TO 83,630", "Indian media", "South Asia", "Markets"),
    ("TATA SONS PUTS ₹11,500 CRORE INTO AIR INDIA", "Indian media", "South Asia", "Business"),
    ("FOUR MIGRANT RESIDENTS KILLED IN NDUGA, PAPUA", "CNN Indonesia", "Southeast Asia", "Security"),
    ("KPK ARRESTS THREE IN TELKOM GROUP CASE", "Antara", "Southeast Asia", "Law & rights"),
    ("INDONESIA LAUNCHES BULLION ASSOCIATION", "Antara", "Southeast Asia", "Economy"),
    ("INDONESIA CPO EXPORTS UP 13.59%", "Tajuk", "Southeast Asia", "Economy"),
    ("PERSIB END ACL TWO GROUP WITH PERFECT RECORD", "Tajuk", "Southeast Asia", "Sport"),
    ("NVIDIA TESTIMONY CLASH ON CAPITOL HILL", "Al Jazeera", "North America", "Tech"),
    ("JUDGE APPROVES EPSTEIN ESTATE'S $35M SETTLEMENT", "Reuters", "North America", "Law & rights"),
    ("DR CONGO HALTS COBALT EXPORTS TO LIFT PRICES", "News reports", "Africa", "Commodities"),
    ("SENEGAL ASKS TIKTOK TO PULL MIGRANT-BOAT POSTS", "Reuters", "Africa", "Migration"),
    ("EL NIÑO AMONG THE STRONGEST EVER MEASURED", "WMO", "Oceania", "Climate"),
    ("DIRE-WOLF PACK GROWS TO FIVE AT COLOSSAL", "Colossal", "World", "Science & space"),
    ("RAHUL IS PLAYER OF THE SERIES AS TEST IS DRAWN", "Indian media", "South Asia", "Sport"),
    ("HAALAND'S RECORD TREBLE AS CITY BEAT LEEDS", "Sports desks", "Europe", "Sport"),
    ("NEWCASTLE BEAT MAN UTD — POCHETTINO'S 3RD LOSS", "Sports desks", "Europe", "Sport"),
]

RIBBON = [
    ("224", "FEARED OFF MAURITANIA"),
    ("25", "DEAD ACROSS UKRAINE"),
    ("+2.05°C", "NOVEMBER — A FIRST"),
    ("20:14", "UTC — CLIPPER AT EARTH"),
    ("918", "DRONES RUSSIA CLAIMS DOWNED"),
    ("$95", "BRENT, $ PER BARREL"),
]


def counts():
    stories = len(HERO) + len(DRAWN) + len(ALSO)
    regions = set()
    fields = set()
    for row in HERO:
        regions.add(row[7]); fields.add(row[8])
    for row in DRAWN:
        regions.add(row[6]); fields.add(row[7])
    for row in ALSO:
        regions.add(row[2]); fields.add(row[3])
    return stories, len(regions), len(fields), len(HERO) + len(DRAWN)


# ---------------------------------------------------------------- layout


def draw_tri_panel(img, d, x, y, w, h, row):
    num, bdg, head, fig, fact, why, scene, _region, _field = row
    d.rectangle([x, y, x + w, y + h], fill=CARD, outline=BORDER)
    img.paste(scene(w - 2, 70), (x + 1, y + 1))
    num_disc(d, x + 16, y + 16, num)
    badge(d, x + w - tw(d, bdg, f_badge, True) - 16, y + 8, bdg)
    ky = y + 78
    text(d, (x + 8, ky), fig, f_fig, RED, bold=True)
    ly = ky + 16
    for ln in wrap(d, head, f_tri, w - 16, 2, bold=True):
        text(d, (x + 8, ly), ln, f_tri, INK, bold=True)
        ly += 19
    fy = ly + 3
    for ln in wrap(d, fact, f_body, w - 16, 2):
        text(d, (x + 8, fy), ln, f_body, INK)
        fy += 12
    fit(d, why, f_why, w - 16)
    text(d, (x + 8, y + h - 14), why, f_why, MUT)
    assert fy <= y + h - 16, f"tri panel {num} overflows"


def draw_drawn_card(img, d, x, y, w, h, row):
    num, bdg, head, fact, why, scene, _region, _field = row
    d.rectangle([x, y, x + w, y + h], fill=CARD, outline=BORDER)
    img.paste(scene(w - 2, 38), (x + 1, y + 1))
    num_disc(d, x + 15, y + 15, num)
    badge(d, x + w - tw(d, bdg, f_badge, True) - 15, y + 7, bdg)
    ly = y + 44
    for ln in wrap(d, head, f_drawn, w - 16, 2, bold=True):
        text(d, (x + 8, ly), ln, f_drawn, INK, bold=True)
        ly += 15
    fit(d, fact, f_fact, w - 16)
    text(d, (x + 8, y + 76), fact, f_fact, INK)
    fit(d, why, f_why, w - 16)
    text(d, (x + 8, y + 88), why, f_why, MUT)


def compose():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    n_stories, n_regions, n_fields, n_drawn = counts()

    # --- masthead ------------------------------------------------------
    text(d, (MX, 8), "THE WORLD IN ONE DAY — A DRAWN FRONT PAGE", f_kick, RED, bold=True)
    r = "ALL EVENTS OF ONE DAY · ANY TIME ZONE"
    fit(d, r, f_kick, 420, bold=True)
    text(d, (W - MX - tw(d, r, f_kick, True), 8), r, f_kick, MUT, bold=True)
    text(d, (MX, 24), "THURSDAY 3 DECEMBER 2026", f_date, INK, bold=True)
    stand = ("Ukraine's toll reaches 25 · 224 feared lost off Mauritania · November the "
             "first month past 2°C · Kim heads home from Beijing")
    fit(d, stand, f_stand, CW)
    text(d, (MX, 68), stand, f_stand, MUT)
    d.rectangle([MX, 86, MX + CW, 106], fill=INK)
    band = (f"{n_stories} STORIES · {n_regions} REGIONS · {n_fields} FIELDS · {n_drawn} DRAWN "
            "SCENES + A MAP · EVERY EVENT OF THURSDAY 3 DECEMBER 2026, AS REPORTED THAT DAY")
    fit(d, band, f_count, CW - 16, bold=True)
    text(d, (MX + 8, 91), band, f_count, (255, 255, 255), bold=True)

    # --- hero triptych ---------------------------------------------------
    ty0, th = 112, 180
    pw = 326
    for i, row in enumerate(HERO):
        draw_tri_panel(img, d, MX + i * (pw + 9), ty0, pw, th, row)

    # --- by the numbers ---------------------------------------------------
    ny = 300
    text(d, (MX, ny), "BY THE NUMBERS", f_sect, RED, bold=True)
    d.line([MX + tw(d, "BY THE NUMBERS", f_sect, True) + 8, ny + 6, MX + CW, ny + 6], fill=BORDER, width=2)
    ry = ny + 16
    d.rectangle([MX, ry, MX + CW, ry + 28], fill=INK)
    cell = CW / len(RIBBON)
    for i, (num, lab) in enumerate(RIBBON):
        cx = MX + i * cell
        nw = tw(d, num, f_num, True)
        text(d, (cx + (cell - nw) / 2, ry + 2), num, f_num, (255, 255, 255), bold=True)
        fit(d, lab, f_numlab, cell - 6)
        lw = tw(d, lab, f_numlab)
        text(d, (cx + (cell - lw) / 2, ry + 18), lab, f_numlab, (214, 208, 196))

    # --- drawn stories ------------------------------------------------------
    gy0 = 352
    text(d, (MX, gy0), "THE DAY IN PICTURES — NINE MORE STORIES, DRAWN", f_sect, NAVY, bold=True)
    d.line([MX + tw(d, "THE DAY IN PICTURES — NINE MORE STORIES, DRAWN", f_sect, True) + 8,
            gy0 + 6, MX + CW, gy0 + 6], fill=BORDER, width=2)
    card_y = gy0 + 18
    for ri in range(3):
        for ci in range(3):
            row = DRAWN[ri * 3 + ci]
            draw_drawn_card(img, d, MX + ci * (pw + 9), card_y + ri * 106, pw, 100, row)

    # --- also list + map -----------------------------------------------------
    ay0 = 694
    text(d, (MX, ay0), "WHERE IT HAPPENED", f_mapt, NAVY, bold=True)
    img.paste(world_map(300, 172), (MX, ay0 + 18))
    cap = ("Pins 1–12 match the numbered stories. 5 = the Pacific, where El Niño drove "
           "November's heat; 6 = Clipper's flyby, west of Africa.")
    ly = ay0 + 194
    for ln in wrap(d, cap, f_why, 300, 3):
        text(d, (MX, ly), ln, f_why, MUT)
        ly += 11

    ax = MX + 312
    text(d, (ax, ay0), "ALSO ON 3 DECEMBER — THE REST OF THE DAY, NUMBERED", f_mapt, NAVY, bold=True)
    col_w = (MX + CW - ax - 10) / 2
    # flow the items down column 1, then column 2, tracking real heights
    items = []
    for i, (head, src, _r, _f) in enumerate(ALSO):
        n = 13 + i
        lines = wrap(d, head, f_also, col_w - 30, 2, bold=True)
        items.append((n, lines, src))
    # sequential split: numbers run down column 1, then down column 2
    total_h = sum(len(it[1]) * 10.5 + 3.5 for it in items)
    columns = [[], []]
    heights = [0, 0]
    for it in items:
        c = 0 if heights[0] + len(it[1]) * 10.5 + 3.5 <= total_h / 2 else 1
        columns[c].append(it)
        heights[c] += len(it[1]) * 10.5 + 3.5
    assert max(heights) <= 926 - (ay0 + 20), f"also list too tall: {heights}"
    for c, col in enumerate(columns):
        x = ax + c * (col_w + 10)
        y = ay0 + 20
        for n, lines, src in col:
            ns = f"{n} · "
            nx = text(d, (x, y), ns, f_also, RED, bold=True)
            for j, ln in enumerate(lines):
                text(d, (nx if j == 0 else x + tw(d, ns, f_also, True), y + j * 10.5),
                     ln, f_also, INK, bold=True)
            lastw = tw(d, lines[-1], f_also, True)
            sx = x + tw(d, ns, f_also, True) + lastw
            srcw = tw(d, " · " + src, f_also_f)
            if sx + srcw <= x + col_w:
                text(d, (sx, y + (len(lines) - 1) * 10.5), " · " + src, f_also_f, MUT)
            y += len(lines) * 10.5 + 3.5

    # --- bottom band -----------------------------------------------------
    by0 = 934
    d.rectangle([MX, by0, 560, by0 + 66], fill=CARD, outline=BORDER)
    text(d, (MX + 8, by0 + 5), "THE DAY IN UTC — FIVE MOMENTS", f_boxt, NAVY, bold=True)
    timeline = [
        ("23:17 · 2 DEC", "Interior Ministry toll of 24 printed — already 3 Dec, UTC+1 to +14"),
        ("01:00", "KCNA publishes the Kim–Xi readout: ties are the 'first strategic task'"),
        ("04:00", "Sydney's heat peaks: 35°C in the city, 40°C+ in western suburbs"),
        ("10:00", "Sensex closes down 852 at 83,630 — a second straight down day"),
        ("20:14", "Europa Clipper's closest approach to Earth, 3,200 km up (NASA)"),
    ]
    tyy = by0 + 21
    for t, s in timeline:
        assert tw(d, t + "  ", f_tlb, True) + tw(d, s, f_tl) <= 532, f"timeline too wide: {s!r}"
        x2 = text(d, (MX + 8, tyy), t + "  ", f_tlb, RED, bold=True)
        text(d, (x2, tyy), s, f_tl, INK)
        tyy += 10.5

    dx = 566
    d.rectangle([dx, by0, 1010, by0 + 66], fill=(252, 244, 224), outline=GOLD)
    text(d, (dx + 8, by0 + 5), "DATE-CHECK — ONLY 3 DECEMBER HERE", f_boxt, BROWN, bold=True)
    datecheck = [
        "NOT THIS DAY: BUFFETT DIED 1 DEC, AGED 96",
        "MICHAEL CAINE DIED 1 DEC, AGED 93",
        "GAIA DR4 WAS UNVEILED 2 DEC",
        "THE MIAMI G20 OPENS 14 DEC — NOT YET",
    ]
    tyy = by0 + 22
    for s in datecheck:
        fit(d, s, f_box, 428)
        text(d, (dx + 8, tyy), s, f_box, INK)
        tyy += 11

    # --- footer ----------------------------------------------------------
    foot = ("SOURCES: REUTERS · AP · BBC · AFP · OHCHR · NASA · COPERNICUS · BOM · KCNA · "
            "KOMPAS · ANTARA · CNN — FIGURES AS REPORTED BY THE SOURCE NAMED ON EACH CARD")
    fit(d, foot, f_foot, CW)
    text(d, (MX + (CW - tw(d, foot, f_foot)) / 2, 1006), foot, f_foot, MUT)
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
