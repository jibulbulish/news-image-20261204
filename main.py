#!/usr/bin/env python3
"""news-image-20261204 v4 — "The World in One Day", Friday 4 December 2026.

A single 1024x1024 newspaper front page summing up the day's world news.
Python 3 standard library only: no Pillow, no network, no clock, no
unseeded randomness. The canvas, the 5x7 bitmap font, the vector scenes and
the PNG encoder (zlib + struct) are all written from scratch in this file.

Layout (top to bottom): masthead | Kyiv hero | world map (12 regions) |
markets strip | 6 featured stories with drawn mini-scenes | UTC timeline |
28-story list | sources footer.

Every story below was first reported on Friday 4 December 2026; see
BUILD-NOTES.md for the date basis of each one. Run twice and the output is
byte-identical (all pseudo-random texture comes from a fixed seed).

Usage:  MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py   # writes entry.png
"""

import hashlib
import math
import os
import random
import struct
import zlib

W, H = 1024, 1024
SEED = 20261204
rng = random.Random(SEED)

# ---------------------------------------------------------------- palette
INK      = (12, 18, 30)      # near-black page ink
PAPER    = (247, 243, 232)    # warm newsprint
NAVY     = (13, 38, 68)      # masthead / deep panels
NAVY2    = (18, 52, 88)
GOLD     = (212, 164, 62)
GOLD_LT  = (232, 196, 110)
RED      = (198, 52, 44)
RED_DK   = (140, 32, 28)
TEAL     = (38, 110, 108)
LAND     = (86, 128, 110)    # map landmass
LAND_LT  = (112, 150, 128)
SEA      = (16, 44, 74)
WHITE    = (245, 245, 240)
GREY     = (120, 126, 134)
GREY_DK  = (70, 76, 86)
DUSK_TOP = (24, 30, 64)
DUSK_MID = (72, 52, 96)
DUSK_LOW = (196, 110, 58)
DUSK_HOR = (240, 178, 96)

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def _i(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._i(x, y)
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            i = self._i(x0, yy)
            self.px[i:i + (x1 - x0) * 3] = bytes(c) * (x1 - x0)

    def hline(self, x0, x1, y, c):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.set(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d <= r * r:
                        self.set(xx, yy, c)
                elif r * r - 2 * r <= d <= r * r:
                    self.set(xx, yy, c)

    def poly(self, pts, c):
        """Scanline fill for a simple polygon (list of (x, y))."""
        if not pts:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(int(xs[k]), int(xs[k + 1]) + 1):
                    self.set(x, y, c)

    def vgrad(self, x, y, w, h, stops):
        """Vertical gradient through colour stops [(pos0-1, colour), ...]."""
        for yy in range(h):
            t = yy / max(1, h - 1)
            for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
                if p0 <= t <= p1:
                    f = 0 if p1 == p0 else (t - p0) / (p1 - p0)
                    col = tuple(int(c0[i] + (c1[i] - c0[i]) * f) for i in range(3))
                    break
            else:
                col = stops[-1][1]
            self.rect(x, y + yy, w, 1, col)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 strings of 5 cells. Baseline sits on row 6; descenders
# (g, j, p, q, y) use rows 2-6 with the tail on row 6.
FONT = {}
def _g(ch, rows):
    FONT[ch] = rows

_g('A', ["01110","10001","10001","11111","10001","10001","10001"])
_g('B', ["11110","10001","10001","11110","10001","10001","11110"])
_g('C', ["01110","10001","10000","10000","10000","10001","01110"])
_g('D', ["11110","10001","10001","10001","10001","10001","11110"])
_g('E', ["11111","10000","10000","11110","10000","10000","11111"])
_g('F', ["11111","10000","10000","11110","10000","10000","10000"])
_g('G', ["01110","10001","10000","10111","10001","10001","01111"])
_g('H', ["10001","10001","10001","11111","10001","10001","10001"])
_g('I', ["01110","00100","00100","00100","00100","00100","01110"])
_g('J', ["00111","00010","00010","00010","00010","10010","01100"])
_g('K', ["10001","10010","10100","11000","10100","10010","10001"])
_g('L', ["10000","10000","10000","10000","10000","10000","11111"])
_g('M', ["10001","11011","10101","10101","10001","10001","10001"])
_g('N', ["10001","11001","10101","10011","10001","10001","10001"])
_g('O', ["01110","10001","10001","10001","10001","10001","01110"])
_g('P', ["11110","10001","10001","11110","10000","10000","10000"])
_g('Q', ["01110","10001","10001","10001","10101","10010","01101"])
_g('R', ["11110","10001","10001","11110","10100","10010","10001"])
_g('S', ["01111","10000","10000","01110","00001","00001","11110"])
_g('T', ["11111","00100","00100","00100","00100","00100","00100"])
_g('U', ["10001","10001","10001","10001","10001","10001","01110"])
_g('V', ["10001","10001","10001","10001","10001","01010","00100"])
_g('W', ["10001","10001","10001","10101","10101","11011","10001"])
_g('X', ["10001","10001","01010","00100","01010","10001","10001"])
_g('Y', ["10001","10001","01010","00100","00100","00100","00100"])
_g('Z', ["11111","00001","00010","00100","01000","10000","11111"])
_g('a', ["00000","00000","01110","00001","01111","10001","01111"])
_g('b', ["10000","10000","11110","10001","10001","10001","11110"])
_g('c', ["00000","00000","01110","10000","10000","10001","01110"])
_g('d', ["00001","00001","01111","10001","10001","10001","01111"])
_g('e', ["00000","00000","01110","10001","11111","10000","01110"])
_g('f', ["00110","01000","01000","11110","01000","01000","01000"])
_g('g', ["00000","01111","10001","10001","01111","00001","01110"])
_g('h', ["10000","10000","11110","10001","10001","10001","10001"])
_g('i', ["00100","00000","01100","00100","00100","00100","01110"])
_g('j', ["00010","00000","00110","00010","00010","10010","01100"])
_g('k', ["10000","10000","10010","10100","11000","10100","10010"])
_g('l', ["01100","00100","00100","00100","00100","00100","01110"])
_g('m', ["00000","00000","11010","10101","10101","10101","10101"])
_g('n', ["00000","00000","11110","10001","10001","10001","10001"])
_g('o', ["00000","00000","01110","10001","10001","10001","01110"])
_g('p', ["00000","00000","11110","10001","10001","11110","10000"])
_g('q', ["00000","00000","01111","10001","10001","01111","00001"])
_g('r', ["00000","00000","10110","11001","10000","10000","10000"])
_g('s', ["00000","00000","01111","10000","01110","00001","11110"])
_g('t', ["01000","01000","11110","01000","01000","01000","00110"])
_g('u', ["00000","00000","10001","10001","10001","10001","01111"])
_g('v', ["00000","00000","10001","10001","10001","01010","00100"])
_g('w', ["00000","00000","10001","10101","10101","10101","01010"])
_g('x', ["00000","00000","10001","01010","00100","01010","10001"])
_g('y', ["00000","00000","10001","10001","01111","00001","01110"])
_g('z', ["00000","00000","11111","00010","00100","01000","11111"])
_g('0', ["01110","10001","10011","10101","11001","10001","01110"])
_g('1', ["00100","01100","00100","00100","00100","00100","01110"])
_g('2', ["01110","10001","00001","00110","01000","10000","11111"])
_g('3', ["11111","00010","00100","00010","00001","10001","01110"])
_g('4', ["00010","00110","01010","10010","11111","00010","00010"])
_g('5', ["11111","10000","11110","00001","00001","10001","01110"])
_g('6', ["00110","01000","10000","11110","10001","10001","01110"])
_g('7', ["11111","00001","00010","00100","01000","01000","01000"])
_g('8', ["01110","10001","10001","01110","10001","10001","01110"])
_g('9', ["01110","10001","10001","01111","00001","00010","01100"])
_g(' ', ["00000","00000","00000","00000","00000","00000","00000"])
_g('.', ["00000","00000","00000","00000","00000","01100","01100"])
_g(',', ["00000","00000","00000","00000","01100","00100","01000"])
_g(':', ["00000","01100","01100","00000","01100","01100","00000"])
_g(';', ["00000","01100","01100","00000","01100","00100","01000"])
_g('!', ["00100","00100","00100","00100","00100","00000","00100"])
_g('?', ["01110","10001","00001","00110","00100","00000","00100"])
_g('-', ["00000","00000","00000","01110","00000","00000","00000"])
_g("'", ["00100","00100","01000","00000","00000","00000","00000"])
_g('"', ["01010","01010","01010","00000","00000","00000","00000"])
_g('(', ["00010","00100","01000","01000","01000","00100","00010"])
_g(')', ["01000","00100","00010","00010","00010","00100","01000"])
_g('/', ["00001","00010","00010","00100","01000","01000","10000"])
_g('%', ["11001","11010","00010","00100","01000","01011","10011"])
_g('+', ["00000","00100","00100","01110","00100","00100","00000"])
_g('=', ["00000","00000","11111","00000","11111","00000","00000"])
_g('&', ["01100","10010","10100","01000","10101","10010","01101"])
_g('\u00b7', ["00000","00000","00000","01100","01100","00000","00000"])  # middle dot
_g('\u00b0', ["01100","10010","10010","01100","00000","00000","00000"])  # degree
_g('$', ["00100","01111","10100","01110","00101","11110","00100"])
_g('#', ["01010","01010","11111","01010","11111","01010","01010"])
_g('*', ["00000","10101","01110","10101","00000","00000","00000"])
_g('~', ["00000","00000","01001","10110","00000","00000","00000"])
_g('>', ["10000","01000","00100","00010","00100","01000","10000"])
_g('<', ["00001","00010","00100","01000","00100","00010","00001"])
_g('[', ["01110","01000","01000","01000","01000","01000","01110"])
_g(']', ["01110","00010","00010","00010","00010","00010","01110"])
_g('\u2014', ["00000","00000","00000","01110","00000","00000","00000"])  # em dash
_g('\u2013', ["00000","00000","00000","01110","00000","00000","00000"])  # en dash
_g('_', ["00000","00000","00000","00000","00000","00000","11111"])

def char_w(ch, scale):
    return 6 * scale

def text_w(s, scale):
    return sum(char_w(c, scale) for c in s) - scale if s else 0

def draw_text(cv, x, y, s, colour, scale=1):
    """Draw text at top-left (x, y). Unknown chars render as space."""
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[' '])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '1':
                    cv.rect(cx + col * scale, y + row * scale, scale, scale, colour)
        cx += 6 * scale
    return cx

def wrap(s, max_w, scale):
    """Greedy word wrap; returns list of lines, each fitting max_w."""
    lines, cur = [], ''
    for word in s.split(' '):
        trial = word if not cur else cur + ' ' + word
        if text_w(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

def draw_block(cv, x, y, lines, colour, scale, pitch):
    for i, ln in enumerate(lines):
        draw_text(cv, x, y + i * pitch, ln, colour, scale)

def fit_assert(lines, max_lines, what):
    assert len(lines) <= max_lines, "%s needs %d lines, max %d: %r" % (
        what, len(lines), max_lines, lines)

# ---------------------------------------------------------------- the day
# Every entry: (region, headline, sub-line). All first reported Fri 4 Dec 2026.
HERO = ("UKRAINE",
        "KYIV HOLDS DAY OF MOURNING",
        "Russian strikes kill 13+; Zelenskyy urges faster aid.",
        "13+ KILLED  ·  DAY OF MOURNING  ·  ZELENSKYY: SPEED UP AID")

FEATURED = [
    ("INDIA", "PARLIAMENT PASSES WOMEN'S QUOTA",
     "Lok Sabha to 850 seats; a third reserved for women.", "parliament"),
    ("VENEZUELA", "GONZALEZ RETURNS FROM EXILE",
     "Crowds chant 'elections now' as the opposition leader comes home.", "crowd"),
    ("PAPUA", "PAPUA UNREST: 62 DEAD, 69 HURT",
     "Police count rises after Dec 1 anniversary violence; 39 dead in Wamena.", "hills"),
    ("HORMUZ", "3 TANKERS HIT MINES IN HORMUZ",
     "Claim unverified; no ships named. US says earlier claims were false.", "tanker"),
    ("AUSTRALIA", "WOOLWORTHS HACK HITS 14M RECORDS",
     "Everyday Rewards database breached; cards, bank data, passwords safe.", "cart"),
    ("KOREA", "KOSPI PLUNGES 5.01% ON AI FEARS",
     "Seoul ends 6-day rally at 5,241.55 after OpenAI revenue report.", "chart"),
]

# 28 list stories: (region, one line, <= ~80 chars at scale 1)
LIST = [
    ("USA", "Trump signs bipartisan permitting overhaul; promotes Keystone XL."),
    ("JAPAN", "Tokyo on alert as China flies H-6 bomber near airspace."),
    ("USA", "Nvidia CEO Huang grilled in Senate; admits chips reached China."),
    ("GAZA", "Rain floods displacement tents across the Strip."),
    ("IRAN", "Iran urges UN council to press US to lift naval blockade."),
    ("ITALY", "General strike halts rail, transport and schools."),
    ("NORWAY", "Labour removes the Nobel Peace Prize committee chair."),
    ("UAE", "UAE quits Quad on Sudan over peace-approach split."),
    ("TURKEY", "M5.5 quake strikes Corum province."),
    ("BANGLADESH", "ADB approves $350M education package."),
    ("NEPAL", "August flood toll jumps to 5,366."),
    ("EU", "EU and France widen checks on ~670 Russian shadow ships."),
    ("USA", "November jobs report due ahead of Fed decision."),
    ("KOREA", "Kim Jong Un returns home after China state visit."),
    ("USA", "Ex-NSA chief John Bolton faces sentencing today."),
    ("AUSTRALIA", "Court rules Woolworths ran illusory discounts."),
    ("EUROPE", "Extreme weather to cost Europe EUR 112bn in 2026."),
    ("UK", "England hits record early-Dec flu admissions."),
    ("SUDAN", "UN condemns Darfur drone strike on aid house."),
    ("GERMANY", "Berlin summons Russian envoy, pledges more Kyiv missiles."),
    ("CLIMATE", "Strongest El Nino ever to peak Dec-Jan, UN says."),
    ("WORLD", "Billionaires pass 3,000; wealth nears $20T."),
    ("MARKETS", "Bitcoin steadies near $93k after quantum-warning rout."),
    ("SERBIA", "Vucic's party to boycott presidential election."),
    ("RUSSIA", "Moscow says leaked Macron-Burnham call is authentic."),
    ("INDIA", "RBI hikes repo rate 50bps to 6.00%, biggest since Sep 2022."),
    ("TUNISIA", "Boat sinks off Tunisia; 23 migrants dead, incl. 4 children."),
    ("AUSTRALIA", "Sydney hits 40.3C in heatwave; airport peaks at 41.7C."),
]

TIMELINE = [
    ("00:04", "TRUMP BACKS US AID FOR SYRIA"),
    ("00:14", "TOKYO ALERT OVER CHINA JETS"),
    ("00:53", "SENATORS GRILL NVIDIA'S HUANG"),
    ("01:19", "BERLIN URGES UNITY ON UKRAINE"),
    ("01:55", "RUBIO WARNS WAR MAY SPREAD"),
    ("02:03", "NORWAY OUSTS NOBEL CHAIR"),
]

# (label, lon, lat, dx, dy) — label offset from the marker in pixels
MARKERS = [
    ("KYIV",      30.5,  50.5,   8, -11),
    ("LONDON",    -0.1,  51.5, -52, -11),
    ("TUNIS",     10.2,  36.8, -46,   8),
    ("GAZA",      34.5,  31.5,   8,   2),
    ("WASHINGTON", -77.0, 38.9, -84, -11),
    ("CARACAS",  -66.9,  10.5, -66,   2),
    ("DELHI",     77.2,  28.6,   8, -11),
    ("HORMUZ",    56.5,  26.5,   8,  10),
    ("WAMENA",   138.9,  -4.1,   8, -11),
    ("SEOUL",    127.0,  37.6,   8, -11),
    ("TOKYO",    139.7,  35.7,   8,   3),
    ("SYDNEY",   151.2, -33.9,   8, -11),
]

# Coarse continent outlines in (lon, lat), equirectangular.
CONTINENTS = [
    # North America
    [(-168, 66), (-150, 70), (-130, 71), (-115, 72), (-100, 73), (-92, 80),
     (-84, 74), (-76, 71), (-66, 62), (-56, 52), (-60, 46), (-68, 43),
     (-75, 36), (-81, 31), (-86, 30), (-90, 21), (-94, 18), (-100, 16),
     (-105, 20), (-111, 24), (-116, 31), (-124, 41), (-125, 49),
     (-133, 57), (-145, 60), (-155, 58), (-162, 59)],
    # South America
    [(-80, 10), (-74, 11), (-68, 12), (-60, 9), (-52, 5), (-50, 0),
     (-42, -3), (-35, -8), (-39, -18), (-46, -25), (-52, -32),
     (-58, -38), (-65, -42), (-70, -52), (-73, -50), (-73, -38),
     (-72, -20), (-77, -12), (-81, -5), (-80, 4)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (4, 53), (7, 57), (10, 59),
     (16, 56), (20, 55), (23, 58), (27, 60), (30, 63), (28, 67),
     (24, 70), (18, 69), (12, 66), (7, 62), (5, 58), (2, 52),
     (-2, 50), (-5, 48), (-9, 44), (-10, 38)],
    # Africa
    [(-17, 15), (-12, 28), (-6, 34), (2, 37), (10, 37), (18, 33),
     (26, 32), (32, 31), (36, 27), (41, 15), (46, 11), (51, 11),
     (48, 1), (41, -8), (38, -15), (35, -22), (32, -29), (27, -33),
     (19, -35), (16, -29), (13, -20), (12, -10), (9, -1), (9, 4),
     (-6, 5), (-12, 8), (-17, 12)],
    # Asia (mainland, simplified)
    [(30, 36), (36, 36), (42, 38), (48, 38), (52, 37), (57, 27),
     (61, 25), (66, 25), (72, 20), (77, 8), (80, 7), (81, 13),
     (85, 19), (89, 22), (92, 16), (96, 16), (99, 10), (101, 7),
     (104, 2), (107, 10), (109, 14), (106, 20), (109, 18), (112, 21),
     (117, 23), (121, 27), (122, 32), (121, 36), (124, 39), (128, 40),
     (131, 43), (135, 44), (139, 46), (141, 50), (142, 55), (140, 60),
     (148, 60), (156, 59), (162, 60), (166, 62), (172, 64), (178, 65),
     (173, 64), (162, 58), (156, 52), (150, 59), (142, 54), (135, 43),
     (128, 38), (122, 37), (118, 34), (112, 31), (105, 28), (100, 25),
     (97, 22), (92, 21), (88, 22), (84, 19), (80, 15), (76, 10),
     (73, 18), (68, 23), (62, 25), (57, 26), (52, 27), (48, 29),
     (44, 30), (40, 31), (36, 36)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (120, -34), (126, -32),
     (130, -32), (134, -33), (137, -35), (140, -38), (145, -38),
     (150, -37), (153, -27), (153, -31), (149, -24), (146, -19),
     (142, -11), (137, -12), (132, -12), (127, -14), (123, -17),
     (118, -20), (114, -22)],
    # Japan (small blob chain)
    [(130, 31), (132, 33), (134, 34), (136, 35), (138, 35), (140, 36),
     (141, 39), (141, 42), (143, 44), (145, 44), (143, 41), (141, 38),
     (139, 36), (136, 33), (133, 33), (131, 31)],
    # United Kingdom
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (1, 52),
     (1, 51), (-2, 50), (-5, 50)],
    # New Zealand
    [(167, -45), (169, -43), (172, -41), (175, -38), (178, -38),
     (176, -40), (173, -42), (169, -46), (167, -45)],
]

# ---------------------------------------------------------------- scenes
def draw_hero(cv, x, y, w, h):
    """Dusk Kyiv skyline: St Sophia bell tower + golden domes, Motherland
    Monument, candle row, black mourning ribbon."""
    cv.vgrad(x, y, w, h, [(0.0, DUSK_TOP), (0.45, DUSK_MID),
                          (0.75, DUSK_LOW), (1.0, DUSK_HOR)])
    base = y + h - 52
    # low sun near the horizon (drawn first so buildings occlude it)
    cv.circle(x + w - 70, base - 26, 18, (244, 196, 110))
    cv.circle(x + w - 70, base - 26, 12, (250, 214, 140))
    # stars in the upper sky
    for _ in range(70):
        sx = x + rng.randint(4, w - 8)
        sy = y + rng.randint(4, 84)
        cv.set(sx, sy, (255, 240, 200))
        if rng.random() < 0.3:
            cv.set(sx + 1, sy, (255, 240, 200))
    # far skyline
    bx = x + 8
    while bx < x + w - 60:
        bw = rng.randint(22, 46)
        bh = rng.randint(26, 66)
        cv.rect(bx, base - bh, bw, bh, (34, 34, 66))
        for wy in range(base - bh + 6, base - 6, 12):
            for wx in range(bx + 5, bx + bw - 4, 10):
                if rng.random() < 0.4:
                    cv.rect(wx, wy, 3, 4, (250, 200, 110))
        bx += bw + rng.randint(2, 8)
    # St Sophia bell tower (left third) — lighter silhouette so it reads
    # against the dusk sky, with a gold band and lit windows
    tx = x + 120
    cv.rect(tx, y + 58, 34, base - y - 58, (86, 76, 118))
    cv.rect(tx - 4, y + 52, 42, 10, (86, 76, 118))
    cv.rect(tx - 4, y + 52, 42, 4, GOLD)
    cv.poly([(tx - 6, y + 52), (tx + 17, y + 18), (tx + 40, y + 52)], (86, 76, 118))
    cv.circle(tx + 17, y + 16, 15, (150, 110, 40))
    cv.circle(tx + 17, y + 16, 13, GOLD)          # golden onion dome
    cv.vline(tx + 17, y + 2, y + 6, GOLD)
    cv.hline(tx + 13, tx + 21, y + 4, GOLD)
    for wy in range(y + 66, base - 8, 16):
        cv.rect(tx + 8, wy, 6, 9, (250, 200, 110))
        cv.rect(tx + 20, wy, 6, 9, (250, 200, 110))
    # golden onion domes of the cathedral (neck + dome + cross)
    for dx, dr in ((x + 192, 20), (x + 238, 15), (x + 276, 11)):
        cv.rect(dx - dr, base - 74, dr * 2, 74, (66, 58, 96))
        cv.rect(dx - 4, base - 74 - 8, 8, 8, (66, 58, 96))
        cv.circle(dx, base - 74, dr + 2, (150, 110, 40))
        cv.circle(dx, base - 74, dr, GOLD)
        cv.vline(dx, base - 74 - dr - 9, base - 74 - dr - 1, GOLD)
    # Motherland Monument (right of centre): thicker, lighter steel-blue
    mx = x + 330
    cv.rect(mx - 7, base - 168, 14, 168, (96, 96, 138))
    cv.circle(mx, base - 172, 10, (96, 96, 138))
    cv.line(mx + 6, base - 150, mx + 22, base - 186, (96, 96, 138))
    cv.line(mx + 22, base - 186, mx + 30, base - 170, (96, 96, 138))
    cv.line(mx - 6, base - 146, mx - 30, base - 128, (96, 96, 138))
    cv.rect(mx - 7, base - 168, 3, 168, (150, 150, 190))  # edge highlight
    # ground + candle row
    cv.rect(x, base, w, h - (base - y), (16, 14, 26))
    for i in range(14):
        cxp = x + 18 + i * 40
        cv.rect(cxp, base + 14, 5, 16, (232, 228, 214))
        cv.circle(cxp + 2, base + 10, 3, (250, 190, 60))
        cv.circle(cxp + 2, base + 10, 1, (255, 240, 160))
    # black mourning ribbon, top-left corner
    cv.poly([(x, y), (x + 118, y), (x + 96, y + 30), (x, y + 30)], INK)
    draw_text(cv, x + 12, y + 10, "IN MEMORIAM", WHITE, 1)

def draw_mini(cv, kind, x, y, w, h):
    """One small drawn scene inside a featured card (96 x ~110)."""
    cx, cy = x + w // 2, y + h // 2
    if kind == "parliament":
        cv.rect(x, y + 8, w, h - 8, NAVY2)
        cv.rect(x + 12, cy - 8, w - 24, 12, GOLD_LT)      # pediment base
        cv.poly([(x + 8, cy - 8), (cx, cy - 34), (x + w - 8, cy - 8)], GOLD)
        cv.circle(cx, cy - 40, 9, GOLD)
        for i in range(5):
            cv.rect(x + 12 + i * 15, cy + 4, 7, h - cy - 14, PAPER)
        cv.rect(x, y + h - 8, w, 8, GOLD)
    elif kind == "crowd":
        cv.rect(x, y + 8, w, h - 8, (64, 40, 60))
        for row in range(4):
            for i in range(6):
                hx = x + 10 + i * 14 + (row % 2) * 5
                hy = y + 34 + row * 18
                cv.circle(hx, hy, 5, (232, 200, 150) if (i + row) % 2 else (200, 170, 130))
                cv.rect(hx - 6, hy + 5, 12, 12, (90, 60, 70) if row % 2 else (60, 90, 120))
        cv.rect(x + 8, y + 12, 26, 5, GOLD)   # flags
        cv.rect(x + 8, y + 17, 26, 5, (40, 90, 160))
        cv.rect(x + 8, y + 22, 26, 5, RED)
        cv.rect(x + w - 34, y + 12, 26, 5, GOLD)
        cv.rect(x + w - 34, y + 17, 26, 5, (40, 90, 160))
        cv.rect(x + w - 34, y + 22, 26, 5, RED)
    elif kind == "hills":
        cv.vgrad(x, y + 8, w, h - 8, [(0.0, (40, 50, 70)), (1.0, (90, 50, 40))])
        cv.poly([(x, y + h - 20), (x + 26, y + 34), (x + 52, y + h - 20)], (30, 44, 60))
        cv.poly([(x + 40, y + h - 20), (x + 70, y + 26), (x + w, y + h - 20)], (24, 38, 52))
        for i, (dx, dy) in enumerate(((18, 52), (52, 62), (74, 48))):
            cv.circle(x + dx, y + dy, 4, RED)
            draw_text(cv, x + dx - 2, y + dy - 13, str(62 if i == 0 else 39 if i == 1 else 69),
                      WHITE, 1)
        cv.rect(x, y + h - 8, w, 8, (20, 22, 34))
    elif kind == "tanker":
        cv.vgrad(x, y + 8, w, h - 8, [(0.0, (20, 48, 84)), (1.0, (16, 40, 66))])
        cv.rect(x + 10, cy - 6, w - 20, 18, (120, 40, 36))   # hull
        cv.rect(x + 14, cy - 22, 16, 16, (200, 200, 200))    # bridge
        cv.rect(x + w - 22, cy - 30, 4, 24, (200, 200, 200)) # funnel
        cv.circle(x + 22, cy + 34, 9, (40, 40, 44))          # mine
        for a in range(8):
            ang = a * math.pi / 4
            cv.line(x + 22, cy + 34,
                    int(x + 22 + 13 * math.cos(ang)),
                    int(cy + 34 + 13 * math.sin(ang)), (40, 40, 44))
        cv.circle(x + w - 26, cy - 34, 7, (250, 190, 60))    # explosion
        cv.circle(x + w - 26, cy - 34, 3, (255, 240, 160))
        for wx in range(x + 6, x + w - 6, 12):
            cv.rect(wx, cy + 22, 7, 2, (120, 170, 200))
    elif kind == "cart":
        cv.rect(x, y + 8, w, h - 8, (30, 60, 66))
        cv.line(x + 12, y + 30, x + w - 14, y + 30, PAPER)
        cv.line(x + 12, y + 30, x + 20, y + 62, PAPER)
        cv.line(x + 20, y + 62, x + w - 18, y + 62, PAPER)
        for wx in range(x + 16, x + w - 16, 9):
            cv.vline(wx, y + 32, y + 60, PAPER)
        cv.circle(x + 26, y + 72, 5, PAPER)
        cv.circle(x + w - 26, y + 72, 5, PAPER)
        # padlock
        cv.rect(cx - 14, cy + 8, 28, 22, GOLD)
        cv.rect(cx - 9, cy - 6, 18, 16, GOLD)
        cv.rect(cx - 5, cy - 2, 10, 8, (30, 60, 66))
        cv.circle(cx, cy + 18, 4, (30, 60, 66))
    elif kind == "chart":
        cv.rect(x, y + 8, w, h - 8, (24, 30, 44))
        cv.hline(x + 6, x + w - 6, y + h - 22, GREY)
        cv.vline(x + 10, y + 16, y + h - 22, GREY)
        pts = [(14, 22), (28, 20), (42, 30), (56, 44), (70, 66), (84, 82)]
        for (px0, py0), (px1, py1) in zip(pts, pts[1:]):
            cv.line(x + px0, y + py0, x + px1, y + py1, RED)
            cv.circle(x + px0, y + py0, 2, RED)
        cv.circle(x + 84, y + 82, 3, RED)
        draw_text(cv, x + 8, y + 12, "-5.01%", RED, 1)
        cv.line(x + w - 30, y + 62, x + w - 12, y + 84, RED)
        cv.line(x + w - 12, y + 84, x + w - 12, y + 72, RED)
        cv.line(x + w - 12, y + 84, x + w - 24, y + 84, RED)

# ---------------------------------------------------------------- PNG out
def write_png(cv, path):
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return png

# ---------------------------------------------------------------- build
def build():
    assert len(FEATURED) == 6, "featured must be 6"
    assert len(LIST) == 28, "list must be 28"
    assert len(TIMELINE) == 6, "timeline must be 6"
    assert len(MARKERS) == 12, "map markers must be 12"
    total = 1 + len(FEATURED) + len(LIST)
    assert total == 35, "total stories must be 35, got %d" % total

    cv = Canvas(W, H, PAPER)

    # ---- masthead (y 0..58)
    cv.rect(0, 0, W, 58, NAVY)
    cv.rect(0, 54, W, 4, GOLD)
    draw_text(cv, 16, 8, "THE WORLD IN ONE DAY", WHITE, 4)
    draw_text(cv, W - 16 - text_w("FRIDAY 4 DECEMBER 2026", 2), 12,
              "FRIDAY 4 DECEMBER 2026", GOLD_LT, 2)
    draw_text(cv, W - 16 - text_w("35 STORIES  ·  6 CONTINENTS  ·  ALL DATED 4 DEC 2026", 1), 36,
              "35 STORIES  ·  6 CONTINENTS  ·  ALL DATED 4 DEC 2026", GOLD, 1)

    # ---- hero (y 58..300)
    HX, HY, HW, HH = 0, 58, 620, 242
    draw_hero(cv, HX, HY, HW, HH)
    cv.rect(HW, HY, W - HW, HH, NAVY)
    cv.rect(HW, HY, 4, HH, GOLD)
    kicker = HERO[0] + "  —  TOP STORY"
    draw_text(cv, HW + 20, HY + 16, kicker, GOLD, 1)
    hl = wrap(HERO[1], W - HW - 40, 3)
    fit_assert(hl, 2, "hero headline")
    draw_block(cv, HW + 20, HY + 36, hl, WHITE, 3, 26)
    sub = wrap(HERO[2], W - HW - 40, 2)
    fit_assert(sub, 2, "hero sub")
    draw_block(cv, HW + 20, HY + 36 + len(hl) * 26 + 8, sub, (210, 214, 220), 2, 18)
    fy = HY + HH - 44
    cv.rect(HW + 20, fy, W - HW - 40, 30, RED_DK)
    draw_text(cv, HW + 28, fy + 11, HERO[3], WHITE, 1)

    # ---- map (y 300..470)
    MX, MY, MW, MH = 0, 300, W, 170
    cv.rect(MX, MY, MW, MH, SEA)
    draw_text(cv, 16, MY + 8, "THE DAY ON THE MAP  —  12 REGIONS", GOLD_LT, 1)
    map_x0, map_y0, map_x1, map_y1 = 16, MY + 22, W - 16, MY + MH - 6
    def proj(lon, lat):
        px = map_x0 + (lon + 180) / 360.0 * (map_x1 - map_x0)
        py = map_y0 + (75 - lat) / 135.0 * (map_y1 - map_y0)
        return int(px), int(py)
    # graticule
    for lon in range(-150, 181, 30):
        x0, _ = proj(lon, 0)
        cv.vline(x0, map_y0, map_y1, (28, 62, 96))
    for lat in (-30, 0, 30, 60):
        _, y0 = proj(0, lat)
        cv.hline(map_x0, map_x1, y0, (28, 62, 96))
    for poly_lonlat in CONTINENTS:
        cv.poly([proj(lon, lat) for lon, lat in poly_lonlat], LAND)
    # markers + labels
    for label, lon, lat, dx, dy in MARKERS:
        mx, my = proj(lon, lat)
        cv.circle(mx, my, 5, RED)
        cv.circle(mx, my, 2, WHITE)
        draw_text(cv, mx + dx, my + dy, label, WHITE, 1)

    # ---- markets strip (y 470..496)
    cv.rect(0, 470, W, 26, INK)
    markets = ("MARKETS  ·  KOSPI -5.01% (5,241.55)  ·  NIKKEI -2.7%  ·  "
               "RBI REPO 6.00%  ·  BITCOIN ~$93K  ·  KOSDAQ -5.92%")
    draw_text(cv, 16, 478, markets, GOLD_LT, 1)

    # ---- featured (y 496..740): 2 rows x 3 cards
    cw, ch, gap = 336, 118, 8
    for idx, (region, head, sub, kind) in enumerate(FEATURED):
        row, col = divmod(idx, 3)
        fx = 4 + col * (cw + gap)
        fy = 496 + row * (ch + gap)
        cv.rect(fx, fy, cw, ch, WHITE)
        cv.rect(fx, fy, cw, 3, GOLD)
        cv.rect(fx, fy, 3, ch, NAVY)
        draw_mini(cv, kind, fx + 8, fy + 4, 92, ch - 8)
        tx = fx + 108
        draw_text(cv, tx, fy + 10, region, RED, 1)
        hl = wrap(head, cw - 116, 2)
        fit_assert(hl, 2, "featured headline %s" % region)
        draw_block(cv, tx, fy + 26, hl, INK, 2, 16)
        sl = wrap(sub, cw - 116, 1)
        fit_assert(sl, 3, "featured sub %s" % region)
        draw_block(cv, tx, fy + 26 + len(hl) * 16 + 4, sl, GREY_DK, 1, 10)

    # ---- timeline (y 740..812)
    cv.rect(0, 740, W, 72, NAVY)
    draw_text(cv, 16, 748, "THE DAY IN UTC", GOLD, 1)
    for i, (t, txt) in enumerate(TIMELINE):
        col, row = i % 3, i // 3
        tx = 16 + col * 336
        ty = 768 + row * 20
        draw_text(cv, tx, ty, t, GOLD_LT, 1)
        draw_text(cv, tx + 42, ty, txt, WHITE, 1)

    # ---- list (y 812..992): 2 cols x 14 rows
    draw_text(cv, 16, 820, "THE REST OF THE DAY  —  28 MORE STORIES", NAVY, 1)
    cv.rect(16, 836, W - 32, 2, GOLD)
    for i, (region, line) in enumerate(LIST):
        col, row = divmod(i, 14)
        lx = 16 + col * 504
        ly = 846 + row * 11
        draw_text(cv, lx, ly, region + " —", RED_DK, 1)
        draw_text(cv, lx + text_w(region + " — ", 1), ly, line, INK, 1)

    # ---- footer (y 992..1024)
    cv.rect(0, 992, W, 32, NAVY)
    draw_text(cv, 16, 998,
              "SOURCES: AP · REUTERS · BBC · AL JAZEERA · THE GUARDIAN · YONHAP · "
              "XINHUA · INDIAN EXPRESS · KOREA JOONGANG DAILY · RBI · WOOLWORTHS GROUP",
              (190, 196, 204), 1)
    draw_text(cv, 16, 1010,
              "ALL STORIES FIRST REPORTED FRIDAY 4 DECEMBER 2026  ·  "
              "BUILT WITH PYTHON STDLIB ONLY  ·  NO IMAGE IS OLDER THAN THE DAY ITSELF",
              GOLD_LT, 1)

    # ---- newsprint grain: sparse seeded darkening over the whole page.
    # Gives the flat colour areas a print texture and lifts the PNG out
    # of the ultra-compressible flat-colour range. Deterministic.
    gr = random.Random(SEED + 7)
    px = cv.px
    for i in range(0, len(px), 3):
        if gr.random() < 0.04:
            d = gr.randint(4, 10)
            px[i] = max(0, px[i] - d)
            px[i + 1] = max(0, px[i + 1] - d)
            px[i + 2] = max(0, px[i + 2] - d)

    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    png = write_png(cv, path)
    sha = hashlib.sha256(png).hexdigest()
    print("wrote %s  %d bytes  sha256=%s" % (path, len(png), sha))
    print("stories: 1 hero + %d featured + %d list = %d"
          % (len(FEATURED), len(LIST), total))

if __name__ == "__main__":
    build()
