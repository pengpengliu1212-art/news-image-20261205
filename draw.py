#!/usr/bin/env python3
"""Render entry.png: Saturday 5 December 2026, thirty stories in one picture.

Layout, top to bottom: navy masthead, red numbers strip, three large pictured
features, a 3x3 grid of small pictured cards, a date-check bar, a dotted world
map with twelve pins beside eighteen numbered one-liners, and the markets foot.

Everything is laid out in 1024-pixel logical units and rasterised at 3x before
a Lanczos downsample, so 12-pixel type and hairlines stay crisp.  All artwork
is drawn here with Pillow primitives; no external images are used.
"""

import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFont

CANVAS = 1024
SS = 3

PAPER = (247, 242, 231)
NAVY = (22, 40, 63)
CRIMSON = (179, 53, 44)
WHITE = (255, 255, 255)
INK = (30, 32, 36)
BODY = (66, 62, 56)
CARD_FILL = (255, 255, 255)
HAIRLINE = (203, 194, 174)
SOFT = (126, 120, 105)
GOLD = (198, 156, 62)

BOLD_TTF = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
REG_TTF = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

DATE_LINE = "SATURDAY, 5 DECEMBER 2026"
DECK = ("THE WORLD IN ONE DAY \u2014 30 STORIES \u00b7 SIX CONTINENTS "
        "\u00b7 ALL REPORTED ON 5 DECEMBER 2026")
NUM_TOP = ("5 DEC IN NUMBERS: HIV DRUG $40/YEAR \u00b7 BITCOIN -13.8% TO "
           "$41,399 \u00b7 US DEFENCE ASK $1.5TN")
NUM_BOT = ("30 HOSTAGES IN PAKISTAN \u00b7 23 DEAD OFF TUNISIA \u00b7 GHANA "
           "7-0 \u00b7 UKRAINE RETAKES 37 SETTLEMENTS")
CHECK_TOP = ("DATE CHECK: SATURDAY 5 DECEMBER 2026 \u00b7 SOURCES: REUTERS "
             "\u00b7 AP \u00b7 NYT \u00b7 ISW")
CHECK_BOT = ("OFFICIAL = stated by authorities \u00b7 REPORTED = news reports "
             "\u00b7 CLAIM = one side's account")
MARKETS = ("MARKETS \u00b7 5 DEC: S&P 500 7,297 -1.47% \u2022 NASDAQ -2.37% "
           "\u2022 NIKKEI 225 -2.70% \u2022 BRENT $91.63 \u2022 GOLD $3,783 "
           "\u2022 BITCOIN $41,399 -13.8%")

LABEL_INKS = [(179, 53, 44), (31, 111, 139), (91, 74, 138),
              (46, 125, 79), (176, 106, 22), (52, 94, 140)]

# ------------------------------------------------------------------ type

_face_cache = {}


def face(weight, size):
    """A TrueType face at `size` logical pixels, rasterised at 3x."""
    key = (weight, int(round(size * 4)))
    f = _face_cache.get(key)
    if f is None:
        f = ImageFont.truetype(BOLD_TTF if weight == "b" else REG_TTF,
                               max(6, int(round(size * SS))))
        _face_cache[key] = f
    return f


def span(txt, f):
    """Width of txt in logical pixels."""
    return f.getlength(txt) / SS


def wrap_text(txt, f, limit, max_lines):
    """Word-wrap txt into at most max_lines lines no wider than limit.

    A newline in txt forces a line break (the caller uses it to kill orphans).
    """
    if not txt:
        return []
    lines = []
    for chunk in txt.split("\n"):
        current = ""
        for word in chunk.split():
            trial = word if not current else current + " " + word
            if span(trial, f) <= limit:
                current = trial
                continue
            if current:
                lines.append(current)
                current = ""
            if span(word, f) > limit:          # unbreakable long token
                cut = len(word)
                while cut > 1 and span(word[:cut], f) > limit:
                    cut -= 1
                lines.append(word[:cut])
                word = word[cut:]
            current = word
        if current:
            lines.append(current)
    if len(lines) > max_lines:
        return None
    if any(span(ln, f) > limit + 0.01 for ln in lines):
        return None
    return lines


def shrink_to_fit(txt, weight, size, limit, floor=8.0):
    """Largest size at or below `size` that keeps txt on one line."""
    s = size
    while s > floor and span(txt, face(weight, s)) > limit:
        s -= 0.25
    return s


def centre_line(d, txt, weight, size, cy, colour, limit=CANVAS - 24, floor=8.0):
    s = shrink_to_fit(txt, weight, size, limit, floor)
    d.text((CANVAS * SS / 2, cy * SS), txt, font=face(weight, s),
           fill=colour, anchor="mm")
    return s


def emit_lines(d, x, y, lines, f, colour, leading):
    for ln in lines:
        d.text((x * SS, y * SS), ln, font=f, fill=colour)
        y += leading

# ------------------------------------------------------------------ shapes


def rect(d, x0, y0, x1, y1, fill=None, edge=None, lw=1.0):
    d.rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=fill,
                outline=edge, width=max(1, int(round(lw * SS))))


def rounded(d, x0, y0, x1, y1, rad, fill=None, edge=None, lw=1.0):
    d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], radius=rad * SS,
                        fill=fill, outline=edge,
                        width=max(1, int(round(lw * SS))))


def disc(d, cx, cy, r, fill=None, edge=None, lw=1.0):
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS],
              fill=fill, outline=edge, width=max(1, int(round(lw * SS))))


def blob(d, points, fill=None, edge=None, lw=1.0):
    pts = [(x * SS, y * SS) for x, y in points]
    d.polygon(pts, fill=fill, outline=edge)
    if edge and lw:
        d.line(pts + [pts[0]], fill=edge, width=max(1, int(round(lw * SS))),
               joint="curve")


def stroke(d, points, colour, lw=1.0):
    d.line([(x * SS, y * SS) for x, y in points], fill=colour,
           width=max(1, int(round(lw * SS))), joint="curve")


def curved(d, x0, y0, x1, y1, start, end, colour, lw=1.0):
    d.arc([x0 * SS, y0 * SS, x1 * SS, y1 * SS], start, end, fill=colour,
          width=max(1, int(round(lw * SS))))


def quad_curve(p0, p1, p2, steps=32):
    out = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def waves(d, w, ys, colour, lw, amp=2.0, period=19.0):
    for k, y in enumerate(ys):
        pts = [(x, y + amp * math.sin((x + k * 23) / period))
               for x in range(0, int(w) + 5, 4)]
        stroke(d, pts, colour, lw)

# ---------------------------------------------------------- feature scenes


def scene_strait(img, d, w, h):
    """Coast guard ship firing a water cannon at a small boat."""
    rect(d, 0, 0, w, 42, (178, 208, 230))
    rect(d, 0, 42, w, h, (32, 96, 148))
    stroke(d, [(0, 42), (w, 42)], (212, 230, 242), 1.1)
    for cx, cy, cw in ((26, 14, 40), (96, 9, 34), (210, 16, 44)):
        disc(d, cx, cy, cw * 0.28, (204, 224, 238))
        disc(d, cx + cw * 0.6, cy + 1, cw * 0.22, (204, 224, 238))
    waves(d, w, (52, 63, 74, 85), (58, 124, 172), 1.0)

    # small boat, bow to the right
    blob(d, [(16, 62), (80, 60), (74, 75), (22, 77)], (244, 244, 240),
         (116, 126, 136), 1.1)
    blob(d, [(18, 68), (78, 66), (75, 72), (20, 74)], (42, 82, 132))
    rect(d, 32, 48, 58, 62, (234, 236, 234), (116, 126, 136), 1.0)
    rect(d, 35, 51, 43, 56, (50, 82, 120))
    rect(d, 48, 51, 56, 56, (50, 82, 120))
    stroke(d, [(64, 48), (64, 30)], (120, 130, 140), 1.3)
    blob(d, [(64, 30), (77, 33), (64, 38)], (198, 66, 58))

    # water cannon: one band that narrows along its arc
    jet = quad_curve((196, 46), (150, 26), (88, 62), 92)
    upper, lower = [], []
    for i, (x, y) in enumerate(jet):
        r = 4.8 - 3.1 * (i / len(jet)) ** 0.75
        upper.append((x, y - r))
        lower.append((x, y + r))
    blob(d, upper + lower[::-1], (238, 248, 252))
    ox, oy = 88, 62
    for ang in (-62, -40, -22, 0, 20, 42, 66):
        a = math.radians(ang)
        stroke(d, [(ox, oy), (ox + 12 * math.cos(a), oy - 9 * math.sin(a))],
               (246, 251, 254), 1.0)
    for x, y, r in ((80, 50, 1.4), (94, 48, 1.1), (76, 74, 1.6),
                    (100, 74, 1.2), (68, 60, 1.1)):
        disc(d, x, y, r, (246, 251, 254))

    # coast guard ship, bow to the left
    blob(d, [(176, 62), (316, 62), (306, 88), (184, 88)], (112, 126, 140),
         (60, 70, 82), 1.2)
    blob(d, [(176, 62), (316, 62), (314, 68), (178, 68)], (232, 236, 240))
    rect(d, 194, 82, 306, 85, (76, 86, 98))
    rect(d, 206, 40, 258, 62, (238, 241, 244), (84, 94, 106), 1.1)
    rect(d, 210, 44, 254, 48, (44, 72, 104))
    rect(d, 210, 52, 236, 56, (44, 72, 104))
    rect(d, 262, 36, 270, 44, (108, 122, 136))
    stroke(d, [(266, 36), (266, 16)], (88, 98, 110), 1.6)
    stroke(d, [(266, 17), (282, 23)], (176, 62, 56), 2.0)
    stroke(d, [(184, 52), (172, 48)], (84, 94, 106), 2.6)
    disc(d, 168, 46, 3.6, (150, 160, 170))
    stroke(d, [(182, 88), (160, 92), (142, 93)], (232, 242, 248), 2.0)
    stroke(d, [(306, 88), (324, 91)], (232, 242, 248), 1.6)


def scene_hiv(img, d, w, h):
    """A syringe and a green shield over the outline of Africa."""
    rect(d, 0, 0, w, h, (232, 240, 230))
    rect(d, 0, 0, w, h * 0.45, (226, 237, 226))
    outline = [(-17, 15), (-16, 21), (-10, 27), (-5, 32), (0, 34), (10, 37),
               (20, 32), (25, 31), (32, 31), (35, 24), (37, 18), (39, 15),
               (43, 11), (48, 11), (51, 12), (48, 5), (43, -1), (40, -8),
               (40, -15), (36, -22), (33, -26), (30, -30), (26, -34),
               (20, -35), (17, -29), (14, -23), (12, -17), (9, -4), (9, 3),
               (3, 5), (-4, 5), (-8, 4), (-13, 8)]
    ox, oy, kx, ky = w * 0.58, h * 0.50, 1.02, 0.96
    blob(d, [(ox + lon * kx, oy - lat * ky) for lon, lat in outline],
         (210, 200, 172), (188, 176, 146), 1.0)

    # shield, top right
    sx, sy, sw, sh = w - 74, 8, 44, 54
    shield = [(sx + sw / 2, sy), (sx + sw, sy + sh * 0.28),
              (sx + sw * 0.86, sy + sh * 0.74),
              (sx + sw / 2, sy + sh),
              (sx + sw * 0.14, sy + sh * 0.74),
              (sx, sy + sh * 0.28)]
    blob(d, shield, (46, 125, 79), (26, 88, 56), 1.4)
    stroke(d, [(sx + sw * 0.30, sy + sh * 0.50),
               (sx + sw * 0.45, sy + sh * 0.67),
               (sx + sw * 0.73, sy + sh * 0.36)], WHITE, 3.2)

    # syringe pointing up and right
    ax, ay = 22, h - 18
    bx, by = w * 0.60, h * 0.30
    vx, vy = bx - ax, by - ay
    length = math.hypot(vx, vy)
    ux, uy = vx / length, vy / length
    nx, ny = -uy, ux

    def at(t, off=0.0):
        return (ax + ux * length * t + nx * off, ay + uy * length * t + ny * off)

    half = 8.4
    blob(d, [at(0.24, half), at(0.70, half), at(0.70, -half), at(0.24, -half)],
         (250, 251, 249), (106, 114, 122), 1.2)
    blob(d, [at(0.30, half - 1.5), at(0.68, half - 1.5),
             at(0.68, -half + 1.5), at(0.30, -half + 1.5)], (194, 224, 214))
    for k in range(5):
        t = 0.30 + k * 0.065
        stroke(d, [at(t, half), at(t, half - 4.0)], (126, 136, 144), 0.8)
    stroke(d, [at(0.24, half + 3.2), at(0.24, -half - 3.2)], (106, 114, 122), 2.8)
    stroke(d, [at(0.10, 0), at(0.24, 0)], (148, 156, 164), 2.2)
    stroke(d, [at(0.10, half + 2.6), at(0.10, -half - 2.6)], (106, 114, 122), 2.8)
    stroke(d, [at(0.70, 0), at(1.12, 0)], (118, 126, 134), 1.5)
    tip = at(1.14, 0)
    disc(d, tip[0], tip[1], 1.9, (92, 164, 144))
    disc(d, tip[0] + 3.4, tip[1] + 1.4, 1.6, (92, 164, 144))


def scene_space(img, d, w, h):
    """A probe sampling a lumpy asteroid, deep space behind."""
    rect(d, 0, 0, w, h, (10, 15, 30))
    rng = random.Random(19)
    for _ in range(64):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(0.45, 1.25)
        tone = rng.randint(150, 245)
        disc(d, x, y, r, (tone, tone, min(255, tone + 7)))
    # asteroid
    cx, cy, base = 80, 50, 30
    edge = []
    for i in range(13):
        a = 2 * math.pi * i / 13
        rad = base * (0.88 + 0.14 * math.sin(i * 2.1 + 0.8))
        edge.append((cx + rad * math.cos(a) * 1.05, cy + rad * math.sin(a) * 0.86))
    blob(d, [(x - 2, y - 2) for x, y in edge], (142, 139, 130))
    blob(d, edge, (114, 112, 106), (76, 74, 70), 1.1)
    disc(d, cx - 13, cy - 6, 7.5, (88, 86, 80))
    disc(d, cx + 7, cy + 9, 6.0, (76, 74, 70))
    disc(d, cx + 9, cy - 14, 5.2, (98, 96, 90))
    disc(d, cx - 17, cy + 12, 4.4, (102, 100, 94))
    # probe
    rect(d, 232, 34, 272, 62, (198, 168, 98), (124, 100, 50), 1.2)
    rect(d, 236, 38, 268, 45, (62, 74, 98))
    rect(d, 236, 50, 268, 57, (176, 148, 84))
    for x0, x1 in ((184, 228), (276, 320)):
        rect(d, x0, 36, x1, 56, (46, 74, 122), (26, 44, 78), 1.0)
        for k in (1, 2):
            xk = x0 + (x1 - x0) * k / 3.0
            stroke(d, [(xk, 36), (xk, 56)], (78, 116, 168), 0.7)
        stroke(d, [(x0, 46), (x1, 46)], (78, 116, 168), 0.7)
    stroke(d, [(228, 44), (232, 44)], (150, 156, 164), 1.5)
    stroke(d, [(272, 44), (276, 44)], (150, 156, 164), 1.5)
    dome = [(252 + 9.5 * math.cos(math.radians(a)),
             25 + 6.5 * math.sin(math.radians(a))) for a in range(180, 361, 20)]
    blob(d, dome, (208, 214, 222), (138, 146, 156), 1.1)
    stroke(d, [(245, 25), (259, 25)], (150, 158, 168), 1.0)
    stroke(d, [(252, 25), (252, 34)], (176, 182, 190), 1.2)
    stroke(d, [(265, 34), (279, 20)], (186, 192, 200), 1.3)
    disc(d, 281, 18, 2.6, (212, 218, 226))
    # sampling arm and dust
    stroke(d, [(232, 56), (198, 65), (164, 63), (128, 57)], (176, 182, 190), 2.3)
    stroke(d, [(232, 60), (202, 67)], (208, 212, 218), 1.0)
    disc(d, 196, 66, 4.0, (150, 156, 164))
    blob(d, [(128, 57), (113, 53), (113, 61)], (206, 210, 216),
         (150, 156, 164), 0.9)
    for x, y, r in ((110, 48, 1.5), (106, 57, 1.9), (112, 66, 1.3),
                    (100, 53, 1.1)):
        disc(d, x, y, r, (196, 190, 170))

# -------------------------------------------------------------- small art


def scene_mine(img, d, w, h):
    rect(d, 0, 0, w, 46, (198, 206, 214))
    blob(d, [(0, h), (0, 52), (22, 44), (46, 50), (w, 44), (w, h)],
         (150, 118, 86))
    blob(d, [(0, h), (0, 70), (26, 62), (w, 66), (w, h)], (120, 92, 66))
    stroke(d, [(20, 66), (29, 12)], (56, 56, 58), 2.4)
    stroke(d, [(43, 68), (34, 12)], (56, 56, 58), 2.4)
    stroke(d, [(25, 50), (38, 50)], (56, 56, 58), 1.5)
    stroke(d, [(27, 36), (36, 36)], (56, 56, 58), 1.5)
    stroke(d, [(23, 58), (35, 32)], (56, 56, 58), 1.1)
    stroke(d, [(41, 60), (31, 32)], (56, 56, 58), 1.1)
    disc(d, 31.5, 9, 6.0, (92, 90, 86), (46, 46, 48), 1.4)
    stroke(d, [(31.5, 9), (31.5, 66)], (96, 92, 84), 0.9)
    rect(d, 29, 66, 34, 72, (86, 84, 78))
    rect(d, 46, 56, 70, 74, (98, 98, 96), (56, 56, 58), 1.0)
    blob(d, [(44, 56), (58, 46), (72, 56)], (128, 74, 60), (72, 46, 40), 1.0)
    rect(d, 54, 64, 60, 74, (46, 46, 48))
    stroke(d, [(0, 78), (w, 76)], (96, 82, 66), 1.4)


def scene_boat(img, d, w, h):
    rect(d, 0, 0, w, 52, (24, 42, 74))
    disc(d, 55, 12, 7.0, (234, 231, 208))
    rect(d, 0, 52, w, h, (16, 50, 88))
    waves(d, w, (56, 67, 78), (50, 100, 146), 1.3, amp=2.6, period=13.0)
    blob(d, [(7, 54), (57, 48), (66, 58), (56, 66), (12, 64)],
         (232, 228, 218), (118, 126, 138), 1.2)
    blob(d, [(11, 58), (56, 52), (60, 57), (14, 62)], (52, 90, 140))
    rect(d, 24, 40, 44, 54, (238, 238, 230), (118, 126, 138), 1.0)
    rect(d, 27, 43, 41, 48, (44, 72, 108))
    stroke(d, [(46, 40), (46, 25)], (150, 156, 164), 1.3)
    blob(d, [(46, 25), (60, 29), (46, 34)], (198, 92, 78))
    for x, y, r in ((4, 66, 2.1), (2, 74, 2.5), (66, 62, 2.1),
                    (70, 70, 2.4), (34, 70, 1.7), (26, 74, 1.3)):
        disc(d, x, y, r, (210, 230, 244))
    stroke(d, [(10, 70), (28, 72)], (210, 230, 244), 1.1)


def scene_football(img, d, w, h):
    rect(d, 0, 0, w, h, (52, 116, 62))
    for i in range(0, int(w) + 12, 20):
        rect(d, i, 0, i + 10, h, (46, 106, 56))
    stroke(d, [(0, 62), (w, 62)], (222, 232, 220), 1.3)
    curved(d, -22, 22, 26, 66, 0, 360, (222, 232, 220), 1.1)
    stroke(d, [(52, 18), (52, 74)], (246, 246, 242), 2.8)
    stroke(d, [(52, 18), (w, 18)], (246, 246, 242), 2.8)
    stroke(d, [(52, 74), (w, 74)], (246, 246, 242), 2.8)
    for x in range(56, int(w), 11):
        stroke(d, [(x, 18), (x, 74)], (204, 216, 206), 0.6)
    for y in range(28, 74, 11):
        stroke(d, [(52, y), (w, y)], (204, 216, 206), 0.6)
    disc(d, 24, 62, 16.0, WHITE, (70, 70, 70), 1.2)
    blob(d, [(24, 54), (31, 58), (28, 66), (20, 66), (17, 58)], (38, 38, 42))
    stroke(d, [(24, 54), (24, 47)], (70, 70, 70), 1.0)
    stroke(d, [(31, 58), (38, 55)], (70, 70, 70), 1.0)
    stroke(d, [(17, 58), (10, 55)], (70, 70, 70), 1.0)
    stroke(d, [(28, 66), (31, 72)], (70, 70, 70), 1.0)
    stroke(d, [(20, 66), (17, 72)], (70, 70, 70), 1.0)


def scene_quantum(img, d, w, h):
    rect(d, 0, 0, w, h, (16, 28, 48))
    teal = (50, 108, 122)
    for path in ([(0, 18), (20, 18), (28, 26), (28, 44)],
                 [(0, 38), (12, 38), (18, 44), (18, 62), (30, 74)],
                 [(w, 14), (56, 14), (48, 22), (48, 34)],
                 [(w, 38), (66, 38), (60, 44), (60, 56)],
                 [(w, 78), (64, 78), (56, 70), (56, 58)]):
        stroke(d, path, teal, 1.2)
    for x, y in ((28, 44), (18, 62), (48, 34), (60, 56), (56, 58)):
        disc(d, x, y, 2.0, (106, 204, 194))
    rounded(d, 20, 46, 56, 80, 4, (198, 164, 74), (130, 102, 42), 1.4)
    curved(d, 27, 26, 49, 54, 180, 360, (198, 164, 74), 3.2)
    stroke(d, [(27, 40), (27, 48)], (198, 164, 74), 3.2)
    stroke(d, [(49, 40), (49, 48)], (198, 164, 74), 3.2)
    disc(d, 38, 56, 4.0, (44, 40, 34))
    blob(d, [(35, 56), (41, 56), (39.5, 68), (36.5, 68)], (44, 40, 34))


def scene_ballot(img, d, w, h):
    rect(d, 0, 0, w, h, (238, 232, 216))
    rect(d, 0, 74, w, h, (212, 202, 180))
    blob(d, [(24, 8), (52, 8), (52, 62), (24, 62)], (252, 251, 246),
         (122, 120, 112), 1.0)
    for y in (15, 22, 29):
        stroke(d, [(29, y), (47, y)], (150, 148, 140), 1.0)
    stroke(d, [(29, 40), (36, 47), (46, 34)], (44, 118, 74), 1.7)
    rounded(d, 9, 56, 67, 80, 2.5, (38, 60, 94), (20, 34, 58), 1.2)
    rect(d, 9, 56, 67, 62, (26, 44, 74))
    rect(d, 15, 57, 61, 60, (12, 22, 40))
    rounded(d, 24, 67, 52, 77, 1.5, (214, 218, 226))
    stroke(d, [(29, 71), (47, 71)], (60, 76, 100), 1.3)
    stroke(d, [(29, 74), (42, 74)], (60, 76, 100), 1.1)


def scene_factory(img, d, w, h):
    rect(d, 0, 0, w, h, (224, 232, 234))
    disc(d, 22, 12, 8.0, (236, 240, 240))
    disc(d, 40, 16, 6.0, (236, 240, 240))
    rect(d, 6, 52, 68, 78, (86, 96, 104), (52, 60, 68), 1.0)
    blob(d, [(6, 52), (20, 43), (42, 52), (56, 43), (68, 52)],
         (104, 86, 78), (58, 48, 44), 1.0)
    for x in (12, 28, 54):
        rect(d, x, 24, x + 6, 52, (120, 112, 104), (58, 52, 48), 0.9)
        rect(d, x - 0.5, 22, x + 6.5, 26, (150, 90, 78))
    rect(d, 10, 58, 20, 66, (198, 216, 220))
    rect(d, 28, 58, 38, 66, (198, 216, 220))
    rect(d, 52, 60, 64, 66, (198, 216, 220))
    blob(d, [(42, 80), (49, 64), (61, 56), (72, 62), (70, 74), (58, 81)],
         (56, 130, 72), (32, 94, 50), 1.0)
    stroke(d, [(46, 79), (67, 63)], (30, 88, 46), 1.1)
    for t in (0.35, 0.55, 0.75):
        x = 46 + (67 - 46) * t
        y = 79 - (79 - 63) * t
        stroke(d, [(x, y), (x + 6, y - 4)], (30, 88, 46), 0.7)
    stroke(d, [(0, 78), (w, 76)], (168, 178, 182), 1.1)


UKRAINE_SHAPE = [(22.1, 48.4), (23.2, 51.5), (24.1, 51.9), (25.5, 51.4),
                 (27.3, 51.7), (28.6, 52.1), (30.5, 52.0), (32.1, 52.2),
                 (33.7, 52.3), (35.5, 51.3), (37.6, 51.0), (39.9, 49.9),
                 (40.2, 48.3), (39.8, 47.2), (38.3, 47.1), (37.0, 46.7),
                 (35.3, 46.4), (34.5, 45.9), (33.6, 46.1), (32.5, 46.2),
                 (31.6, 46.6), (30.6, 46.4), (29.7, 45.4), (28.9, 45.3),
                 (28.4, 45.5), (27.9, 46.5), (26.9, 46.9), (26.2, 47.6),
                 (24.9, 47.6), (23.8, 48.0), (22.8, 47.9), (22.2, 48.4)]


def scene_ukraine(img, d, w, h):
    """Ukraine in its flag colours under a bold arrow pointing up."""
    rect(d, 0, 0, w, h, (232, 238, 244))
    lon0, lon1, lat0, lat1 = 21.5, 40.8, 44.6, 52.6
    pad = 5

    def place(lon, lat):
        return (pad + (lon - lon0) / (lon1 - lon0) * (w - 2 * pad),
                pad + (lat1 - lat) / (lat1 - lat0) * (h - 2 * pad))

    shape = [place(lon, lat) for lon, lat in UKRAINE_SHAPE]
    blob(d, shape, (0, 87, 183), (16, 60, 120), 1.0)
    yellow = Image.new("RGB", img.size, (255, 213, 0))
    mask = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(mask)
    md.polygon([(x * SS, y * SS) for x, y in shape], fill=255)
    band = Image.new("L", img.size, 0)
    bd = ImageDraw.Draw(band)
    bd.rectangle([0, int(h * 0.54 * SS), img.size[0], img.size[1]], fill=255)
    img.paste(yellow, (0, 0), ImageChops.multiply(mask, band))
    blob(d, shape, None, (16, 60, 120), 1.2)
    # arrow: up and slightly right, clear of the map edge
    ax, ay = 22, 68
    bx, by = 30, 20
    stroke(d, [(ax, ay), (bx, by)], (179, 53, 44), 5.0)
    blob(d, [(bx - 8, by + 9), (bx, by - 6), (bx + 8, by + 9)],
         (179, 53, 44))
    stroke(d, [(ax, ay), (bx, by)], (179, 53, 44), 5.0)


def scene_finland(img, d, w, h):
    """A wire fence and a watchtower on a snowy border at night."""
    rect(d, 0, 0, w, 62, (26, 38, 54))
    rect(d, 0, 62, w, h, (232, 236, 242))
    stroke(d, [(0, 62), (w, 62)], (204, 212, 224), 1.2)
    for x in (5, 23, 41, 59):
        stroke(d, [(x, 46), (x, 78)], (92, 84, 74), 2.2)
    for y in (52, 60, 68):
        stroke(d, [(0, y), (w, y)], (150, 150, 146), 0.9)
    for x in range(2, int(w), 9):
        stroke(d, [(x, 52), (x + 4, 60)], (150, 150, 146), 0.6)
    # tower
    stroke(d, [(48, 30), (44, 76)], (64, 64, 66), 2.0)
    stroke(d, [(68, 30), (72, 76)], (64, 64, 66), 2.0)
    stroke(d, [(50, 46), (67, 46)], (64, 64, 66), 1.2)
    rect(d, 44, 20, 72, 32, (78, 80, 84), (44, 46, 50), 1.2)
    rect(d, 48, 22, 68, 26, (206, 216, 226))
    blob(d, [(42, 20), (58, 11), (74, 20)], (96, 70, 58), (48, 40, 36), 1.0)
    disc(d, 70, 28, 2.2, (250, 240, 180))
    stroke(d, [(72, 28), (w, 6)], (250, 240, 180), 0.8)
    blob(d, [(30, 76), (34, 62), (38, 76)], (52, 82, 64))
    blob(d, [(36, 76), (40, 58), (44, 76)], (44, 72, 56))


def scene_chip(img, d, w, h):
    """A processor package on a dark board, traces and gold pins."""
    rect(d, 0, 0, w, h, (22, 38, 34))
    for path in ([(0, 16), (14, 16), (18, 24)], [(0, 68), (14, 68), (18, 60)],
                 [(w, 20), (62, 20), (58, 28)], [(w, 66), (62, 66), (58, 58)]):
        stroke(d, path, (56, 110, 96), 1.0)
    for x, y in ((14, 16), (14, 68), (62, 20), (62, 66)):
        disc(d, x, y, 1.6, (198, 164, 74))
    rounded(d, 16, 28, 58, 62, 3.0, (58, 60, 64), (28, 30, 34), 1.2)
    rect(d, 22, 34, 52, 56, (40, 44, 48))
    for i in range(5):
        y = 32 + i * 6.5
        rect(d, 12, y, 16, y + 2.4, (198, 164, 74))
        rect(d, 58, y, 62, y + 2.4, (198, 164, 74))
    for i in range(4):
        x = 21 + i * 9
        rect(d, x, 24, x + 2.4, 28, (198, 164, 74))
    rect(d, 28, 40, 46, 50, (34, 94, 92))
    for x in (31, 35, 39, 43):
        stroke(d, [(x, 40), (x, 50)], (86, 160, 150), 0.6)
    stroke(d, [(28, 45), (46, 45)], (86, 160, 150), 0.6)
    disc(d, 21, 55, 2.2, (198, 164, 74))

# ------------------------------------------------------------- dotted world


def point_in_poly(x, y, pts):
    hit = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y):
            cut = (xj - xi) * (y - yi) / (yj - yi) + xi
            if x < cut:
                hit = not hit
        j = i
    return hit


LANDMASS = [
    # north america, with a clean central-american return path
    [(-168, 65), (-160, 71), (-148, 71), (-132, 70), (-118, 71), (-104, 71),
     (-92, 70), (-82, 68), (-78, 62), (-70, 60), (-64, 60), (-58, 52),
     (-66, 48), (-70, 44), (-74, 40), (-76, 36), (-80, 32), (-81, 27),
     (-84, 30), (-90, 29), (-95, 29), (-97, 26), (-97, 22), (-94, 18),
     (-90, 16), (-86, 15), (-83, 9), (-85, 11), (-90, 13), (-95, 15),
     (-100, 17), (-105, 21), (-110, 24), (-114, 29), (-117, 33), (-121, 36),
     (-124, 41), (-124, 48), (-128, 54), (-134, 57), (-142, 60), (-152, 59),
     (-162, 55), (-166, 60)],
    # greenland
    [(-44, 60), (-29, 68), (-21, 72), (-30, 78), (-46, 82), (-58, 80),
     (-56, 68)],
    # south america
    [(-81, 8), (-75, 11), (-68, 11), (-60, 10), (-52, 5), (-44, -2),
     (-35, -6), (-38, -13), (-40, -20), (-45, -23), (-48, -27), (-58, -34),
     (-62, -40), (-65, -45), (-68, -52), (-73, -54), (-75, -46), (-73, -38),
     (-71, -30), (-70, -20), (-75, -15), (-79, -6), (-81, 0), (-79, 6)],
    # africa
    [(-17, 15), (-16, 21), (-10, 27), (-5, 32), (0, 34), (10, 37), (20, 32),
     (25, 31), (32, 31), (35, 24), (37, 18), (39, 15), (43, 11), (48, 11),
     (51, 12), (48, 5), (43, -1), (40, -8), (40, -15), (36, -22), (33, -26),
     (30, -30), (26, -34), (20, -35), (17, -29), (14, -23), (12, -17),
     (9, -4), (9, 3), (3, 5), (-4, 5), (-8, 4), (-13, 8)],
    # europe and asia
    [(-9, 37), (-9, 43), (-2, 43.5), (-1, 46), (-4, 48.5), (2, 51), (4, 53),
     (8, 54), (10, 57), (5, 59), (12, 65), (20, 69), (28, 70), (40, 68),
     (55, 70), (70, 72), (85, 74), (100, 77), (115, 74), (130, 72),
     (145, 70), (160, 69), (178, 68), (180, 64), (170, 60), (160, 58),
     (155, 52), (150, 45), (140, 45), (135, 42), (130, 35), (126, 34),
     (122, 31), (120, 25), (110, 21), (108, 11), (104, 10), (103, 1),
     (100, 6), (96, 16), (93, 22), (89, 22), (86, 20), (80, 15), (77, 8),
     (74, 15), (70, 21), (66, 25), (61, 25), (57, 25), (52, 29), (48, 30),
     (43, 12), (39, 15), (35, 24), (32, 30), (28, 31), (24, 35), (20, 40),
     (16, 41), (13, 45), (9, 44), (3, 43), (-6, 36)],
    # australia
    [(114, -22), (113, -26), (115, -32), (118, -35), (129, -32), (138, -35),
     (147, -38), (150, -33), (153, -28), (153, -25), (146, -19), (142, -11),
     (136, -12), (130, -11), (126, -14), (122, -17), (116, -20)],
    # japan
    [(130, 31), (135, 34), (140, 36), (142, 40), (145, 44), (141, 45),
     (139, 38), (133, 33)],
    # britain and ireland
    [(-5, 50), (-5, 58), (-2, 58), (0, 52), (-3, 50)],
    [(-10, 52), (-6, 55), (-6, 52)],
    # madagascar
    [(43, -25), (50, -15), (50, -12), (45, -20)],
    # new zealand
    [(166, -46), (174, -41), (178, -38), (173, -43), (167, -45)],
    # sumatra, java, borneo, new guinea, philippines
    [(95, 5), (99, -2), (106, -6), (102, -3), (96, 2)],
    [(105, -7), (114, -8), (114, -9), (105, -8)],
    [(109, 2), (117, 4), (119, -3), (111, -3)],
    [(131, -1), (141, -3), (150, -8), (147, -9), (138, -4), (132, -3)],
    [(120, 18), (122, 14), (124, 8), (121, 6), (119, 10), (119, 15)],
]

# (number, longitude, latitude, badge dx, badge dy) -- dx/dy shift a crowded
# badge off its exact dot, joined back with a leader line.
PINS = [
    ("1", 115, 12, 0, 0),
    ("2", 27, -14, 0, 0),
    ("3", 105, 35, 0, 0),
    ("4", 66, 30, 0, 0),
    ("5", 10, 34, 0, 0),
    ("6", 0, 52, 0, 0),
    ("7", -77, 39, -30, -15),
    ("8", -15, 13, 0, 0),
    ("9", 79, 20, 0, 0),
    ("10", 31, 49, 0, 0),
    ("11", 29, 64, 0, 0),
    ("12", -74, 41, 27, 16),
]

MAP_CAPTION = [
    "1 South China Sea \u00b7 2 Zambia \u00b7 3 China \u00b7 4 Pakistan "
    "\u00b7 5 Tunisia \u00b7 6 England",
    "7 USA cyber \u00b7 8 Gambia \u00b7 9 India \u00b7 10 Ukraine "
    "\u00b7 11 Finland \u00b7 12 New York",
]

MAP_X, MAP_Y, MAP_W, MAP_H = 14.0, 706.0, 460.0, 205.0


def draw_world(d):
    def project(lon, lat):
        return (MAP_X + (lon + 170) / 360.0 * MAP_W,
                MAP_Y + (72 - lat) / 128.0 * MAP_H)

    step_x, step_y = 3.6, 3.75
    y = MAP_Y + 1.4
    while y < MAP_Y + MAP_H:
        x = MAP_X + 1.4
        while x < MAP_X + MAP_W:
            lon = (x - MAP_X) / MAP_W * 360.0 - 170.0
            lat = 72.0 - (y - MAP_Y) / MAP_H * 128.0
            for land in LANDMASS:
                if point_in_poly(lon, lat, land):
                    disc(d, x, y, 1.22, (120, 114, 98))
                    break
            x += step_x
        y += step_y

    for num, lon, lat, dx, dy in PINS:
        px, py = project(lon, lat)
        if dx or dy:
            disc(d, px, py, 1.9, (179, 53, 44))
            stroke(d, [(px, py), (px + dx * 0.55, py + dy * 0.55)],
                   (179, 53, 44), 0.9)
            px, py = px + dx, py + dy
        disc(d, px, py, 7.3, (179, 53, 44))
        disc(d, px, py, 7.3, None, WHITE, 1.1)
        d.text((px * SS, py * SS), num, font=face("b", 8.4), fill=WHITE,
               anchor="mm")

# ---------------------------------------------------------------- cards


FEATURES = [
    ("SOUTH CHINA SEA", "China water cannon hits Philippine ship",
     "Coast Guard: the Philippine vessel neared research ship Tan Suo Er Hao "
     "despite warnings", scene_strait),
    ("ZAMBIA \u00b7 HEALTH", "$40-a-year HIV shield\nreaches Zambia",
     "Lenacapavir, a twice-yearly injection, is near 100% effective; "
     "180,000+ people dosed worldwide", scene_hiv),
    ("CHINA \u00b7 SPACE", "Tianwen-2 samples\nasteroid 2016 HO3",
     "Kamoalewa is the smallest body ever sampled; its samples return in 2027",
     scene_space),
]

DIGEST = [
    ("PAKISTAN", "Gunmen seize 30 hostages at mine",
     "Reko Diq site, Balochistan", scene_mine),
    ("TUNISIA", "23 migrants die as boat sinks", "Four children among the dead",
     scene_boat),
    ("ENGLAND \u00b7 FOOTBALL", "England book World Cup\nplace, 3-0",
     "7-0 aggregate vs Ukraine", scene_football),
    ("CYBERSECURITY", "NSA, Big Tech rush quantum-proof codes",
     "AI finds a 'significant threat'", scene_quantum),
    ("GAMBIA", "Barrow seeks third term as nation votes",
     "Youth job protests backdrop", scene_ballot),
    ("INDIA", "IOC approves $1.8bn green projects",
     "500,000-ton green ammonia plant", scene_factory),
    ("UKRAINE", "Kyiv force retakes 37 settlements",
     "800+ sq km regained in 10 months (ISW)", scene_ukraine),
    ("FINLAND BORDER", "Russia builds 5 bases near border",
     "Satellite images show expansion (Reuters)", scene_finland),
    ("NEW YORK \u00b7 CHIPS", "Solidigm scraps\n$45bn chip plant",
     "SK hynix unit drops upstate NY complex", scene_chip),
]

MORE = [
    (13, "BELGIUM", "PM De Wever calls coalition budget talks for Monday"),
    (14, "GERMANY", "AfD bids to install its first state premier, Saxony-Anhalt"),
    (15, "NEW ZEALAND", "Labour wins second recount, in Wairarapa"),
    (16, "UKRAINE TALKS", "West ready for talks, asks Moscow to name a date"),
    (17, "LEBANON", "Hezbollah chief Qassem vows a protest campaign"),
    (18, "DOHA", "Qatar mediates between Washington and Tehran at forum"),
    (19, "HORMUZ", "Report: Iran hit 15 US-escorted ships in two weeks"),
    (20, "USA", "Bolton sentenced to 6 months over classified memoir material"),
    (21, "USA", "Hegseth presses Congress for a $1.5tn defence budget"),
    (22, "CUBA", "Plane drops leaflets calling for elections over Havana"),
    (23, "AI", "MI6 chief Metreweli warns of severe AI risks, urges cooperation"),
    (24, "WORLD BANK", "$100bn funding round aimed for the poorest nations"),
    (25, "LITHUANIA", "Extra troop mission on Kaliningrad border ends, 100 soldiers"),
    (26, "SABOTAGE", "Ukraine, Poland expose Russian sabotage network in Baltics"),
    (27, "US SENATE", "Vote set for 7 Dec on Ukraine Support Act with sanctions"),
    (28, "WEF", "Board offers chair to outgoing ECB chief Lagarde, from Mar 2027"),
    (29, "AI BUSINESS", "Cognition raises $3bn at a $78bn valuation for Devin agent"),
    (30, "VENEZUELA", "Opposition convoy attacked, say Dec 5 reports"),
]

MARGIN = 14.0
GUTTER = 10.0
COL_W = 325.0

FEATURE_TOP = 134.0
FEATURE_H = 218.0
ART_H = 92.0

GRID_TOP = 360.0
GRID_H = 88.0
GRID_GAP = 5.0
THUMB_W = 72.0
TEXT_PAD = 7.0


def feature_layout(tag, title, detail, scale, limit):
    ls, ts, ds = 15.0 * scale, 20.0 * scale, 15.0 * scale
    lf, tf, df = face("b", ls), face("b", ts), face("r", ds)
    if span(tag, lf) > limit:
        return None
    tl = wrap_text(title, tf, limit, 2)
    dl = wrap_text(detail, df, limit, 3)
    if tl is None or dl is None:
        return None
    lead_l, lead_t, lead_d = ls * 1.2, ts * 1.16, ds * 1.22
    height = (lead_l + 2.0 + lead_t * len(tl) + 2.0
              + lead_d * (len(dl) - 1) + df.getbbox(dl[-1])[3] / SS)
    return {"lf": lf, "tf": tf, "df": df, "tl": tl, "dl": dl,
            "ll": lead_l, "lt": lead_t, "ld": lead_d, "h": height}


def mini_layout(tag, title, detail, limit):
    ls, ts, ds = 12.5, 15.5, 12.5
    lf, tf, df = face("b", ls), face("b", ts), face("r", ds)
    if span(tag, lf) > limit:
        return None
    tl = wrap_text(title, tf, limit, 2)
    if tl is None:
        return None
    dl = wrap_text(detail, df, limit, 1) if detail else []
    if detail and dl is None:
        return None
    lead_l, lead_t, lead_d = ls * 1.20, ts * 1.17, ds * 1.24
    height = (lead_l + 2.0 + lead_t * len(tl) + 3.0
              + (lead_d * (len(dl) - 1) if dl else 0)
              + (df.getbbox(dl[-1])[3] / SS if dl else 0))
    return {"lf": lf, "tf": tf, "df": df, "tl": tl, "dl": dl,
            "ll": lead_l, "lt": lead_t, "ld": lead_d, "h": height}


def common_scale(cards, builder, limit, max_h, floor):
    scale = 1.0
    while scale >= floor:
        laid = [builder(*card[:3], scale, limit) for card in cards]
        if all(b is not None and b["h"] <= max_h for b in laid):
            return scale, laid
        scale -= 0.01
    raise RuntimeError("no common type scale fits the cards")


def paint_card(img, painter, x, y, w, h):
    art = Image.new("RGB", (int(round(w * SS)), int(round(h * SS))), WHITE)
    painter(art, ImageDraw.Draw(art), w, h)
    img.paste(art, (int(round(x * SS)), int(round(y * SS))))


def build():
    img = Image.new("RGB", (CANVAS * SS, CANVAS * SS), PAPER)
    d = ImageDraw.Draw(img)

    # masthead
    rect(d, 0, 0, CANVAS, 88, NAVY)
    rect(d, 0, 86, CANVAS, 88, GOLD)
    centre_line(d, DATE_LINE, "b", 52, 36, WHITE, CANVAS - 64)
    centre_line(d, DECK, "r", 15.5, 68, (206, 216, 230), CANVAS - 64)

    # numbers strip
    rect(d, 0, 88, CANVAS, 126, CRIMSON)
    size = 15.5
    while size > 12.0 and max(span(NUM_TOP, face("b", size)),
                              span(NUM_BOT, face("b", size))) > CANVAS - 26:
        size -= 0.25
    centre_line(d, NUM_TOP, "b", size, 102, WHITE, CANVAS - 26)
    centre_line(d, NUM_BOT, "b", size, 119, WHITE, CANVAS - 26)

    # three large features
    text_limit = COL_W - 18
    f_scale, f_cards = common_scale(FEATURES, feature_layout, text_limit,
                                    FEATURE_H - ART_H - 8, 0.92)
    for i, (tag, title, detail, painter) in enumerate(FEATURES):
        x = MARGIN + i * (COL_W + GUTTER)
        rect(d, x, FEATURE_TOP, x + COL_W, FEATURE_TOP + FEATURE_H,
             CARD_FILL, HAIRLINE, 1.0)
        paint_card(img, painter, x, FEATURE_TOP, COL_W, ART_H)
        stroke(d, [(x, FEATURE_TOP + ART_H), (x + COL_W, FEATURE_TOP + ART_H)],
               HAIRLINE, 1.0)
        blk = f_cards[i]
        top = FEATURE_TOP + ART_H + 6 + (FEATURE_H - ART_H - 10 - blk["h"]) / 2
        tx = x + 9
        d.text((tx * SS, top * SS), tag, font=blk["lf"],
               fill=LABEL_INKS[i % len(LABEL_INKS)])
        cursor = top + blk["ll"] + 2.0
        emit_lines(d, tx, cursor, blk["tl"], blk["tf"], NAVY, blk["lt"])
        cursor += blk["lt"] * len(blk["tl"]) + 2.0
        emit_lines(d, tx, cursor, blk["dl"], blk["df"], BODY, blk["ld"])

    # 3x3 pictured digest
    mini_limit = COL_W - THUMB_W - TEXT_PAD - 6
    m_scale, m_cards = 1.0, []
    for tag, title, detail, _p in DIGEST:
        blk = mini_layout(tag, title, detail, mini_limit)
        if blk is None:                        # brief: drop detail, keep title
            blk = mini_layout(tag, title, "", mini_limit)
        if blk is None:
            raise RuntimeError("digest card does not fit: " + tag)
        if blk["h"] > GRID_H - 8:
            raise RuntimeError("digest card too tall: " + tag)
        m_cards.append(blk)
    for i, (tag, title, detail, painter) in enumerate(DIGEST):
        row, col = divmod(i, 3)
        x = MARGIN + col * (COL_W + GUTTER)
        y = GRID_TOP + row * (GRID_H + GRID_GAP)
        rect(d, x, y, x + COL_W, y + GRID_H, CARD_FILL, HAIRLINE, 1.0)
        paint_card(img, painter, x, y, THUMB_W, GRID_H)
        stroke(d, [(x + THUMB_W, y), (x + THUMB_W, y + GRID_H)], HAIRLINE, 0.8)
        blk = m_cards[i]
        tx = x + THUMB_W + TEXT_PAD
        top = y + (GRID_H - blk["h"]) / 2
        d.text((tx * SS, top * SS), tag, font=blk["lf"],
               fill=LABEL_INKS[(i + 2) % len(LABEL_INKS)])
        cursor = top + blk["ll"] + 2.0
        emit_lines(d, tx, cursor, blk["tl"], blk["tf"], NAVY, blk["lt"])
        cursor += blk["lt"] * len(blk["tl"]) + 3.0
        if blk["dl"]:
            emit_lines(d, tx, cursor, blk["dl"], blk["df"], BODY, blk["ld"])

    # date-check bar
    rect(d, 14, 642, CANVAS - 14, 676, (239, 229, 205), HAIRLINE, 1.0)
    centre_line(d, CHECK_TOP, "b", 15, 652, (88, 44, 38), CANVAS - 60)
    centre_line(d, CHECK_BOT, "r", 13, 667, (74, 62, 48), CANVAS - 60)

    # map column
    d.text((MARGIN * SS, 684 * SS), "WHERE IT HAPPENED \u2014 STORIES 1-12 "
           "ON THE MAP", font=face("b", 16), fill=NAVY)
    draw_world(d)
    cy = MAP_Y + MAP_H + 5
    for row in MAP_CAPTION:
        d.text((MARGIN * SS, cy * SS), row, font=face("r", 11.5), fill=SOFT)
        cy += 13

    # list column
    stroke(d, [(490, 686), (490, 944)], HAIRLINE, 0.9)
    lx = 498.0
    d.text((lx * SS, 684 * SS), "ALSO ON SATURDAY \u2014 18 MORE STORIES",
           font=face("b", 16), fill=NAVY)
    stroke(d, [(lx, 700), (CANVAS - 14, 700)], HAIRLINE, 1.0)
    limit = CANVAS - 14 - lx
    size = 13.5                     # 14 spills past 512px; the brief allows 13.5
    widest_row = max(
        span("%d " % n, face("b", size)) + span(region, face("b", size))
        + span(" \u2014 " + text, face("r", size))
        for n, region, text in MORE)
    if widest_row > limit:
        raise RuntimeError("list row overflows at 13.5px: %.1f" % widest_row)
    pitch = 13.25
    y = 701.0
    for n, region, text in MORE:
        d.text((lx * SS, y * SS), str(n), font=face("b", size), fill=CRIMSON)
        dx = span("%d " % n, face("b", size))
        d.text(((lx + dx) * SS, y * SS), region, font=face("b", size),
               fill=NAVY)
        dx += span(region, face("b", size))
        d.text(((lx + dx) * SS, y * SS), " \u2014 " + text,
               font=face("r", size), fill=INK)
        y += pitch

    # foot
    rect(d, 0, 952, CANVAS, CANVAS, NAVY)
    centre_line(d, MARKETS, "b", 15.5, 988, WHITE, CANVAS - 24)

    out = img.resize((CANVAS, CANVAS), Image.LANCZOS)
    target = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "entry.png")
    out.save(target, format="PNG", optimize=True)
    print("wrote %s  features %.2f  list %.2f" % (target, f_scale, size))


if __name__ == "__main__":
    build()
