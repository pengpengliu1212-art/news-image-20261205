#!/usr/bin/env python3
"""Draw entry.png: the world's news of Saturday 5 December 2026 on one dense wall.

24 stories, three columns by eight rows, dated in the masthead, with the day's
market closes along the foot.  Everything is laid out in logical 1024 px units,
rendered at 2x and downsampled, so the type stays clean at small sizes.
"""

from PIL import Image, ImageDraw, ImageFont

W = H = 1024
S = 2  # supersample factor

BG = (247, 242, 231)
NAVY = (22, 40, 63)
RED = (179, 53, 44)
DETAIL = (58, 58, 54)
CARD = (255, 255, 255)
BORDER = (118, 113, 101)
WHITE = (255, 255, 255)

TAG_COLORS = [
    (179, 53, 44),
    (31, 111, 139),
    (91, 74, 138),
    (46, 125, 79),
    (192, 122, 30),
    (56, 97, 140),
]

FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
FONT_RGN = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

HEADLINE = "SATURDAY, 5 DECEMBER 2026"
SUBLINE = "THE WORLD IN ONE DAY \u2014 24 STORIES \u00b7 SIX CONTINENTS \u00b7 ONE PICTURE"
DATELINE = ("DATE CHECK: SATURDAY 5 DECEMBER 2026 \u2014 EVERY STORY BELOW WAS "
            "REPORTED ON 5 DECEMBER 2026")
MARKETS = ("MARKETS \u00b7 5 DEC: S&P 500 7,297 -1.47% \u2022 NASDAQ -2.37% "
           "\u2022 NIKKEI 225 -2.70% \u2022 BRENT $91.63 \u2022 GOLD $3,783 "
           "\u2022 BITCOIN $41,399 -13.8%")

STORIES = [
    ("SOUTH CHINA SEA",
     "China water cannon hits Philippine ship",
     "Coast Guard: Philippine vessel neared research ship Tan Suo Er Hao despite warnings"),
    ("CHINA \u00b7 SPACE",
     "Tianwen-2 samples asteroid 2016 HO3",
     "Kamoalewa is the smallest body ever sampled; its samples return in 2027"),
    ("INDIA",
     "IOC approves $1.8bn green projects",
     "Includes a 500,000-ton-a-year green ammonia plant at Nagapattinam"),
    ("PAKISTAN",
     "Gunmen seize 30 hostages at mine",
     "Separatists attack the Reko Diq copper-gold site in Balochistan, run by Barrick"),
    ("BELGIUM",
     "PM calls coalition talks for Monday",
     "De Wever seeks a budget deal to stop his government collapsing"),
    ("GERMANY",
     "AfD bids for its first state premier",
     "The party targets Saxony-Anhalt in a political milestone"),
    ("NEW ZEALAND",
     "Labour wins second election recount",
     "The Wairarapa win is a setback for Luxon's National-led bid to govern"),
    ("UKRAINE TALKS",
     "West ready for talks, asks Moscow a date",
     "US, EU, NATO, Kyiv and five European states issue a joint statement"),
    ("SAUDI ARABIA",
     "Riyadh vows response to Houthi attacks",
     "The kingdom cites civilian protection as Red Sea tension rises"),
    ("LEBANON",
     "Hezbollah chief vows protest campaign",
     "Naim Qassem opposes government moves against the group"),
    ("DOHA FORUM",
     "Qatar mediates Washington\u2013Tehran",
     "Diplomacy continues at the Doha Forum despite big obstacles"),
    ("HORMUZ REPORT",
     "Iran hit 15 escorted ships in 2 weeks",
     "Report counts attacks on US-escorted merchant ships in the strait"),
    ("GAMBIA",
     "Barrow seeks third term as nation votes",
     "Youth job protests push many to risk boat journeys to Europe"),
    ("ZAMBIA \u00b7 HEALTH",
     "$40-a-year HIV shield reaches Zambia",
     "Lenacapavir is near 100% effective; 180,000+ people dosed worldwide"),
    ("TUNISIA",
     "23 migrants die as boat sinks",
     "Four children are among the dead off the Tunisian coast"),
    ("UNITED STATES",
     "Hegseth presses $1.5tn defence budget",
     "Trump's request dwarfs the $901bn Congress approved for 2026"),
    ("UNITED STATES",
     "Bolton sentenced to 6 months in prison",
     "The ex-security adviser mishandled classified material for his memoir"),
    ("CUBA",
     "Plane drops election leaflets on Havana",
     "Leaflets calling for elections fall over the capital"),
    ("CYBERSECURITY",
     "NSA, Big Tech rush quantum-proof codes",
     "AI discoveries are called a 'significant threat' to encryption"),
    ("SPACE WARFARE",
     "China satellite weapon test 'brazen'",
     "A US admiral says the first weapon fired from orbit lifts the veil on space war"),
    ("ARTIFICIAL INTELLIGENCE",
     "MI6 chief warns of severe AI risks",
     "Blaise Metreweli urges world cooperation at the Doha Forum"),
    ("WORLD BANK",
     "$100bn round aimed for poorest nations",
     "The bank seeks to match a record funding round for the poorest countries"),
    ("WOMEN'S FOOTBALL",
     "England book World Cup place, 3\u20130",
     "A 7\u20130 aggregate win over Ukraine; Iceland reach the finals for the first time"),
    ("WOMEN'S FOOTBALL",
     "Ghana rout PNG 7\u20130, S. Africa win 3\u20130",
     "Ghana's Zakaria scores five; both sides close on 2027 World Cup places"),
]

_fonts = {}


def font(kind, size):
    """Return a cached font at a logical size, created at the supersampled size."""
    key = (kind, round(size))
    if key not in _fonts:
        path = FONT_BOLD if kind == "b" else FONT_RGN
        _fonts[key] = ImageFont.truetype(path, max(6, int(round(size * S))))
    return _fonts[key]


def text_width(txt, f):
    return f.getlength(txt) / S


def wrap(txt, f, maxw, max_lines):
    """Greedy word wrap by pixel width; split a word that is wider than the box.

    Returns the lines, or None when the text cannot be broken into max_lines
    without a line overflowing.
    """
    words = txt.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, f) <= maxw:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        cur = ""
        # a single word wider than the whole box: break it by characters
        while text_width(word, f) > maxw:
            cut = len(word)
            while cut > 1 and text_width(word[:cut], f) > maxw:
                cut -= 1
            lines.append(word[:cut])
            word = word[cut:]
        cur = word
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        return None
    if any(text_width(ln, f) > maxw + 0.01 for ln in lines):
        return None
    return lines


def typeset(tag, title, detail, s, maxw):
    """Lay one card's text out at scale s; None when any part will not fit."""
    ls, ts, ds = 15.0 * s, 18.0 * s, 14.0 * s
    lb, ft, fr = font("b", ls), font("b", ts), font("r", ds)
    if text_width(tag, lb) > maxw:
        return None
    tl = wrap(title, ft, maxw, 2)
    dl = wrap(detail, fr, maxw, 2)
    if tl is None or dl is None:
        return None
    lh, th, dh = ls * 1.12, ts * 1.16, ds * 1.18
    # ink extents, in device pixels, so the block is measured as it is painted
    top_ink = lb.getbbox(tag)[1] / S
    last_ink = fr.getbbox(dl[-1])[3] / S
    advance = (lh + 1.5 + th * len(tl) + 2.0 + dh * (len(dl) - 1))
    ink_h = advance + last_ink - top_ink
    return (lb, ft, fr, tl, dl, lh, th, dh, ink_h, top_ink)


def choose_scale(cards, maxw, max_h):
    """One type scale shared by every card, the largest whose tallest card still fits."""
    for step in range(0, 46):
        s = 1.0 - step * 0.01
        blocks = [typeset(tag, title, detail, s, maxw) for tag, title, detail in cards]
        if all(b is not None and b[-2] <= max_h for b in blocks):
            return s, blocks
    raise RuntimeError("no type scale fits every card")


def draw_lines(d, x, y, lines, f, fill, lh):
    for ln in lines:
        d.text((x * S, y * S), ln, font=f, fill=fill)
        y += lh


def fit_one_line(d, txt, kind, size, maxw, cy, fill):
    """Draw one centred line, shrinking the type until it fits the given width."""
    s = size
    f = font(kind, s)
    while text_width(txt, f) > maxw and s > 8:
        s -= 0.25
        f = font(kind, s)
    d.text((W * S / 2, cy * S), txt, font=f, fill=fill, anchor="mm")
    return s


def main():
    img = Image.new("RGB", (W * S, H * S), BG)
    d = ImageDraw.Draw(img)

    # masthead
    d.rectangle([0, 0, W * S, 108 * S], fill=NAVY)
    fit_one_line(d, HEADLINE, "b", 58, 980, 44, WHITE)
    fit_one_line(d, SUBLINE, "r", 20, 950, 85, (216, 224, 234))

    # date strip
    d.rectangle([0, 108 * S, W * S, 140 * S], fill=RED)
    fit_one_line(d, DATELINE, "b", 20, 944, 124, WHITE)

    # card grid
    M, G, TOP, BOT = 14, 10, 148, 944
    cw = (W - 2 * M - 2 * G) / 3
    ch = (BOT - TOP - 7 * G) / 8
    padx, pady = 9, 6
    maxw = cw - 2 * padx
    scale, blocks = choose_scale(STORIES, maxw, ch - 2 * pady)

    for i, (tag, title, detail) in enumerate(STORIES):
        r, c = divmod(i, 3)
        x0 = M + c * (cw + G)
        y0 = TOP + r * (ch + G)
        d.rectangle([x0 * S, y0 * S, (x0 + cw) * S, (y0 + ch) * S],
                    fill=CARD, outline=BORDER, width=max(1, S))
        lb, ft, fr, tl, dl, lh, th, dh, ink_h, top_ink = blocks[i]
        y = y0 + (ch - ink_h) / 2.0 - top_ink
        draw_lines(d, x0 + padx, y, [tag], lb, TAG_COLORS[r % 6], lh)
        y += lh + 1.5
        draw_lines(d, x0 + padx, y, tl, ft, NAVY, th)
        y += th * len(tl) + 2.0
        draw_lines(d, x0 + padx, y, dl, fr, DETAIL, dh)

    # foot
    d.rectangle([0, 952 * S, W * S, H * S], fill=NAVY)
    fit_one_line(d, MARKETS, "b", 19, 1000, 988, WHITE)

    out = img.resize((W, H), Image.LANCZOS)
    out.save("/home/hatch/workspace/makefun/news-image-20261205/work/entry.png",
             format="PNG", optimize=True)
    print("wrote entry.png; type scale %.2f" % scale)


if __name__ == "__main__":
    main()
