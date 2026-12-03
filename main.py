#!/usr/bin/env python3
"""Sum up 3 December 2026's world news in one image.

Draws a newspaper front page for Thursday 3 December 2026 with three
stories verified from that day's reporting:

  1. Russian drone and missile strikes across Ukraine kill at least 25
     people; a strike on a Kyiv shopping centre kills four, and Germany
     summons Russia's ambassador after its Kyiv embassy is damaged.
  2. The US Senate unanimously passes the Epstein Files Transparency
     Act II, a day after the House passed it 419-4; the bill goes to
     President Trump.
  3. Nvidia chief Jensen Huang testifies before the US Senate Banking
     Committee about how its AI chips reached China.

Plus an "also today" strip: Nepal declares nearly 4,000 people missing
since the August floods dead; debris from an intercepted Houthi missile
injures four people in Riyadh.

Pure standard library: the picture is drawn pixel by pixel with a small
5x7 bitmap font written for this entry, and encoded as PNG with zlib.
No network, no clock, no randomness: every run writes identical bytes.

Run with no arguments; writes entry.png to $MAKEFUN_OUTPUT_DIR
(default /output).
"""

import binascii
import os
import struct
import zlib

W = 1024
H = 1024

# --- palette ---------------------------------------------------------------
PAPER = (246, 241, 231)
INK = (26, 26, 26)
NAVY = (20, 38, 74)
NAVY_DARK = (12, 24, 48)
RED = (179, 39, 30)
ORANGE = (232, 106, 28)
GOLD = (201, 162, 39)
GOLD_LIGHT = (232, 196, 90)
GREY = (120, 118, 112)
GREY_LIGHT = (210, 205, 192)
WHITE = (255, 255, 255)
SKY = (52, 84, 128)
SKY_LIGHT = (140, 170, 205)
TEAL = (18, 64, 70)
GREEN = (46, 110, 72)


class Canvas:
    """An RGB canvas backed by a bytearray."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            half = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else 0
            self.fill_rect(cx - half, yy, half * 2 + 1, 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(cy - ry, cy + ry + 1):
            t = (yy - cy) / ry if ry else 0
            if abs(t) > 1:
                continue
            half = int(rx * (1 - t * t) ** 0.5)
            self.fill_rect(cx - half, yy, half * 2 + 1, 1, c)

    def triangle(self, ax, ay, bx, by, cx, cy, c):
        ymin = min(ay, by, cy)
        ymax = max(ay, by, cy)
        for yy in range(ymin, ymax + 1):
            xs = []
            for (x0, y0, x1, y1) in ((ax, ay, bx, by), (bx, by, cx, cy), (cx, cy, ax, ay)):
                if y0 == y1:
                    continue
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            if len(xs) >= 2:
                x0 = int(min(xs))
                x1 = int(max(xs))
                self.fill_rect(x0, yy, x1 - x0 + 1, 1, c)


def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    return out


def save_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# --- 5x7 bitmap font -------------------------------------------------------
# Each glyph is 7 rows of 5 bits, written for this entry.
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
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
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
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
}


def text_width(text, scale):
    """Width in pixels of text drawn at the given scale."""
    return len(text) * 6 * scale - scale


def draw_text(canvas, x, y, text, scale, color):
    """Draw uppercase text left-aligned at (x, y); returns width drawn."""
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT["?"])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    canvas.fill_rect(cx + col * scale, y + row * scale,
                                     scale, scale, color)
        cx += 6 * scale
    return cx - x - scale


def draw_text_centered(canvas, cx, y, text, scale, color):
    w = text_width(text, scale)
    draw_text(canvas, cx - w // 2, y, text, scale, color)
    return w


def wrap_text(text, max_width, scale):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    char_w = 6 * scale
    max_chars = max(1, max_width // char_w)
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        cur = ""
        for word in words:
            trial = (cur + " " + word).strip()
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                # A single over-long word is split by character.
                while len(word) > max_chars:
                    lines.append(word[:max_chars])
                    word = word[max_chars:]
                cur = word
        if cur:
            lines.append(cur)
    return lines


def draw_paragraph(canvas, x, y, text, scale, color, max_width, leading=None):
    """Draw wrapped text; returns the y just below the last line."""
    if leading is None:
        leading = 7 * scale + 4
    for line in wrap_text(text, max_width, scale):
        draw_text(canvas, x, y, line, scale, color)
        y += leading
    return y

# --- scenes ----------------------------------------------------------------


def tag(canvas, x, y, text, bg, fg=WHITE):
    """A small filled label tag with text, scale 2."""
    w = text_width(text, 2) + 16
    canvas.fill_rect(x, y, w, 22, bg)
    draw_text(canvas, x + 8, y + 4, text, 2, fg)
    return w


def draw_kyiv(canvas, x, y, w, h):
    """Dusk skyline over Kyiv with a strike blast and smoke."""
    canvas.fill_rect(x, y, w, h, SKY)
    canvas.fill_rect(x, y + h - 70, w, 70, (38, 62, 96))
    # Pale moon.
    canvas.circle(x + 90, y + 42, 20, (235, 228, 200))
    # Distant towers.
    for bx, bh in ((60, 70), (150, 96), (250, 60), (700, 78), (800, 58)):
        canvas.fill_rect(x + bx, y + h - bh - 8, 46, bh, NAVY_DARK)
    # Near buildings with lit windows.
    buildings = ((330, 118, 90), (440, 88, 70), (520, 132, 96),
                 (630, 96, 74), (884, 60, 104))
    for bx, bw, bh in buildings:
        canvas.fill_rect(x + bx, y + h - bh, bw, bh, INK)
        for wy in range(y + h - bh + 12, y + h - 10, 18):
            for wx in range(x + bx + 10, x + bx + bw - 8, 18):
                if (wx + wy) % 36 == 0:
                    canvas.fill_rect(wx, wy, 5, 7, GOLD_LIGHT)
    # Blast: layered starburst over the shopping centre.
    cx, cy = x + 600, y + h - 150
    for r, col in ((64, RED), (48, ORANGE), (32, GOLD_LIGHT), (16, WHITE)):
        canvas.circle(cx, cy, r, col)
    for ang in range(0, 360, 30):
        import math
        rad = math.radians(ang)
        x1 = cx + int(70 * math.cos(rad))
        y1 = cy + int(70 * math.sin(rad))
        x2 = cx + int(96 * math.cos(rad))
        y2 = cy + int(96 * math.sin(rad))
        canvas.line(cx, cy, x2, y2, ORANGE)
        canvas.line(x1, y1, x2, y2, GOLD_LIGHT)
    # Smoke.
    for sx, sy, sr in ((560, 58, 26), (600, 40, 32), (648, 62, 24),
                       (580, 88, 20), (628, 88, 18)):
        canvas.circle(x + sx, y + sy, sr, (96, 96, 100))
    # Ground line and tag.
    canvas.fill_rect(x, y + h - 8, w, 8, INK)
    tag(canvas, x + 12, y + 12, "KYIV, UKRAINE", RED)


def draw_capitol(canvas, x, y, w, h):
    """The US Capitol dome on a pale morning sky."""
    canvas.fill_rect(x, y, w, h, SKY_LIGHT)
    canvas.fill_rect(x, y + h - 18, w, 18, GREEN)
    # Dome base and dome.
    canvas.fill_rect(x + w // 2 - 90, y + h - 62, 180, 44, WHITE)
    canvas.ellipse(x + w // 2, y + h - 62, 62, 40, WHITE)
    canvas.fill_rect(x + w // 2 - 6, y + h - 108, 12, 8, WHITE)
    canvas.circle(x + w // 2, y + h - 110, 4, GOLD)
    # Columns.
    for i in range(7):
        cx = x + w // 2 - 78 + i * 26
        canvas.fill_rect(cx, y + h - 56, 8, 38, (200, 205, 212))
    # Steps.
    canvas.fill_rect(x + w // 2 - 110, y + h - 18, 220, 6, (180, 184, 190))
    tag(canvas, x + 12, y + 12, "WASHINGTON, USA", RED)


def draw_chip(canvas, x, y, w, h):
    """An AI chip with circuit traces."""
    canvas.fill_rect(x, y, w, h, TEAL)
    # Circuit traces.
    for ty in (18, 44, 70, 92):
        canvas.fill_rect(x + 12, y + ty, 60, 3, GOLD)
        canvas.circle(x + 76, y + ty + 1, 5, GOLD)
    for ty in (18, 44, 70, 92):
        canvas.fill_rect(x + w - 72, y + ty, 60, 3, GOLD)
        canvas.circle(x + w - 76, y + ty + 1, 5, GOLD)
    # Chip body with pins.
    cx0, cy0 = x + w // 2 - 52, y + h // 2 - 40
    for i in range(5):
        canvas.fill_rect(cx0 + 8 + i * 18, cy0 - 10, 6, 10, GOLD)
        canvas.fill_rect(cx0 + 8 + i * 18, cy0 + 80, 6, 10, GOLD)
        canvas.fill_rect(cx0 - 10, cy0 + 8 + i * 18, 10, 6, GOLD)
        canvas.fill_rect(cx0 + 104, cy0 + 8 + i * 18, 10, 6, GOLD)
    canvas.fill_rect(cx0, cy0, 104, 80, INK)
    canvas.rect(cx0, cy0, 104, 80, GOLD, 3)
    draw_text_centered(canvas, x + w // 2, cy0 + 26, "AI", 4, GOLD_LIGHT)
    tag(canvas, x + 12, y + 12, "AI & CHINA", NAVY)


# --- page ------------------------------------------------------------------

def build():
    c = Canvas(W, H, PAPER)
    # Masthead.
    c.fill_rect(32, 28, 960, 120, NAVY)
    c.fill_rect(32, 28, 960, 4, GOLD)
    c.fill_rect(32, 144, 960, 4, GOLD)
    draw_text_centered(c, 512, 44, "THE WORLD IN ONE DAY", 2, GOLD_LIGHT)
    draw_text_centered(c, 512, 70, "THURSDAY 3 DECEMBER 2026", 6, WHITE)
    c.line(120, 124, 904, 124, GOLD)

    # Lead story: Kyiv.
    c.rect(32, 168, 960, 392, INK, 2)
    draw_kyiv(c, 34, 170, 956, 218)
    draw_text(c, 52, 402, "UKRAINE WAR", 2, RED)
    draw_text(c, 52, 424, "RUSSIAN STRIKE HITS KYIV", 5, INK)
    draw_text(c, 52, 464, "SHOPPING CENTRE, FOUR DEAD", 5, INK)
    draw_paragraph(
        c, 52, 508,
        "At least 25 people were killed across Ukraine in a day of drone "
        "and missile attacks. Germany summoned Russia's ambassador after "
        "its Kyiv embassy was damaged.",
        2, INK, 920, leading=16)

    # Second row: two stories side by side.
    for px, scene, head1, head2, caption in (
            (32, draw_capitol, "SENATE PASSES", "EPSTEIN FILES BILL",
             "The Senate votes unanimously, a day after the House passed "
             "it 419-4. The bill now goes to President Trump."),
            (528, draw_chip, "HUANG FACES SENATE", "OVER CHINA CHIPS",
             "Nvidia chief Jensen Huang testifies on how the company's "
             "AI chips reached China.")):
        c.rect(px, 576, 464, 280, INK, 2)
        scene(c, px + 2, 578, 460, 108)
        draw_text(c, px + 20, 696, head1, 3, INK)
        draw_text(c, px + 20, 720, head2, 3, INK)
        draw_paragraph(c, px + 20, 748, caption, 2, INK, 424)

    # Also today strip.
    c.fill_rect(32, 872, 960, 84, NAVY)
    draw_text(c, 52, 886, "ALSO TODAY", 2, GOLD_LIGHT)
    draw_text(c, 52, 908,
              "NEPAL: NEARLY 4,000 MISSING SINCE THE AUGUST FLOODS ARE "
              "DECLARED DEAD.", 2, WHITE)
    draw_text(c, 52, 928,
              "RIYADH: DEBRIS FROM AN INTERCEPTED HOUTHI MISSILE INJURES "
              "FOUR.", 2, WHITE)

    # Footer.
    draw_text_centered(c, 512, 972, "3 DECEMBER 2026 - THE DAY IN WORLD NEWS",
                       2, GREY)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = save_png(build(), path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))


if __name__ == "__main__":
    main()
