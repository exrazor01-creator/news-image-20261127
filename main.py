#!/usr/bin/env python3
"""THE DAILY WORLD - front page for Friday 27 November 2026.

Draws a 1024x1024 newspaper front page summing up the day's world news
as a PNG, using only the Python standard library. No network, no
randomness, no clock: two runs produce byte-identical output.

Layout: masthead, hero story (Kuwait drone attack), two mid stories
(Ukraine power grid, EU funding), three lower stories (Gaza, US storm,
UK migration), and a ticker of the day's other headlines.
"""

import binascii
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (245, 239, 224)
INK = (26, 26, 26)
RED = (176, 42, 30)
NAVY = (31, 58, 95)
GOLD = (201, 162, 39)
GREY = (107, 107, 107)
LIGHT_GREY = (200, 196, 184)
SKY = (178, 205, 224)
DARK = (44, 44, 44)
ORANGE = (232, 122, 26)
YELLOW = (244, 196, 66)
SMOKE = (150, 150, 148)

# ---------------------------------------------------------------- font
# Hand-built 5x7 bitmap glyphs, written out by hand for this entry.
# Each glyph is 7 rows of 5 bits, '#' = on, '.' = off.
_G = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '<': ("00001", "00010", "00100", "01000", "00100", "00010", "00001"),
    '>': ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '*': ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    '\u2022': ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
}
_BLANK = ("00000",) * 7


def text_width(text, scale):
    """Pixel width of text at the given scale (6 px advance per char)."""
    return len(text) * 6 * scale


def wrap(text, max_chars):
    """Greedy word wrap into lines of at most max_chars characters."""
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for word in words:
            if not cur:
                cur = word
            elif len(cur) + 1 + len(word) <= max_chars:
                cur += " " + word
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def put(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(max(0, y), min(self.h, y + h)):
            base = (yy * self.w + max(0, x)) * 3
            for xx in range(max(0, x), min(self.w, x + w)):
                self.px[base:base + 3] = bytes(color)
                base += 3

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.put(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.put(xx, yy, color)

    def disc_ring(self, cx, cy, r0, r1, color):
        for yy in range(cy - r1, cy + r1 + 1):
            for xx in range(cx - r1, cx + r1 + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if r0 * r0 <= d2 <= r1 * r1:
                    self.put(xx, yy, color)

    def glyph(self, ch, x, y, scale, color):
        rows = _G.get(ch.upper(), _BLANK)
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == '1':
                    self.rect(x + c * scale, y + r * scale,
                              scale, scale, color)

    def text(self, s, x, y, scale, color):
        cx = x
        for ch in s:
            self.glyph(ch, cx, y, scale, color)
            cx += 6 * scale
        return cx

    def text_center(self, s, cx, y, scale, color):
        self.text(s, cx - text_width(s, scale) // 2, y, scale, color)

    def para(self, s, x, y, max_chars, scale, color, leading=None):
        lead = leading if leading is not None else 7 * scale + 4
        yy = y
        for line in wrap(s, max_chars):
            self.text(line, x, yy, scale, color)
            yy += lead
        return yy

    def panel(self, x, y, w, h):
        self.rect(x, y, w, h, (255, 255, 255))
        self.rect(x, y, w, 2, INK)
        self.rect(x, y + h - 2, w, 2, INK)
        self.rect(x, y, 2, h, INK)
        self.rect(x + w - 2, y, 2, h, INK)

    def kicker(self, s, x, y, color=RED):
        self.text(s, x, y, 1, color)


# ---------------------------------------------------------------- png
def encode_png(canvas):
    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = canvas.w * 3
    for yy in range(canvas.h):
        raw.append(0)
        raw += canvas.px[yy * stride:(yy + 1) * stride]
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- pictures
def draw_drone_scene(cv, x, y, w, h):
    """Hero illustration: a drone over a city skyline at dusk."""
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + w - 70, y + 46, 30, YELLOW)
    cv.disc_ring(x + w - 70, y + 46, 30, 34, GOLD)
    # distant skyline
    for i, (bx, bw, bh) in enumerate([(0, 46, 60), (52, 34, 92), (92, 52, 70),
                                      (150, 30, 110), (186, 48, 64)]):
        cv.rect(x + bx, y + h - bh - 26, bw, bh, (120, 130, 145))
    # near buildings
    for bx, bw, bh in [(0, 70, 44), (78, 56, 66), (142, 84, 52), (232, 60, 74)]:
        cv.rect(x + bx, y + h - bh, bw, bh, DARK)
        for wy in range(y + h - bh + 8, y + h - 8, 14):
            for wx in range(x + bx + 8, x + bx + bw - 8, 14):
                cv.rect(wx, wy, 5, 6, YELLOW)
    # explosion burst above the skyline
    ex, ey = x + 150, y + 78
    for r, col in [(46, ORANGE), (34, YELLOW), (20, (255, 240, 180))]:
        cv.circle(ex, ey, r, col)
    for k in range(12):
        import math
        a = k * 3.14159265 / 6
        cv.line(ex, ey, int(ex + 58 * math.cos(a)),
                int(ey + 58 * math.sin(a)), ORANGE)
    # drone: body, arms, spinning rotors
    dx, dy = x + 250, y + 52
    cv.line(dx - 34, dy - 8, dx + 34, dy + 8, INK)
    cv.line(dx - 34, dy + 8, dx + 34, dy - 8, INK)
    cv.rect(dx - 16, dy - 6, 32, 12, INK)
    cv.circle(dx - 34, dy - 8, 8, GREY)
    cv.circle(dx + 34, dy + 8, 8, GREY)
    cv.circle(dx - 34, dy + 8, 8, GREY)
    cv.circle(dx + 34, dy - 8, 8, GREY)
    cv.line(dx - 46, dy - 8, dx - 22, dy - 8, INK)
    cv.line(dx + 22, dy + 8, dx + 46, dy + 8, INK)
    cv.line(dx - 46, dy + 8, dx - 22, dy + 8, INK)
    cv.line(dx + 22, dy - 8, dx + 46, dy - 8, INK)
    # smoke plume
    for cx, cy, r in [(110, 108, 16), (128, 92, 20), (150, 96, 14),
                      (172, 84, 18), (196, 96, 14)]:
        cv.circle(x + cx, y + cy, r, SMOKE)


def draw_pylon(cv, x, y, w, h):
    """Power pylon with a lightning bolt."""
    cv.rect(x, y, w, h, (226, 236, 242))
    cx = x + w // 2
    cv.line(cx - 26, y + h - 8, cx, y + 12, INK)
    cv.line(cx + 26, y + h - 8, cx, y + 12, INK)
    cv.line(cx - 26, y + h - 8, cx + 26, y + h - 8, INK)
    cv.line(cx - 14, y + h - 44, cx + 14, y + h - 44, INK)
    cv.line(cx - 44, y + 34, cx + 44, y + 34, INK)
    cv.line(cx - 34, y + 52, cx + 34, y + 52, INK)
    cv.line(cx - 44, y + 34, cx - 34, y + 52, INK)
    cv.line(cx + 44, y + 34, cx + 34, y + 52, INK)
    # lightning bolt, drawn as a thick zig-zag
    bolt = [(cx + 52, y + 16), (cx + 38, y + 46), (cx + 48, y + 46),
            (cx + 32, y + 84), (cx + 46, y + 52), (cx + 36, y + 52),
            (cx + 52, y + 16)]
    for i in range(len(bolt) - 1):
        cv.line(bolt[i][0], bolt[i][1], bolt[i + 1][0], bolt[i + 1][1], GOLD)
        cv.line(bolt[i][0] + 1, bolt[i][1], bolt[i + 1][0] + 1,
                bolt[i + 1][1], GOLD)


def draw_eu_stars(cv, x, y, w, h):
    """Ring of stars with three gold coins."""
    import math
    cv.rect(x, y, w, h, NAVY)
    cx, cy = x + w // 2 - 44, y + h // 2
    for k in range(12):
        a = k * 3.14159265 / 6
        sx = int(cx + 56 * math.cos(a))
        sy = int(cy + 56 * math.sin(a))
        cv.line(sx - 7, sy, sx + 7, sy, YELLOW)
        cv.line(sx, sy - 7, sx, sy + 7, YELLOW)
        cv.line(sx - 5, sy - 5, sx + 5, sy + 5, YELLOW)
        cv.line(sx - 5, sy + 5, sx + 5, sy - 5, YELLOW)
    for ox, oy in [(cx + 80, cy - 20), (cx + 80, cy + 12), (cx + 98, cy - 4)]:
        cv.circle(ox, oy, 16, GOLD)
        cv.disc_ring(ox, oy, 12, 16, (150, 116, 18))
        cv.text("E", ox - 6, oy - 8, 2, (120, 90, 10))


def draw_gaza_skyline(cv, x, y, w, h):
    """City skyline with smoke rising (fits a short strip)."""
    cv.rect(x, y, w, h, (238, 214, 186))
    for cx, cy, r in [(96, 14, 8), (112, 10, 10), (132, 14, 7),
                      (214, 12, 9), (232, 10, 7)]:
        cv.circle(x + cx, y + cy, r, SMOKE)
    cv.circle(x + 258, y + 12, 8, (255, 250, 230))
    for bx, bw, bh in [(0, 44, 20), (50, 30, 28), (86, 56, 24),
                        (148, 34, 30), (188, 52, 22), (246, 40, 26)]:
        cv.rect(x + bx, y + h - bh, bw, bh, (90, 70, 60))
        for wy in range(y + h - bh + 5, y + h - 4, 9):
            for wx in range(x + bx + 5, x + bx + bw - 5, 10):
                cv.rect(wx, wy, 3, 3, (255, 220, 150))


def draw_storm_plane(cv, x, y, w, h):
    """Airplane under a storm cloud with rain (fits a short strip)."""
    cv.rect(x, y, w, h, (205, 220, 232))
    for cx, cy, r in [(40, 10, 9), (56, 7, 11), (74, 11, 8),
                      (92, 8, 9)]:
        cv.circle(x + cx, y + cy, r, (96, 96, 100))
    # rain, slanted
    for i in range(10):
        rx = x + 6 + i * 12
        cv.line(rx, y + 20, rx - 3, y + 28, (60, 90, 140))
    # small plane: fuselage, wings, tail
    px, py = x + 190, y + 32
    cv.rect(px - 44, py - 4, 88, 8, (255, 255, 255))
    cv.rect(px + 36, py - 3, 14, 6, (255, 255, 255))
    cv.line(px - 12, py - 4, px + 4, py - 14, INK)
    cv.line(px - 12, py + 4, px + 4, py + 14, INK)
    cv.line(px - 38, py - 4, px - 50, py - 12, INK)
    cv.circle(px + 38, py, 2, NAVY)
    for wx in range(px - 36, px + 30, 11):
        cv.rect(wx, py - 2, 5, 4, NAVY)
    cv.text("56 MPH", x + w - 62, y + 4, 1, RED)


def draw_migration_chart(cv, x, y, w, h):
    """Falling bar chart: net migration at its lowest since 1997."""
    cv.rect(x, y, w, h, (255, 255, 255))
    cv.text("LOWEST SINCE 1997", x + 10, y + 4, 1, RED)
    ox, oy = x + 20, y + h - 6
    cv.line(ox, y + 16, ox, oy, INK)
    cv.line(ox, oy, x + w - 10, oy, INK)
    bars = [("1997", 20), ("2010", 23), ("2020", 18), ("2024", 12),
            ("2026", 7)]
    bx = ox + 10
    for label, bh in bars:
        cv.rect(bx, oy - bh, 30, bh, NAVY if label != "2026" else RED)
        bx += 44
    cv.line(ox + 14, y + 18, x + w - 24, oy - 6, RED)
    cv.line(x + w - 24, oy - 6, x + w - 34, oy - 6, RED)
    cv.line(x + w - 24, oy - 6, x + w - 24, oy - 14, RED)


# ---------------------------------------------------------------- page
def build():
    cv = Canvas(W, H, PAPER)

    # ---- masthead
    cv.hline(24, 24, 976, INK, 4)
    cv.text_center("THE DAILY WORLD", 512, 40, 7, INK)
    cv.text("VOL. 1 - NO. 331", 30, 118, 1, GREY)
    cv.text_center("FRIDAY 27 NOVEMBER 2026", 512, 112, 2, INK)
    cv.text("WORLD EDITION", 876, 118, 1, GREY)
    cv.hline(24, 140, 976, INK, 2)

    # ---- hero: Kuwait drone attack
    hx, hy, hw, hh = 24, 152, 976, 268
    cv.panel(hx, hy, hw, hh)
    cv.kicker("KUWAIT  •  MIDDLE EAST", hx + 18, hy + 14)
    cv.text("DRONE ATTACK IN KUWAIT", hx + 18, hy + 40, 3, INK)
    cv.text("KILLS TWO ITALIANS", hx + 18, hy + 70, 3, RED)
    cv.hline(hx + 18, hy + 104, 560, LIGHT_GREY, 2)
    cv.para("An Iranian drone strike hit a site in Kuwait, killing two "
            "Italian workers. Tehran denies any involvement in the "
            "attack, officials said on Friday.", hx + 18, hy + 122, 47, 2,
            INK)
    draw_drone_scene(cv, hx + 612, hy + 14, 346, 240)

    # ---- row 2: Ukraine grid + EU funding
    y2, h2 = 436, 248
    # story 2
    x2 = 24
    cv.panel(x2, y2, 476, h2)
    cv.kicker("UKRAINE  •  WAR", x2 + 16, y2 + 12)
    cv.text("ZELENSKYY WARNS OF NEW", x2 + 16, y2 + 36, 2, INK)
    cv.text("ATTACK ON POWER GRID", x2 + 16, y2 + 58, 2, INK)
    cv.para("President Volodymyr Zelenskyy warned Russia could launch a "
            "major new attack on Ukraine's power grid, as winter strains "
            "the energy system, in a briefing on Friday.", x2 + 16,
            y2 + 88, 22, 2, INK)
    draw_pylon(cv, x2 + 296, y2 + 92, 164, 148)
    # story 3
    x3 = 524
    cv.panel(x3, y2, 476, h2)
    cv.kicker("EUROPE  •  BRUSSELS", x3 + 16, y2 + 12)
    cv.text("EU SPLIT OVER UKRAINE", x3 + 16, y2 + 36, 2, INK)
    cv.text("FUNDING, 45BN LOAN ON", x3 + 16, y2 + 58, 2, INK)
    cv.text("THE TABLE", x3 + 16, y2 + 80, 2, INK)
    cv.para("EU leaders are split over funding for Ukraine, with a 45 "
            "billion euro loan on the table.", x3 + 16, y2 + 112, 22, 2,
            INK)
    draw_eu_stars(cv, x3 + 296, y2 + 92, 164, 128)

    # ---- row 3: Gaza, storm, migration
    y3, h3 = 700, 192
    w3 = 312
    # story 4
    xa = 24
    cv.panel(xa, y3, w3, h3)
    cv.kicker("GAZA", xa + 14, y3 + 10)
    cv.text("HAMAS WEIGHS RESPONSE", xa + 14, y3 + 30, 2, INK)
    cv.text("AFTER 10 KILLED", xa + 14, y3 + 50, 2, INK)
    cv.para("Hamas weighed its response after Israel killed 10 in Gaza.",
            xa + 14, y3 + 68, 24, 2, INK)
    # story 5
    xb = 356
    cv.panel(xb, y3, w3, h3)
    cv.kicker("USA  •  THANKSGIVING", xb + 14, y3 + 10)
    cv.text("STORM HITS THANKSGIVING", xb + 14, y3 + 30, 2, INK)
    cv.text("TRAVEL", xb + 14, y3 + 50, 2, INK)
    cv.para("Thanksgiving storm: 56 mph gusts at LaGuardia, East Coast "
            "flights disrupted.", xb + 14, y3 + 68, 24, 2, INK)
    # story 6
    xc = 688
    cv.panel(xc, y3, w3, h3)
    cv.kicker("UK  •  MIGRATION", xc + 14, y3 + 10)
    cv.text("UK MIGRATION AT LOWEST", xc + 14, y3 + 30, 2, INK)
    cv.text("SINCE 1997", xc + 14, y3 + 50, 2, INK)
    cv.para("Net migration to Britain fell to its lowest since 1997 "
            "outside the pandemic.", xc + 14, y3 + 68, 24, 2, INK)
    # small illustrations along the bottom of row 3
    draw_gaza_skyline(cv, xa + 14, y3 + 140, 284, 44)
    draw_storm_plane(cv, xb + 14, y3 + 140, 284, 44)
    draw_migration_chart(cv, xc + 14, y3 + 140, 284, 44)

    # ---- ticker
    ty = 908
    cv.rect(24, ty, 976, 88, NAVY)
    cv.text("GUKESH DRAWS MARATHON GAME 3 IN WORLD CHESS FINAL",
            40, ty + 10, 2, (255, 255, 255))
    cv.text("NETANYAHU TRIAL: JUDGES QUESTION KEY CHARGE",
            40, ty + 30, 2, (255, 255, 255))
    cv.text("US APPROVES $621.9M F-16 PACKAGE FOR UKRAINE",
            40, ty + 50, 2, (255, 255, 255))
    cv.text("BLACK FRIDAY DEALS DEEPER THAN LAST YEAR  •  STEELERS "
            "RELEASE AARON RODGERS", 40, ty + 70, 1, YELLOW)

    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = encode_png(build())
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
