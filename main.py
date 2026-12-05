# main.py — news-image-20261204
# "Sum up 4 December's world news in one image"
#
# A newspaper front page for Friday 4 December 2026, drawn entirely in
# code with the Python standard library only (no Pillow, no fonts on disk:
# text is rendered from a built-in 5x7 bitmap font, and the PNG is encoded
# by hand with zlib + struct). The grader runs this in a bare
# python:3.13-slim image, so nothing outside this file is needed.
#
# Writes entry.png (1024x1024, under 1 MiB) to $MAKEFUN_OUTPUT_DIR
# (default /output). Deterministic: two runs write byte-identical files
# (no timestamps, no randomness, fixed zlib level).
#
# The four stories, each verified against same-day reporting:
#   LEAD  Blast at Russia's main nuclear arms research centre, Sarov:
#         5 killed; officials say a gunpowder charge detonated at a
#         munitions shop and no radiation was released.
#         First reported Friday 4 Dec 2026 (AP, Reuters, CNN, WSJ).
#   2     Kim Jong Un returns home on Friday 4 Dec after his first
#         state visit to China in 44 years (since Kim Il Sung, 1982);
#         talks with Xi in Beijing, tour of Tianjin. (KCNA via AP /
#         Reuters; Korea JoongAng Daily; Arirang.)
#   3     Syria's navy chief killed at a Saudi naval base: four Syrian
#         officers dead, seven wounded; Houthis claim a missile strike,
#         Riyadh and Damascus call it a training accident. Reported
#         Friday 4 Dec 2026 (AP, Reuters, NPR).
#   4     Seoul High Court cuts ex-president Yoon Suk Yeol's prison term
#         from 30 to 23 years in the Pyongyang drone case, Friday
#         4 Dec 2026 (Reuters, Yonhap, Korea JoongAng Daily, Xinhua).
# Ticker: Papua unrest toll rises to 62; storm kills 3 in California
# and Mexico; Philippine VP testifies at her impeachment trial
# (all AP, 4 Dec 2026).

import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 241, 229)   # newsprint
INK = (25, 23, 19)        # near-black
RED = (166, 30, 34)       # headline red
BLUE = (31, 78, 121)      # steel blue
GREY = (120, 114, 102)    # muted rule grey
LIGHT = (232, 226, 210)   # light panel
DARK = (38, 44, 58)       # night sky
ORANGE = (232, 122, 32)   # explosion
YELLOW = (245, 196, 66)   # explosion core
WHITE = (250, 248, 242)
CREAM = (255, 252, 244)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 strings of 5 chars, '#' = ink, '.' = blank.
FONT = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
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
    '0': (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".....", "..#.."),
    ',': (".....", ".....", ".....", ".....", ".....", "..#..", ".#..."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
    ':': (".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."),
    ';': (".....", "..#..", "..#..", ".....", "..#..", "..#..", ".#..."),
    '-': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '(': ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ')': ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    '/': ("....#", "...#.", "...#.", "..#..", ".#...", "#....", "#...."),
    '&': (".###.", "#...#", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    '%': ("##..#", "##.#.", "....#", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    '*': (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    # bullet: a small centred block
    '\u2022': (".....", ".....", ".###.", ".###.", ".###.", ".....", "....."),
    # middle dot (used in the ticker): a single centred pixel row
    '\u00b7': (".....", ".....", ".....", "..#..", ".....", ".....", "....."),
}


def text_width(text, scale):
    """Pixel width of text at the given scale (6 units per glyph)."""
    return len(text) * 6 * scale


def draw_text(px, x, y, text, scale, color):
    """Draw upper-cased text with the bitmap font; returns width drawn."""
    text = text.upper()
    cx = x
    for ch in text:
        glyph = FONT.get(ch)
        if glyph is None:
            glyph = FONT[' ']
        for gy in range(7):
            row = glyph[gy]
            for gx in range(5):
                if row[gx] == '#':
                    px.fill_rect(cx + gx * scale, y + gy * scale,
                                 scale, scale, color)
        cx += 6 * scale
    return cx - x


def wrap_text(text, scale, max_width):
    """Greedy word wrap; returns a list of lines fitting max_width."""
    words = text.upper().split(' ')
    lines, cur = [], ''
    for w in words:
        trial = (cur + ' ' + w).strip()
        if text_width(trial, scale) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_text_block(px, x, y, text, scale, color, max_width, line_gap=4):
    """Draw wrapped text; returns the y just below the last line."""
    lines = wrap_text(text, scale, max_width)
    for line in lines:
        draw_text(px, x, y, line, scale, color)
        y += 7 * scale + line_gap
    return y


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.buf), 3):
            self.buf[i] = r
            self.buf[i + 1] = g
            self.buf[i + 2] = b

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = color

    def fill_rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i] = r
                self.buf[i + 1] = g
                self.buf[i + 2] = b

    def hline(self, x, y, w, color, thick=1):
        self.fill_rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.fill_rect(x, y, thick, h, color)

    def rect(self, x, y, w, h, color, thick=1):
        self.hline(x, y, w, color, thick)
        self.hline(x, y + h - thick, w, color, thick)
        self.vline(x, y, h, color, thick)
        self.vline(x + w - thick, y, h, color, thick)

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def line(self, x0, y0, x1, y1, color):
        """Bresenham line, 1px."""
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def burst(self, cx, cy, r_outer, r_inner, color, spikes=12):
        """Starburst: alternating long/short radial spikes, filled."""
        import math
        pts = []
        for i in range(spikes * 2):
            ang = math.pi * i / spikes
            r = r_outer if i % 2 == 0 else r_inner
            pts.append((cx + int(r * math.cos(ang)),
                        cy + int(r * math.sin(ang))))
        # fill by scanline: for each y, find x-range of the polygon
        ys = [p[1] for p in pts]
        for yy in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    if y1 != y0:
                        t = (yy - y0) / (y1 - y0)
                        xs.append(x0 + t * (x1 - x0))
            if len(xs) >= 2:
                xs.sort()
                for xx in range(int(xs[0]), int(xs[-1]) + 1):
                    self.set(xx, yy, color)


# ------------------------------------------------------------------- drawing
def draw_masthead(px):
    # outer double border
    px.rect(8, 8, W - 16, H - 16, INK, 3)
    px.rect(16, 16, W - 32, H - 32, INK, 1)
    # nameplate, centred
    title = "THE WORLD IN ONE DAY"
    tw = text_width(title, 7)
    draw_text(px, (W - tw) // 2, 30, title, 7, INK)
    # red rule under the nameplate
    px.hline(24, 104, W - 48, RED, 4)
    px.hline(24, 112, W - 48, INK, 1)
    # dateline
    date = "FRIDAY, 4 DECEMBER 2026"
    dw = text_width(date, 4)
    draw_text(px, (W - dw) // 2, 122, date, 4, RED)
    tag = "ONE DAY  \u00b7  FOUR STORIES  \u00b7  AS REPORTED"
    tgw = text_width(tag, 2)
    draw_text(px, (W - tgw) // 2, 152, tag, 2, GREY)


def draw_lead_art(px, x, y, w, h):
    """Sarov: night sky, research-centre silhouette, explosion burst."""
    px.fill_rect(x, y, w, h, DARK)
    # stars
    for sx, sy in ((30, 18), (90, 42), (150, 14), (210, 36), (260, 20),
                   (320, 44), (380, 16), (430, 38), (60, 70), (340, 66)):
        px.set(x + sx, y + sy, WHITE)
        px.set(x + sx + 1, y + sy, WHITE)
    # ground
    px.fill_rect(x, y + h - 46, w, 46, (22, 26, 34))
    # factory silhouette: long hall + chimneys + dome
    px.fill_rect(x + 24, y + h - 118, 200, 72, (14, 17, 24))
    px.fill_rect(x + 230, y + h - 150, 26, 104, (14, 17, 24))
    px.fill_rect(x + 264, y + h - 132, 20, 86, (14, 17, 24))
    px.fill_rect(x + 300, y + h - 100, 130, 54, (14, 17, 24))
    # lit windows on the hall
    for wx in range(x + 40, x + 210, 26):
        px.fill_rect(wx, y + h - 96, 10, 12, YELLOW)
    for wx in range(x + 316, x + 420, 26):
        px.fill_rect(wx, y + h - 82, 10, 12, YELLOW)
    # chimney tops glowing
    px.fill_rect(x + 230, y + h - 154, 26, 5, ORANGE)
    px.fill_rect(x + 264, y + h - 136, 20, 5, ORANGE)
    # explosion burst over the hall
    cx, cy = x + 130, y + h - 150
    px.burst(cx, cy, 74, 34, ORANGE, spikes=12)
    px.burst(cx, cy, 52, 24, YELLOW, spikes=10)
    px.disc(cx, cy, 20, CREAM)
    # smoke puffs
    for sx, sy, sr in ((cx - 88, cy - 46, 12), (cx - 60, cy - 66, 16),
                       (cx + 78, cy - 58, 14), (cx + 108, cy - 34, 10)):
        px.disc(sx, sy, sr, (90, 96, 110))
    # caption tag inside the art
    px.fill_rect(x + 12, y + h - 40, 250, 26, RED)
    draw_text(px, x + 22, y + h - 34, "SAROV, RUSSIA", 2, WHITE)
    # radiation-trefoil-ish warning badge (plain triangle + dot, no leak implied)
    bx, by = x + w - 66, y + 14
    px.disc(bx + 26, by + 26, 26, YELLOW)
    px.disc(bx + 26, by + 26, 21, INK)
    px.disc(bx + 26, by + 18, 6, YELLOW)
    px.disc(bx + 16, by + 32, 6, YELLOW)
    px.disc(bx + 36, by + 32, 6, YELLOW)
    px.disc(bx + 26, by + 26, 4, YELLOW)


def draw_lead_text(px, x, y, w):
    draw_text(px, x, y, "RUSSIA  \u00b7  LEAD STORY", 2, RED)
    y += 30
    y = draw_text_block(px, x, y, "BLAST AT RUSSIA'S NUCLEAR ARMS CENTRE KILLS FIVE",
                        4, INK, w, line_gap=6)
    y += 10
    px.hline(x, y, w, RED, 3)
    y += 14
    y = draw_text_block(
        px, x, y,
        "A gunpowder charge detonates at the Sarov weapons research site, "
        "killing five workers. Officials say the fire hit a munitions shop "
        "and released no radiation.",
        3, INK, w, line_gap=6)
    y += 8
    draw_text(px, x, y, "REPORTED FRIDAY  \u00b7  AP / REUTERS / CNN",
              2, GREY)


def draw_train(px, x, y, w):
    """Small armoured train pictogram for the Kim panel."""
    # track
    px.hline(x, y + 44, w, INK, 3)
    for tx in range(x + 6, x + w - 6, 18):
        px.vline(tx, y + 47, 8, INK, 2)
    # locomotive + two cars
    px.fill_rect(x + 8, y + 8, 52, 36, BLUE)
    px.fill_rect(x + 64, y + 14, 44, 30, RED)
    px.fill_rect(x + 112, y + 14, 44, 30, BLUE)
    # windows
    for wx in (x + 16, x + 34, x + 72, x + 92, x + 120, x + 140):
        px.fill_rect(wx, y + 16, 10, 10, YELLOW)
    # wheels
    for wx in (x + 20, x + 44, x + 76, x + 100, x + 124, x + 148):
        px.disc(wx, y + 46, 5, INK)
        px.disc(wx, y + 46, 2, PAPER)
    # star on the locomotive
    px.disc(x + 34, y + 26, 4, YELLOW)


def draw_missile(px, x, y, w):
    """Missile arc + ship silhouette for the Houthi panel."""
    # sea
    px.fill_rect(x, y + 46, w, 10, BLUE)
    for sx in range(x + 4, x + w - 4, 22):
        px.hline(sx, y + 50, 12, WHITE, 2)
    # ship
    px.fill_rect(x + 18, y + 30, 90, 16, INK)
    px.fill_rect(x + 48, y + 16, 10, 14, INK)
    px.fill_rect(x + 62, y + 22, 26, 8, INK)
    # missile streaking down from upper right
    px.line(x + w - 16, y + 2, x + 96, y + 34, RED)
    px.line(x + w - 14, y + 4, x + 98, y + 36, RED)
    px.disc(x + w - 18, y + 4, 6, ORANGE)
    px.disc(x + w - 18, y + 4, 3, YELLOW)
    # blast marks where it lands
    px.burst(x + 100, y + 34, 16, 7, ORANGE, spikes=8)


def draw_gavel(px, x, y, w):
    """Gavel + sound block for the Yoon panel."""
    # gavel head
    px.fill_rect(x + 20, y + 6, 74, 18, INK)
    px.fill_rect(x + 20, y + 6, 74, 5, (70, 64, 54))
    # handle
    px.line(x + 57, y + 24, x + 96, y + 52, INK)
    px.line(x + 58, y + 24, x + 97, y + 52, INK)
    px.line(x + 56, y + 24, x + 95, y + 52, INK)
    # sound block
    px.fill_rect(x + 84, y + 48, 64, 10, (70, 64, 54))
    px.fill_rect(x + 84, y + 48, 64, 3, INK)
    # "23" badge
    px.disc(x + w - 34, y + 22, 26, RED)
    draw_text(px, x + w - 48, y + 12, "23", 3, WHITE)


def draw_column(px, x, y, w, h, kicker, headline, dek, art, source):
    px.rect(x, y, w, h, INK, 2)
    px.fill_rect(x + 2, y + 2, w - 4, 26, LIGHT)
    draw_text(px, x + 10, y + 9, kicker, 2, RED)
    ay = y + 34
    art(px, x + 10, ay, w - 20)
    ty = ay + 62
    ty = draw_text_block(px, x + 10, ty, headline, 3, INK, w - 20, line_gap=4)
    ty += 6
    px.hline(x + 10, ty, w - 20, GREY, 1)
    ty += 8
    draw_text_block(px, x + 10, ty, dek, 2, INK, w - 20, line_gap=4)


def draw_ticker(px, y):
    px.fill_rect(24, y, W - 48, 44, INK)
    draw_text(px, 36, y + 5,
              "ALSO: PAPUA UNREST TOLL RISES TO 62  \u00b7  STORM KILLS 3 IN CALIFORNIA",
              2, YELLOW)
    draw_text(px, 36, y + 23,
              "AND MEXICO  \u00b7  PHILIPPINE VP TESTIFIES AT IMPEACHMENT TRIAL",
              2, WHITE)


def draw_footer(px, y):
    draw_text(px, 24, y, "SOURCES: AP, REUTERS, CNN, KCNA, YONHAP, XINHUA",
              2, GREY)
    right = "DRAWN IN CODE  \u00b7  NO PHOTOGRAPHS"
    draw_text(px, W - 24 - text_width(right, 2), y, right, 2, GREY)


def build():
    px = Canvas(W, H, PAPER)
    draw_masthead(px)

    # ---- lead story band
    ly = 186
    px.hline(24, ly, W - 48, INK, 2)
    draw_lead_art(px, 24, ly + 10, 470, 344)
    draw_lead_text(px, 520, ly + 16, 480)

    # ---- three columns
    cy = 576
    ch = 308
    cw = 312
    gap = 16
    x0 = 24
    draw_column(px, x0, cy, cw, ch,
                "CHINA  \u00b7  DIPLOMACY",
                "KIM ENDS FIRST STATE VISIT TO CHINA IN 44 YEARS",
                "Kim crosses back into North Korea at dawn on Friday after "
                "talks with Xi in Beijing and a tour of Tianjin.",
                draw_train, "KCNA VIA AP / REUTERS")
    draw_column(px, x0 + cw + gap, cy, cw, ch,
                "MIDEAST  \u00b7  CONFLICT",
                "SYRIA'S NAVY CHIEF KILLED AT SAUDI BASE",
                "Four Syrian officers dead, seven wounded. Houthis claim a "
                "strike; Riyadh and Damascus call it an accident.",
                draw_missile, "AP / REUTERS / NPR")
    draw_column(px, x0 + 2 * (cw + gap), cy, cw, ch,
                "SOUTH KOREA  \u00b7  COURTS",
                "YOON'S JAIL TERM CUT TO 23 YEARS",
                "Seoul High Court cuts the ex-president's term in the "
                "Pyongyang drone case; 30 years becomes 23 on appeal.",
                draw_gavel, "REUTERS / YONHAP")

    # ---- ticker + footer
    draw_ticker(px, 896)
    draw_footer(px, 952)
    px.hline(24, 974, W - 48, INK, 1)
    note = "THE WORLD IN ONE DAY  \u00b7  FRIDAY 4 DECEMBER 2026"
    draw_text(px, (W - text_width(note, 2)) // 2, 986, note, 2, GREY)
    return px


# ---------------------------------------------------------------- PNG encode
def encode_png(px):
    def chunk(kind, data):
        out = struct.pack('>I', len(data)) + kind + data
        out += struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack('>IIBBBBB', px.w, px.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for yy in range(px.h):
        raw.append(0)  # filter: none
        raw += px.buf[yy * px.w * 3:(yy + 1) * px.w * 3]
    idat = zlib.compress(bytes(raw), 9)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', idat) + chunk(b'IEND', b''))


def main():
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    png = encode_png(build())
    path = os.path.join(out_dir, 'entry.png')
    with open(path, 'wb') as f:
        f.write(png)
    if len(png) > 1048576:
        print(f'entry.png is {len(png)} bytes (max 1048576)', file=sys.stderr)
        return 1
    print(f'wrote {path}: {len(png)} bytes, 1024x1024')
    return 0


if __name__ == '__main__':
    sys.exit(main())
