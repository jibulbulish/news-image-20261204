#!/usr/bin/env python3
"""news-image-20261204 v3 — "The World in One Day", Friday 4 December 2026.

Draws a 1024x1024 newspaper front page summing up the day's world news,
hero story: Kyiv holds a day of mourning after Russian strikes.

Python 3 standard library ONLY (no Pillow, no network, no clock, no
unseeded randomness). Everything is drawn from scratch: a bytearray canvas,
a hand-written 5x7 bitmap font, and a minimal PNG encoder (zlib + struct).

Output: entry.png in MAKEFUN_OUTPUT_DIR (default /output).
Deterministic: two runs produce byte-identical output.
"""

import os
import random
import struct
import zlib

W, H = 1024, 1024
SEED = 20261204
GRAIN_DENSITY = 0.15   # fraction of pixels touched by print grain (size tuning)
GRAIN_DELTA = 7        # max brightness jitter per grain pixel

# ---------------------------------------------------------------- palette
PAPER = (247, 242, 231)
PAPER2 = (255, 253, 246)   # card face
INK = (26, 26, 26)
GREY = (96, 94, 88)
RED = (163, 22, 33)
NAVY = (31, 56, 100)
GOLD = (217, 164, 65)
SAGE = (168, 178, 150)     # land
SAGE_DK = (120, 130, 104)  # land outline
SEA = (214, 224, 228)
DUSK1 = (35, 45, 74)
DUSK2 = (48, 62, 96)
DUSK3 = (64, 80, 118)
GLOW = (198, 158, 92)
SILH = (20, 28, 52)        # skyline silhouette
CANDLE = (240, 230, 205)
FLAME = (255, 196, 66)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 chars, '#' = ink. Written from scratch for this
# entry. Covers ASCII printable plus the bullet used as a separator.
_FONT_RAW = {
    ' ': "...../...../...../...../...../...../.....",
    '!': "..#../..#../..#../..#../..#../...../..#..",
    '"': ".#.#./.#.#./...../...../...../...../.....",
    '#': ".#.#./.#.#./#####/.#.#./#####/.#.#./.#.#.",
    '$': "..#../.####/#.#../.###./..#.#/####./..#..",
    '%': "##..#/##.#./...#./..#../.#.../#.##./#..##",
    '&': ".##../#..#./#.#../.#.../#.#.#/#..#./.##.#",
    "'": "..#../..#../.#.../...../...../...../.....",
    '(': "...##/..#../.#.../.#.../.#.../..#../...##",
    ')': "##.../..#../...#./...#./...#./..#../##...",
    '*': "...../.#.#./..#../#####/..#../.#.#./.....",
    '+': "...../..#../..#../#####/..#../..#../.....",
    ',': "...../...../...../...../.##../.##../.#...",
    '-': "...../...../...../#####/...../...../.....",
    '.': "...../...../...../...../...../.##../.##..",
    '/': "....#/....#/....#/...#./..#../.#.../.#...",
    '0': ".###./#..##/#.#.#/##..#/#...#/#...#/.###.",
    '1': "..#../.##../..#../..#../..#../..#../.###.",
    '2': ".###./#...#/....#/...#./..#../.#.../#####",
    '3': "####./....#/....#/.###./....#/....#/####.",
    '4': "...#./..##./.#.#./#..#./#####/...#./...#.",
    '5': "#####/#..../####./....#/....#/#...#/.###.",
    '6': ".###./#..../#..../####./#...#/#...#/.###.",
    '7': "#####/....#/...#./..#../..#../.#.../.#...",
    '8': ".###./#...#/#...#/.###./#...#/#...#/.###.",
    '9': ".###./#...#/#...#/.####/....#/....#/.###.",
    ':': "...../.##../.##../...../.##../.##../.....",
    ';': "...../.##../.##../...../.##../.##../.#...",
    '<': "...#./..#../.#.../#..../.#.../..#../...#.",
    '=': "...../...../#####/...../#####/...../.....",
    '>': ".#.../..#../...#./....#/..#../..#../.#...",
    '?': ".###./#...#/....#/...#./..#../...../..#..",
    '@': ".###./#...#/#.###/#.#.#/#.###/#..../.###.",
    'A': ".###./#...#/#...#/#####/#...#/#...#/#...#",
    'B': "####./#...#/#...#/####./#...#/#...#/####.",
    'C': ".####/#..../#..../#..../#..../#..../.####",
    'D': "####./#...#/#...#/#...#/#...#/#...#/####.",
    'E': "#####/#..../#..../####./#..../#..../#####",
    'F': "#####/#..../#..../####./#..../#..../#....",
    'G': ".####/#..../#..../#.###/#...#/#...#/.###.",
    'H': "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    'I': "#####/..#../..#../..#../..#../..#../#####",
    'J': "..###/...#./...#./...#./...#./#..#./.##..",
    'K': "#...#/#..#./#.#../##.../#.#../#..#./#...#",
    'L': "#..../#..../#..../#..../#..../#..../#####",
    'M': "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    'N': "#...#/##..#/##..#/#.#.#/#..##/#..##/#...#",
    'O': ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    'P': "####./#...#/#...#/####./#..../#..../#....",
    'Q': ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#",
    'R': "####./#...#/#...#/####./#.#../#..#./#...#",
    'S': ".####/#..../#..../.###./....#/....#/####.",
    'T': "#####/..#../..#../..#../..#../..#../..#..",
    'U': "#...#/#...#/#...#/#...#/#...#/#...#/.###.",
    'V': "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    'W': "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
    'X': "#...#/#...#/.#.#./..#../.#.#./#...#/#...#",
    'Y': "#...#/#...#/.#.#./..#../..#../..#../..#..",
    'Z': "#####/....#/...#./..#../.#.../#..../#####",
    '[': ".###./.#.../.#.../.#.../.#.../.#.../.###.",
    '\\': "#..../.#.../.#.../..#../...#./...#./....#",
    ']': ".###./...#./...#./...#./...#./...#./.###.",
    '^': "..#../.#.#./...../...../...../...../.....",
    '_': "...../...../...../...../...../...../#####",
    '`': ".#.../..#../...../...../...../...../.....",
    'a': "...../...../.###./....#/.####/#...#/.###.",
    'b': "#..../#..../####./#...#/#...#/#...#/####.",
    'c': "...../...../.####/#..../#..../#..../.####",
    'd': "....#/....#/.####/#...#/#...#/#...#/.####",
    'e': "...../...../.###./#...#/#####/#..../.###.",
    'f': "..##./.#..#/.#.../####./.#.../.#.../.#...",
    'g': "...../.####/#...#/#...#/.####/....#/.###.",
    'h': "#..../#..../####./#...#/#...#/#...#/#...#",
    'i': "..#../...../.##../..#../..#../..#../.###.",
    'j': "...#./...../..##./...#./...#./...#./##...",
    'k': "#..../#..../#..#./#.#../##.../#.#../#..#.",
    'l': ".##../..#../..#../..#../..#../..#../.###.",
    'm': "...../...../##.#./#.#.#/#.#.#/#.#.#/#.#.#",
    'n': "...../...../####./#...#/#...#/#...#/#...#",
    'o': "...../...../.###./#...#/#...#/#...#/.###.",
    'p': "...../...../####./#...#/#...#/####./#....",
    'q': "...../...../.####/#...#/#...#/.####/....#",
    'r': "...../...../#.##./##..#/#..../#..../#....",
    's': "...../...../.####/#..../.###./....#/####.",
    't': ".#.../.#.../####./.#.../.#.../.#.../..##.",
    'u': "...../...../#...#/#...#/#...#/#..##/.##.#",
    'v': "...../...../#...#/#...#/#...#/.#.#./..#..",
    'w': "...../...../#...#/#.#.#/#.#.#/#.#.#/.#.#.",
    'x': "...../...../#...#/.#.#./..#../.#.#./#...#",
    'y': "...../#...#/#...#/#...#/.####/....#/.###.",
    'z': "...../...../#####/....#/...#./..#../#####",
    '{': "..###/..#../..#../.##../..#../..#../..###",
    '|': "..#../..#../..#../..#../..#../..#../..#..",
    '}': "###../..#../..#../..##./..#../..#../###..",
    '~': "...../...../.##.#/#.#.#/...../...../.....",
    '\u2022': "...../...../.##../.##../...../...../.....",  # bullet
    '\u00b0': ".##../#..#./.##../...../...../...../.....",  # degree
}
FONT = {ch: rows.split('/') for ch, rows in _FONT_RAW.items()}
for _ch, _rows in FONT.items():
    assert len(_rows) == 7 and all(len(r) == 5 for r in _rows), _ch

CHAR_ADV = 6  # 5 px glyph + 1 px gap


def text_width(s, scale):
    return len(s) * CHAR_ADV * scale - scale


def wrap_text(s, scale, max_w):
    """Greedy word wrap; raises if a single word is too wide."""
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            if text_width(word, scale) > max_w:
                raise ValueError("word too wide: %r (scale %d, max %d)"
                                 % (word, scale, max_w))
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = self._off(x, y)
            self.px[o:o + 3] = bytes(c)

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            o = self._off(x0, yy)
            self.px[o:o + len(row)] = row

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c, t=1):
        self.fill_rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill_rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def disc_outline(self, cx, cy, r, c):
        for a in range(360):
            import math
            self.set(round(cx + r * math.cos(math.radians(a))),
                     round(cy + r * math.sin(math.radians(a))), c)

    def poly(self, pts, c):
        """Scanline fill of a simple polygon."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[i]), y, int(xs[i + 1]) - int(xs[i]) + 1, 1, c)

    def text(self, x, y, s, scale, c):
        """Draw text at top-left (x, y); unknown chars become blank."""
        cx = x
        for ch in s:
            rows = FONT.get(ch)
            if rows:
                for r, row in enumerate(rows):
                    for col, bit in enumerate(row):
                        if bit == '#':
                            self.fill_rect(cx + col * scale, y + r * scale,
                                           scale, scale, c)
            cx += CHAR_ADV * scale

    def text_center(self, y, s, scale, c, x0=0, x1=None):
        x1 = self.w if x1 is None else x1
        x = x0 + ((x1 - x0) - text_width(s, scale)) // 2
        self.text(x, y, s, scale, c)
        return x


# ---------------------------------------------------------------- PNG encoder
def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: None
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))

# ---------------------------------------------------------------- stories
# Every story was first reported on Friday 4 December 2026 (date in the
# reporting source, or the event itself fell on 4 Dec). Sources: AP,
# Reuters, BBC, Al Jazeera, The Guardian, Indian Express, ANI, Yonhap,
# Xinhua, DPA, Agence Europe, Euronews, NPR. ASCII text only (the
# hand-written font covers ASCII + bullet/degree).

HERO = {
    "region": "UKRAINE",
    "headline": "KYIV HOLDS DAY OF MOURNING",
    "sub": ("Russian strikes kill 13 or more. Zelenskyy urges faster aid "
            "as Kyiv lights candles for its dead."),
    "fact": "13+ LIVES LOST",
    "fact_sub": "IN THE RUSSIAN STRIKES ON THE CAPITAL",
    "note": "PRESIDENT ZELENSKYY URGES ALLIES TO SPEED UP AID.",
}

FEATURED = [
    {"region": "INDIA", "scene": "parliament",
     "headline": "PARLIAMENT PASSES WOMEN'S QUOTA BILLS",
     "sub": "Lok Sabha grows to 850 seats, a third for women."},
    {"region": "VENEZUELA", "scene": "crowd",
     "headline": "GONZALEZ RETURNS FROM EXILE",
     "sub": "Back after two years; crowds chant 'elections now' in Caracas."},
    {"region": "USA", "scene": "capitol",
     "headline": "TRUMP SIGNS PERMITTING OVERHAUL",
     "sub": "Bipartisan law signed; promotes Keystone XL pipeline."},
    {"region": "JAPAN", "scene": "jets",
     "headline": "TOKYO ON ALERT AS CHINA FLIES JETS NEAR",
     "sub": "H-6 bomber and spy planes near airspace; Tokyo on alert."},
    {"region": "USA", "scene": "chip",
     "headline": "HUANG GRILLED IN SENATE OVER SMUGGLED CHIPS",
     "sub": "Nvidia CEO admits chips were smuggled to China."},
    {"region": "GAZA", "scene": "tents",
     "headline": "RAIN FLOODS GAZA DISPLACEMENT TENTS",
     "sub": "Torrential rain submerges tents across the Strip."},
]

# (region, headline) — 22 items
LIST = [
    ("IRAN", "Iran urges UN Security Council to press US to lift naval blockade"),
    ("ITALY", "General strike halts rail, transport and schools"),
    ("NORWAY", "Labour Party removes the Nobel Peace Prize committee chair"),
    ("UAE", "UAE quits Quad on Sudan over peace approach differences"),
    ("TURKEY", "M5.5 quake strikes Corum province"),
    ("BANGLADESH", "ADB approves $350M education package"),
    ("NEPAL", "August flood toll jumps to 5,366"),
    ("EU", "EU and France widen checks on 670 Russian shadow ships"),
    ("USA", "November jobs report due ahead of Fed decision"),
    ("KOREA", "Kim Jong Un returns home after China state visit"),
    ("USA", "Ex-NSA chief John Bolton faces sentencing today"),
    ("AUSTRALIA", "Court rules Woolworths ran illusory discounts"),
    ("EUROPE", "Extreme weather to cost Europe EUR 112bn in 2026"),
    ("UK", "England hits record early-December flu admissions"),
    ("SUDAN", "UN condemns Darfur drone strike on aid house"),
    ("GERMANY", "Berlin summons Russian envoy, pledges more missiles"),
    ("CHESS", "Gukesh draws game 7 at World Chess Championship"),
    ("CLIMATE", "Strongest El Nino ever to peak Dec-Jan, says UN"),
    ("WORLD", "Billionaires pass 3,000; wealth nears $20T"),
    ("MARKETS", "Bitcoin steadies near $93k after quantum-warning rout"),
    ("SERBIA", "Vucic party to boycott presidential election"),
    ("RUSSIA", "Moscow says leaked Macron-Burnham call is authentic"),
]

TIMELINE = [
    ("00:04", "Trump backs US aid for Syria"),
    ("00:14", "Tokyo alert over China jets"),
    ("00:53", "Senators grill Nvidia's Huang"),
    ("01:19", "Berlin urges unity on Ukraine"),
    ("01:55", "Rubio warns war may spread"),
    ("02:03", "Norway ousts Nobel chair"),
]

# 12 map markers: (number, region label, x, y, label dx, label dy)
MARKERS = [
    (1, "USA", 140, 408, -52, -14),
    (2, "VENEZUELA", 252, 470, -14, 12),
    (3, "NORWAY", 492, 378, 12, -4),
    (4, "GERMANY", 512, 402, -62, -4),
    (5, "ITALY", 530, 420, 12, 2),
    (6, "UKRAINE", 550, 392, 12, -4),
    (7, "TURKEY", 572, 412, 10, 10),
    (8, "UAE", 642, 434, -6, 12),
    (9, "IRAN", 676, 420, 12, -4),
    (10, "INDIA", 726, 444, -8, 12),
    (11, "KOREA", 848, 416, -52, 10),
    (12, "JAPAN", 884, 398, 10, -4),
]

SOURCES = ("AP \u2022 Reuters \u2022 BBC \u2022 Al Jazeera \u2022 The Guardian "
           "\u2022 Indian Express \u2022 ANI \u2022 Yonhap \u2022 Xinhua "
           "\u2022 DPA \u2022 Agence Europe \u2022 Euronews \u2022 NPR")


# ---------------------------------------------------------------- mini scenes
def draw_flag_stripes(cv, x, y, w, h, colors):
    n = len(colors)
    for i, c in enumerate(colors):
        cv.fill_rect(x, y + i * h // n, w, h // n + 1, c)


def mini_parliament(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (233, 226, 205))
    # dome
    cx, cy = x + w // 2, y + h - 26
    cv.poly([(cx - 26, cy), (cx - 26, cy - 12), (cx, cy - 30),
             (cx + 26, cy - 12), (cx + 26, cy)], (176, 138, 72))
    cv.fill_rect(cx - 2, cy - 38, 4, 10, (176, 138, 72))
    cv.circle(cx, cy - 40, 3, GOLD)
    cv.fill_rect(x + 8, cy, w - 16, 6, (120, 96, 60))
    # flag: saffron / white / green
    cv.fill_rect(x + w - 20, y + 8, 3, 34, INK)
    draw_flag_stripes(cv, x + w - 17, y + 8, 12, 16,
                      [(255, 153, 51), WHITE, (19, 136, 8)])
    # ballot box
    cv.fill_rect(x + 12, y + h - 22, 22, 16, (90, 60, 40))
    cv.fill_rect(x + 16, y + h - 26, 14, 4, (60, 40, 26))


def mini_crowd(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (226, 232, 240))
    draw_flag_stripes(cv, x, y, w, 18,
                      [(252, 203, 0), (0, 56, 147), (207, 20, 43)])
    rng = random.Random(7)
    for i in range(26):
        px = x + 6 + rng.randrange(w - 12)
        py = y + 26 + rng.randrange(h - 32)
        cv.circle(px, py, 3, (40, 40, 40) if i % 3 else (150, 40, 40))
        cv.fill_rect(px - 3, py + 3, 6, 6, (40, 40, 40) if i % 3 else (150, 40, 40))


def mini_capitol(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (232, 228, 216))
    cx, cy = x + w // 2, y + h - 24
    cv.poly([(cx - 24, cy), (cx - 24, cy - 10), (cx, cy - 28),
             (cx + 24, cy - 10), (cx + 24, cy)], (168, 162, 148))
    cv.fill_rect(cx - 2, cy - 36, 4, 10, (168, 162, 148))
    cv.circle(cx, cy - 38, 3, (168, 162, 148))
    cv.fill_rect(x + 10, cy, w - 20, 6, (120, 115, 100))
    # signed document + pen
    cv.fill_rect(x + 12, y + h - 20, 26, 14, WHITE)
    cv.rect(x + 12, y + h - 20, 26, 14, INK)
    cv.hline(x + 16, y + h - 15, 18, INK)
    cv.hline(x + 16, y + h - 11, 12, INK)
    cv.line(x + 44, y + h - 8, x + 58, y + h - 18, RED)


def mini_jets(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (208, 220, 232))
    # alert triangle
    cv.poly([(x + w - 22, y + 8), (x + w - 6, y + 30), (x + w - 38, y + 30)],
            (255, 196, 66))
    cv.text(x + w - 25, y + 16, "!", 1, INK)
    for j, (jx, jy) in enumerate([(x + 8, y + 26), (x + 26, y + 52),
                                  (x + 52, y + 72)]):
        # simple jet silhouette: fuselage + swept wings
        cv.poly([(jx, jy), (jx + 30, jy + 6), (jx + 4, jy + 10),
                 (jx + 2, jy + 6)], (60, 66, 80))
        cv.poly([(jx + 12, jy + 2), (jx + 20, jy + 12), (jx + 14, jy + 12)],
                (60, 66, 80))
        cv.fill_rect(jx + 30, jy + 5, 8, 2, (120, 126, 140))


def mini_chip(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (222, 226, 232))
    cx, cy = x + w // 2, y + h // 2
    for dx in (-26, -14, 14, 26):
        cv.fill_rect(cx + dx - 2, cy - 10, 4, 20, (140, 145, 155))
    for dy in (-26, -14, 14, 26):
        cv.fill_rect(cx - 10, cy + dy - 2, 20, 4, (140, 145, 155))
    cv.fill_rect(cx - 24, cy - 24, 48, 48, (30, 34, 44))
    cv.fill_rect(cx - 16, cy - 16, 32, 32, (74, 120, 74))
    cv.text(cx - 9, cy - 4, "AI", 1, WHITE)


def mini_tents(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (206, 214, 222))
    # rain
    for i in range(10):
        rx = x + 6 + i * 9
        cv.line(rx, y + 6, rx - 3, y + 18, (90, 130, 180))
    for j, tx in enumerate([x + 10, x + 40, x + 66]):
        cv.poly([(tx, y + h - 8), (tx + 12, y + h - 34), (tx + 24, y + h - 8)],
                (240, 236, 220) if j % 2 == 0 else (200, 196, 178))
        cv.line(tx + 12, y + h - 34, tx + 12, y + h - 40, INK)
    cv.fill_rect(x, y + h - 8, w, 8, (120, 140, 170))


MINI_SCENES = {
    "parliament": mini_parliament,
    "crowd": mini_crowd,
    "capitol": mini_capitol,
    "jets": mini_jets,
    "chip": mini_chip,
    "tents": mini_tents,
}


# ---------------------------------------------------------------- hero scene
def draw_hero_scene(cv, x, y, w, h, rng):
    # dusk sky in three bands + horizon glow
    cv.fill_rect(x, y, w, h // 3, DUSK1)
    cv.fill_rect(x, y + h // 3, w, h // 3, DUSK2)
    cv.fill_rect(x, y + 2 * h // 3, w, h - 2 * h // 3, DUSK3)
    cv.fill_rect(x, y + h - 52, w, 10, GLOW)
    # stars
    for _ in range(42):
        sx = x + rng.randrange(w)
        sy = y + rng.randrange(h // 2)
        cv.set(sx, sy, (220, 224, 235))
        if rng.random() < 0.3:
            cv.set(sx + 1, sy, (220, 224, 235))
    # skyline silhouette
    base = y + h - 26
    bx = x
    while bx < x + w - 20:
        bw = rng.randrange(18, 42)
        bh = rng.randrange(28, 78)
        cv.fill_rect(bx, base - bh, bw, bh, SILH)
        # lit windows
        for _ in range(bh // 9):
            wx = bx + 3 + rng.randrange(max(1, bw - 6))
            wy = base - bh + 4 + rng.randrange(max(1, bh - 8))
            cv.set(wx, wy, (255, 210, 110))
        bx += bw + rng.randrange(2, 8)
    # St Sophia bell tower + golden domes
    tx = x + 78
    cv.fill_rect(tx - 11, base - 96, 22, 96, SILH)
    cv.fill_rect(tx - 15, base - 96, 30, 6, SILH)
    cv.circle(tx, base - 102, 8, GOLD)
    cv.poly([(tx - 3, base - 108), (tx + 3, base - 108), (tx, base - 118)], GOLD)
    for dx in (150, 218, 292):
        dx0 = x + dx
        cv.fill_rect(dx0 - 12, base - 52, 24, 52, SILH)
        cv.circle(dx0, base - 58, 11, GOLD)
        cv.poly([(dx0 - 2, base - 66), (dx0 + 2, base - 66), (dx0, base - 76)], GOLD)
    # Motherland Monument silhouette (tall figure with raised sword)
    mx = x + w - 66
    cv.fill_rect(mx - 3, base - 96, 6, 96, SILH)
    cv.circle(mx, base - 100, 5, SILH)
    cv.line(mx + 3, base - 92, mx + 16, base - 116, SILH)
    cv.line(mx + 16, base - 116, mx + 22, base - 112, SILH)
    # ground + candles
    cv.fill_rect(x, base, w, 26, (14, 18, 34))
    for i in range(30):
        cxp = x + 8 + i * 17 + rng.randrange(-3, 4)
        ch = 8 + rng.randrange(7)
        cv.fill_rect(cxp, base + 22 - ch, 4, ch, CANDLE)
        cv.circle(cxp + 2, base + 18 - ch, 2, FLAME)
        cv.set(cxp + 2, base + 17 - ch, (255, 240, 180))
    # black mourning ribbon, top-left corner
    cv.poly([(x, y), (x + 128, y), (x + 96, y + 26), (x, y + 26)], BLACK)
    cv.text(x + 10, y + 9, "DAY OF MOURNING", 1, WHITE)

# ---------------------------------------------------------------- world map
# Schematic continents (rough, hand-placed polygons in map coordinates).
CONTINENTS = [
    # North America
    [(58, 392), (150, 380), (212, 386), (238, 402), (214, 424), (196, 448),
     (158, 462), (108, 452), (66, 428), (52, 406)],
    # South America
    [(232, 458), (272, 450), (300, 462), (296, 488), (272, 508), (246, 494),
     (230, 474)],
    # Europe
    [(470, 386), (520, 378), (556, 384), (560, 402), (536, 418), (500, 420),
     (474, 408), (462, 394)],
    # Africa
    [(478, 428), (530, 422), (556, 436), (560, 462), (538, 496), (512, 506),
     (492, 488), (478, 458)],
    # Asia
    [(562, 382), (700, 372), (880, 374), (946, 392), (936, 416), (880, 430),
     (820, 452), (742, 462), (668, 452), (600, 436), (566, 412)],
    # Australia
    [(828, 478), (890, 472), (922, 484), (908, 500), (856, 506), (828, 494)],
]

MAP_X, MAP_Y, MAP_W, MAP_H = 16, 366, 992, 146


def draw_map(cv):
    cv.fill_rect(MAP_X, MAP_Y, MAP_W, MAP_H, SEA)
    cv.rect(MAP_X, MAP_Y, MAP_W, MAP_H, INK)
    for pts in CONTINENTS:
        cv.poly(pts, SAGE)
        n = len(pts)
        for i in range(n):
            cv.line(pts[i][0], pts[i][1], pts[(i + 1) % n][0],
                    pts[(i + 1) % n][1], SAGE_DK)
    for num, label, mx, my, ldx, ldy in MARKERS:
        cv.circle(mx, my, 8, RED)
        cv.disc_outline(mx, my, 8, WHITE)
        cv.text(mx - 3 if num < 10 else mx - 6, my - 3, str(num), 1, WHITE)
        lx, ly = mx + ldx, my + ldy
        if ldx != 0 or ldy != 0:
            cv.line(mx, my, lx + (4 if ldx > 0 else -4), ly + 4, INK)
        cv.text(lx, ly, label, 1, INK)


# ---------------------------------------------------------------- layout
def section_title(cv, y, s):
    cv.text(16, y, s, 2, RED)
    cv.hline(16 + text_width(s, 2) + 12, y + 7, 1008 - (16 + text_width(s, 2) + 12),
             INK, 2)


def build():
    assert 1 + len(FEATURED) + len(LIST) == 29, "story count must be 29"
    assert len(TIMELINE) == 6
    assert len(MARKERS) == 12
    rng = random.Random(SEED)
    cv = Canvas(W, H, PAPER)

    # ---- masthead
    cv.hline(16, 10, 992, INK, 3)
    cv.text_center(20, "THE WORLD IN ONE DAY", 5, INK)
    cv.text_center(62, "FRIDAY 4 DECEMBER 2026  \u2022  29 STORIES  \u2022  12 REGIONS",
                   2, GREY)
    cv.hline(16, 84, 992, INK, 2)

    # ---- hero: Kyiv day of mourning
    hx, hy, hw, hh = 16, 92, 524, 238
    draw_hero_scene(cv, hx, hy, hw, hh, rng)
    cv.rect(hx, hy, hw, hh, INK)
    tx = 556
    cv.text(tx, 96, "UKRAINE", 2, RED)
    cv.hline(tx, 118, 452, RED, 2)
    lines = wrap_text(HERO["headline"], 3, 452)
    assert len(lines) <= 2, lines
    yy = 128
    for ln in lines:
        cv.text(tx, yy, ln, 3, INK)
        yy += 27
    sub = wrap_text(HERO["sub"], 2, 452)
    assert len(sub) <= 4, sub
    yy += 4
    for ln in sub:
        cv.text(tx, yy, ln, 2, INK)
        yy += 18
    # fact box
    fy = 262
    cv.fill_rect(tx, fy, 452, 44, NAVY)
    cv.text(tx + 14, fy + 6, HERO["fact"], 3, GOLD)
    cv.text(tx + 14, fy + 30, HERO["fact_sub"], 1, WHITE)
    cv.text(tx, 316, HERO["note"], 1, GREY)

    # ---- map
    section_title(cv, 342, "THE WORLD TODAY")
    draw_map(cv)

    # ---- featured cards (6)
    section_title(cv, 522, "SIX STORIES IN FOCUS")
    cw, chh, gx, gy = 320, 106, 16, 8
    for i, f in enumerate(FEATURED):
        col, row = i % 3, i // 3
        cx = 16 + col * (cw + gx)
        cy = 546 + row * (chh + gy)
        cv.fill_rect(cx, cy, cw, chh, PAPER2)
        cv.rect(cx, cy, cw, chh, INK)
        MINI_SCENES[f["scene"]](cv, cx + 1, cy + 1, 96, chh - 2)
        cv.vline(cx + 98, cy + 1, chh - 2, INK)
        tx2 = cx + 106
        tw = cw - 106 - 8
        cv.text(tx2, cy + 6, f["region"], 1, RED)
        hl = wrap_text(f["headline"], 2, tw)
        assert len(hl) <= 3, (f["region"], hl)
        yy = cy + 18
        for ln in hl:
            cv.text(tx2, yy, ln, 2, INK)
            yy += 17
        sb = wrap_text(f["sub"], 1, tw)
        assert len(sb) <= 2, (f["region"], sb)
        for ln in sb:
            cv.text(tx2, yy, ln, 1, GREY)
            yy += 10

    # ---- timeline
    section_title(cv, 772, "THE DAY IN SIX MOMENTS  --  ALL TIMES UTC")
    for i, (t, txt) in enumerate(TIMELINE):
        col, row = i % 3, i // 3
        x = 16 + col * 336
        y = 796 + row * 18
        cv.text(x, y, t, 1, RED)
        cv.text(x + 36, y, txt, 1, INK)

    # ---- 22-story list
    section_title(cv, 836, "22 MORE STORIES FROM FRIDAY")
    for i, (region, head) in enumerate(LIST):
        col, row = i // 11, i % 11
        x = 16 + col * 504
        y = 860 + row * 12
        item = "\u2022 " + region + " -- " + head
        assert text_width(item, 1) <= 488, item
        cv.text(x, y, "\u2022", 1, RED)
        cv.text(x + 12, y, region, 1, RED)
        cv.text(x + 12 + text_width(region + " ", 1), y, "-- " + head, 1, INK)

    # ---- footer
    cv.hline(16, 996, 992, INK, 2)
    cv.text(16, 1004, "SOURCES: " + SOURCES, 1, GREY)
    assert text_width("SOURCES: " + SOURCES, 1) <= 992, "footer too wide"

    # ---- print grain (deterministic) to land in the 150-400 KB band
    n_grain = int(W * H * GRAIN_DENSITY)
    for _ in range(n_grain):
        gx = rng.randrange(W)
        gy = rng.randrange(H)
        o = (gy * W + gx) * 3
        d = rng.randrange(-GRAIN_DELTA, GRAIN_DELTA + 1)
        for k in range(3):
            v = cv.px[o + k] + d
            cv.px[o + k] = 0 if v < 0 else (255 if v > 255 else v)

    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    data = png_bytes(cv)
    assert len(data) < 1048576, "PNG over 1 MiB: %d" % len(data)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), W, H))


if __name__ == "__main__":
    main()
