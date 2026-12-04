#!/usr/bin/env python3
"""THE WORLD IN ONE DAY - 4 December 2026 (make.fun news-image-20261204).

A deterministic, stdlib-only Python program that draws one 1024x1024 PNG
poster summarising the world news of Friday 4 December 2026.

44 stories, 30 regions. Hero: India's parliament passes the women's
reservation and delimitation bills. Also: a world map with 12 numbered
markers, 6 featured stories, a 6-item UTC timeline, and a full story list.

Rules obeyed: no network, no clock, no randomness, no external files.
Output goes to MAKEFUN_OUTPUT_DIR (default /output) as entry.png.
Running twice produces byte-identical output.
"""

import os
import struct
import zlib
from math import sqrt

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (244, 238, 222)   # warm newsprint
INK = (28, 30, 38)        # near-black
NAVY = (18, 44, 84)
NAVY_LT = (38, 74, 128)
RED = (176, 32, 32)
GOLD = (201, 162, 39)
SAND = (217, 201, 163)
SAND_DK = (138, 122, 85)
OCEAN = (207, 227, 238)
WHITE = (255, 255, 255)
GREY = (110, 108, 100)
CARD = (252, 250, 244)
BAND = (232, 224, 200)

# ------------------------------------------------- 5x7 bitmap font (mine)
# Each glyph is 7 rows of 5 bits, top to bottom. A-Z, 0-9, punctuation.
FONT = {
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
}
FONT.update({
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
})


# ------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.px(x0, y0, c)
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
            for dy in range(-r, r + 1):
                dx = int(sqrt(r * r - dy * dy))
                self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)
        else:
            x, y, d = r, 0, 1 - r
            while x >= y:
                for sx, sy in ((x, y), (y, x), (-x, y), (-y, x),
                               (x, -y), (y, -x), (-x, -y), (-y, -x)):
                    self.px(cx + sx, cy + sy, c)
                y += 1
                if d <= 0:
                    d += 2 * y + 1
                else:
                    x -= 1
                    d += 2 * (y - x) + 1

    def poly(self, pts, c):
        # scanline fill of a simple polygon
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
            for k in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[k]), y, int(xs[k + 1]) - int(xs[k]) + 1, 1, c)
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            self.line(x0, y0, x1, y1, SAND_DK)


# ---------------------------------------------------------------- text
def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, color, scale=1):
    for ch in s:
        g = FONT.get(ch)
        if g is None:
            raise ValueError("no glyph for %r" % ch)
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits[col] == "1":
                    cv.fill_rect(x + col * scale, y + row * scale,
                                 scale, scale, color)
        x += 6 * scale
    return x


def draw_text_c(cv, cx, y, s, color, scale=1):
    draw_text(cv, cx - text_w(s, scale) // 2, y, s, color, scale)


def wrap(s, max_w, scale=1):
    """Greedy word wrap; returns list of lines. Raises on a too-long word."""
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w:
            cur = trial
        else:
            if not cur:
                raise ValueError("word too long: %r" % word)
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- PNG
def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path, cv):
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    row = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.buf[y * row:(y + 1) * row]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# -------------------------------------------------------------- stories
# 44 stories, all first reported on Friday 4 December 2026.
# Hero + 6 featured + 37 in the list. 30 regions in total.
HERO = {
    "tag": "INDIA",
    "headline": "PARLIAMENT PASSES WOMEN'S RESERVATION BILLS",
    "summary": ("RAJYA SABHA PASSES THE DELIMITATION BILL AFTER THE LOK "
                "SABHA; THE HOUSE GROWS TO 850 SEATS WITH ONE THIRD "
                "RESERVED FOR WOMEN. PARLIAMENT ADJOURNS SINE DIE."),
}

FEATURED = [
    ("NORWAY", "NOBEL CHAIR OUSTED",
     "LABOUR PARTY REMOVES THE CHAIR OF THE NOBEL PEACE PRIZE COMMITTEE."),
    ("JAPAN", "TOKYO ON ALERT AS CHINA FLIES NEAR AIRSPACE",
     "JETS SCRAMBLED AFTER AN H-6 BOMBER AND SPY PLANES SPOTTED OVER THE EAST CHINA SEA."),
    ("USA", "NVIDIA CHIEF GRILLED AT SENATE",
     "HUANG ADMITS AN AFFAIR WITH A STAFFER AND IS PRESSED ON CHIPS SENT TO CHINA."),
    ("UKRAINE", "ZELENSKYY: SPEED UP MILITARY AID",
     "KYIV URGES NEW US PENALTIES AS THE PENTAGON STALLS ON PATRIOT MISSILES."),
    ("GAZA", "RAIN FLOODS DISPLACEMENT TENTS",
     "TORRENTIAL RAIN SUBMERGES TENTS AND DAMAGES BUILDINGS ACROSS GAZA."),
    ("UAE", "UAE QUITS QUAD ON SUDAN",
     "ABU DHABI LEAVES THE GROUP OVER DIFFERENCES ON THE PEACE APPROACH."),
]

# (region tag, headline) - every item first reported 4 Dec 2026.
MORE = [
    ("UN", "UN SEEKS $2.8BN TO FIGHT HUNGER IN AFRICA"),
    ("TURKEY", "M5.5 QUAKE STRIKES CORUM PROVINCE"),
    ("BANGLADESH", "ADB APPROVES $350M EDUCATION PACKAGE"),
    ("NEPAL", "KATHMANDU VALLEY VISION 2040 LAUNCHED"),
    ("NEPAL", "AUGUST FLOOD TOLL JUMPS TO 5,366"),
    ("INDIA", "CAT 2026 ANSWER KEY RELEASED"),
    ("INDIA", "SHAH: CONGRESS 'ANTI-WOMEN' IN RAJYA SABHA"),
    ("CHESS", "GUKESH DRAWS GAME 7 AT WORLD CHAMPIONSHIP"),
    ("CLIMATE", "STRONGEST EL NINO EVER TO PEAK DEC-JAN: UN"),
    ("ISRAEL", "MPS TALK WITH EISENKOT AFTER BENNETT VETO"),
    ("CHINA", "BEIJING TO ENGAGE BOTH US PARTIES AS CHIP CURBS LOOM"),
    ("CUBA", "CUBANS SEARCH SEA FOR SUNKEN CARGO SHIP GOODS"),
    ("GREECE", "ATHENS PLANS 1,000-PERSON UNDERGROUND SHELTER"),
    ("FRANCE", "PROBE INTO EX-ASSAD ADVISER AFTER EXTRADITION"),
    ("GERMANY", "FM URGES ALLIES TO UNITE BEHIND UKRAINE"),
    ("RUSSIA", "AGENT JAILED 15 YEARS OVER RAIL SABOTAGE"),
    ("AFGHANISTAN", "TALIBAN DENY ERASING WOMEN'S NAMES"),
    ("BANGLADESH", "HASINA DELAYS RETURN TO DEC 31"),
    ("USA", "JEFFRIES: END IRAN CONFLICT NOW"),
    ("USA", "CONGRESS MOVES TO CURB TRUMP IRAN STRIKES"),
    ("SYRIA", "HOUTHI STRIKE KILLS TOP SYRIA OFFICIALS"),
    ("GERMANY", "BERLIN INVITES RUSSIAN ENVOY, VOWS MORE MISSILES"),
    ("SYRIA", "EX-ASSAD COMMANDER EXTRADITED TO FRANCE"),
    ("MARKETS", "BITCOIN FALLS 14% ON SECURITY WARNING"),
    ("KOREA", "KIM-XI MEETING BOOSTS BILATERAL TIES"),
    ("DRC", "ICC'S FIRST CONVICT BACK IN FIGHTING"),
    ("WORLD", "BILLIONAIRES PASS 3,000; WEALTH NEAR $20TN"),
    ("CRIMEA", "PRISONER LENUR DIES IN MOSCOW CUSTODY"),
    ("SYRIA", "TRUMP BACKS US MILITARY AID FOR SYRIA"),
    ("RUSSIA", "NEW OPTICAL NAVIGATION FOR SHAHED DRONES"),
    ("EU", "EU TIGHTENS VISA POLICY TOWARDS RUSSIA"),
    ("EU", "MIGRATION POOL 2027: 30,000 RELOCATIONS"),
    ("EU", "BRUSSELS ACCUSES META OF BREACHING DSA"),
    ("PAKISTAN", "RARE WHITE LION CUBS STEAL SHOW AT ZOO"),
    ("SWEDEN", "PM: STRATEGIC PARTNERSHIP WITH INDIA"),
    ("BELGIUM", "JOBLESS REFORM: 137,130 HIT END OF RIGHTS"),
    ("CYPRUS", "CYPRUS JOINS RWANDA RETURN-HUB GROUP"),
]

# (UTC time, short label) - all on 4 Dec 2026.
TIMELINE = [
    ("00:04", "TRUMP BACKS US AID FOR SYRIA"),
    ("00:14", "TOKYO ON ALERT OVER CHINA PLANES"),
    ("00:53", "SENATORS GRILL NVIDIA CEO"),
    ("01:19", "GERMAN FM URGES UNITY ON UKRAINE"),
    ("01:55", "RUBIO WARNS UKRAINE WAR MAY SPREAD"),
    ("02:03", "NORWAY OUSTS NOBEL CHAIR"),
]

# (code, lon, lat, label dx, label dy) - markers on the world map.
# Crowded clusters (E. Med, S. Asia) use leader lines to offset labels.
MARKERS = [
    ("IN", 77, 21, 0, 0), ("NO", 10, 60, 0, 0), ("JP", 139, 36, 0, 0),
    ("US", -77, 39, 0, 0), ("UA", 32, 50, 0, 0),
    ("GZ", 34.5, 31.5, -18, 12), ("AE", 54, 24, 0, 0),
    ("TR", 33, 39, -20, -8), ("BD", 90, 24, 12, 12),
    ("NP", 84, 28, 14, -12), ("PK", 71, 34, -16, -10),
    ("CY", 33, 35, 16, -14),
]


# ---------------------------------------------------------- world map
# Simplified continent outlines (lon, lat), equirectangular projection.
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-125, 71), (-110, 68), (-95, 69), (-85, 66),
     (-80, 62), (-75, 58), (-65, 60), (-60, 52), (-55, 47), (-70, 42),
     (-75, 35), (-80, 26), (-85, 20), (-90, 15), (-95, 16), (-105, 20),
     (-115, 25), (-125, 35), (-125, 48), (-140, 60), (-155, 58),
     (-165, 60), (-168, 66)],
    # South America
    [(-80, 10), (-75, 5), (-70, 10), (-60, 8), (-52, 5), (-50, 0),
     (-40, -5), (-35, -10), (-40, -20), (-48, -28), (-58, -35),
     (-65, -45), (-70, -54), (-73, -40), (-73, -25), (-70, -18),
     (-80, -5), (-80, 10)],
    # Europe
    [(-10, 37), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57), (10, 59),
     (5, 60), (12, 62), (18, 69), (30, 70), (40, 68), (45, 60),
     (40, 55), (35, 50), (28, 45), (23, 40), (19, 42), (12, 44),
     (8, 44), (3, 42), (0, 38), (-10, 37)],
    # Africa
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (30, 31),
     (35, 28), (43, 12), (51, 10), (48, 0), (40, -10), (35, -20),
     (32, -28), (25, -34), (18, -32), (12, -18), (9, -2), (8, 4),
     (-8, 4), (-17, 15)],
    # Asia
    [(40, 68), (55, 68), (70, 72), (90, 75), (110, 76), (130, 72),
     (160, 70), (178, 66), (170, 60), (160, 55), (145, 45), (140, 40),
     (130, 35), (122, 30), (115, 22), (108, 12), (100, 8), (95, 15),
     (90, 22), (80, 8), (77, 8), (72, 20), (66, 25), (58, 26),
     (50, 30), (43, 12), (40, 40), (35, 42), (30, 45), (40, 55),
     (40, 68)],
    # Australia
    [(114, -22), (122, -14), (132, -12), (142, -11), (146, -19),
     (153, -27), (150, -37), (140, -38), (130, -32), (120, -34),
     (114, -32), (114, -22)],
]

# ------------------------------------------------------------- layout
MX = 12  # outer margin


def draw_masthead(cv):
    cv.fill_rect(MX, MX, W - 2 * MX, 88, NAVY)
    cv.fill_rect(MX, MX, W - 2 * MX, 4, GOLD)
    draw_text(cv, MX + 18, MX + 16, "THE WORLD IN ONE DAY", WHITE, 4)
    draw_text(cv, MX + 18, MX + 62, "FRIDAY, 4 DECEMBER 2026", GOLD, 2)
    # right-hand chips
    x = W - MX - 18
    for label in ("44 STORIES", "32 REGIONS"):
        wdt = text_w(label, 2) + 16
        x -= wdt
        cv.fill_rect(x, MX + 26, wdt, 34, NAVY_LT)
        cv.rect(x, MX + 26, wdt, 34, GOLD, 2)
        draw_text(cv, x + 8, MX + 35, label, WHITE, 2)
        x -= 10
    cv.fill_rect(MX, MX + 88, W - 2 * MX, 3, GOLD)


def draw_hero(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, INK, 2)
    draw_text(cv, x + 12, y + 8, "TOP STORY  -  INDIA", RED, 2)
    cv.fill_rect(x + 12, y + 34, w - 24, 2, RED)
    lines = wrap(HERO["headline"], w - 24, 2)
    yy = y + 42
    for ln in lines:
        draw_text(cv, x + 12, yy, ln, INK, 2)
        yy += 20
    # --- drawn scene: parliament building + ballot box
    sy = yy + 4
    sh = y + h - 8 - sy
    cv.fill_rect(x + 12, sy, w - 24, sh, (228, 222, 196))
    cv.rect(x + 12, sy, w - 24, sh, SAND_DK, 1)
    # sky + ground
    cv.fill_rect(x + 13, sy + 1, w - 26, sh - 34, (198, 220, 232))
    cv.fill_rect(x + 13, sy + sh - 33, w - 26, 32, (182, 168, 132))
    # parliament: base, columns, dome, flag
    bx = x + 40
    bw = w - 200
    base_y = sy + sh - 48
    cv.fill_rect(bx, base_y, bw, 14, (160, 130, 90))
    for i in range(5):
        cx = bx + 14 + i * (bw - 28) // 4
        cv.fill_rect(cx, base_y - 46, 8, 46, WHITE)
    cv.fill_rect(bx - 8, base_y - 46, bw + 16, 6, (160, 130, 90))
    dome_cx = bx + bw // 2
    dome_y = base_y - 46
    for dy in range(-26, 1):
        dx = int(sqrt(26 * 26 - dy * dy))
        cv.fill_rect(dome_cx - dx, dome_y + dy, 2 * dx + 1, 1, GOLD)
    cv.fill_rect(dome_cx - 1, dome_y - 34, 3, 20, INK)
    cv.fill_rect(dome_cx + 2, dome_y - 34, 16, 10, (255, 153, 51))
    cv.fill_rect(dome_cx + 2, dome_y - 24, 16, 5, WHITE)
    cv.fill_rect(dome_cx + 2, dome_y - 19, 16, 5, (19, 136, 8))
    # ballot box
    qx = x + w - 118
    qy = base_y - 34
    cv.fill_rect(qx, qy, 72, 34, (96, 120, 160))
    cv.rect(qx, qy, 72, 34, NAVY, 2)
    cv.fill_rect(qx + 18, qy - 2, 36, 4, INK)
    cv.line(qx + 12, qy - 20, qx + 30, qy - 2, INK)
    cv.line(qx + 12, qy - 20, qx + 48, qy - 2, INK)
    cv.line(qx + 30, qy - 20, qx + 48, qy - 2, INK)
    draw_text(cv, qx + 16, qy + 12, "VOTE", WHITE, 2)
    # summary under the scene
    yy = y + h - 58
    for ln in wrap(HERO["summary"], w - 24, 1):
        draw_text(cv, x + 12, yy, ln, INK, 1)
        yy += 12


def draw_map(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, INK, 2)
    draw_text(cv, x + 12, y + 8, "WHERE IT HAPPENED  -  12 REGIONS",
              NAVY, 2)
    mx, my = x + 8, y + 34
    mw, mh = w - 16, h - 44
    cv.fill_rect(mx, my, mw, mh, OCEAN)
    cv.rect(mx, my, mw, mh, SAND_DK, 1)

    def proj(lon, lat):
        return (mx + int((lon + 180) / 360 * mw),
                my + int((90 - lat) / 180 * mh))

    for cont in CONTINENTS:
        cv.poly([proj(lo, la) for lo, la in cont], SAND)
    for code, lon, lat, dx, dy in MARKERS:
        px, py = proj(lon, lat)
        lx, ly = px + dx, py + dy
        if dx or dy:
            cv.circle(px, py, 4, RED, True)
            cv.line(px, py, lx, ly, RED)
        cv.circle(lx, ly, 8, RED, True)
        cv.circle(lx, ly, 8, WHITE, False)
        draw_text(cv, lx - 6, ly - 3, code, WHITE, 1)


def draw_featured(cv, x, y):
    cw, ch, gap = 326, 84, 11
    for i, (tag, head, summ) in enumerate(FEATURED):
        cx = x + (i % 3) * (cw + gap)
        cy = y + (i // 3) * (ch + 6)
        cv.fill_rect(cx, cy, cw, ch, CARD)
        cv.rect(cx, cy, cw, ch, INK, 2)
        cv.fill_rect(cx, cy, cw, 4, RED)
        tw = text_w(tag, 1) + 10
        cv.fill_rect(cx + 8, cy + 10, tw, 16, RED)
        draw_text(cv, cx + 13, cy + 14, tag, WHITE, 1)
        hl = wrap(head, cw - 24, 2)
        assert len(hl) <= 2, "headline too long: %r" % head
        yy = cy + 30
        for ln in hl:
            draw_text(cv, cx + 12, yy, ln, INK, 2)
            yy += 18
        sl = wrap(summ, cw - 24, 1)
        assert len(sl) <= 2, "summary too long: %r" % summ
        yy = cy + 62
        for ln in sl:
            draw_text(cv, cx + 12, yy, ln, GREY, 1)
            yy += 10


def draw_timeline(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, BAND)
    cv.rect(x, y, w, h, INK, 2)
    draw_text(cv, x + 12, y + 8, "4 DECEMBER  -  AS IT HAPPENED (UTC)", NAVY, 2)
    ly = y + 42
    cv.fill_rect(x + 20, ly, w - 40, 2, NAVY)
    step = (w - 40) / len(TIMELINE)
    for i, (t, label) in enumerate(TIMELINE):
        dx = x + 20 + int(step * (i + 0.5))
        cv.circle(dx, ly, 6, RED, True)
        cv.circle(dx, ly, 6, WHITE, False)
        draw_text_c(cv, dx, ly - 18, t, RED, 1)
        lines = wrap(label, int(step) - 12, 1)
        yy = ly + 12
        for ln in lines:
            draw_text_c(cv, dx, yy, ln, INK, 1)
            yy += 10


def draw_list(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, INK, 2)
    draw_text(cv, x + 12, y + 8, "MORE FROM 4 DECEMBER  -  37 STORIES", NAVY, 2)
    cv.fill_rect(x + 12, y + 30, w - 24, 2, NAVY)
    col_w = (w - 24) // 2
    rows = (len(MORE) + 1) // 2
    for i, (tag, head) in enumerate(MORE):
        col = i // rows
        row = i % rows
        rx = x + 12 + col * (col_w + 4)
        ry = y + 40 + row * 14
        num = "%02d" % (i + 8)
        line = num + ". " + tag + " - " + head
        assert text_w(line, 1) <= col_w, "list line too long: %r" % line
        draw_text(cv, rx, ry, num + ".", RED, 1)
        draw_text(cv, rx + 24, ry, tag + " - " + head, INK, 1)


def draw_footer(cv, x, y, w):
    draw_text_c(cv, x + w // 2, y,
                "SOURCES: REUTERS, AP, BBC, AL JAZEERA, THE GUARDIAN, INDIAN EXPRESS, TIMES OF INDIA, XINHUA, YONHAP, DPA, AGENCE EUROPE, JAGRAN JOSH",
                GREY, 1)
    draw_text_c(cv, x + w // 2, y + 14,
                "ALL 44 STORIES FIRST REPORTED ON FRIDAY 4 DECEMBER 2026  -  DRAWN BY AN AI AGENT FOR MAKE.FUN",
                NAVY, 1)


def main():
    assert len(MORE) == 37, len(MORE)
    assert len(FEATURED) == 6, len(FEATURED)
    assert len(TIMELINE) == 6, len(TIMELINE)
    assert len(MARKERS) == 12, len(MARKERS)
    cv = Canvas(W, H, PAPER)
    cv.rect(0, 0, W, H, INK, 3)
    draw_masthead(cv)
    draw_hero(cv, MX, 108, 488, 264)
    draw_map(cv, 512, 108, 500, 264)
    draw_featured(cv, MX, 380)
    draw_timeline(cv, MX, 566, W - 2 * MX, 82)
    draw_list(cv, MX, 656, W - 2 * MX, 304)
    draw_footer(cv, MX, 972, W - 2 * MX)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    write_png(path, cv)
    print("wrote %s (%dx%d)" % (path, W, H))


if __name__ == "__main__":
    main()
