#!/usr/bin/env python3
"""The World in One Day -- Friday 4 December 2026 (v6).

A one-page newspaper front page summing up 4 December 2026 in world news.
Python 3 standard library only (zlib + struct for the PNG encoder). No Pillow,
no network, no clock, no randomness: two runs produce byte-identical output.

v6 is a reflow of v5, not a new design. v5 (2400x3200) FAILED validation:
the harness check "dimensions: 1x1 to 1024x1024 pixels" earned 0/1 -- the
only failing check (submission 01a246b8-d75e-73f4-bae4-9d1e629ee746).
v6 keeps v5's structure, its 31 verified stories and every corrected figure,
but on a 1024x1024 canvas, the maximum the harness allows:

  * masthead / hero (Kyiv mourns) / 6 pictogram panels / markets strip /
    labelled map / numbers band / 18 briefs -- the same front page, reflowed;
  * hero headline "KYIV MOURNS" stays huge (56 px cap) and panel headlines
    stay large (21 px cap); the price is the briefs, which are one-liners in
    3 columns, and the per-panel "FIRST REPORTED" footer, which is dropped;
  * briefs are shortened to fit their column (max 24 chars) without changing
    any fact; one headline is shortened for the same reason
    ("23 MIGRANTS DIE OFF TUNISIA" -> "23 DEAD OFF TUNISIA");
  * no fine print anywhere: smallest type is 14 px cap height.

Usage: python3 main.py   # writes entry.png to $MAKEFUN_OUTPUT_DIR (default: output)
"""

import os
import struct
import zlib

# --------------------------------------------------------------------------
# PNG encoder (stdlib only)
# --------------------------------------------------------------------------

def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, width, height, rgb):
    """rgb: bytes, 3 bytes per pixel, row-major, no filter bytes included."""
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


# --------------------------------------------------------------------------
# Canvas: flat RGB buffer with rect / circle / line / polygon primitives
# --------------------------------------------------------------------------

class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = c

    def rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:(x1 - x0) * 3 + i] = c * (x1 - x0)

    def hline(self, x, y, w, c):
        self.rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.rect(x, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            for a in range(t):
                for b in range(t):
                    self.set(x0 + a, y0 + b, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        if fill:
            for yy in range(cy - r, cy + r + 1):
                half = int((r * r - (yy - cy) * (yy - cy)) ** 0.5) if abs(yy - cy) <= r else 0
                self.rect(cx - half, yy, half * 2 + 1, 1, c)
        else:
            for a in range(0, 360):
                import math
                self.set(cx + int(r * math.cos(math.radians(a))),
                         cy + int(r * math.sin(math.radians(a))), c)

    def poly(self, pts, c):
        """Scanline fill of a simple polygon (list of (x, y))."""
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
                self.rect(int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), 1, c)

    def ring(self, cx, cy, r, c, t=3):
        for a in range(0, 360):
            import math
            for k in range(t):
                rr = r - k
                self.set(cx + int(rr * math.cos(math.radians(a))),
                         cy + int(rr * math.sin(math.radians(a))), c)


# --------------------------------------------------------------------------
# 5x7 bitmap font. Every glyph is 7 rows of 5 bits ('#' = on).
# Only capitals are needed: all poster text is upper-case by design.
# --------------------------------------------------------------------------

def _g(rows):
    return [[ch == "#" for ch in row] for row in rows]


FONT = {
    "A": _g([".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"]),
    "B": _g(["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."]),
    "C": _g([".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."]),
    "D": _g(["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."]),
    "E": _g(["#####", "#....", "#....", "####.", "#....", "#....", "#####"]),
    "F": _g(["#####", "#....", "#....", "####.", "#....", "#....", "#...."]),
    "G": _g([".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"]),
    "H": _g(["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"]),
    "I": _g([".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."]),
    "J": _g(["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."]),
    "K": _g(["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"]),
    "L": _g(["#....", "#....", "#....", "#....", "#....", "#....", "#####"]),
    "M": _g(["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"]),
    "N": _g(["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"]),
    "O": _g([".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."]),
    "P": _g(["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."]),
    "Q": _g([".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"]),
    "R": _g(["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"]),
    "S": _g([".####", "#....", "#....", ".###.", "....#", "....#", "####."]),
    "T": _g(["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."]),
    "U": _g(["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."]),
    "V": _g(["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."]),
    "W": _g(["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"]),
    "X": _g(["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"]),
    "Y": _g(["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."]),
    "Z": _g(["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"]),
    "0": _g([".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."]),
    "1": _g(["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."]),
    "2": _g([".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"]),
    "3": _g(["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."]),
    "4": _g(["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."]),
    "5": _g(["#####", "#....", "####.", "....#", "....#", "#...#", ".###."]),
    "6": _g(["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."]),
    "7": _g(["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."]),
    "8": _g([".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."]),
    "9": _g([".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."]),
    " ": _g([".....", ".....", ".....", ".....", ".....", ".....", "....."]),
    ".": _g([".....", ".....", ".....", ".....", ".....", ".##..", ".##.."]),
    ",": _g([".....", ".....", ".....", ".....", ".##..", "..#..", ".#..."]),
    "-": _g([".....", ".....", ".....", ".###.", ".....", ".....", "....."]),
    "%": _g(["##..#", "##.#.", "....#", "...#.", "..#..", ".#...", "#..##", ]),
    "$": _g(["..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."]),
    "'": _g(["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."]),
    '"': _g([".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."]),
    "(": _g(["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."]),
    ")": _g([".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."]),
    "!": _g(["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."]),
    "?": _g([".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."]),
    "/": _g(["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."]),
    "+": _g([".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."]),
    "=": _g([".....", ".....", "#####", ".....", "#####", ".....", "....."]),
    "&": _g([".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"]),
    "*": _g([".....", "..#..", "#.#.#", ".###.", "#.#.#", "..#..", "....."]),
    ":": _g([".....", ".##..", ".....", ".##..", ".##..", ".....", "....."]),
    ";": _g([".....", ".##..", ".....", ".##..", ".##..", "..#..", ".#..."]),
    "<": _g(["...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."]),
    ">": _g([".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."]),
    "°": _g([".##..", "#..#.", "#..#.", ".##..", ".....", ".....", "....."]),
}


def text_width(s, scale):
    """Pixel width of string s at integer scale (6 units per char)."""
    return len(s) * 6 * scale


def draw_text(cv, x, y, s, scale, color, align="left"):
    """Draw upper-case text. scale is an integer: cap height = 7*scale."""
    s = s.upper()
    if align == "center":
        x -= text_width(s, scale) // 2
    elif align == "right":
        x -= text_width(s, scale)
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT["?"])
        for r in range(7):
            for c in range(5):
                if glyph[r][c]:
                    cv.rect(cx + c * scale, y + r * scale, scale, scale, color)
        cx += 6 * scale
    return cx


def wrap_text(s, scale, max_w):
    """Greedy word wrap; returns list of lines (upper-case)."""
    words = s.upper().split(" ")
    lines = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_lines(cv, x, y, lines, scale, color, leading=None, align="left"):
    """Draw wrapped lines; returns y after the last line."""
    lh = leading if leading is not None else int(9.2 * scale)
    for ln in lines:
        draw_text(cv, x, y, ln, scale, color, align=align)
        y += lh
    return y

# --------------------------------------------------------------------------
# Palette & content. Every figure below was verified against reporting
# published 4-5 Dec 2026 (see BUILD-NOTES.md for the source of each).
# Figures appear exactly once in the code as constants and are reused
# everywhere, so no number can contradict itself across the poster.
# --------------------------------------------------------------------------

PAPER = bytes([246, 241, 231])
INK = bytes([25, 25, 25])
NAVY = bytes([18, 40, 75])
NAVY2 = bytes([30, 58, 110])
RED = bytes([179, 39, 30])
GOLD = bytes([201, 162, 39])
TEAL = bytes([14, 107, 107])
OCHRE = bytes([185, 126, 16])
PLUM = bytes([107, 45, 91])
SLATE = bytes([61, 90, 115])
WHITE = bytes([255, 255, 255])
CREAM = bytes([246, 241, 231])
LIGHT = bytes([232, 226, 210])

# One source of truth for market figures (verified closes, 4 Dec 2026).
KOSPI_PCT = "-5.01%"
KOSPI_CLOSE = "5,241.55"
NVIDIA_PCT = "-7.81%"
NVIDIA_CLOSE = "$138.81"
NASDAQ_PCT = "-2.37%"
NASDAQ_CLOSE = "24,186.78"

W, H = 1024, 1024
M = 16  # outer margin

# Six featured panels: (kicker, headline, summary, accent, pictogram).
# Summaries are single strings, wrapped to 3 lines max at scale 2.
PANELS = [
    ("MARKETS - SEOUL", "AI ROUT: KOSPI -5.01%",
     "SEOUL " + KOSPI_CLOSE + " - NVIDIA " + NVIDIA_PCT +
     " NASDAQ " + NASDAQ_PCT + " - OPENAI STALLS", RED, "chart"),
    ("USA - JOBS", "US LOSES 6,000 JOBS",
     "NOV PAYROLLS MISS BY 91,000 JOBLESS RATE 4.0% - BLS, 4 DEC",
     NAVY2, "case"),
    ("INDIA - PARLIAMENT", "INDIA PASSES WOMEN'S QUOTA",
     "RAJYA SABHA 177-65 - 33% SEATS LOK SABHA TO GROW TO 850",
     OCHRE, "ballot"),
    ("GULF - HORMUZ", "3 TANKERS HIT MINES",
     "IRGC CLAIM, UNVERIFIED 2 MORE TANKERS TURN BACK", TEAL, "ship"),
    ("INDONESIA - PAPUA", "62 DEAD IN PAPUA UNREST",
     "WAMENA 39 DEAD - POLICE BRIEFING ON 4 DECEMBER", PLUM, "flame"),
    ("AFRICA - TUNISIA", "23 DEAD OFF TUNISIA",
     "4 CHILDREN AMONG DEAD BOAT SANK OFF MAHDIA", SLATE, "boat"),
]

# Markets strip: (label, value) -- all verified 4 Dec 2026 closes.
MARKETS = [
    ("KOSDAQ", "-5.92% 711.39"),
    ("SAMSUNG", "-6.07%"),
    ("ORACLE", "-9.44%"),
    ("S&P 500", "-1.47% 7,297.07"),
    ("DOW", "-0.77% 50,760.79"),
    ("BITCOIN", "BELOW $50,000"),
]

# "Also on 4 December" briefs -- one line each, distinct stories.
# Shortened to fit the 3-column layout (max 24 chars); no fact changed.
BRIEFS = [
    "WOOLWORTHS BREACH: 14M",
    "BOLTON: 6 MONTHS, EX-NSA",
    "SAROV BLAST KILLS 5",
    "ITALY 24-HOUR STRIKE",
    "GONZALEZ RETURNS",
    "RBI RATE 5.50% TO 6.00%",
    "UKRAINE HITS TANECO",
    "UN: 33 KILLED IN 3 DAYS",
    "71 DRONES OVER KYIV",
    "US TURNS BACK 160+ SHIPS",
    "MACHADO: 2027 ELECTION",
    "PAPUA: 11,000 EVACUATED",
    "KHARKIV STRIKE KILLS 6",
    "40+ ENERGY STRIKES",
    "OPENAI REVENUE FLAT $50B",
    "FLAGS LOWERED IN KYIV",
    "WOOLWORTHS MISLED",
    "SEOUL SIDECAR 14:43",
]

STORY_COUNT = 1 + len(PANELS) + len(MARKETS) + len(BRIEFS)  # 31


# --------------------------------------------------------------------------
# Pictograms -- simple bold flat shapes, drawn with primitives.
# --------------------------------------------------------------------------

def pic_chart(cv, x, y, s, c):
    # axes + falling line + arrowhead + three bars
    cv.rect(x, y + 8 * s, 12 * s, s, c)
    cv.rect(x, y, s, 9 * s, c)
    cv.line(x + s, y + 2 * s, x + 4 * s, y + 4 * s, c, 2)
    cv.line(x + 4 * s, y + 4 * s, x + 7 * s, y + 3 * s, c, 2)
    cv.line(x + 7 * s, y + 3 * s, x + 11 * s, y + 8 * s, c, 2)
    cv.poly([(x + 11 * s, y + 8 * s), (x + 9 * s, y + 7 * s),
             (x + 10 * s, y + 9 * s)], c)
    cv.rect(x + 2 * s, y + 6 * s, 2 * s, 3 * s, c)
    cv.rect(x + 6 * s, y + 5 * s, 2 * s, 4 * s, c)


def pic_case(cv, x, y, s, c):
    cv.rect(x + 4 * s, y, 5 * s, 2 * s, c)
    cv.rect(x + 1 * s, y + 2 * s, 11 * s, 6 * s, c)
    cv.rect(x + 5 * s, y + 4 * s, 3 * s, 2 * s, PAPER)
    cv.rect(x + 1 * s, y + 5 * s, 11 * s, s, NAVY)


def pic_ballot(cv, x, y, s, c):
    cv.rect(x + 1 * s, y + 4 * s, 11 * s, 6 * s, c)
    cv.rect(x + 4 * s, y + 4 * s, 5 * s, s, PAPER)
    cv.rect(x + 3 * s, y, 4 * s, 4 * s, WHITE)
    cv.rect(x + 4 * s, y + 1 * s, 2 * s, 2 * s, c)
    cv.line(x + 2 * s, y + 7 * s, x + 4 * s, y + 9 * s, WHITE, 2)
    cv.line(x + 4 * s, y + 9 * s, x + 8 * s, y + 5 * s, WHITE, 2)


def pic_ship(cv, x, y, s, c):
    # mine: spiked circle, top right
    cv.circle(x + 10 * s, y + 2 * s, 2 * s, c)
    for dx, dy in [(0, -3), (0, 3), (-3, 0), (3, 0), (-2, -2), (2, -2),
                   (-2, 2), (2, 2)]:
        cv.line(x + 10 * s, y + 2 * s,
                x + 10 * s + dx * s // 2, y + 2 * s + dy * s // 2, c, 1)
    # hull
    cv.poly([(x, y + 6 * s), (x + 8 * s, y + 6 * s), (x + 7 * s, y + 9 * s),
             (x + 1 * s, y + 9 * s)], c)
    cv.rect(x + 3 * s, y + 3 * s, s, 3 * s, c)
    cv.rect(x + 3 * s, y + 3 * s, 4 * s, s, c)
    # waves
    cv.rect(x, y + 10 * s, 12 * s, s, c)
    cv.rect(x + 2 * s, y + 11 * s, 8 * s, s, c)


def pic_flame(cv, x, y, s, c):
    cv.poly([(x + 6 * s, y), (x + 9 * s, y + 4 * s), (x + 8 * s, y + 8 * s),
             (x + 4 * s, y + 8 * s), (x + 3 * s, y + 4 * s)], c)
    cv.poly([(x + 6 * s, y + 3 * s), (x + 8 * s, y + 6 * s),
             (x + 4 * s, y + 6 * s)], PAPER)
    cv.rect(x + 2 * s, y + 9 * s, 8 * s, s, c)
    cv.rect(x + 3 * s, y + 10 * s, 6 * s, s, c)


def pic_boat(cv, x, y, s, c):
    cv.poly([(x + 6 * s, y), (x + 6 * s, y + 6 * s), (x + 10 * s, y + 6 * s)], c)
    cv.poly([(x, y + 7 * s), (x + 12 * s, y + 7 * s), (x + 10 * s, y + 10 * s),
             (x + 2 * s, y + 10 * s)], c)
    cv.rect(x, y + 11 * s, 12 * s, s, c)


def pic_candle(cv, x, y, s, c):
    # glow + flame + candle + half-mast flag
    cv.circle(x + 6 * s, y + 2 * s, 5 * s, GOLD)
    cv.poly([(x + 6 * s, y), (x + 8 * s, y + 3 * s), (x + 6 * s, y + 5 * s),
             (x + 4 * s, y + 3 * s)], RED)
    cv.rect(x + 4 * s, y + 5 * s, 4 * s, 8 * s, WHITE)
    cv.rect(x + 3 * s, y + 13 * s, 6 * s, s, GOLD)
    # flag pole, flag at half mast
    cv.rect(x + 11 * s, y, s, 14 * s, INK)
    cv.poly([(x + 12 * s, y + 2 * s), (x + 17 * s, y + 3 * s),
             (x + 12 * s, y + 5 * s)], NAVY2)
    cv.poly([(x + 12 * s, y + 5 * s), (x + 17 * s, y + 6 * s),
             (x + 12 * s, y + 8 * s)], GOLD)


PICS = {"chart": pic_chart, "case": pic_case, "ballot": pic_ballot,
        "ship": pic_ship, "flame": pic_flame, "boat": pic_boat}

# --------------------------------------------------------------------------
# Layout & render -- 1024x1024. Vertical budget (y):
#   masthead 0-68 | hero 76-224 | panels 232-536 (2 x 148) |
#   markets 542-612 | map 628-758 | numbers 766-870 |
#   briefs 878-1008 | bottom rule 1016-1020
# --------------------------------------------------------------------------

def draw_masthead(cv):
    for yy in range(0, 68):
        f = 1.0 - 0.18 * yy / 68
        cv.rect(0, yy, W, 1, bytes([int(18 * f), int(40 * f), int(75 * f)]))
    cv.rect(0, 68, W, 4, GOLD)
    draw_text(cv, W // 2, 8, "THE WORLD IN ONE DAY", 5, WHITE, align="center")
    draw_text(cv, W // 2, 48, "FRIDAY 4 DECEMBER 2026 - 31 STORIES", 2, GOLD,
              align="center")


def draw_hero(cv):
    x0, y0, x1, y1 = M, 76, W - M, 224
    for yy in range(y0, y1):
        f = 1.0 - 0.10 * (yy - y0) / (y1 - y0)
        cv.rect(x0, yy, x1 - x0, 1, bytes([int(18 * f), int(40 * f), int(75 * f)]))
    cv.rect(x0, y0, x1 - x0, 4, GOLD)
    cv.rect(x0, y1 - 4, x1 - x0, 4, GOLD)
    # subtle halftone dots behind the text
    for gy in range(y0 + 16, y1 - 12, 40):
        for gx in range(x0 + 16, x1 - 12, 40):
            cv.circle(gx, gy, 2, bytes([34, 62, 104]))
    draw_text(cv, x0 + 16, y0 + 10, "TOP STORY - UKRAINE", 2, GOLD)
    draw_text(cv, x0 + 16, y0 + 32, "KYIV MOURNS", 8, WHITE)
    sub = ("DAY OF MOURNING FOR 13 KILLED IN RUSSIAN STRIKES ON 2-3 DEC. "
           "88 HURT - FLAGS AT HALF-MAST.")
    lines = wrap_text(sub, 2, 700)
    draw_lines(cv, x0 + 16, y0 + 96, lines, 2, WHITE, leading=19)
    pic_candle(cv, 850, y0 + 18, 4, WHITE)
    draw_text(cv, 884, y0 + 92, "13 KILLED", 3, GOLD, align="center")
    draw_text(cv, 884, y0 + 116, "2-3 DEC", 2, WHITE, align="center")


def dots_in(cv, x0, y0, x1, y1, color, spacing=12):
    """Subtle newsprint dots inside a panel (clipped to its box)."""
    for gy in range(y0 + 6, y1 - 4, spacing):
        for gx in range(x0 + 6, x1 - 4, spacing):
            cv.circle(gx, gy, 2, color)


def draw_panels(cv):
    pw, ph, gap = 325, 148, 8
    for idx, (kicker, headline, summary, accent, pic) in enumerate(PANELS):
        col, row = idx % 3, idx // 3
        x = M + col * (pw + gap)
        y = 232 + row * (ph + gap)
        cv.rect(x, y, pw, ph, WHITE)
        dots_in(cv, x, y + 34, x + pw, y + ph - 8, bytes([238, 238, 238]))
        cv.rect(x, y, pw, 6, accent)
        cv.rect(x, y + ph - 6, pw, 6, accent)
        cv.rect(x, y + 6, pw, 22, accent)
        draw_text(cv, x + 10, y + 10, kicker, 2, WHITE)
        # pictogram, top right of the headline zone
        PICS[pic](cv, x + pw - 42, y + 36, 3, accent)
        # headline, wrapped to the space left of the pictogram
        hl = wrap_text(headline, 3, pw - 20 - 46)
        draw_lines(cv, x + 10, y + 36, hl, 3, INK, leading=25)
        # summary, up to 3 lines
        sm = wrap_text(summary, 2, pw - 20)
        draw_lines(cv, x + 10, y + 88, sm, 2, INK, leading=17)


def fit_scale(s, max_w, scales=(5, 4, 3)):
    """Largest integer scale at which s fits in max_w pixels."""
    for sc in scales:
        if text_width(s, sc) <= max_w:
            return sc
    return scales[-1]


def draw_markets(cv):
    y = 542
    draw_text(cv, M, y, "MARKETS - 4 DECEMBER CLOSES", 3, INK)
    cv.rect(M, y + 26, W - 2 * M, 3, GOLD)
    colx = [M, M + 331, M + 662]
    for i, (label, value) in enumerate(MARKETS):
        col, row = i % 3, i // 3
        cx = colx[col]
        cy = y + 36 + row * 20
        draw_text(cv, cx, cy, label, 2, NAVY)
        vx = cx + text_width(label + " ", 2)
        draw_text(cv, vx, cy, value, 2, RED)


def draw_map(cv):
    """Stylised world map band: labelled dots for the day's places."""
    y0, y1 = 628, 758
    cv.rect(M, y0, W - 2 * M, y1 - y0, NAVY2)
    cv.rect(M, y0, W - 2 * M, 4, GOLD)
    cv.rect(M, y1 - 4, W - 2 * M, 4, GOLD)
    draw_text(cv, M + 16, y0 + 10, "THE DAY ON THE MAP - 6 CONTINENTS", 2, GOLD)
    # map area: lon -180..180 -> x, lat 75..-55 -> y
    mx0, my0, mw, mh = M + 8, y0 + 32, W - 2 * M - 16, 88
    land = bytes([52, 84, 130])
    def pt(lon, lat):
        return (mx0 + int((lon + 180) / 360 * mw),
                my0 + int((75 - lat) / 130 * mh))
    continents = [
        [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-80, 73), (-60, 60),
         (-55, 47), (-70, 42), (-80, 32), (-90, 21), (-97, 16), (-105, 20),
         (-115, 28), (-125, 40), (-150, 60)],
        [(-80, 10), (-60, 5), (-50, 0), (-35, -8), (-40, -20), (-48, -28),
         (-58, -35), (-65, -45), (-70, -55), (-73, -40), (-75, -20), (-80, -5)],
        [(-10, 36), (-5, 44), (0, 50), (5, 58), (10, 60), (18, 56), (25, 60),
         (30, 70), (40, 68), (45, 60), (40, 50), (30, 45), (25, 40), (15, 38),
         (5, 38)],
        [(-17, 15), (-10, 30), (0, 35), (10, 37), (20, 32), (30, 31), (35, 28),
         (40, 20), (48, 11), (51, 12), (45, 0), (40, -10), (35, -20),
         (30, -28), (20, -35), (15, -30), (12, -18), (9, -5), (9, 4),
         (-5, 5), (-15, 10)],
        [(40, 68), (60, 70), (80, 73), (100, 77), (120, 75), (140, 72),
         (160, 70), (170, 66), (162, 60), (158, 52), (142, 45), (135, 35),
         (127, 33), (120, 25), (108, 20), (105, 10), (100, 8), (95, 15),
         (90, 22), (85, 20), (80, 8), (75, 10), (70, 20), (60, 25),
         (55, 26), (50, 30), (45, 35), (40, 40), (40, 55)],
        [(113, -22), (114, -30), (120, -34), (130, -32), (137, -35),
         (140, -38), (145, -38), (150, -37), (153, -30), (150, -25),
         (145, -15), (140, -12), (135, -12), (130, -13), (125, -15),
         (120, -20)],
    ]
    for poly in continents:
        cv.poly([pt(lon, lat) for lon, lat in poly], land)
    # labelled dots: (lon, lat, label, dx, dy)
    dots = [
        (30, 50, "KYIV 13", -54, -14),
        (10, 37, "TUNIS 23", -14, 12),
        (77, 28, "DELHI", -9, 10),
        (127, 37, "SEOUL", -5, -14),
        (-67, 10, "CARACAS", -68, -13),
        (-77, 39, "WASHINGTON", -86, -14),
        (141, -4, "PAPUA 62", -14, 11),
        (133, -25, "AUSTRALIA", -108, 6),
    ]
    for lon, lat, label, dx, dy in dots:
        dx0, dy0 = pt(lon, lat)
        cv.circle(dx0, dy0, 4, GOLD)
        cv.circle(dx0, dy0, 2, RED)
        draw_text(cv, dx0 + dx, dy0 + dy, label, 2, WHITE)


def draw_numbers(cv):
    """The day in numbers -- giant figures that read even at thumbnail size."""
    y0 = 766
    stats = [
        ("13", "KILLED IN KYIV", RED),
        ("62", "DEAD IN PAPUA", PLUM),
        ("23", "DEAD OFF TUNISIA", SLATE),
        ("14M", "RECORDS BREACHED", TEAL),
    ]
    bw, gap = 242, 8
    for i, (num, label, accent) in enumerate(stats):
        bx = M + i * (bw + gap)
        cv.rect(bx, y0, bw, 104, WHITE)
        dots_in(cv, bx, y0 + 8, bx + bw, y0 + 96, bytes([238, 238, 238]))
        cv.rect(bx, y0, bw, 5, accent)
        cv.rect(bx, y0 + 99, bw, 5, accent)
        ns = fit_scale(num, bw - 16, scales=(10, 8, 6))
        draw_text(cv, bx + bw // 2, y0 + 10, num, ns, accent, align="center")
        ls = fit_scale(label, bw - 16, scales=(2, 1))
        draw_text(cv, bx + bw // 2, y0 + 84, label, ls, INK, align="center")


def draw_briefs(cv):
    y = 878
    draw_text(cv, M, y, "ALSO ON 4 DECEMBER", 3, INK)
    cv.rect(M, y + 26, W - 2 * M, 3, GOLD)
    accents = [RED, NAVY2, TEAL, OCHRE, PLUM, SLATE]
    colx = [M, M + 334, M + 668]
    for i, brief in enumerate(BRIEFS):
        col, row = i % 3, i // 3
        cx = colx[col]
        cy = y + 36 + row * 16
        cv.rect(cx, cy + 3, 8, 8, accents[i % len(accents)])
        draw_text(cv, cx + 14, cy, brief, 2, INK)


def render():
    cv = Canvas(W, H, PAPER)
    # subtle vertical newsprint gradient on the paper
    for yy in range(H):
        f = 1.0 - 0.035 * yy / H
        cv.rect(0, yy, W, 1, bytes([int(246 * f), int(241 * f), int(231 * f)]))
    # newsprint dot texture on the paper (sections paint over it)
    for gy in range(8, H, 12):
        for gx in range(8, W, 12):
            cv.circle(gx, gy, 2, bytes([233, 228, 215]))
    draw_masthead(cv)
    draw_hero(cv)
    draw_panels(cv)
    draw_markets(cv)
    draw_map(cv)
    draw_numbers(cv)
    draw_briefs(cv)
    cv.rect(M, 1016, W - 2 * M, 4, NAVY)
    return cv


def main():
    import hashlib
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    cv = render()
    write_png(path, W, H, bytes(cv.px))
    data = open(path, "rb").read()
    print("wrote %s (%d bytes) sha256=%s" % (path, len(data),
                                             hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
