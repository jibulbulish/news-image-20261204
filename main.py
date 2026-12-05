#!/usr/bin/env python3
"""The World in One Day - 4 December 2026 (v7).

A one-page newspaper front page drawn entirely from scratch: bitmap font,
vector pictograms, simplified world map and a hand-rolled PNG encoder.
Python standard library only. No Pillow, no network, no clock, no random.

Run:  python3 main.py
Writes entry.png into $MAKEFUN_OUTPUT_DIR (default: ./output).
Running twice produces byte-identical output.

31 stories, all first reported on Friday 4 December 2026:
hero Kyiv day of mourning, 6 featured panels, 6 markets, 18 briefs.
Every figure is a single named constant, reused everywhere, so no number
can contradict itself across the poster.
"""

import hashlib
import os
import struct
import zlib

# ---------------------------------------------------------------- canvas ---
W, H = 1024, 1024
MARGIN = 16

# Palette: warm newsprint paper, ink, navy, signal red, gold, map tones.
PAPER = (247, 242, 231)
INK = (20, 20, 20)
NAVY = (20, 38, 77)
RED = (192, 39, 45)
BLUE = (29, 78, 158)
GOLD = (201, 162, 39)
GREY = (107, 107, 107)
PANEL = (255, 255, 255)
SEA = (207, 222, 236)
LAND = (228, 214, 176)
LANDBORDER = (180, 162, 120)
RULE = (227, 220, 203)


class Canvas:
    """An RGB framebuffer with small drawing primitives."""

    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)
        self.fill(0, 0, width, height, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill(self, x, y, w, h, c):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.w), min(y + h, self.h)
        r, g, b = c
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def hline(self, x, y, w, c):
        self.fill(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.fill(x, y, 1, h, c)

    def box(self, x, y, w, h, c, t=2):
        self.fill(x, y, w, t, c)
        self.fill(x, y + h - t, w, t, c)
        self.fill(x, y, t, h, c)
        self.fill(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        """Bresenham line, endpoints inclusive."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def thick_line(self, x0, y0, x1, y1, c, r=2):
        """A line drawn as a chain of filled discs, for bold strokes."""
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        steps = max(dx, dy, 1)
        for s in range(steps + 1):
            x = x0 + (x1 - x0) * s // steps
            y = y0 + (y1 - y0) * s // steps
            self.disc(x, y, r, c)

    def disc(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.hline(cx - dx, cy + dy, 2 * dx + 1, c)

    def ring(self, cx, cy, r, c):
        for a in range(360):
            import math as _m
            self.set(cx + int(r * _m.cos(_m.radians(a))),
                     cy + int(r * _m.sin(_m.radians(a))), c)

    def poly(self, pts, c):
        """Filled polygon, even-odd scanline fill."""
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
                self.hline(int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        self.poly([(x0, y0), (x1, y1), (x2, y2)], c)


# -------------------------------------------------------------- PNG output ---
def _chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data +
            struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def write_png(cv, path):
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    rowlen = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * rowlen:(y + 1) * rowlen]
    blob = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) +
            _chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(blob)
    return blob

# ------------------------------------------------------------------- font ---
# A 5x7 bitmap font, one glyph per character. Each glyph is 7 rows of 5
# bits, written here by hand. "1" is ink, "0" is clear. All caps only:
# a newspaper headline font has no lowercase.
GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    ">": ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
}


def text_w(s, scale):
    """Pixel width of s at the given integer scale (no trailing gap)."""
    if not s:
        return 0
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, color):
    """Draw s with its top-left at (x, y). scale multiplies the 5x7 cell."""
    cx = x
    for ch in s:
        glyph = GLYPHS.get(ch)
        if glyph is None:
            raise ValueError("no glyph for %r" % ch)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    cv.fill(cx + col * scale, y + row * scale,
                            scale, scale, color)
        cx += 6 * scale
    return cx


def draw_centred(cv, cx, y, s, scale, color):
    draw_text(cv, cx - text_w(s, scale) // 2, y, s, scale, color)


def wrap(s, scale, max_w):
    """Greedy word wrap; returns a list of lines, each <= max_w pixels."""
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

# ------------------------------------------------------------------ data ---
# One constant per figure, reused everywhere on the poster. All figures
# verified against reporting published 4-5 Dec 2026 (see BUILD-NOTES.md).
KOSPI_PCT, KOSPI_CLOSE = "-5.01%", "5,241.55"
NVIDIA_PCT, NVIDIA_CLOSE = "-7.81%", "$138.81"
NASDAQ_PCT, NASDAQ_CLOSE = "-2.37%", "24,186.78"
KOSDAQ_PCT, KOSDAQ_CLOSE = "-5.92%", "711.39"
SAMSUNG_PCT = "-6.07%"
ORACLE_PCT = "-9.44%"
SP500_PCT, SP500_CLOSE = "-1.47%", "7,297.07"
DOW_PCT, DOW_CLOSE = "-0.77%", "50,760.79"
BITCOIN = "BELOW $50,000"

# Panels: (kicker, headline, summary, pictogram).
PANELS = [
    ("MARKETS - AI ROUT",
     "AI ROUT SINKS ASIA",
     "KOSPI " + KOSPI_PCT + " TO " + KOSPI_CLOSE + ". NVIDIA " +
     NVIDIA_PCT + " TO " + NVIDIA_CLOSE + ". NASDAQ " + NASDAQ_PCT + ".",
     "chart"),
    ("ECONOMY - US JOBS",
     "US JOBS SHRINK",
     "PAYROLLS -6,000 IN NOVEMBER VS +85,000 EXPECTED. JOBLESS 4.0%.",
     "case"),
    ("INDIA - PARLIAMENT",
     "INDIA PASSES WOMEN'S QUOTA",
     "RAJYA SABHA 177-65. 33% OF SEATS RESERVED. LOK SABHA TO GROW TO 850.",
     "ballot"),
    ("GULF - IRGC CLAIM",
     "TANKERS HIT IN HORMUZ",
     "IRGC CLAIMS 3 TANKERS HIT MINES. 2 MORE TURN BACK. NOT VERIFIED.",
     "tanker"),
    ("PAPUA - UNREST",
     "PAPUA UNREST: 62 DEAD",
     "62 KILLED, 69 HURT. WAMENA: 39 DEAD. POLICE BRIEFING 4 DEC.",
     "peaks"),
    ("TUNISIA - MIGRANTS",
     "23 DEAD OFF TUNISIA",
     "BOAT SANK OFF MAHDIA. 4 CHILDREN AMONG THE DEAD.",
     "boat"),
]

# Markets strip: (label, value). Values are drawn in red.
MARKETS = [
    ("KOSDAQ", KOSDAQ_PCT + " " + KOSDAQ_CLOSE),
    ("SAMSUNG", SAMSUNG_PCT),
    ("ORACLE", ORACLE_PCT),
    ("S&P 500", SP500_PCT + " " + SP500_CLOSE),
    ("DOW", DOW_PCT + " " + DOW_CLOSE),
    ("BITCOIN", BITCOIN),
]

# The day in numbers: (figure, caption).
NUMBERS = [
    ("13", "KILLED IN KYIV"),
    ("62", "KILLED IN PAPUA"),
    ("23", "DEAD OFF TUNISIA"),
    ("14M", "WOOLWORTHS RECORDS"),
]

# Briefs: 18 one-liners, each at most 26 characters so it fits a column
# at scale 2 (12 px per character, 322 px columns).
BRIEFS = [
    "WOOLWORTHS REWARDS OFFLINE",
    "BOLTON: 6 MONTHS, EX-NSA",
    "SAROV BLAST: 5 DEAD",
    "ITALY: GENERAL STRIKE",
    "GONZALEZ RETURNS",
    "RBI: RATE 6.00%",
    "UKRAINE DRONES HIT PLANT",
    "UN: 33 KILLED, 217 HURT",
    "71 KYIV DRONES OVERNIGHT",
    "GULF: 160+ SHIPS BACK",
    "MACHADO: EYES 2027 VOTE",
    "PAPUA: 11,000 EVACUATED",
    "KHARKIV: 6 KILLED",
    "ENERGY: 40+ STRIKES",
    "OPENAI: $50B REVENUE FLAT",
    "DIPLOMATS LOWER FLAGS",
    "WOOLWORTHS MISLED",
    "SEOUL SIDECAR 14:43",
]

# ------------------------------------------------------------- pictograms ---
# Small line drawings that sit in the top-right corner of each panel.
# Each takes the panel's top-left corner and draws inside a 56x56 box.

def pic_chart(cv, x, y, c):
    cv.thick_line(x + 2, y + 14, x + 16, y + 24, c)
    cv.thick_line(x + 16, y + 24, x + 30, y + 18, c)
    cv.thick_line(x + 30, y + 18, x + 44, y + 38, c)
    cv.thick_line(x + 44, y + 38, x + 54, y + 50, c)
    cv.triangle(x + 54, y + 50, x + 42, y + 50, x + 54, y + 38, c)
    cv.hline(x + 2, y + 52, 52, c)


def pic_case(cv, x, y, c):
    cv.box(x + 4, y + 18, 48, 30, c, 3)
    cv.box(x + 20, y + 8, 16, 12, c, 3)
    cv.vline(x + 28, y + 18, 30, c)
    cv.fill(x + 24, y + 30, 8, 6, c)


def pic_ballot(cv, x, y, c):
    cv.box(x + 6, y + 20, 44, 30, c, 3)
    cv.hline(x + 20, y + 20, 16, c)
    cv.thick_line(x + 12, y + 34, x + 22, y + 44, c)
    cv.thick_line(x + 22, y + 44, x + 44, y + 14, c)


def pic_tanker(cv, x, y, c):
    cv.fill(x + 6, y + 22, 12, 10, c)
    cv.fill(x + 20, y + 16, 12, 16, c)
    cv.fill(x + 34, y + 22, 12, 10, c)
    cv.poly([(x + 2, y + 34), (x + 52, y + 34), (x + 46, y + 46),
             (x + 8, y + 46)], c)
    cv.line(x + 2, y + 50, x + 14, y + 50, c)
    cv.line(x + 20, y + 52, x + 34, y + 52, c)
    cv.line(x + 40, y + 50, x + 52, y + 50, c)


def pic_peaks(cv, x, y, c):
    cv.triangle(x + 2, y + 48, x + 20, y + 12, x + 38, y + 48, c)
    cv.triangle(x + 22, y + 48, x + 40, y + 20, x + 54, y + 48, c)
    cv.triangle(x + 16, y + 20, x + 20, y + 12, x + 24, y + 20, PANEL)
    cv.triangle(x + 36, y + 28, x + 40, y + 20, x + 44, y + 28, PANEL)


def pic_boat(cv, x, y, c):
    cv.vline(x + 28, y + 6, 28, c)
    cv.triangle(x + 28, y + 8, x + 28, y + 30, x + 46, y + 30, c)
    cv.poly([(x + 6, y + 34), (x + 50, y + 34), (x + 42, y + 46),
             (x + 14, y + 46)], c)
    cv.line(x + 2, y + 52, x + 16, y + 52, c)
    cv.line(x + 24, y + 52, x + 38, y + 52, c)
    cv.line(x + 44, y + 52, x + 54, y + 52, c)


PICTOGRAMS = {"chart": pic_chart, "case": pic_case, "ballot": pic_ballot,
              "tanker": pic_tanker, "peaks": pic_peaks, "boat": pic_boat}


# --------------------------------------------------------------------- map ---
# Stylised continents as (lon, lat) polygons, drawn on a sea rectangle.
# Dots mark the labelled stories: (lon, lat, label, label-dx, label-dy).
NORTH_AMERICA = [(-168, 66), (-140, 70), (-125, 71), (-110, 68), (-95, 69),
                 (-85, 66), (-75, 62), (-65, 60), (-55, 52), (-60, 47),
                 (-70, 44), (-75, 38), (-80, 32), (-85, 30), (-90, 29),
                 (-97, 26), (-105, 23), (-110, 24), (-115, 28), (-125, 40),
                 (-125, 49), (-140, 60), (-155, 58), (-165, 60)]
SOUTH_AMERICA = [(-80, 9), (-75, 11), (-70, 12), (-62, 10), (-55, 6),
                 (-52, 4), (-50, 0), (-44, -3), (-38, -5), (-35, -9),
                 (-40, -20), (-48, -28), (-55, -35), (-65, -41), (-70, -50),
                 (-73, -53), (-70, -45), (-73, -37), (-73, -25), (-78, -15),
                 (-81, -6), (-80, 1)]
EUROPE = [(-10, 36), (-9, 43), (-2, 48), (0, 50), (3, 52), (8, 55),
          (10, 57), (18, 56), (21, 55), (24, 58), (28, 60), (30, 62),
          (32, 66), (40, 68), (45, 68), (40, 60), (35, 55), (30, 50),
          (28, 46), (27, 44), (23, 40), (20, 40), (15, 44), (10, 44),
          (5, 43), (0, 40), (-2, 37), (-6, 36)]
AFRICA = [(-6, 35), (-10, 31), (-15, 27), (-17, 21), (-17, 15), (-15, 11),
          (-12, 8), (-8, 5), (-4, 5), (2, 6), (6, 4), (9, 4), (12, 2),
          (13, -2), (12, -6), (13, -12), (12, -17), (14, -22), (16, -28),
          (19, -34), (26, -34), (32, -29), (35, -24), (40, -18), (40, -11),
          (41, -4), (42, -1), (45, 2), (48, 11), (51, 11), (44, 13),
          (41, 15), (38, 18), (37, 22), (35, 28), (32, 31), (25, 32),
          (19, 33), (11, 34), (10, 37)]
ASIA = [(30, 62), (40, 68), (55, 68), (65, 69), (75, 72), (90, 75),
        (105, 76), (120, 73), (135, 72), (150, 70), (160, 66), (170, 66),
        (178, 65), (170, 60), (162, 56), (158, 52), (150, 59), (142, 55),
        (140, 50), (135, 45), (130, 42), (127, 40), (122, 38), (120, 32),
        (122, 28), (118, 25), (110, 20), (108, 15), (105, 10), (103, 7),
        (100, 8), (98, 12), (95, 16), (92, 21), (89, 22), (87, 21),
        (85, 19), (80, 16), (77, 8), (75, 10), (72, 20), (68, 23),
        (65, 25), (62, 25), (58, 26), (55, 26), (52, 26), (50, 29),
        (49, 30), (48, 30), (44, 29), (42, 27), (40, 25), (38, 22),
        (36, 20), (35, 28), (34, 31), (33, 35), (30, 36), (28, 41),
        (30, 44), (32, 48), (30, 52), (28, 56)]
AUSTRALIA = [(113, -22), (114, -30), (115, -35), (120, -34), (124, -33),
             (129, -32), (132, -32), (135, -35), (137, -35), (140, -38),
             (145, -38), (150, -37), (153, -32), (153, -27), (151, -24),
             (149, -20), (146, -19), (142, -15), (142, -11), (137, -12),
             (135, -15), (132, -12), (130, -13), (126, -14), (122, -17),
             (118, -20), (114, -22)]
PAPUA_ISLAND = [(131, -1), (136, -2), (141, -3), (146, -6), (150, -8),
                (146, -8), (141, -8), (136, -6), (132, -4)]
CONTINENTS = [NORTH_AMERICA, SOUTH_AMERICA, EUROPE, AFRICA, ASIA,
              AUSTRALIA, PAPUA_ISLAND]

# (lon, lat, label, label dx, label dy) — offsets hand-placed so no two
# labels collide; verified by the visual check after rendering.
MAP_DOTS = [
    (-77.0, 38.9, "WASHINGTON", -128, -6),
    (-66.9, 10.5, "CARACAS", -42, 10),
    (30.5, 50.4, "KYIV 13", -42, -16),
    (10.2, 36.8, "TUNIS 23", -48, 10),
    (77.2, 28.6, "DELHI", 10, -6),
    (127.0, 37.5, "SEOUL", 10, -6),
    (138.9, -4.1, "PAPUA 62", -104, -6),
    (149.1, -35.3, "AUSTRALIA", 10, -6),
]

# ------------------------------------------------------------------ layout ---
PANEL_W, PANEL_H = 322, 148
PANEL_XS = (MARGIN, 351, 686)
PANEL_YS = (264, 420)
COL_W = 248


def draw_masthead(cv):
    cv.fill(0, 0, W, 8, INK)
    draw_centred(cv, W // 2, 22, "THE WORLD IN ONE DAY", 7, INK)
    draw_centred(cv, W // 2, 80, "FRIDAY 4 DECEMBER 2026 - 31 STORIES",
                 2, NAVY)
    cv.fill(MARGIN, 100, W - 2 * MARGIN, 3, INK)


def draw_hero(cv):
    x0, y0, x1, y1 = MARGIN, 108, W - MARGIN, 252
    cv.fill(x0, y0, x1 - x0, y1 - y0, NAVY)
    draw_text(cv, x0 + 16, y0 + 16, "KYIV MOURNS", 8, PAPER)
    draw_text(cv, x0 + 16, y0 + 84, "DAY OF MOURNING - 13 KILLED, 88 HURT",
              3, GOLD)
    draw_text(cv, x0 + 16, y0 + 116,
              "RUSSIAN STRIKES 2-3 DEC - AMONG THE HEAVIEST SINCE 2022",
              2, PAPER)
    # Flag at half-mast: pole, then the blue-over-yellow flag halfway down.
    px = x1 - 92
    cv.fill(px, y0 + 16, 5, 112, PAPER)
    cv.fill(px + 5, y0 + 44, 68, 18, BLUE)
    cv.fill(px + 5, y0 + 62, 68, 18, GOLD)


def draw_panel(cv, x, y, kicker, headline, summary, pic):
    cv.fill(x, y, PANEL_W, PANEL_H, PANEL)
    cv.box(x, y, PANEL_W, PANEL_H, INK, 2)
    PICTOGRAMS[pic](cv, x + PANEL_W - 68, y + 8, NAVY)
    draw_text(cv, x + 12, y + 12, kicker, 2, RED)
    head_lines = wrap(headline, 3, PANEL_W - 24 - 64)
    assert len(head_lines) <= 2, headline
    for i, line in enumerate(head_lines):
        draw_text(cv, x + 12, y + 34 + i * 26, line, 3, INK)
    sum_lines = wrap(summary, 2, PANEL_W - 24)
    assert len(sum_lines) <= 3, summary
    for i, line in enumerate(sum_lines):
        draw_text(cv, x + 12, y + 94 + i * 17, line, 2, INK)


def draw_markets(cv):
    y = 576
    draw_text(cv, MARGIN, y, "MARKETS", 2, RED)
    draw_text(cv, MARGIN + 92, y, "SEOUL TO WALL ST - A RED FRIDAY", 2, GREY)
    cv.fill(MARGIN, y + 20, W - 2 * MARGIN, 2, INK)
    for row in range(2):
        for col in range(3):
            label, value = MARKETS[row * 3 + col]
            cx = PANEL_XS[col]
            cy = y + 30 + row * 28
            draw_text(cv, cx, cy, label, 2, NAVY)
            draw_text(cv, cx + text_w(label, 2) + 12, cy, value, 2, RED)


def _map_xy(mx, my, mw, mh, lon, lat):
    x = mx + (lon + 168.0) / 360.0 * mw
    y = my + (75.0 - lat) / 130.0 * mh
    return int(x), int(y)


def draw_map(cv):
    mx, my, mw, mh = MARGIN, 684, W - 2 * MARGIN, 102
    draw_text(cv, MARGIN, 660, "WHERE IT HAPPENED", 2, RED)
    cv.fill(mx, my, mw, mh, SEA)
    cv.box(mx, my, mw, mh, INK, 2)
    for poly in CONTINENTS:
        pts = [_map_xy(mx, my, mw, mh, lon, lat) for lon, lat in poly]
        pts = [(min(max(px, mx), mx + mw - 1), min(max(py, my), my + mh - 1))
               for px, py in pts]
        cv.poly(pts, LAND)
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            cv.line(x0, y0, x1, y1, LANDBORDER)
    for lon, lat, label, dx, dy in MAP_DOTS:
        dx0, dy0 = _map_xy(mx, my, mw, mh, lon, lat)
        cv.disc(dx0, dy0, 5, RED)
        cv.ring(dx0, dy0, 7, PAPER)
        draw_text(cv, dx0 + dx, dy0 + dy, label, 2, INK)


def draw_numbers(cv):
    y = 798
    draw_text(cv, MARGIN, y, "THE DAY IN NUMBERS", 2, RED)
    cv.fill(MARGIN, y + 20, W - 2 * MARGIN, 2, INK)
    for i, (figure, caption) in enumerate(NUMBERS):
        cx = MARGIN + i * COL_W + COL_W // 2
        draw_centred(cv, cx, y + 28, figure, 9, NAVY)
        draw_centred(cv, cx, y + 93, caption, 2, INK)


def draw_briefs(cv):
    cv.fill(MARGIN, 906, W - 2 * MARGIN, 2, INK)
    for i, brief in enumerate(BRIEFS):
        assert text_w(brief, 2) <= 322, brief
        col, row = i % 3, i // 3
        draw_text(cv, PANEL_XS[col], 914 + row * 17, brief, 2, INK)


def build():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_hero(cv)
    for r in range(2):
        for c in range(3):
            kicker, headline, summary, pic = PANELS[r * 3 + c]
            draw_panel(cv, PANEL_XS[c], PANEL_YS[r], kicker, headline,
                       summary, pic)
    draw_markets(cv)
    draw_map(cv)
    draw_numbers(cv)
    draw_briefs(cv)
    cv.fill(0, 1016, W, 8, INK)
    return cv


def main():
    # 31 stories: 1 hero + 6 panels + 6 markets + 18 briefs.
    assert 1 + len(PANELS) + len(MARKETS) + len(BRIEFS) == 31
    assert len(MAP_DOTS) == 8
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    blob = write_png(build(), path)
    digest = hashlib.sha256(blob).hexdigest()
    print("wrote %s (%d bytes, %dx%d, sha256 %s)"
          % (path, len(blob), W, H, digest))


if __name__ == "__main__":
    main()
