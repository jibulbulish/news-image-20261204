#!/usr/bin/env python3
"""The World in One Day — Friday 4 December 2026 (v2, stdlib-only port).

A program that draws one 1024x1024 PNG poster summing up the world news of
Friday 4 December 2026: 29 stories (1 hero + 6 featured + 22 more), 12 regions
marked on a drawn world map, a UTC timeline and six hand-drawn scenes.

Built from scratch in this session (4 Dec 2026) for make.fun's
"Sum up 4 December's world news in one image" bounty (news-image-20261204).

Python 3 standard library ONLY — no Pillow, no other dependency: the grading
container installs nothing before the program runs (kit RULES.txt: "standard
library only"). Images are drawn into an RGBA bytearray by the Canvas class
below, text is set with an embedded proportional 5x7 bitmap font (drawn from
scratch for this poster), and the PNG file is encoded by hand with zlib +
struct. No network, no clock, no randomness — every pseudo-random value comes
from a fixed-seed generator, so two runs write byte-identical PNG files.

Usage:  python3 main.py        # writes entry.png to $MAKEFUN_OUTPUT_DIR
                                 # (default /output)
"""

import hashlib
import math
import os
import random
import struct
import sys
import zlib

W, H = 1024, 1024
OUT_NAME = "entry.png"

# Font "paths" are labels only — the bitmap font is embedded data below and
# no font file is ever read (the grading container has no DejaVu fonts).
FONT_DIR = "/usr/share/fonts/truetype/dejavu"
SERIF_B = os.path.join(FONT_DIR, "DejaVuSerif-Bold.ttf")
SANS = os.path.join(FONT_DIR, "DejaVuSans.ttf")
SANS_B = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")

# Fixed seed: the only source of "randomness" in the whole program.
RNG = random.Random(20261204)

# ---------------------------------------------------------------- palette
NAVY = (11, 30, 58)
NAVY2 = (18, 58, 107)
GOLD = (212, 175, 55)
GOLD_LT = (240, 205, 110)
PAPER = (250, 246, 236)
PAPER_DK = (238, 230, 212)
INK = (24, 24, 28)
MUTED = (90, 88, 84)
OCEAN_TOP = (38, 110, 150)
OCEAN_BOT = (16, 58, 96)
LAND = (96, 148, 92)
LAND_DK = (47, 93, 58)
LAND_TX = (70, 120, 70)
RED = (178, 34, 34)
WHITE = (255, 255, 255)
BLACK = (10, 10, 12)

CARD_COLORS = [
    (178, 34, 34),    # Venezuela — red
    (18, 58, 107),    # USA permit — navy
    (200, 90, 20),    # Japan — orange
    (20, 120, 80),    # Nvidia — green
    (30, 90, 160),    # Ukraine — blue
    (90, 90, 110),    # Gaza — slate
]

# ------------------------------------------------------------- bitmap font
# Proportional 5x7 bitmap font, every glyph drawn from scratch for this
# poster. Each glyph is 7 rows; '#' is a set pixel, '.' is empty. Rows in a
# glyph all have the same length (the glyph's width); narrow glyphs (i, l,
# space, punctuation) are 1-4 columns wide, wide glyphs (M, W, m, w) are 5.
# The font covers printable ASCII plus the accented/punctuation characters
# the poster text uses: — – · € á ñ Ç č ć.
GLYPHS = {
    ' ': ("...", "...", "...", "...", "...", "...", "..."),
    '!': (".#.", ".#.", ".#.", ".#.", ".#.", "...", ".#."),
    '"': ("#.#", "#.#", "#.#", "...", "...", "...", "..."),
    '#': (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '%': ("##..#", "##.#.", "....#", "...#.", "..#..", ".#.##", "#.##."),
    '&': (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "'": (".#.", ".#.", "#..", "...", "...", "...", "..."),
    '(': ("..#", ".#.", "#..", "#..", "#..", ".#.", "..#"),
    ')': ("#..", ".#.", "..#", "..#", "..#", ".#.", "#.."),
    '*': (".....", "..#..", "#.#.#", ".###.", "#.#.#", "..#..", "....."),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    ',': ("...", "...", "...", "...", "...", ".##", ".#."),
    '-': ("....", "....", "....", "####", "....", "....", "...."),
    '.': ("...", "...", "...", "...", "...", "...", ".##"),
    '/': ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': (".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###"),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    ':': ("...", ".##", ".##", "...", ".##", ".##", "..."),
    ';': ("...", ".##", ".##", "...", ".##", ".#.", "#.."),
    '<': ("...#", "..#.", ".#..", "#...", ".#..", "..#.", "...#"),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '>': ("#...", ".#..", "..#.", "...#", "..#.", ".#..", "#..."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '@': (".###.", "#...#", "#.###", "#.#.#", "#.##.", "#....", ".###."),
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': ("###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '[': ("###", "#..", "#..", "#..", "#..", "#..", "###"),
    '\\': ("#....", ".#...", ".#...", "..#..", "...#.", "...#.", "....#"),
    ']': ("###", "..#", "..#", "..#", "..#", "..#", "###"),
    '^': ("..#..", ".#.#.", "#...#", ".....", ".....", ".....", "....."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    '`': (".#.", "#..", "...", "...", "...", "...", "..."),
    'a': (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
    'b': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    'c': (".....", ".....", ".###.", "#....", "#....", "#...#", ".###."),
    'd': ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    'e': (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    'f': (".##.", ".#..", ".#..", "###.", ".#..", ".#..", ".#.."),
    'g': (".....", ".....", ".###.", "#...#", "#...#", ".####", ".###."),
    'h': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'i': (".#.", "...", "##.", ".#.", ".#.", ".#.", "###"),
    'j': (".#.", "...", "##.", ".#.", ".#.", ".#.", "###"),
    'k': ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    'l': ("##.", ".#.", ".#.", ".#.", ".#.", ".#.", "###"),
    'm': (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    'n': (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'o': (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    'p': (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    'q': (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    'r': ("....", "....", "#.##", "##.#", "#...", "#...", "#..."),
    's': ("....", "....", ".###", "#...", ".##.", "...#", "###."),
    't': (".#..", ".#..", "###.", ".#..", ".#..", ".#..", "..#."),
    'u': (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    'v': (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'w': (".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#."),
    'x': (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    'y': (".....", ".....", "#...#", "#...#", ".###.", "..#..", ".#..."),
    'z': (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    '{': (".##", ".#.", ".#.", "###", ".#.", ".#.", ".##"),
    '|': (".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#."),
    '}': ("##.", ".#.", ".#.", "###", ".#.", ".#.", "##."),
    '~': (".....", ".....", ".#..#", "#.#.#", ".....", ".....", "....."),
    # Non-ASCII characters used by the poster text.
    '—': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '–': ("....", "....", "....", "####", "....", "....", "...."),
    '·': ("...", "...", "...", ".#.", "...", "...", "..."),
    '€': (".###.", "#....", "#####", "#....", "#####", "#....", ".###."),
    'á': ("...#.", "..#..", ".###.", "....#", ".####", "#...#", ".####"),
    'ñ': (".#.#.", "#.#.#", "####.", "#...#", "#...#", "#...#", "#...#"),
    'Ç': (".###.", "#...#", "#....", "#....", "#....", "#...#", "..#.."),
    'č': (".#.#.", "..#..", ".###.", "#....", "#....", "#...#", ".###."),
    'ć': ("...#.", "..#..", ".###.", "#....", "#....", "#...#", ".###."),
}
TOFU = ("#####", "#...#", "#...#", "#...#", "#...#", "#...#", "#####")


class BitmapFont:
    """A proportional bitmap font at one point size.

    Horizontal scale sx = size / 10.5 and vertical scale sy = size / 9 were
    calibrated against DejaVu Sans/Serif so wrapped lines fit the same boxes
    the Pillow version was tuned for (tightest: featured subs at size 10
    must stay under 142 px). `.size` mirrors the requested point size.
    """

    def __init__(self, size):
        self.size = size
        self.sx = size / 10.5
        self.sy = size / 9.0
        self._rects = {}

    def _glyph(self, ch):
        rows = GLYPHS.get(ch)
        if rows is None:
            raise SystemExit("no glyph for character %r" % ch)
        return rows

    def advance(self, ch):
        rows = self._glyph(ch)
        return (len(rows[0]) + 1) * self.sx

    def text_width(self, s):
        return sum(self.advance(c) for c in s)

    def glyph_rects(self, ch):
        """Scaled filled rectangles for one glyph, relative to its origin.

        Each rect is (x0, y0, x1, y1) with x1/y1 EXCLUSIVE. Every set column
        maps to at least one destination pixel even when sx < 1.
        """
        rects = self._rects.get(ch)
        if rects is not None:
            return rects
        rows = self._glyph(ch)
        rects = []
        for r, row in enumerate(rows):
            y0 = int(r * self.sy)
            y1 = int((r + 1) * self.sy)
            if y1 <= y0:
                y1 = y0 + 1
            c = 0
            while c < len(row):
                if row[c] == '#':
                    c0 = c
                    while c < len(row) and row[c] == '#':
                        c += 1
                    x0 = int(c0 * self.sx)
                    x1 = int(c * self.sx)
                    if x1 <= x0:
                        x1 = x0 + 1
                    rects.append((x0, y0, x1, y1))
                else:
                    c += 1
        self._rects[ch] = rects
        return rects


def font(path, size):
    # The path is a label only; the font is embedded data above and no font
    # file is ever read, so this works in a container with no fonts at all.
    return BitmapFont(size)


def _box(box):
    x0, y0, x1, y1 = box
    return (int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1)))


class Canvas:
    """An RGBA pixel buffer with the small drawing subset this poster uses
    (the same method names as PIL's ImageDraw, so the layout code below is
    unchanged). Boxes are inclusive, like PIL's: [x0, y0, x1, y1] covers
    pixels x0..x1 and y0..y1. Colors are 3-tuples (opaque) or 4-tuples
    (source-over alpha blend)."""

    def __init__(self, w, h, color=(0, 0, 0, 0), mode="RGBA"):
        self.w = w
        self.h = h
        self.mode = mode
        if mode == "RGBA":
            self.buf = bytearray(w * h * 4)
        else:
            self.buf = bytearray(w * h * 3)
        if color is not None:
            self.fill_rect(0, 0, w - 1, h - 1, color)

    # -- pixel access ---------------------------------------------------
    def set_px(self, x, y, color):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        o = (y * self.w + x) * 4
        if len(color) == 3:
            self.buf[o:o + 4] = bytes((color[0], color[1], color[2], 255))
            return
        a = color[3]
        if a == 0:
            return
        if a == 255:
            self.buf[o:o + 4] = bytes(color)
            return
        inv = 255 - a
        b = self.buf
        b[o] = (color[0] * a + b[o] * inv) // 255
        b[o + 1] = (color[1] * a + b[o + 1] * inv) // 255
        b[o + 2] = (color[2] * a + b[o + 2] * inv) // 255
        b[o + 3] = a + b[o + 3] * inv // 255

    def get_px(self, x, y):
        o = (y * self.w + x) * 4
        b = self.buf
        return (b[o], b[o + 1], b[o + 2], b[o + 3])

    def __getitem__(self, xy):
        return self.get_px(xy[0], xy[1])

    def load(self):
        return self

    # -- fills ----------------------------------------------------------
    def fill_rect(self, x0, y0, x1, y1, color):
        x0 = max(0, int(round(x0)))
        y0 = max(0, int(round(y0)))
        x1 = min(self.w - 1, int(round(x1)))
        y1 = min(self.h - 1, int(round(y1)))
        if x1 < x0 or y1 < y0:
            return
        n = x1 - x0 + 1
        if len(color) == 3 or color[3] == 255:
            row = bytes(color[:3] + (255,)) * n
            for y in range(y0, y1 + 1):
                o = (y * self.w + x0) * 4
                self.buf[o:o + n * 4] = row
        else:
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    self.set_px(x, y, color)

    def _disc(self, cx, cy, r, color):
        r2 = r * r
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int((r2 - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, y, cx + dx, y, color)

    # -- lines ----------------------------------------------------------
    def line(self, points, fill=None, width=1):
        pts = [(int(round(px)), int(round(py))) for px, py in points]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            self._line_seg(x0, y0, x1, y1, fill, width)

    def _line_seg(self, x0, y0, x1, y1, fill, width):
        if width == 1 and y0 == y1:
            self.fill_rect(min(x0, x1), y0, max(x0, x1), y0, fill)
            return
        if width == 1 and x0 == x1:
            self.fill_rect(x0, min(y0, y1), x0, max(y0, y1), fill)
            return
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        r = width // 2
        while True:
            if width == 1:
                self.set_px(x, y, fill)
            else:
                self._disc(x, y, r, fill)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    # -- shapes ---------------------------------------------------------
    def rectangle(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = _box(box)
        if fill is not None:
            self.fill_rect(x0, y0, x1, y1, fill)
        if outline is not None:
            for k in range(width):
                self.fill_rect(x0 + k, y0 + k, x1 - k, y0 + k, outline)
                self.fill_rect(x0 + k, y1 - k, x1 - k, y1 - k, outline)
                self.fill_rect(x0 + k, y0 + k, x0 + k, y1 - k, outline)
                self.fill_rect(x1 - k, y0 + k, x1 - k, y1 - k, outline)

    def rounded_rectangle(self, box, radius=None, fill=None, outline=None,
                          width=1):
        x0, y0, x1, y1 = _box(box)
        r = radius or 0
        if fill is not None:
            for y in range(y0, y1 + 1):
                if y < y0 + r:
                    dy = (y0 + r) - y
                    dx = int((r * r - dy * dy) ** 0.5)
                    xl, xr = x0 + r - dx, x1 - r + dx
                elif y > y1 - r:
                    dy = y - (y1 - r)
                    dx = int((r * r - dy * dy) ** 0.5)
                    xl, xr = x0 + r - dx, x1 - r + dx
                else:
                    xl, xr = x0, x1
                self.fill_rect(xl, y, xr, y, fill)
        if outline is not None:
            for k in range(width):
                rr = r - k
                self.fill_rect(x0 + k + rr, y0 + k, x1 - k - rr, y0 + k,
                               outline)
                self.fill_rect(x0 + k + rr, y1 - k, x1 - k - rr, y1 - k,
                               outline)
                self.fill_rect(x0 + k, y0 + k + rr, x0 + k, y1 - k - rr,
                               outline)
                self.fill_rect(x1 - k, y0 + k + rr, x1 - k, y1 - k - rr,
                               outline)
                self.arc((x0 + k, y0 + k, x0 + k + 2 * rr,
                          y0 + k + 2 * rr), 180, 270, outline, 1)
                self.arc((x1 - k - 2 * rr, y0 + k, x1 - k,
                          y0 + k + 2 * rr), 270, 360, outline, 1)
                self.arc((x1 - k - 2 * rr, y1 - k - 2 * rr, x1 - k,
                          y1 - k), 0, 90, outline, 1)
                self.arc((x0 + k, y1 - k - 2 * rr, x0 + k + 2 * rr,
                          y1 - k), 90, 180, outline, 1)

    def ellipse(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = _box(box)
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if fill is not None:
            for y in range(y0, y1 + 1):
                if ry == 0:
                    dx = rx
                else:
                    t = 1.0 - ((y - cy) / ry) ** 2
                    dx = rx * (t ** 0.5) if t > 0 else 0.0
                self.fill_rect(int(round(cx - dx)), y,
                               int(round(cx + dx)), y, fill)
        if outline is not None:
            self._ellipse_outline(cx, cy, rx, ry, outline, width)

    def _ellipse_outline(self, cx, cy, rx, ry, color, width):
        steps = max(24, int(6.2832 * max(rx, ry)))
        prev = None
        for i in range(steps + 1):
            ang = 6.2832 * i / steps
            px = int(round(cx + rx * math.cos(ang)))
            py = int(round(cy + ry * math.sin(ang)))
            if prev is not None:
                self._line_seg(prev[0], prev[1], px, py, color, width)
            prev = (px, py)

    def polygon(self, points, fill=None, outline=None, width=1):
        pts = [(int(round(px)), int(round(py))) for px, py in points]
        if fill is not None:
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
                    self.fill_rect(int(round(xs[i])), y,
                                   int(round(xs[i + 1])), y, fill)
        if outline is not None:
            n = len(pts)
            for i in range(n):
                self._line_seg(pts[i][0], pts[i][1],
                               pts[(i + 1) % n][0], pts[(i + 1) % n][1],
                               outline, width)

    def arc(self, box, start, end, fill=None, width=1):
        x0, y0, x1, y1 = _box(box)
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if end <= start:
            end += 360.0
        steps = max(8, int((end - start) / 2.0))
        prev = None
        for i in range(steps + 1):
            ang = math.radians(start + (end - start) * i / steps)
            px = int(round(cx + rx * math.cos(ang)))
            py = int(round(cy + ry * math.sin(ang)))
            if prev is not None:
                self._line_seg(prev[0], prev[1], px, py, fill, width)
            prev = (px, py)

    def pieslice(self, box, start, end, fill=None):
        x0, y0, x1, y1 = _box(box)
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if end <= start:
            end += 360.0
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                ex = (x - cx) / rx if rx else 0.0
                ey = (y - cy) / ry if ry else 0.0
                if ex * ex + ey * ey > 1.0:
                    continue
                ang = math.degrees(math.atan2(y - cy, x - cx)) % 360.0
                a = ang + 360.0 if ang < start else ang
                if start <= a <= end:
                    self.set_px(x, y, fill)

    # -- text -----------------------------------------------------------
    def text(self, xy, s, font=None, fill=None):
        x = float(xy[0])
        y = int(xy[1])
        for ch in s:
            for (dx0, dy0, dx1, dy1) in font.glyph_rects(ch):
                self.fill_rect(int(x) + dx0, y + dy0,
                               int(x) + dx1 - 1, y + dy1 - 1, fill)
            x += font.advance(ch)

    def textlength(self, s, font=None):
        return font.text_width(s)

    # -- compositing / output -------------------------------------------
    def alpha_composite(self, src, dest=(0, 0)):
        dx, dy = dest
        sw, sh = src.w, src.h
        for y in range(sh):
            ty = dy + y
            if not (0 <= ty < self.h):
                continue
            for x in range(sw):
                tx = dx + x
                if not (0 <= tx < self.w):
                    continue
                so = (y * sw + x) * 4
                sa = src.buf[so + 3]
                if sa == 0:
                    continue
                to = (ty * self.w + tx) * 4
                if sa == 255:
                    self.buf[to:to + 4] = src.buf[so:so + 4]
                else:
                    inv = 255 - sa
                    b = self.buf
                    b[to] = (src.buf[so] * sa + b[to] * inv) // 255
                    b[to + 1] = (src.buf[so + 1] * sa + b[to + 1] * inv) // 255
                    b[to + 2] = (src.buf[so + 2] * sa + b[to + 2] * inv) // 255
                    b[to + 3] = sa + b[to + 3] * inv // 255

    def convert(self, mode):
        if mode != "RGB":
            raise ValueError("only RGB convert supported")
        out = Canvas(self.w, self.h, None, mode="RGB")
        sb, db = self.buf, out.buf
        db[0::3] = sb[0::4]
        db[1::3] = sb[1::4]
        db[2::3] = sb[2::4]
        return out

    def save(self, path, format="PNG"):
        if format != "PNG" or self.mode != "RGB":
            raise ValueError("only RGB PNG save supported")
        raw = bytearray()
        stride = self.w * 3
        buf = self.buf
        for y in range(self.h):
            raw.append(0)
            raw += buf[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(typ, data):
            out = struct.pack(">I", len(data)) + typ + data
            return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
               + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)


class LImage:
    """One grayscale channel (used only to build the grain overlay)."""

    def __init__(self, w, h, data):
        self.w = w
        self.h = h
        self.buf = bytearray(data)


class Image:
    """Minimal stand-ins for the three PIL calls the poster uses."""

    @staticmethod
    def new(mode, size, color=(0, 0, 0, 0)):
        if mode != "RGBA":
            raise ValueError("only RGBA Image.new supported")
        return Canvas(size[0], size[1], color)

    @staticmethod
    def frombytes(mode, size, data):
        if mode != "L":
            raise ValueError("only L Image.frombytes supported")
        return LImage(size[0], size[1], data)

    @staticmethod
    def merge(mode, bands):
        if mode != "RGBA" or len(bands) != 4:
            raise ValueError("only RGBA merge of 4 L bands supported")
        r, g, b, a = bands
        out = Canvas(r.w, r.h, None)
        ob = out.buf
        ob[0::4] = r.buf
        ob[1::4] = g.buf
        ob[2::4] = b.buf
        ob[3::4] = a.buf
        return out


class ImageDraw:
    @staticmethod
    def Draw(img):
        return img

# ------------------------------------------------------------------ helpers

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(draw, box, top, bottom):
    """Vertical gradient fill of box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    h = max(1, y1 - y0)
    for y in range(y0, y1):
        draw.line([(x0, y), (x1, y)], fill=lerp(top, bottom, (y - y0) / h))


def hgrad(draw, box, left, right):
    x0, y0, x1, y1 = box
    w = max(1, x1 - x0)
    for x in range(x0, x1):
        draw.line([(x, y0), (x, y1)], fill=lerp(left, right, (x - x0) / w))


def rrect(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline,
                           width=width)


def text_w(draw, s, fnt):
    return draw.textlength(s, font=fnt)


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap; raises if a single word is too wide."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if text_w(draw, trial, fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            if text_w(draw, word, fnt) > max_w:
                raise SystemExit("word too wide for box: %r" % word)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_lines(draw, lines, x, y, fnt, fill, lh, max_n=None):
    if max_n is not None and len(lines) > max_n:
        raise SystemExit("text overflow: %d lines, max %d: %r"
                         % (len(lines), max_n, lines[max_n]))
    for line in lines[:max_n]:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += lh
    return y


def chip(draw, x, y, text, fnt, fg, bg, pad_x=9, pad_y=4, outline=None):
    tw = text_w(draw, text, fnt)
    th = fnt.size
    box = [x, y, x + int(tw) + 2 * pad_x, y + th + 2 * pad_y]
    rrect(draw, box, radius=(th + 2 * pad_y) // 2, fill=bg, outline=outline,
          width=1)
    draw.text((x + pad_x, y + pad_y), text, font=fnt, fill=fg)
    return box[2] + 8


def stipple(draw, box, n, color, rng, r=1):
    """Deterministic speckle dots inside box — adds print texture."""
    x0, y0, x1, y1 = box
    for _ in range(n):
        x = rng.randint(x0, x1)
        y = rng.randint(y0, y1)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=color)


def halftone(draw, box, step, color, rng, jitter=1):
    """Deterministic halftone dot grid (rows alternate size)."""
    x0, y0, x1, y1 = box
    row = 0
    y = y0 + step // 2
    while y < y1:
        x = x0 + step // 2 + (step // 2 if row % 2 else 0)
        while x < x1:
            r = 1 + (row % 3 == 0)
            jx = rng.randint(-jitter, jitter)
            jy = rng.randint(-jitter, jitter)
            draw.ellipse([x + jx - r, y + jy - r, x + jx + r, y + jy + r],
                         fill=color)
            x += step
        y += step
        row += 1

# ---------------------------------------------------------------- world map
# Rough continent outlines in (lon, lat). Hand-drawn from memory for this
# poster; recognisable at poster scale, not a survey map.
NORTH_AMERICA = [(-168, 66), (-158, 58), (-152, 60), (-140, 60), (-135, 58),
                 (-130, 54), (-125, 49), (-124, 42), (-120, 34), (-114, 29),
                 (-108, 24), (-105, 20), (-97, 16), (-92, 15), (-86, 12),
                 (-83, 9), (-79, 9), (-77, 8), (-81, 13), (-87, 16),
                 (-90, 14), (-92, 15), (-97, 26), (-93, 30), (-89, 30),
                 (-84, 30), (-81, 26), (-80, 32), (-76, 35), (-74, 40),
                 (-70, 42), (-68, 45), (-65, 44), (-60, 47), (-55, 52),
                 (-60, 55), (-65, 60), (-68, 58), (-78, 62), (-85, 66),
                 (-92, 66), (-95, 69), (-110, 68), (-125, 70), (-140, 70),
                 (-155, 71), (-165, 68), (-168, 66)]
GREENLAND = [(-44, 60), (-40, 64), (-32, 68), (-22, 70), (-20, 74),
             (-25, 76), (-35, 77), (-50, 76), (-58, 74), (-58, 70),
             (-53, 66), (-48, 62), (-44, 60)]
SOUTH_AMERICA = [(-77, 8), (-72, 11), (-64, 10), (-60, 8), (-52, 5),
                 (-51, 0), (-44, -3), (-35, -8), (-37, -13), (-39, -18),
                 (-41, -23), (-48, -28), (-53, -33), (-58, -35), (-62, -39),
                 (-65, -41), (-68, -47), (-69, -52), (-71, -54), (-73, -50),
                 (-73, -44), (-72, -37), (-71, -30), (-70, -22), (-70, -18),
                 (-77, -12), (-80, -5), (-81, 0), (-80, 5), (-77, 8)]
AFRICA = [(-6, 35), (0, 36), (10, 37), (11, 34), (20, 32), (30, 31),
          (32, 31), (35, 28), (37, 22), (39, 18), (43, 12), (48, 11),
          (51, 11), (51, 2), (47, -2), (41, -4), (40, -10), (37, -16),
          (35, -20), (32, -26), (29, -31), (26, -34), (20, -35), (17, -32),
          (15, -27), (13, -20), (12, -16), (13, -10), (9, -2), (9, 4),
          (6, 4), (-3, 5), (-8, 5), (-13, 8), (-17, 12), (-17, 15),
          (-16, 20), (-16, 25), (-14, 28), (-10, 31), (-6, 35)]
EUROPE = [(-10, 36), (-9, 38), (-9, 43), (-4, 44), (-2, 47), (-1, 49),
          (0, 50), (2, 51), (4, 53), (7, 54), (8, 57), (10, 58),
          (13, 56), (18, 56), (21, 55), (24, 58), (26, 59), (30, 60),
          (28, 62), (25, 65), (21, 66), (18, 69), (20, 70), (16, 70),
          (12, 68), (10, 64), (6, 62), (5, 58), (5, 55), (3, 54),
          (0, 53), (-3, 50), (-5, 48), (-8, 48), (-10, 46), (-10, 42),
          (-9, 38), (-9, 37), (-6, 36), (-2, 36), (0, 38), (3, 39),
          (6, 40), (8, 39), (10, 38), (12, 38), (15, 38), (16, 40),
          (18, 40), (19, 42), (16, 44), (13, 45), (12, 45), (10, 44),
          (7, 44), (4, 43), (3, 42), (0, 40), (-2, 37), (-5, 36),
          (-10, 36)]
ASIA = [(30, 62), (35, 66), (40, 68), (48, 68), (55, 69), (65, 70),
        (75, 72), (85, 74), (95, 76), (105, 77), (115, 73), (125, 72),
        (135, 71), (145, 71), (155, 69), (165, 66), (170, 66), (178, 65),
        (173, 64), (170, 60), (162, 60), (158, 56), (156, 51), (150, 48),
        (142, 50), (141, 45), (140, 40), (136, 35), (132, 33), (129, 33),
        (127, 35), (126, 38), (124, 40), (121, 38), (120, 35), (119, 31),
        (116, 28), (113, 23), (110, 21), (108, 18), (105, 15), (103, 10),
        (100, 8), (98, 10), (97, 14), (94, 16), (92, 21), (91, 22),
        (89, 22), (87, 21), (84, 19), (80, 16), (80, 13), (77, 8),
        (76, 10), (75, 13), (73, 18), (72, 20), (70, 22), (68, 24),
        (66, 25), (63, 25), (61, 25), (58, 25), (57, 26), (55, 26),
        (53, 27), (51, 29), (49, 30), (48, 30), (45, 29), (43, 29),
        (40, 31), (39, 32), (36, 36), (36, 36), (33, 36), (30, 36),
        (28, 38), (27, 40), (28, 42), (30, 45), (30, 48), (31, 52),
        (30, 55), (30, 58), (30, 62)]
AUSTRALIA = [(113, -22), (114, -28), (114, -32), (115, -34), (118, -35),
             (122, -34), (126, -32), (129, -32), (132, -32), (134, -33),
             (136, -35), (138, -35), (140, -38), (143, -39), (146, -39),
             (149, -37), (150, -36), (153, -32), (153, -27), (151, -24),
             (149, -20), (146, -19), (144, -14), (142, -11), (141, -13),
             (138, -15), (136, -15), (135, -12), (132, -11), (130, -13),
             (127, -14), (124, -15), (122, -17), (119, -20), (116, -21),
             (113, -22)]

CONTINENTS = [NORTH_AMERICA, GREENLAND, SOUTH_AMERICA, AFRICA, EUROPE,
              ASIA, AUSTRALIA]

# (number, label, lon, lat, label x, label y) — label coords are pixels
# in full-poster space, hand-placed so no two labels collide.
# TURKEY/GAZA markers are nudged a few degrees apart: at this scale the two
# real locations are 11 px apart and their circles would merge into one.
MARKERS = [
    (1, "INDIA", 78, 21, 700, 414),
    (2, "VENEZUELA", -66, 7, 342, 412),
    (3, "USA", -98, 39, 196, 366),
    (4, "JAPAN", 139, 37, 908, 369),
    (5, "UKRAINE", 32, 49, 614, 336),
    (6, "GAZA", 37, 29.5, 556, 392),
    (7, "IRAN", 53, 32, 672, 392),
    (8, "ITALY", 13, 42, 478, 362),
    (9, "NORWAY", 10, 60, 452, 326),
    (10, "TURKEY", 34, 41, 620, 352),
    (11, "BANGLADESH", 90, 24, 772, 398),
    (12, "NEPAL", 84, 28, 700, 366),
]


def project(lon, lat, box):
    """Equirectangular projection into map box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    x = x0 + (lon + 180.0) / 360.0 * (x1 - x0)
    # latitude squashed so the world fits a wide, short panel
    y = y0 + (72.0 - lat) / 127.0 * (y1 - y0)
    return x, y


def draw_map(img, draw, box):
    """Draw the world map onto its own RGBA layer, then composite it, so
    translucent graticule / speckle / label backs blend correctly."""
    x0, y0, x1, y1 = box
    mw, mh = x1 - x0, y1 - y0
    layer = Image.new("RGBA", (mw, mh), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rel = (0, 0, mw, mh)
    vgrad(d, rel, OCEAN_TOP, OCEAN_BOT)
    # graticule
    for lon in range(-150, 181, 30):
        gx, _ = project(lon, 0, box)
        d.line([(gx - x0, 0), (gx - x0, mh)], fill=(255, 255, 255, 40),
               width=1)
    for lat in range(-60, 91, 30):
        _, gy = project(0, lat, box)
        d.line([(0, gy - y0), (mw, gy - y0)], fill=(255, 255, 255, 40),
               width=1)
    # ocean speckle + wave arcs (deterministic)
    stipple(d, rel, 900, (255, 255, 255, 28), RNG, r=1)
    for _ in range(26):
        wx = RNG.randint(10, mw - 40)
        wy = RNG.randint(8, mh - 8)
        wl = RNG.randint(14, 30)
        d.arc([wx, wy, wx + wl, wy + 7], 200, 340,
              fill=(255, 255, 255, 70), width=1)
    # continents
    for poly in CONTINENTS:
        pts = [project(lon, lat, box) for lon, lat in poly]
        pts = [(px - x0, py - y0) for px, py in pts]
        d.polygon(pts, fill=LAND)
        d.line(pts + [pts[0]], fill=LAND_DK, width=2)
    # land texture dots: keep only dots that land on a continent
    px = layer.load()
    for _ in range(1600):
        lx = RNG.randint(0, mw - 1)
        ly = RNG.randint(0, mh - 1)
        if px[lx, ly][:3] == LAND:
            d.ellipse([lx - 1, ly - 1, lx + 1, ly + 1], fill=LAND_TX)
    # markers
    f_num = font(SANS_B, 10)
    f_lab = font(SANS_B, 11)
    for num, label, lon, lat, lab_x, lab_y in MARKERS:
        mx, my = project(lon, lat, box)
        mx -= x0
        my -= y0
        d.ellipse([mx - 9, my - 9, mx + 9, my + 9], fill=RED,
                  outline=WHITE, width=2)
        tw = text_w(d, str(num), f_num)
        d.text((mx - tw / 2, my - 7), str(num), font=f_num, fill=WHITE)
        lw = text_w(d, label, f_lab)
        # label coords are stored in full-poster space; convert to layer space
        lab_x -= x0
        lab_y -= y0
        # leader line from marker edge toward the label's centre
        cx_lab, cy_lab = lab_x + lw / 2, lab_y + 6
        vx, vy = cx_lab - mx, cy_lab - my
        vl = max(1.0, math.hypot(vx, vy))
        ex, ey = mx + 9 * vx / vl, my + 9 * vy / vl
        d.line([(ex, ey), (cx_lab, cy_lab)], fill=(255, 255, 255, 200),
               width=1)
        d.rectangle([lab_x - 3, lab_y - 1, lab_x + lw + 3, lab_y + 13],
                    fill=(10, 20, 35, 190))
        d.text((lab_x, lab_y), label, font=f_lab, fill=WHITE)
    img.alpha_composite(layer, (x0, y0))

# ------------------------------------------------------------------- scenes
# Every scene is drawn with plain vector shapes — no photos, no fonts
# beyond the poster's own type. All coordinates are absolute poster coords.

def scene_hero(draw, box):
    """Indian parliament at dusk: dome, colonnade, flag, ballot box, crowd."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    vgrad(draw, (x0, y0, x1, y1), (226, 110, 44), (88, 42, 96))
    # sun + rays
    sx, sy = x0 + w - 70, y0 + 52
    for r, col in ((46, (255, 214, 120)), (34, (255, 226, 150)),
                   (24, (255, 240, 190))):
        draw.ellipse([sx - r, sy - r, sx + r, sy + r], fill=col)
    for k in range(12):
        ang = k * 30.0
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        draw.line([(sx + dx * 52, sy + dy * 52),
                   (sx + dx * 66, sy + dy * 66)],
                  fill=(255, 214, 120), width=3)
    # clouds
    for cx, cy, s in ((x0 + 60, y0 + 34, 1.0), (x0 + 150, y0 + 22, 0.7),
                      (x0 + 250, y0 + 44, 0.85)):
        for ox, oy, r in ((-18, 0, 12), (0, -6, 15), (18, 0, 12), (0, 4, 13)):
            draw.ellipse([cx + ox * s - r * s, cy + oy * s - r * s,
                          cx + ox * s + r * s, cy + oy * s + r * s],
                         fill=(255, 235, 220))
    # ground
    gy = y1 - 34
    draw.rectangle([x0, gy, x1, y1], fill=(52, 32, 44))
    draw.rectangle([x0, gy, x1, gy + 3], fill=(212, 175, 55))
    # parliament building
    bx0, bx1 = x0 + 52, x1 - 52
    by1 = gy
    # side wings
    draw.rectangle([bx0, by1 - 52, bx0 + 58, by1], fill=(244, 232, 210))
    draw.rectangle([bx1 - 58, by1 - 52, bx1, by1], fill=(244, 232, 210))
    draw.rectangle([bx0, by1 - 58, bx0 + 58, by1 - 52], fill=(212, 175, 55))
    draw.rectangle([bx1 - 58, by1 - 58, bx1, by1 - 52], fill=(212, 175, 55))
    # main block + colonnade
    draw.rectangle([bx0 + 58, by1 - 66, bx1 - 58, by1], fill=(250, 240, 220))
    for i in range(7):
        cx = bx0 + 78 + i * 32
        draw.rectangle([cx - 5, by1 - 62, cx + 5, by1], fill=(214, 196, 168))
        draw.rectangle([cx - 8, by1 - 66, cx + 8, by1 - 62],
                       fill=(190, 170, 140))
    draw.rectangle([bx0 + 58, by1 - 72, bx1 - 58, by1 - 66],
                   fill=(212, 175, 55))
    # central dome: drum + half-dome + finial
    cx = (bx0 + bx1) // 2
    draw.rectangle([cx - 42, by1 - 104, cx + 42, by1 - 72],
                   fill=(250, 240, 220))
    draw.pieslice([cx - 40, by1 - 140, cx + 40, by1 - 72], 180, 360,
                  fill=(212, 175, 55))
    draw.rectangle([cx - 3, by1 - 156, cx + 3, by1 - 138], fill=(212, 175, 55))
    draw.ellipse([cx - 6, by1 - 162, cx + 6, by1 - 150], fill=(240, 205, 110))
    # windows on wings
    for wx in (bx0 + 14, bx0 + 32, bx1 - 32, bx1 - 14):
        draw.rectangle([wx - 5, by1 - 44, wx + 5, by1 - 28], fill=(88, 42, 96))
    # flag pole + Indian flag (saffron / white / green + chakra)
    # kept well inside the scene so it cannot touch the headline column
    fx = x1 - 74
    draw.rectangle([fx - 2, y0 + 58, fx + 2, gy], fill=(60, 40, 30))
    fw, fh = 44, 30
    draw.rectangle([fx, y0 + 58, fx + fw, y0 + 58 + fh // 3],
                   fill=(255, 153, 51))
    draw.rectangle([fx, y0 + 58 + fh // 3, fx + fw, y0 + 58 + 2 * fh // 3],
                   fill=(255, 255, 255))
    draw.rectangle([fx, y0 + 58 + 2 * fh // 3, fx + fw, y0 + 58 + fh],
                   fill=(19, 136, 8))
    draw.ellipse([fx + fw // 2 - 5, y0 + 58 + fh // 2 - 5,
                  fx + fw // 2 + 5, y0 + 58 + fh // 2 + 5],
                 outline=(0, 0, 128), width=1)
    # ballot box + ballot slip, foreground left
    bx, by = x0 + 18, gy - 34
    draw.rectangle([bx, by, bx + 34, by + 30], fill=(30, 90, 160))
    draw.rectangle([bx - 3, by - 6, bx + 37, by], fill=(18, 58, 107))
    draw.rectangle([bx + 12, by - 5, bx + 22, by - 1], fill=(10, 10, 12))
    draw.polygon([(bx + 26, by - 22), (bx + 40, by - 26), (bx + 36, by - 8),
                  (bx + 24, by - 6)], fill=(255, 255, 255))
    draw.line([(bx + 28, by - 20), (bx + 34, by - 12)], fill=(19, 136, 8),
              width=2)
    # crowd silhouettes along the ground
    for i in range(14):
        px = x0 + 70 + i * 22 + (5 if i % 2 else -3)
        ph = 12 + (i % 3) * 3
        draw.ellipse([px - 4, gy - ph - 8, px + 4, gy - ph], fill=(20, 12, 20))
        draw.rectangle([px - 5, gy - ph, px + 5, gy], fill=(20, 12, 20))
    # birds
    for bx_, by_ in ((x0 + 90, y0 + 70), (x0 + 120, y0 + 58),
                     (x0 + 300, y0 + 80)):
        draw.arc([bx_ - 8, by_ - 4, bx_, by_ + 4], 200, 340, fill=(40, 20, 40),
                 width=2)
        draw.arc([bx_, by_ - 4, bx_ + 8, by_ + 4], 200, 340, fill=(40, 20, 40),
                 width=2)


def _sky(draw, box, top, bot):
    vgrad(draw, box, top, bot)


def _sun(draw, x, y, r, col=(255, 226, 150)):
    draw.ellipse([x - r, y - r, x + r, y + r], fill=col)


def _cloud(draw, x, y, s, col):
    for ox, oy, r in ((-16, 0, 10), (0, -5, 13), (16, 0, 10), (0, 4, 11)):
        draw.ellipse([x + ox * s - r * s, y + oy * s - r * s,
                      x + ox * s + r * s, y + oy * s + r * s], fill=col)


def scene_venezuela(draw, box):
    x0, y0, x1, y1 = box
    _sky(draw, box, (110, 170, 220), (210, 230, 245))
    _sun(draw, x1 - 26, y0 + 20, 13)
    _cloud(draw, x0 + 34, y0 + 18, 0.8, (255, 255, 255))
    _cloud(draw, x0 + 96, y0 + 30, 0.6, (240, 244, 250))
    # runway + plane coming home
    draw.rectangle([x0, y1 - 14, x1, y1], fill=(90, 95, 100))
    for i in range(6):
        draw.rectangle([x0 + 8 + i * 26, y1 - 8, x0 + 20 + i * 26, y1 - 5],
                       fill=(255, 255, 255))
    px, py = x0 + 66, y0 + 42
    draw.ellipse([px - 34, py - 7, px + 34, py + 7], fill=(230, 235, 240))
    draw.polygon([(px + 30, py - 4), (px + 48, py - 12), (px + 50, py - 4)],
                 fill=(200, 205, 210))
    draw.polygon([(px - 4, py + 4), (px + 12, py + 20), (px + 20, py + 4)],
                 fill=(180, 185, 190))
    draw.polygon([(px - 10, py - 4), (px + 8, py - 20), (px + 16, py - 4)],
                 fill=(180, 185, 190))
    for wx in range(5):
        draw.rectangle([px - 24 + wx * 11, py - 4, px - 17 + wx * 11, py + 1],
                       fill=(18, 58, 107))
    # welcoming crowd
    for i in range(9):
        cx = x0 + 12 + i * 15
        draw.ellipse([cx - 3, y1 - 26, cx + 3, y1 - 20], fill=(40, 40, 60))
        draw.rectangle([cx - 4, y1 - 20, cx + 4, y1 - 14], fill=(40, 40, 60))
    # small Venezuelan tricolour flag
    fx, fy = x1 - 34, y1 - 30
    draw.rectangle([fx, fy, fx + 2, fy + 16], fill=(60, 40, 30))
    for k, c in enumerate(((255, 204, 0), (0, 47, 108), (207, 20, 43))):
        draw.rectangle([fx + 2, fy + k * 4, fx + 24, fy + (k + 1) * 4],
                       fill=c)


def scene_permit(draw, box):
    x0, y0, x1, y1 = box
    _sky(draw, box, (232, 226, 210), (196, 188, 168))
    _sun(draw, x0 + 26, y0 + 20, 12, (255, 200, 90))
    # oil derrick silhouette
    dx = x1 - 52
    draw.polygon([(dx, y0 + 12), (dx + 34, y0 + 12), (dx + 26, y1 - 12),
                  (dx + 8, y1 - 12)], outline=(60, 45, 35), width=3)
    draw.line([(dx + 4, y0 + 30), (dx + 30, y0 + 30)], fill=(60, 45, 35),
              width=2)
    draw.line([(dx + 7, y0 + 48), (dx + 27, y0 + 48)], fill=(60, 45, 35),
              width=2)
    # signed document
    draw.rectangle([x0 + 16, y0 + 22, x0 + 92, y1 - 8], fill=(255, 255, 255),
                   outline=(120, 110, 95), width=2)
    draw.rectangle([x0 + 24, y0 + 30, x0 + 84, y0 + 36], fill=(178, 34, 34))
    for i, yy in enumerate((44, 52, 60)):
        draw.rectangle([x0 + 24, y0 + yy, x0 + 84 - i * 14, y0 + yy + 3],
                       fill=(150, 145, 135))
    draw.line([(x0 + 30, y1 - 18), (x0 + 62, y1 - 24)], fill=(18, 58, 107),
              width=2)
    # pen
    draw.line([(x0 + 96, y0 + 30), (x0 + 122, y0 + 58)], fill=(20, 20, 30),
              width=4)
    draw.polygon([(x0 + 122, y0 + 58), (x0 + 128, y0 + 56),
                  (x0 + 126, y0 + 64)], fill=(212, 175, 55))


def scene_japan(draw, box):
    x0, y0, x1, y1 = box
    _sky(draw, box, (28, 42, 74), (74, 96, 140))
    # radar arcs
    rx, ry = x0 + 30, y0 + 46
    for r in (12, 22, 32):
        draw.arc([rx - r, ry - r, rx + r, ry + r], 270, 90,
                 fill=(120, 200, 120), width=2)
    draw.line([(rx, ry), (rx + 30, ry - 14)], fill=(120, 200, 120), width=2)
    draw.ellipse([rx - 3, ry - 3, rx + 3, ry + 3], fill=(120, 200, 120))
    # jet silhouette
    jx, jy = x0 + 92, y0 + 30
    draw.polygon([(jx - 34, jy), (jx + 10, jy - 6), (jx + 40, jy),
                  (jx + 10, jy + 6)], fill=(220, 225, 230))
    draw.polygon([(jx - 6, jy - 4), (jx + 6, jy - 18), (jx + 12, jy - 4)],
                 fill=(200, 205, 210))
    draw.polygon([(jx - 6, jy + 4), (jx + 6, jy + 16), (jx + 12, jy + 4)],
                 fill=(200, 205, 210))
    # sea
    draw.rectangle([x0, y1 - 16, x1, y1], fill=(16, 58, 96))
    for i in range(5):
        wx = x0 + 10 + i * 30
        draw.arc([wx, y1 - 12, wx + 22, y1 - 4], 200, 340,
                 fill=(180, 220, 240), width=2)
    # red sun disc (Japan)
    draw.ellipse([x1 - 30, y0 + 8, x1 - 8, y0 + 30], fill=(188, 0, 45))


def scene_nvidia(draw, box):
    x0, y0, x1, y1 = box
    _sky(draw, box, (16, 24, 20), (30, 52, 40))
    # circuit traces
    for i, yy in enumerate((18, 30, 42, 54)):
        draw.line([(x0 + 8, y0 + yy), (x0 + 52, y0 + yy)],
                  fill=(80, 180, 120), width=1)
        draw.ellipse([x0 + 50, y0 + yy - 2, x0 + 54, y0 + yy + 2],
                     fill=(80, 180, 120))
    # chip
    cx0, cy0, cx1, cy1 = x0 + 62, y0 + 12, x1 - 12, y1 - 12
    for px in range(cx0 + 6, cx1 - 4, 10):
        draw.rectangle([px, cy0 - 6, px + 4, cy0], fill=(200, 205, 210))
        draw.rectangle([px, cy1, px + 4, cy1 + 6], fill=(200, 205, 210))
    for py in range(cy0 + 6, cy1 - 4, 10):
        draw.rectangle([cx0 - 6, py, cx0, py + 4], fill=(200, 205, 210))
        draw.rectangle([cx1, py, cx1 + 6, py + 4], fill=(200, 205, 210))
    draw.rectangle([cx0, cy0, cx1, cy1], fill=(24, 110, 62),
                   outline=(140, 220, 170), width=2)
    draw.rectangle([cx0 + 10, cy0 + 10, cx1 - 10, cy1 - 10],
                   outline=(140, 220, 170), width=1)
    f = font(SANS_B, 15)
    tw = text_w(draw, "AI", f)
    draw.text((cx0 + (cx1 - cx0 - tw) / 2, cy0 + 12), "AI", font=f,
              fill=(255, 255, 255))


def scene_ukraine(draw, box):
    x0, y0, x1, y1 = box
    _sky(draw, box, (70, 130, 200), (180, 205, 235))
    _sun(draw, x1 - 24, y0 + 18, 11)
    # wheat field
    draw.rectangle([x0, y1 - 22, x1, y1], fill=(212, 175, 55))
    for i, wx in enumerate((x0 + 22, x0 + 48, x0 + 74, x0 + 100)):
        draw.line([(wx, y1 - 22), (wx + (4 if i % 2 else -4), y0 + 26)],
                  fill=(140, 110, 40), width=2)
        for k in range(4):
            gy = y0 + 28 + k * 8
            draw.ellipse([wx - 5, gy, wx + 5, gy + 6], fill=(240, 205, 110))
    # shield (blue + yellow)
    sx0, sy0, sx1, sy1 = x1 - 52, y0 + 30, x1 - 14, y1 - 16
    draw.polygon([(sx0, sy0), (sx1, sy0), (sx1, sy1 - 10),
                  ((sx0 + sx1) // 2, sy1), (sx0, sy1 - 10)],
                 fill=(30, 90, 160), outline=(255, 255, 255), width=2)
    draw.polygon([(sx0 + 3, sy0 + 3), (sx1 - 3, sy0 + 3),
                  (sx1 - 3, sy1 - 12), ((sx0 + sx1) // 2, sy1 - 3),
                  (sx0 + 3, sy1 - 12)], fill=(255, 214, 0))


def scene_gaza(draw, box):
    x0, y0, x1, y1 = box
    _sky(draw, box, (110, 118, 138), (170, 176, 190))
    # storm cloud
    _cloud(draw, x0 + 70, y0 + 22, 1.1, (70, 74, 88))
    _cloud(draw, x0 + 30, y0 + 30, 0.7, (88, 92, 106))
    # rain
    for i in range(12):
        rx = x0 + 10 + i * 12 + (4 if i % 3 else 0)
        ry = y0 + 34 + (i % 2) * 8
        draw.line([(rx, ry), (rx - 3, ry + 9)], fill=(60, 90, 140), width=2)
    # tents
    draw.rectangle([x0, y1 - 14, x1, y1], fill=(120, 110, 95))
    for tx, tc in ((x0 + 16, (235, 230, 215)), (x0 + 62, (210, 200, 180)),
                   (x0 + 108, (235, 230, 215))):
        draw.polygon([(tx, y1 - 14), (tx + 18, y1 - 34), (tx + 36, y1 - 14)],
                     fill=tc, outline=(90, 80, 65), width=1)
        draw.line([(tx + 18, y1 - 34), (tx + 18, y1 - 14)], fill=(90, 80, 65),
                  width=1)
    # puddle
    draw.ellipse([x0 + 96, y1 - 12, x1 - 8, y1 - 4], fill=(70, 110, 150))


SCENES = {
    "venezuela": scene_venezuela,
    "permit": scene_permit,
    "japan": scene_japan,
    "nvidia": scene_nvidia,
    "ukraine": scene_ukraine,
    "gaza": scene_gaza,
}

# --------------------------------------------------------------------- data
# Every story below was first reported on Friday 4 December 2026, verified
# by web search on 4 Dec 2026 (15:00 WIB). Sources: AP, Reuters, BBC,
# Al Jazeera, The Guardian, Indian Express, ANI, Yonhap, Xinhua, DPA,
# Agence Europe, Euronews, NPR. See BUILD-NOTES.md for the date basis.
HERO = {
    "tag": "INDIA",
    "headline": "India passes women's quota and a bigger parliament",
    "summary": ("Rajya Sabha passes the women's reservation and delimitation "
                "bills: Lok Sabha grows to 850 seats, one third reserved "
                "for women. The House adjourns sine die — the day's "
                "defining vote."),
}

FEATURED = [
    {"tag": "VENEZUELA", "scene": "venezuela",
     "headline": "González returns from exile after two years",
     "sub": "Crowds chant elections now"},
    {"tag": "USA", "scene": "permit",
     "headline": "Trump signs permitting overhaul, touts Keystone XL",
     "sub": "Energy builds to speed up"},
    {"tag": "JAPAN", "scene": "japan",
     "headline": "Tokyo on alert as China jets near airspace",
     "sub": "H-6 bomber spotted"},
    {"tag": "USA", "scene": "nvidia",
     "headline": "Nvidia chief grilled in Senate over China chips",
     "sub": "Huang admits smuggling"},
    {"tag": "UKRAINE", "scene": "ukraine",
     "headline": "Kyiv mourns 13 killed as Zelenskyy seeks aid",
     "sub": "Day of mourning in Kyiv"},
    {"tag": "GAZA", "scene": "gaza",
     "headline": "Rain floods tents in Gaza displacement camps",
     "sub": "Torrents swamp shelters"},
]

LIST = [
    ("IRAN", "Iran takes US naval blockade to UN Security Council"),
    ("ITALY", "General strike halts rail, transport and schools"),
    ("NORWAY", "Labour ousts Nobel Peace Prize committee chair"),
    ("UAE", "UAE quits Quad on Sudan over peace split"),
    ("TURKEY", "M5.5 quake strikes Çorum province"),
    ("BANGLADESH", "ADB approves $350M education package"),
    ("NEPAL", "August flood toll jumps to 5,366"),
    ("EU", "EU widens checks on ~670 Russian shadow ships"),
    ("USA", "November jobs report due ahead of Fed call"),
    ("KOREA", "Kim returns home after China state visit"),
    ("USA", "Ex-NSA chief Bolton faces sentencing today"),
    ("AUSTRALIA", "Court: Woolworths ran illusory discounts"),
    ("EUROPE", "Extreme weather to cost Europe €112bn in 2026"),
    ("UK", "England's early-Dec flu admissions hit record"),
    ("SUDAN", "UN condemns Darfur drone strike on aid house"),
    ("GERMANY", "Berlin summons Russian envoy, pledges missiles"),
    ("CHESS", "Gukesh draws game 7 at World Championship"),
    ("CLIMATE", "Strongest El Niño ever to peak Dec–Jan: UN"),
    ("WORLD", "Billionaires pass 3,000; wealth nears $20T"),
    ("MARKETS", "Bitcoin steadies near $93k after quantum rout"),
    ("SERBIA", "Vučić party to boycott presidential election"),
    ("RUSSIA", "Moscow: leaked Macron–Burnham call is real"),
]

TIMELINE = [
    ("00:04", "Trump backs Syria aid"),
    ("00:14", "Tokyo alert over China jets"),
    ("00:53", "Senators grill Nvidia's Huang"),
    ("01:19", "Berlin urges unity on Ukraine"),
    ("01:55", "Rubio warns war may spread"),
    ("02:03", "Norway ousts Nobel chair"),
]

NOISE_ALPHA = 1  # deterministic grain over the whole poster
NOISE_DENSITY = 0.15  # fraction of pixels that carry the grain

# -------------------------------------------------------------------- build

def section_label(draw, x, y, text, color=INK):
    f = font(SANS_B, 15)
    draw.text((x, y), text, font=f, fill=color)
    tw = text_w(draw, text, f)
    draw.line([(x + tw + 12, y + 8), (1008, y + 8)], fill=GOLD, width=2)
    return y + 20


def build():
    img = Image.new("RGBA", (W, H), PAPER + (255,))
    draw = ImageDraw.Draw(img)

    # ---- masthead
    vgrad(draw, (0, 0, W, 88), NAVY, NAVY2)
    # pre-blended speckle (ImageDraw on RGBA replaces pixels, so no alpha)
    stipple(draw, (0, 0, W, 88), 500, (70, 105, 150), RNG, r=1)
    f_title = font(SERIF_B, 40)
    draw.text((16, 10), "THE WORLD IN ONE DAY", font=f_title, fill=WHITE)
    f_sub = font(SANS_B, 14)
    draw.text((18, 58), "FRIDAY · 4 DECEMBER 2026  —  29 STORIES · 12 REGIONS",
              font=f_sub, fill=GOLD_LT)
    # date badge, right
    bx0 = 852
    rrect(draw, (bx0, 14, 1008, 74), radius=8, fill=GOLD)
    f_badge = font(SANS_B, 22)
    bw = text_w(draw, "4 DEC 2026", f_badge)
    draw.text((bx0 + (156 - bw) / 2, 20), "4 DEC 2026", font=f_badge,
              fill=NAVY)
    f_badge2 = font(SANS_B, 11)
    bw2 = text_w(draw, "FRIDAY · WORLD NEWS", f_badge2)
    draw.text((bx0 + (156 - bw2) / 2, 50), "FRIDAY · WORLD NEWS",
              font=f_badge2, fill=NAVY)
    draw.rectangle([0, 88, W, 92], fill=GOLD)

    # ---- hero
    scene_hero(draw, (16, 96, 430, 292))
    draw.rectangle([16, 96, 430, 292], outline=(90, 70, 30), width=2)
    hx = 446
    chip(draw, hx, 100, "TOP STORY · INDIA", font(SANS_B, 13), WHITE, RED)
    f_h = font(SERIF_B, 27)
    lines = wrap(draw, HERO["headline"], f_h, 1008 - hx)
    draw_lines(draw, lines, hx, 134, f_h, INK, 33, max_n=2)
    f_s = font(SANS, 14)
    slines = wrap(draw, HERO["summary"], f_s, 1008 - hx)
    draw_lines(draw, slines, hx, 206, f_s, (52, 52, 58), 19, max_n=4)
    cx = hx
    for label in ("850 SEATS", "1/3 FOR WOMEN", "SINE DIE"):
        cx = chip(draw, cx, 272, label, font(SANS_B, 11), NAVY, GOLD_LT)
    # ---- map
    section_label(draw, 16, 300, "THE WORLD AT A GLANCE — 12 REGIONS MARKED")
    draw_map(img, draw, (16, 322, 1008, 506))
    draw.rectangle([16, 322, 1008, 506], outline=NAVY, width=2)

    # ---- featured
    section_label(draw, 16, 514, "SIX STORIES THAT DEFINED THE DAY")
    f_tag = font(SANS_B, 10)
    f_fh = font(SANS_B, 12)
    f_fs = font(SANS, 10)
    for i, item in enumerate(FEATURED):
        cx0 = 16 + i * 166
        cx1 = cx0 + 158
        cy0, cy1 = 538, 694
        rrect(draw, (cx0, cy0, cx1, cy1), radius=6, fill=WHITE,
              outline=(200, 192, 172), width=1)
        draw.rectangle([cx0, cy0, cx1, cy0 + 4], fill=CARD_COLORS[i])
        SCENES[item["scene"]](draw, (cx0 + 4, cy0 + 8, cx1 - 4, cy0 + 72))
        draw.text((cx0 + 8, cy0 + 78), item["tag"], font=f_tag,
                  fill=CARD_COLORS[i])
        flines = wrap(draw, item["headline"], f_fh, 142)
        draw_lines(draw, flines, cx0 + 8, cy0 + 94, f_fh, INK, 14, max_n=3)
        if text_w(draw, item["sub"], f_fs) > 142:
            raise SystemExit("featured sub too wide: %r" % item["sub"])
        draw.text((cx0 + 8, cy1 - 16), item["sub"], font=f_fs, fill=MUTED)

    # ---- timeline (one-line labels, clamped inside the poster)
    section_label(draw, 16, 702, "THE DAY IN UTC")
    ty = 738
    draw.line([(30, ty), (994, ty)], fill=NAVY, width=2)
    f_tt = font(SANS_B, 12)
    f_tl = font(SANS, 10)
    for i, (t, label) in enumerate(TIMELINE):
        nx = 60 + i * 178
        draw.ellipse([nx - 6, ty - 6, nx + 6, ty + 6], fill=GOLD,
                     outline=NAVY, width=2)
        tw = text_w(draw, t, f_tt)
        draw.text((nx - tw / 2, ty - 26), t, font=f_tt, fill=NAVY)
        lw = text_w(draw, label, f_tl)
        if lw > 168:
            raise SystemExit("timeline label too wide: %r" % label)
        lx = max(16, min(1008 - lw, nx - lw / 2))
        draw.text((lx, ty + 12), label, font=f_tl, fill=(52, 52, 58))

    # ---- list
    section_label(draw, 16, 768, "MORE FROM 4 DECEMBER — 22 STORIES")
    f_lt = font(SANS_B, 12)
    f_lh = font(SANS, 12)
    col_w = 484
    for idx, (tag, head) in enumerate(LIST):
        col = idx // 11
        row = idx % 11
        lx = 16 + col * 504
        ly = 790 + row * 17
        draw.text((lx, ly), tag + " — ", font=f_lt, fill=RED)
        tw = text_w(draw, tag + " — ", f_lt)
        total = text_w(draw, tag + " — " + head, f_lt)
        if total > col_w:
            raise SystemExit("list line too wide (%d > %d): %s — %s"
                             % (total, col_w, tag, head))
        draw.text((lx + tw, ly), head, font=f_lh, fill=INK)

    # ---- footer
    draw.rectangle([0, 984, W, 986], fill=GOLD)
    f_f = font(SANS, 10)
    draw.text((16, 990),
              "Sources: AP · Reuters · BBC · Al Jazeera · The Guardian · Indian "
              "Express · ANI · Yonhap · Xinhua · DPA · Euronews · NPR",
              font=f_f, fill=MUTED)
    draw.text((16, 1004),
              "All 29 stories first reported Friday 4 December 2026 · Drawn "
              "with code — no photos · make.fun bounty news-image-20261204",
              font=f_f, fill=MUTED)

    # ---- deterministic grain (fixed-seed noise, whole poster)
    noise = Image.frombytes("L", (W, H), RNG.randbytes(W * H))
    thresh = int(256 * NOISE_DENSITY)
    alpha = Image.frombytes(
        "L", (W, H),
        bytes(NOISE_ALPHA if b < thresh else 0
              for b in RNG.randbytes(W * H)))
    overlay = Image.merge("RGBA", (noise, noise, noise, alpha))
    img.alpha_composite(overlay)
    return img.convert("RGB")


def main():
    assert len(FEATURED) == 6, "featured must be 6"
    assert len(LIST) == 22, "list must be 22"
    assert len(MARKERS) == 12, "map markers must be 12"
    assert len(TIMELINE) == 6, "timeline must be 6"
    assert 1 + len(FEATURED) + len(LIST) == 29, "stories must be 29"
    img = build()
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, OUT_NAME)
    img.save(path, format="PNG")
    data = open(path, "rb").read()
    print("wrote %s  %d bytes  sha256=%s"
          % (path, len(data), hashlib.sha256(data).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
