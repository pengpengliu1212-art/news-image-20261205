#!/usr/bin/env python3
"""Draw entry.png: the world's news of Saturday 5 December 2026, pictured.

Three feature scenes across the top, six pictured digest cards beneath them,
a number strip, a dotted world map with nine pins, twelve numbered one-liners
and the day's market closes along the foot.  The canvas is laid out in logical
1024 px units and rendered at 3x, then downsampled, so type and hairlines stay
clean.  Every illustration is drawn here with Pillow primitives.
"""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

W = H = 1024
SS = 3  # supersample factor

BG = (247, 242, 231)
NAVY = (22, 40, 63)
RED = (179, 53, 44)
WHITE = (255, 255, 255)
INK = (26, 29, 33)
DETAIL = (62, 60, 55)
CARD = (255, 255, 255)
RULE = (203, 194, 174)
MUTED = (128, 122, 106)
GOLD = (198, 156, 62)

BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

HEADLINE = "SATURDAY, 5 DECEMBER 2026"
KICKER = ("THE WORLD IN ONE DAY \u2014 21 STORIES \u00b7 SIX CONTINENTS "
          "\u00b7 ALL REPORTED ON 5 DECEMBER 2026")
NUMBERS_A = ("5 DEC IN NUMBERS: HIV DRUG $40/YEAR \u00b7 BITCOIN -13.8% TO "
             "$41,399 \u00b7 US DEFENCE ASK $1.5TN")
NUMBERS_B = ("30 HOSTAGES IN PAKISTAN \u00b7 23 DEAD OFF TUNISIA "
             "\u00b7 GHANA 7\u20130")
DATECHECK_1 = ("DATE CHECK: SATURDAY 5 DECEMBER 2026 \u00b7 SOURCES: REUTERS "
               "\u00b7 AP \u00b7 NYT \u00b7 ISW")
DATECHECK_2 = ("OFFICIAL = stated by authorities \u00b7 REPORTED = news reports "
               "\u00b7 CLAIM = one side's account")
MARKETS = ("MARKETS \u00b7 5 DEC: S&P 500 7,297 -1.47% \u2022 NASDAQ -2.37% "
           "\u2022 NIKKEI 225 -2.70% \u2022 BRENT $91.63 \u2022 GOLD $3,783 "
           "\u2022 BITCOIN $41,399 -13.8%")

TAG_COLORS = [(179, 53, 44), (31, 111, 139), (91, 74, 138),
              (46, 125, 79), (176, 106, 22), (52, 94, 140)]

# ---------------------------------------------------------------- text engine

_fonts = {}


def font(kind, size):
    key = (kind, round(size * 4))
    if key not in _fonts:
        path = BOLD if kind == "b" else REG
        _fonts[key] = ImageFont.truetype(path, max(6, int(round(size * SS))))
    return _fonts[key]


def tw(txt, f):
    return f.getlength(txt) / SS


def wrap(txt, f, maxw, max_lines):
    """Greedy word wrap; None when the text needs more than max_lines."""
    words = txt.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if tw(trial, f) <= maxw:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        cur = ""
        while tw(word, f) > maxw:            # a word wider than the box
            cut = len(word)
            while cut > 1 and tw(word[:cut], f) > maxw:
                cut -= 1
            lines.append(word[:cut])
            word = word[cut:]
        cur = word
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        return None
    if any(tw(ln, f) > maxw + 0.01 for ln in lines):
        return None
    return lines


def fit_line(txt, kind, size, maxw, lo=9.0):
    """Largest size at or below `size` at which txt fits on one line."""
    s = size
    while s > lo and tw(txt, font(kind, s)) > maxw:
        s -= 0.25
    return s


def centred(d, txt, kind, size, cy, fill, maxw=W - 24, lo=8.0):
    s = fit_line(txt, kind, size, maxw, lo)
    d.text((W * SS / 2, cy * SS), txt, font=font(kind, s),
           fill=fill, anchor="mm")
    return s


def paragraph(d, x, y, lines, f, fill, lh):
    for ln in lines:
        d.text((x * SS, y * SS), ln, font=f, fill=fill)
        y += lh


# ------------------------------------------------------------ shape helpers
# Every helper takes logical (1024-unit) coordinates and paints at SS scale.


def rect(d, box, fill=None, outline=None, width=1.0):
    d.rectangle([box[0] * SS, box[1] * SS, box[2] * SS, box[3] * SS],
                fill=fill, outline=outline,
                width=max(1, int(round(width * SS))))


def rrect(d, box, r, fill=None, outline=None, width=1.0):
    d.rounded_rectangle([box[0] * SS, box[1] * SS, box[2] * SS, box[3] * SS],
                        radius=r * SS, fill=fill, outline=outline,
                        width=max(1, int(round(width * SS))))


def oval(d, box, fill=None, outline=None, width=1.0):
    d.ellipse([box[0] * SS, box[1] * SS, box[2] * SS, box[3] * SS],
              fill=fill, outline=outline,
              width=max(1, int(round(width * SS))))


def poly(d, pts, fill=None, outline=None, width=1.0):
    pts = [(x * SS, y * SS) for x, y in pts]
    d.polygon(pts, fill=fill, outline=outline)
    if outline and width:
        d.line(pts + [pts[0]], fill=outline,
               width=max(1, int(round(width * SS))), joint="curve")


def line(d, pts, fill, width=1.0):
    d.line([(x * SS, y * SS) for x, y in pts], fill=fill,
           width=max(1, int(round(width * SS))), joint="curve")


def arc(d, box, start, end, fill, width=1.0):
    d.arc([box[0] * SS, box[1] * SS, box[2] * SS, box[3] * SS],
          start, end, fill=fill, width=max(1, int(round(width * SS))))


def bezier(p0, p1, p2, n=28):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


# --------------------------------------------------------------- the scenes


def scene_sea(d, w, h):
    """Coast guard ship firing a water cannon at a small boat."""
    rect(d, (0, 0, w, 46), (176, 208, 230))
    rect(d, (0, 46, w, h), (34, 98, 150))
    line(d, [(0, 46), (w, 46)], (208, 228, 240), 1.2)
    for band in ((18, 5), (74, 4)):
        for x0, wd in ((band[0], 34), (band[0] + 44, 26)):
            oval(d, (x0, band[1], x0 + wd, band[1] + 8), (208, 226, 238))
    # swell
    for i, y in enumerate((60, 74, 88, 100)):
        pts = [(x, y + 2.2 * math.sin((x + i * 26) / 17.0))
               for x in range(0, int(w) + 4, 4)]
        line(d, pts, (56, 122, 170), 1.1)
    # small boat, bow to the right
    hull = [(56, 70), (106, 68), (100, 84), (62, 86)]
    poly(d, hull, (246, 246, 242), (118, 128, 138), 1.1)
    poly(d, [(58, 76), (104, 74), (101, 80), (60, 82)], (44, 84, 136))
    rect(d, (70, 56, 94, 70), (232, 234, 232), (118, 128, 138), 1.0)
    rect(d, (73, 59, 80, 64), (52, 84, 122))
    rect(d, (84, 59, 91, 64), (52, 84, 122))
    line(d, [(94, 56), (94, 40)], (120, 130, 140), 1.3)
    poly(d, [(94, 40), (106, 43), (94, 47)], (196, 66, 58))
    # water cannon jet: one continuous tapered band
    jet = bezier((178, 58), (146, 38), (108, 70), 90)
    upper, lower = [], []
    for i, (x, y) in enumerate(jet):
        r = 5.0 - 2.6 * (i / len(jet)) ** 0.7
        upper.append((x, y - r))
        lower.append((x, y + r))
    poly(d, upper + lower[::-1], (238, 248, 252))
    # spray fan and droplets where the jet strikes
    ox, oy = 108, 70
    for ang in (-55, -35, -18, 4, 24, 46, 70):
        a = math.radians(ang)
        line(d, [(ox, oy), (ox + 11 * math.cos(a), oy - 8 * math.sin(a))],
             (246, 251, 254), 1.1)
    for x, y, r in ((100, 58, 1.5), (112, 56, 1.2), (94, 80, 1.7),
                    (116, 82, 1.3), (86, 66, 1.2)):
        oval(d, (x - r, y - r, x + r, y + r), (246, 251, 254))
    # coast guard ship, bow facing left
    poly(d, [(184, 70), (306, 70), (296, 96), (192, 96)], (110, 124, 138),
         (58, 68, 80), 1.2)
    poly(d, [(184, 70), (306, 70), (304, 76), (186, 76)], (230, 234, 238))
    rect(d, (198, 90, 298, 93), (74, 84, 96))
    rect(d, (218, 50, 268, 70), (238, 241, 244), (86, 96, 108), 1.1)
    rect(d, (222, 54, 264, 58), (44, 72, 104))
    rect(d, (222, 61, 248, 65), (44, 72, 104))
    rect(d, (252, 42, 260, 50), (110, 124, 138))
    line(d, [(256, 42), (256, 24)], (88, 98, 110), 1.6)
    line(d, [(256, 25), (272, 31)], (176, 62, 56), 2.0)
    rect(d, (230, 16, 234, 22), (220, 228, 236))
    # bow cannon
    line(d, [(190, 60), (178, 58)], (84, 94, 106), 2.8)
    oval(d, (173, 54, 182, 63), (152, 162, 172))
    # bow wave
    line(d, [(188, 96), (166, 100), (148, 101)], (232, 242, 248), 2.2)
    line(d, [(298, 96), (318, 99)], (232, 242, 248), 1.8)


def scene_hiv(d, w, h):
    """Syringe and green shield over a plain outline of Africa."""
    rect(d, (0, 0, w, h), (232, 240, 230))
    africa = [(-14, 14), (-16, 20), (-6, 26), (4, 33), (14, 36), (24, 32),
              (33, 31), (36, 24), (40, 16), (44, 11), (50, 12), (47, 3),
              (41, -4), (40, -12), (37, -20), (32, -27), (27, -33),
              (21, -34), (16, -28), (13, -18), (9, -4), (9, 3), (1, 6),
              (-6, 5), (-11, 6), (-14, 14)]
    # map lon/lat straight into the card's right half
    ox, oy, sx, sy = w * 0.54, h * 0.50, 1.48, 1.10
    pts = [(ox + lon * sx, oy - lat * sy) for lon, lat in africa]
    poly(d, pts, (208, 198, 170), (188, 176, 146), 1.0)
    # shield
    sx0, sy0, sw, sh = w - 78, 12, 46, 56
    shield = [(sx0 + sw / 2, sy0), (sx0 + sw, sy0 + sh * 0.30),
              (sx0 + sw * 0.86, sy0 + sh * 0.74),
              (sx0 + sw / 2, sy0 + sh),
              (sx0 + sw * 0.14, sy0 + sh * 0.74),
              (sx0, sy0 + sh * 0.30)]
    poly(d, shield, (46, 125, 79), (28, 92, 58), 1.4)
    poly(d, [(p[0], p[1]) for p in shield], (52, 138, 88))
    # tick inside the shield
    line(d, [(sx0 + sw * 0.30, sy0 + sh * 0.50),
             (sx0 + sw * 0.45, sy0 + sh * 0.66),
             (sx0 + sw * 0.72, sy0 + sh * 0.36)], WHITE, 3.4)
    # syringe, tilted, pointing up-right
    ax, ay = 26, h - 26
    bx, by = w * 0.62, h * 0.34
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux

    def p(t, off=0.0):
        return (ax + ux * L * t + nx * off, ay + uy * L * t + ny * off)

    bar = 9.0
    body0, body1 = 0.26, 0.70
    poly(d, [p(body0, bar), p(body1, bar), p(body1, -bar), p(body0, -bar)],
         (250, 251, 249), (108, 116, 124), 1.2)
    # fluid
    poly(d, [p(body0 + 0.06, bar - 1.4), p(body1 - 0.02, bar - 1.4),
             p(body1 - 0.02, -bar + 1.4), p(body0 + 0.06, -bar + 1.4)],
         (196, 224, 216))
    # graduations
    for i in range(5):
        t = body0 + 0.07 + i * 0.06
        line(d, [p(t, bar), p(t, bar - 4.2)], (128, 138, 146), 0.8)
    # flange and plunger
    line(d, [p(body0, bar + 3.5), p(body0, -bar - 3.5)], (108, 116, 124), 3.0)
    line(d, [p(body0 - 0.14, 0), p(body0, 0)], (150, 158, 166), 2.4)
    line(d, [p(body0 - 0.14, bar + 3.0), p(body0 - 0.14, -bar - 3.0)],
         (108, 116, 124), 3.0)
    # needle
    line(d, [p(body1, 0), p(1.16, 0)], (120, 128, 136), 1.6)
    tip = p(1.18, 0)
    oval(d, (tip[0] - 1.8, tip[1] - 1.8, tip[0] + 1.8, tip[1] + 1.8),
         (96, 168, 148))
    # a drop leaving the needle
    oval(d, (tip[0] + 2, tip[1] - 1, tip[0] + 5, tip[1] + 3), (96, 168, 148))


def scene_space(d, w, h):
    """Probe sampling a small irregular asteroid in deep space."""
    rect(d, (0, 0, w, h), (10, 15, 30))
    rng = random.Random(7)
    for _ in range(58):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(0.5, 1.3)
        shade = rng.randint(150, 245)
        oval(d, (x - r, y - r, x + r, y + r), (shade, shade, min(255, shade + 8)))
    # asteroid: rounded, lumpy rock
    cx, cy, rr = 82, 58, 33
    pts = []
    for i in range(12):
        a = 2 * math.pi * i / 12
        rad = rr * (0.90 + 0.12 * math.sin(i * 2.3 + 1.1))
        pts.append((cx + rad * math.cos(a) * 1.04, cy + rad * math.sin(a) * 0.88))
    poly(d, [(p[0] - 2, p[1] - 2) for p in pts], (146, 143, 134))
    poly(d, pts, (116, 114, 108), (80, 78, 74), 1.1)
    oval(d, (cx - 17, cy - 10, cx - 3, cy + 3), (90, 88, 82))
    oval(d, (cx + 4, cy + 7, cx + 17, cy + 19), (78, 76, 72))
    oval(d, (cx + 6, cy - 18, cx + 17, cy - 7), (96, 94, 88))
    oval(d, (cx - 21, cy + 11, cx - 11, cy + 20), (100, 98, 92))
    # probe: gold bus, wing panels either side, dish above
    rect(d, (236, 40, 272, 66), (198, 168, 98), (126, 102, 52), 1.2)
    rect(d, (240, 44, 268, 51), (64, 76, 100))
    rect(d, (240, 56, 268, 63), (176, 148, 84))
    for x0, x1 in ((188, 232), (276, 320)):
        rect(d, (x0, 42, x1, 62), (46, 74, 122), (26, 44, 78), 1.0)
        for k in range(1, 3):
            xk = x0 + (x1 - x0) * k / 3.0
            line(d, [(xk, 42), (xk, 62)], (78, 116, 168), 0.7)
        line(d, [(x0, 52), (x1, 52)], (78, 116, 168), 0.7)
    line(d, [(232, 50), (236, 50)], (150, 156, 164), 1.6)
    line(d, [(272, 50), (276, 50)], (150, 156, 164), 1.6)
    # dish and antenna
    dome = [(253 + 10 * math.cos(math.radians(a)),
             30 + 7 * math.sin(math.radians(a))) for a in range(180, 361, 20)]
    poly(d, dome, (208, 214, 222), (140, 148, 158), 1.1)
    line(d, [(246, 30), (260, 30)], (150, 158, 168), 1.0)
    line(d, [(253, 30), (253, 40)], (176, 182, 190), 1.2)
    line(d, [(266, 40), (280, 26)], (186, 192, 200), 1.3)
    oval(d, (278, 22, 284, 28), (212, 218, 226))
    # sampling arm reaching the asteroid
    line(d, [(236, 62), (200, 70), (166, 68), (132, 64)], (176, 182, 190), 2.4)
    line(d, [(236, 66), (204, 72)], (208, 212, 218), 1.0)
    oval(d, (196, 66, 204, 74), (150, 156, 164))
    poly(d, [(132, 64), (118, 60), (118, 68)], (206, 210, 216),
         (150, 156, 164), 0.9)
    # dust kicked up at the sample point
    for x, y, r in ((114, 55, 1.6), (110, 64, 2.0), (116, 72, 1.4),
                    (104, 60, 1.2)):
        oval(d, (x - r, y - r, x + r, y + r), (196, 190, 170))


# small card scenes, 86 x 105


def scene_mine(d, w, h):
    rect(d, (0, 0, w, h), (206, 212, 218))
    poly(d, [(0, h), (0, 66), (26, 52), (54, 62), (w, 54), (w, h)],
         (150, 118, 86))
    poly(d, [(0, h), (0, 84), (30, 74), (w, 80), (w, h)], (122, 94, 68))
    # headframe
    line(d, [(26, 74), (36, 22)], (58, 58, 60), 2.6)
    line(d, [(50, 76), (40, 22)], (58, 58, 60), 2.6)
    line(d, [(31, 58), (45, 58)], (58, 58, 60), 1.6)
    line(d, [(34, 44), (43, 44)], (58, 58, 60), 1.6)
    line(d, [(29, 66), (42, 40)], (58, 58, 60), 1.2)
    line(d, [(48, 66), (37, 40)], (58, 58, 60), 1.2)
    oval(d, (31, 14, 45, 28), (90, 88, 84), (48, 48, 50), 1.4)
    line(d, [(38, 14), (38, 20)], (70, 70, 72), 1.2)
    line(d, [(38, 20), (38, 76)], (96, 92, 84), 1.0)
    rect(d, (38, 76, 44, 84), (86, 84, 78))
    # shed
    rect(d, (56, 70, 82, 88), (96, 96, 94), (56, 56, 58), 1.0)
    poly(d, [(54, 70), (69, 60), (84, 70)], (128, 74, 60), (72, 46, 40), 1.0)
    rect(d, (64, 78, 70, 88), (46, 46, 48))
    line(d, [(0, 92), (w, 90)], (96, 82, 66), 1.4)


def scene_boat(d, w, h):
    rect(d, (0, 0, w, h), (26, 46, 78))
    oval(d, (54, 8, 70, 24), (234, 231, 208))
    rect(d, (0, 60, w, h), (18, 54, 92))
    for i, y in enumerate((64, 76, 88, 99)):
        pts = [(x, y + 3 * math.sin((x + i * 30) / 12.0))
               for x in range(0, int(w) + 3, 3)]
        line(d, pts, (52, 102, 148), 1.4)
    # listing boat, bow at the right
    poly(d, [(12, 62), (66, 56), (74, 68), (64, 78), (18, 76)],
         (232, 228, 218), (118, 126, 138), 1.2)
    poly(d, [(16, 66), (66, 60), (70, 67), (20, 73)], (54, 92, 142))
    rect(d, (32, 44, 54, 60), (238, 238, 230), (118, 126, 138), 1.0)
    rect(d, (35, 47, 51, 53), (46, 74, 110))
    line(d, [(56, 44), (56, 28)], (150, 156, 164), 1.3)
    poly(d, [(56, 28), (70, 32), (56, 37)], (198, 92, 78))
    # spray and foam
    for x, y, r in ((8, 72, 2.2), (4, 80, 2.6), (74, 70, 2.2),
                    (78, 78, 2.6), (40, 82, 1.8), (30, 86, 1.4)):
        oval(d, (x - r, y - r, x + r, y + r), (210, 230, 244))
    line(d, [(14, 84), (30, 86)], (210, 230, 244), 1.2)


def scene_football(d, w, h):
    rect(d, (0, 0, w, h), (52, 116, 62))
    for i in range(0, int(w), 22):
        rect(d, (i, 0, i + 11, h), (46, 106, 56))
    # pitch markings
    line(d, [(0, 78), (w, 78)], (222, 232, 220), 1.4)
    arc(d, (-18, 14, 34, 66), 0, 360, (222, 232, 220), 1.2)
    # goal
    line(d, [(58, 30), (58, 92)], (246, 246, 242), 3.0)
    line(d, [(58, 30), (w, 30)], (246, 246, 242), 3.0)
    line(d, [(58, 92), (w, 92)], (246, 246, 242), 3.0)
    for x in range(60, w, 12):
        line(d, [(x, 30), (x, 92)], (204, 216, 206), 0.7)
    for y in range(42, 92, 12):
        line(d, [(58, y), (w, y)], (204, 216, 206), 0.7)
    # ball
    oval(d, (16, 62, 50, 96), WHITE, (70, 70, 70), 1.2)
    poly(d, [(33, 70), (40, 75), (37, 83), (29, 83), (26, 75)], (40, 40, 44))
    line(d, [(33, 70), (33, 64)], (70, 70, 70), 1.0)
    line(d, [(40, 75), (47, 72)], (70, 70, 70), 1.0)
    line(d, [(26, 75), (19, 72)], (70, 70, 70), 1.0)
    line(d, [(37, 83), (40, 89)], (70, 70, 70), 1.0)
    line(d, [(29, 83), (26, 89)], (70, 70, 70), 1.0)


def scene_quantum(d, w, h):
    rect(d, (0, 0, w, h), (16, 28, 48))
    # circuit traces
    trace = (50, 108, 122)
    for pts in ([(0, 24), (22, 24), (30, 32), (30, 52)],
                [(0, 44), (14, 44), (20, 50), (20, 70), (34, 84)],
                [(w, 20), (62, 20), (54, 28), (54, 40)],
                [(w, 44), (72, 44), (66, 50), (66, 62)],
                [(w, 88), (70, 88), (62, 80), (62, 68)]):
        line(d, pts, trace, 1.3)
    for x, y in ((30, 52), (20, 70), (54, 40), (66, 62), (62, 68)):
        oval(d, (x - 2.2, y - 2.2, x + 2.2, y + 2.2), (108, 206, 196))
    # padlock body
    rrect(d, (24, 54, 62, 92), 4, (198, 164, 74), (132, 104, 44), 1.4)
    arc(d, (31, 34, 55, 62), 180, 360, (198, 164, 74), 3.4)
    line(d, [(31, 48), (31, 56)], (198, 164, 74), 3.4)
    line(d, [(55, 48), (55, 56)], (198, 164, 74), 3.4)
    oval(d, (39, 62, 47, 70), (44, 40, 34))
    poly(d, [(40, 68), (46, 68), (44.5, 80), (41.5, 80)], (44, 40, 34))


def scene_ballot(d, w, h):
    rect(d, (0, 0, w, h), (238, 232, 216))
    rect(d, (0, 84, w, h), (212, 202, 180))
    # ballot paper rising out of the slot
    poly(d, [(28, 16), (58, 16), (58, 70), (28, 70)], (252, 251, 246),
         (120, 118, 110), 1.0)
    for y in (24, 32, 40):
        line(d, [(33, y), (53, y)], (150, 148, 140), 1.0)
    line(d, [(33, 50), (41, 57), (52, 44)], (44, 118, 74), 1.8)
    # box, wider than tall, with a slot and a label panel
    rrect(d, (12, 64, 74, 100), 3, (38, 60, 94), (20, 34, 58), 1.2)
    rect(d, (12, 64, 74, 72), (26, 44, 74))
    rect(d, (18, 66, 68, 69), (12, 22, 40))
    rrect(d, (28, 80, 58, 96), 2, (214, 218, 226))
    line(d, [(33, 86), (53, 86)], (60, 76, 100), 1.4)
    line(d, [(33, 90), (46, 90)], (60, 76, 100), 1.2)


def scene_factory(d, w, h):
    rect(d, (0, 0, w, h), (224, 232, 234))
    oval(d, (18, 8, 34, 22), (236, 240, 240))
    oval(d, (34, 12, 48, 24), (236, 240, 240))
    # plant
    rect(d, (8, 62, 78, 96), (86, 96, 104), (52, 60, 68), 1.0)
    poly(d, [(8, 62), (22, 52), (48, 62), (64, 52), (78, 62)],
         (104, 86, 78), (58, 48, 44), 1.0)
    for x in (14, 30, 62):
        rect(d, (x, 30, x + 7, 62), (120, 112, 104), (58, 52, 48), 0.9)
        rect(d, (x - 0.5, 28, x + 7.5, 32), (150, 90, 78))
    rect(d, (12, 70, 24, 80), (198, 216, 220))
    rect(d, (30, 70, 42, 80), (198, 216, 220))
    rect(d, (60, 72, 74, 80), (198, 216, 220))
    # leaf
    poly(d, [(50, 98), (58, 80), (71, 72), (84, 77), (82, 90), (68, 99)],
         (56, 130, 72), (32, 94, 50), 1.1)
    line(d, [(54, 97), (78, 80)], (30, 88, 46), 1.2)
    for t in (0.35, 0.55, 0.75):
        x = 54 + (78 - 54) * t
        y = 97 - (97 - 80) * t
        line(d, [(x, y), (x + 7, y - 5)], (30, 88, 46), 0.7)
    line(d, [(0, 96), (w, 94)], (168, 178, 182), 1.2)


# ---------------------------------------------------------------- world map


def _inside(x, y, pts):
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y):
            xc = (xj - xi) * (y - yi) / (yj - yi) + xi
            if x < xc:
                inside = not inside
        j = i
    return inside


LAND = [
    # North America
    [(-168, 65), (-162, 71), (-150, 71), (-135, 70), (-125, 70), (-115, 71),
     (-100, 71), (-88, 70), (-80, 68), (-78, 62), (-70, 60), (-64, 60),
     (-58, 52), (-66, 48), (-70, 44), (-74, 40), (-76, 36), (-80, 32),
     (-81, 26), (-84, 30), (-90, 29), (-95, 29), (-97, 26), (-97, 22),
     (-94, 18), (-90, 16), (-86, 15), (-83, 9), (-85, 11), (-90, 13),
     (-95, 15), (-100, 17), (-105, 21), (-110, 24), (-114, 29), (-117, 33),
     (-121, 36),
     (-124, 41), (-124, 48), (-128, 54), (-133, 57), (-140, 60), (-150, 59),
     (-160, 55), (-165, 60)],
    # Greenland
    [(-45, 60), (-30, 68), (-22, 72), (-30, 78), (-45, 82), (-58, 80),
     (-56, 68)],
    # South America
    [(-81, 8), (-75, 11), (-68, 11), (-60, 10), (-52, 5), (-44, -2),
     (-35, -6), (-38, -13), (-40, -20), (-45, -23), (-48, -27), (-58, -34),
     (-62, -40), (-65, -45), (-68, -52), (-73, -54), (-75, -46), (-73, -38),
     (-71, -30), (-70, -20), (-75, -15), (-79, -6), (-81, 0), (-79, 6)],
    # Africa
    [(-17, 15), (-16, 21), (-10, 27), (-5, 32), (0, 34), (10, 37), (20, 32),
     (25, 31), (32, 31), (35, 24), (37, 18), (39, 15), (43, 11), (48, 11),
     (51, 12), (48, 5), (43, -1), (40, -8), (40, -15), (36, -22), (33, -26),
     (30, -30), (26, -34), (20, -35), (17, -29), (14, -23), (12, -17),
     (9, -4), (9, 3), (3, 5), (-4, 5), (-8, 4), (-13, 8)],
    # Europe and Asia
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
    # Australia
    [(114, -22), (113, -26), (115, -32), (118, -35), (129, -32), (138, -35),
     (147, -38), (150, -33), (153, -28), (153, -25), (146, -19), (142, -11),
     (136, -12), (130, -11), (126, -14), (122, -17), (116, -20)],
    # Japan
    [(130, 31), (135, 34), (140, 36), (142, 40), (145, 44), (141, 45),
     (139, 38), (133, 33)],
    # British Isles and Ireland
    [(-5, 50), (-5, 58), (-2, 58), (0, 52), (-3, 50)],
    [(-10, 52), (-6, 55), (-6, 52)],
    # Madagascar
    [(43, -25), (50, -15), (50, -12), (45, -20)],
    # New Zealand
    [(166, -46), (174, -41), (178, -38), (173, -43), (167, -45)],
    # Sumatra, Java, Borneo, New Guinea
    [(95, 5), (99, -2), (106, -6), (102, -3), (96, 2)],
    [(105, -7), (114, -8), (114, -9), (105, -8)],
    [(109, 2), (117, 4), (119, -3), (111, -3)],
    [(131, -1), (141, -3), (150, -8), (147, -9), (138, -4), (132, -3)],
    # Philippines
    [(120, 18), (122, 14), (124, 8), (121, 6), (119, 10), (119, 15)],
]

PINS = [
    ("1", 115, 12),   # South China Sea
    ("2", 27, -14),   # Zambia
    ("3", 105, 35),   # China, asteroid mission
    ("4", 66, 30),    # Pakistan
    ("5", 10, 34),    # Tunisia
    ("6", 0, 52),     # England
    ("7", -77, 39),   # Washington
    ("8", -15, 13),  # Gambia
    ("9", 79, 20),    # India
]

CAPTION = [
    "Map pins: 1 South China Sea \u00b7 2 Zambia \u00b7 3 China space "
    "\u00b7 4 Pakistan \u00b7 5 Tunisia",
    "6 England \u00b7 7 USA cyber \u00b7 8 Gambia \u00b7 9 India",
]


def draw_map(d, x0, y0, mw, mh):
    def proj(lon, lat):
        return (x0 + (lon + 170) / 360.0 * mw,
                y0 + (72 - lat) / 128.0 * mh)

    step_x, step_y = 5.0, 5.3
    y = y0 + 2
    while y < y0 + mh:
        x = x0 + 2
        while x < x0 + mw:
            lon = (x - x0) / mw * 360.0 - 170
            lat = 72 - (y - y0) / mh * 128.0
            if any(_inside(lon, lat, poly_) for poly_ in LAND):
                oval(d, (x - 1.55, y - 1.55, x + 1.55, y + 1.55),
                     (126, 120, 104))
            x += step_x
        y += step_y
    # pins
    for num, lon, lat in PINS:
        px, py = proj(lon, lat)
        oval(d, (px - 8.2, py - 8.2, px + 8.2, py + 8.2), (179, 53, 44))
        oval(d, (px - 8.2, py - 8.2, px + 8.2, py + 8.2), None, WHITE, 1.2)
        d.text((px * SS, py * SS), num, font=font("b", 9.2),
               fill=WHITE, anchor="mm")


# ------------------------------------------------------------------- layout


FEATURES = [
    ("SOUTH CHINA SEA", "China water cannon hits Philippine ship",
     "Coast Guard: the Philippine vessel neared research ship Tan Suo Er Hao "
     "despite warnings", scene_sea),
    ("ZAMBIA \u00b7 HEALTH", "$40-a-year HIV shield reaches Zambia",
     "Lenacapavir, a twice-yearly injection, is near 100% effective; "
     "180,000+ people dosed worldwide", scene_hiv),
    ("CHINA \u00b7 SPACE", "Tianwen-2 samples asteroid 2016 HO3",
     "Kamoalewa is the smallest body ever sampled; its samples return in 2027",
     scene_space),
]

DIGEST = [
    ("PAKISTAN", "Gunmen seize 30 hostages at mine",
     "Reko Diq copper-gold site, Balochistan", scene_mine),
    ("TUNISIA", "23 migrants die as boat sinks", "Four children among the dead",
     scene_boat),
    ("ENGLAND \u00b7 FOOTBALL", "England book World Cup place, 3\u20130",
     "7\u20130 on aggregate vs Ukraine; Iceland in first time", scene_football),
    ("CYBERSECURITY", "NSA, Big Tech rush quantum-proof codes",
     "AI discoveries a 'significant threat'", scene_quantum),
    ("GAMBIA", "Barrow seeks third term as nation votes",
     "Youth job protests backdrop to the poll", scene_ballot),
    ("INDIA", "IOC approves $1.8bn green projects",
     "500,000-ton-a-year green ammonia plant", scene_factory),
]

MORE = [
    ("10", "BELGIUM", "PM De Wever calls coalition budget talks for Monday"),
    ("11", "GERMANY", "AfD bids to install its first state premier, "
                      "Saxony-Anhalt"),
    ("12", "NEW ZEALAND", "Labour wins second recount, in Wairarapa"),
    ("13", "UKRAINE", "West ready for peace talks, asks Moscow to name a date"),
    ("14", "LEBANON", "Hezbollah chief Qassem vows a protest campaign"),
    ("15", "DOHA", "Qatar mediates between Washington and Tehran at forum"),
    ("16", "HORMUZ", "Report: Iran hit 15 US-escorted ships in two weeks"),
    ("17", "USA", "Bolton sentenced to 6 months over classified memoir "
                  "material"),
    ("18", "USA", "Hegseth presses Congress for a $1.5tn defence budget"),
    ("19", "CUBA", "Plane drops leaflets calling for elections over Havana"),
    ("20", "AI", "MI6 chief Metreweli warns of severe AI risks, urges "
                 "cooperation"),
    ("21", "WORLD BANK", "$100bn funding round aimed for the poorest nations"),
]


def feature_block(tag, title, detail, scale, maxw):
    """Typeset a feature card at `scale`; None when it cannot fit."""
    ls, ts, ds = 15.0 * scale, 20.0 * scale, 15.0 * scale
    lb, tb, db = font("b", ls), font("b", ts), font("r", ds)
    if tw(tag, lb) > maxw:
        return None
    tl = wrap(title, tb, maxw, 2)
    dl = wrap(detail, db, maxw, 3)
    if tl is None or dl is None:
        return None
    lh, th, dh = ls * 1.20, ts * 1.17, ds * 1.22
    ink_top = lb.getbbox(tag)[1] / SS
    ink_bot = db.getbbox(dl[-1])[3] / SS
    height = (lh + 2.0 + th * len(tl) + 2.5 + dh * (len(dl) - 1)
              + ink_bot - ink_top)
    return {"lb": lb, "tb": tb, "db": db, "tl": tl, "dl": dl,
            "lh": lh, "th": th, "dh": dh, "h": height, "top": ink_top}


def digest_block(tag, title, detail, scale, maxw, max_lines=2):
    ls, ts, ds = 13.0 * scale, 16.5 * scale, 13.5 * scale
    lb, tb, db = font("b", ls), font("b", ts), font("r", ds)
    if tw(tag, lb) > maxw:
        return None
    tl = wrap(title, tb, maxw, 2)
    dl = wrap(detail, db, maxw, max_lines)
    if tl is None or dl is None:
        return None
    lh, th, dh = ls * 1.22, ts * 1.18, ds * 1.24
    ink_top = lb.getbbox(tag)[1] / SS
    ink_bot = db.getbbox(dl[-1])[3] / SS
    height = (lh + 1.5 + th * len(tl) + 1.5 + dh * (len(dl) - 1)
              + ink_bot - ink_top)
    return {"lb": lb, "tb": tb, "db": db, "tl": tl, "dl": dl,
            "lh": lh, "th": th, "dh": dh, "h": height, "top": ink_top}


def pick_scale(cards, builder, maxw, max_h, floor=0.78):
    """One shared type scale, the largest at which every card fits."""
    s = 1.0
    while s >= floor:
        blocks = [builder(*card[:3], s, maxw) for card in cards]
        if all(b is not None and b["h"] <= max_h for b in blocks):
            return s, blocks
        s -= 0.01
    raise RuntimeError("no common type scale fits")


def main():
    img = Image.new("RGB", (W * SS, H * SS), BG)
    d = ImageDraw.Draw(img)

    # masthead
    rect(d, (0, 0, W, 92), NAVY)
    centred(d, HEADLINE, "b", 54, 38, WHITE, W - 60)
    centred(d, KICKER, "r", 15.5, 72, (206, 216, 230), W - 60)

    # number strip, wrapped over two centred lines at the largest size that fits
    rect(d, (0, 92, W, 134), RED)
    num_size = 15.5
    while num_size > 12.0 and max(
            tw(NUMBERS_A, font("b", num_size)),
            tw(NUMBERS_B, font("b", num_size))) > W - 26:
        num_size -= 0.25
    centred(d, NUMBERS_A, "b", num_size, 106.0, WHITE, W - 26)
    centred(d, NUMBERS_B, "b", num_size, 123.0, WHITE, W - 26)

    # three feature scenes
    M, G = 14, 10
    cw = (W - 2 * M - 2 * G) / 3.0
    fy0, fh, imgh = 140, 230, 106
    padded = cw - 18
    fscale, fblocks = pick_scale(FEATURES, feature_block, padded, fh - imgh - 10)
    for i, (tag, title, detail, painter) in enumerate(FEATURES):
        x0 = M + i * (cw + G)
        rect(d, (x0, fy0, x0 + cw, fy0 + fh), CARD, RULE, 1.0)
        art = Image.new("RGB", (int(cw * SS), imgh * SS), WHITE)
        painter(ImageDraw.Draw(art), cw, imgh)
        img.paste(art, (int(x0 * SS), int(fy0 * SS)))
        line(d, [(x0, fy0 + imgh), (x0 + cw, fy0 + imgh)], RULE, 1.0)
        blk = fblocks[i]
        blk_tag = tag
        y = fy0 + imgh + 6 - blk["top"]
        d.text(((x0 + 9) * SS, y * SS), tag, font=blk["lb"],
               fill=TAG_COLORS[i % len(TAG_COLORS)])
        y += blk["lh"] + 2.0
        paragraph(d, x0 + 9, y, blk["tl"], blk["tb"], NAVY, blk["th"])
        y += blk["th"] * len(blk["tl"]) + 2.5
        paragraph(d, x0 + 9, y, blk["dl"], blk["db"], DETAIL, blk["dh"])

    # six pictured digest cards
    dy0, dh_row, dh_gap, thumb = 376, 105, 10, 86
    dscale, dblocks = pick_scale(DIGEST, digest_block, cw - thumb - 18, dh_row - 12)
    for i, (tag, title, detail, painter) in enumerate(DIGEST):
        r, c = divmod(i, 3)
        x0 = M + c * (cw + G)
        y0 = dy0 + r * (dh_row + dh_gap)
        rect(d, (x0, y0, x0 + cw, y0 + dh_row), CARD, RULE, 1.0)
        art = Image.new("RGB", (thumb * SS, dh_row * SS), WHITE)
        painter(ImageDraw.Draw(art), thumb, dh_row)
        img.paste(art, (int(x0 * SS), int(y0 * SS)))
        blk = dblocks[i]
        tx = x0 + thumb + 9
        y = y0 + 6 - blk["top"]
        d.text((tx * SS, y * SS), tag, font=blk["lb"],
               fill=TAG_COLORS[(i + 2) % len(TAG_COLORS)])
        y += blk["lh"] + 1.5
        paragraph(d, tx, y, blk["tl"], blk["tb"], NAVY, blk["th"])
        y += blk["th"] * len(blk["tl"]) + 1.5
        paragraph(d, tx, y, blk["dl"], blk["db"], DETAIL, blk["dh"])

    # date check bar
    rect(d, (14, 604, W - 14, 640), (239, 229, 205), RULE, 1.0)
    centred(d, DATECHECK_1, "b", 15, 614.5, (88, 44, 38), W - 60)
    centred(d, DATECHECK_2, "r", 13.5, 630, (74, 62, 48), W - 60)

    # map column
    mx, my, mw, mh = 14, 674, 460, 238
    d.text((mx * SS, 646 * SS), "WHERE IT HAPPENED \u2014 STORIES 1\u20139 "
           "ON THE MAP", font=font("b", 17), fill=NAVY)
    draw_map(d, mx, my, mw, mh)
    cy = my + mh + 8
    for row in CAPTION:
        d.text((mx * SS, cy * SS), row, font=font("r", 12.0), fill=MUTED)
        cy += 13

    # list column
    lx, ly = 498, 674
    line(d, [(487, 644), (487, 944)], RULE, 0.9)
    d.text((lx * SS, 646 * SS), "ALSO ON SATURDAY \u2014 12 MORE STORIES",
           font=font("b", 17), fill=NAVY)
    line(d, [(lx, 668), (W - 14, 668)], RULE, 1.0)
    size = 15.5
    while size > 13.0:
        widest = 0
        for num, region, text in MORE:
            wpx = (tw(num + " ", font("b", size))
                   + tw(region, font("b", size))
                   + tw(" \u2014 " + text, font("r", size)))
            widest = max(widest, wpx)
        if widest <= W - 14 - lx:
            break
        size -= 0.25
    row_h = 22.4
    y = ly + 3
    for num, region, text in MORE:
        d.text((lx * SS, y * SS), num, font=font("b", size), fill=RED)
        wnum = tw(num + " ", font("b", size))
        d.text(((lx + wnum) * SS, y * SS), region, font=font("b", size),
               fill=NAVY)
        wreg = tw(region, font("b", size))
        d.text(((lx + wnum + wreg) * SS, y * SS), " \u2014 " + text,
               font=font("r", size), fill=INK)
        y += row_h

    # foot
    rect(d, (0, 952, W, H), NAVY)
    centred(d, MARKETS, "b", 18.5, 988, WHITE, W - 24)

    out = img.resize((W, H), Image.LANCZOS)
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    out.save(path, format="PNG", optimize=True)
    print("wrote %s  feature %.2f  digest %.2f  list %.2f"
          % (path, fscale, dscale, size))


if __name__ == "__main__":
    main()
