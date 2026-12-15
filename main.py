#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded sofa cushion, zero confessions.

Pure-stdlib deterministic renderer. Writes one 1024x1024 PNG to
/output/entry.png (override with the ENTRY_OUT environment variable).
"""
import math
import os
import random
import struct
import zlib

W = H = 1024

# Palette: warm cream room, teal sofa, golden dog, white fluff.
CREAM = (250, 238, 214)
WALL = (246, 226, 188)
FLOOR = (176, 118, 74)
FLOOR_D = (150, 96, 58)
RUG = (178, 62, 58)
RUG_D = (146, 44, 44)
TEAL = (24, 128, 134)
TEAL_D = (16, 96, 104)
TEAL_L = (52, 160, 164)
GOLD = (232, 168, 76)
GOLD_D = (198, 128, 48)
GOLD_L = (250, 206, 128)
MUZZLE = (252, 230, 188)
INK = (52, 36, 28)
WHITE = (255, 253, 248)
FLUFF_SH = (216, 222, 226)
PINK = (240, 140, 140)
RED = (198, 52, 48)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x0, y0, x1, y1, c):
        x0, x1 = max(0, int(x0)), min(self.w, int(x1))
        y0, y1 = max(0, int(y0)), min(self.h, int(y1))
        row = bytes(c) * max(0, x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, c, outline=None, ow=6):
        if outline:
            self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.rect(cx - dx, y, cx + dx, y + 1, c)

    def circle(self, cx, cy, r, c, outline=None, ow=6):
        self.ellipse(cx, cy, r, r, c, outline, ow)

    def rrect(self, x0, y0, x1, y1, r, c, outline=None, ow=6):
        if outline:
            self.rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, outline)
        self.rect(x0 + r, y0, x1 - r, y1, c)
        self.rect(x0, y0 + r, x1, y1 - r, c)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, c)

    def line(self, x0, y0, x1, y1, c, w=6):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
        r = w / 2
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, c)

    def poly(self, pts, c, outline=None, ow=6):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(xs[i], y, xs[i + 1], y + 1, c)
        if outline:
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                self.line(x0, y0, x1, y1, outline, ow)

    def fluff(self, cx, cy, s, rng):
        """A puffy tuft of cushion stuffing: grey-shadowed white blobs."""
        blobs = [(0, 0, 1.0), (-0.8, 0.25, 0.7), (0.8, 0.25, 0.72),
                 (-0.4, -0.45, 0.66), (0.45, -0.42, 0.62)]
        for dx, dy, k in blobs:
            self.circle(cx + dx * s, cy + dy * s + 4, s * k, FLUFF_SH)
        for dx, dy, k in blobs:
            self.circle(cx + dx * s, cy + dy * s, s * k, WHITE)
        self.circle(cx - s * 0.3, cy - s * 0.35, s * 0.22, WHITE)

    def save_png(self, path):
        raw = b"".join(b"\x00" + bytes(self.px[y * self.w * 3:(y + 1) * self.w * 3])
                       for y in range(self.h))

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw, 9))
               + chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)
        return len(png)


# Tiny 5x7 bitmap font, just the letters the gag needs.
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "?": "01110 10001 00001 00110 00100 00000 00100",
    ".": "00000 00000 00000 00000 00000 01100 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text(cv, s, cx, y, scale, c):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        rows = FONT[ch].split()
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    cv.rect(x + rx * scale, y + ry * scale,
                            x + (rx + 1) * scale, y + (ry + 1) * scale, c)
        x += 6 * scale
    return w


def draw():
    rng = random.Random(417)  # the 4:17 alibi: fully deterministic
    cv = Canvas(W, H, WALL)

    # Room: floor, rug, a crooked picture that also saw nothing.
    cv.rect(0, 760, W, H, FLOOR)
    for i in range(6):
        cv.rect(0, 760 + i * 46, W, 764 + i * 46, FLOOR_D)
    cv.ellipse(512, 905, 470, 105, RUG, outline=RUG_D, ow=8)
    cv.ellipse(512, 905, 380, 76, RUG_D)
    cv.ellipse(512, 905, 300, 54, RUG)
    cv.poly([(96, 108), (300, 88), (312, 268), (108, 290)], WHITE, outline=INK, ow=7)
    cv.poly([(126, 132), (276, 116), (284, 244), (134, 262)], TEAL_L)
    cv.circle(205, 168, 26, GOLD_L)                      # sun in the painting
    cv.poly([(126, 262), (196, 196), (244, 238), (284, 204), (284, 244), (134, 262)], TEAL_D)

    # Sofa: teal back, arms, two surviving cushions.
    cv.rrect(118, 356, 906, 712, 56, TEAL, outline=INK, ow=8)
    for x in (300, 512, 724):                            # button tufts
        for y in (430, 520):
            cv.circle(x, y, 9, TEAL_D)
    cv.rrect(92, 500, 232, 786, 48, TEAL_D, outline=INK, ow=8)    # left arm
    cv.rrect(792, 500, 932, 786, 48, TEAL_D, outline=INK, ow=8)   # right arm
    cv.rrect(150, 640, 398, 780, 34, TEAL_L, outline=INK, ow=7)   # intact cushion L
    cv.rrect(626, 640, 874, 780, 34, TEAL_L, outline=INK, ow=7)   # intact cushion R
    cv.rect(150, 768, 874, 800, TEAL_D)
    for x in (190, 820):
        cv.rect(x, 800, x + 26, 852, INK)                # sofa feet

    # The crime scene: burst centre cushion, torn flaps, sprung springs.
    cv.poly([(392, 776), (420, 600), (512, 668), (604, 600), (632, 776)],
            CREAM, outline=INK, ow=7)
    flaps = [[(404, 784), (292, 628), (442, 632)], [(620, 784), (736, 620), (586, 632)],
             [(428, 648), (356, 496), (492, 584)], [(598, 648), (674, 490), (536, 584)],
             [(392, 720), (268, 724), (404, 640)], [(632, 720), (758, 718), (622, 640)]]
    for f in flaps:
        cv.poly(f, TEAL, outline=INK, ow=7)
        cv.poly([f[0], f[1], ((f[0][0] + f[2][0]) / 2, (f[0][1] + f[2][1]) / 2)], CREAM)
    for sx, sy in ((356, 612), (668, 606)):              # escaped springs
        pts = [(sx + (26 if i % 2 else -26), sy - i * 17) for i in range(6)]
        for a, b in zip(pts, pts[1:]):
            cv.line(a[0], a[1], b[0], b[1], INK, 7)
    # Red burst stitching along the torn seam.
    for i in range(9):
        x = 408 + i * 26
        cv.line(x, 742 - (i % 2) * 14, x + 14, 728 + (i % 2) * 14, RED, 6)

    # Fluff drift the dog is enthroned in, plus strays across the room.
    for cx, cy, s in [(330, 742, 62), (700, 740, 64), (512, 800, 78), (238, 806, 48),
                      (792, 808, 50), (420, 826, 56), (612, 828, 56), (168, 716, 34),
                      (862, 712, 36), (512, 742, 66)]:
        cv.fluff(cx, cy, s, rng)
    for _ in range(46):
        x, y = rng.uniform(60, 964), rng.uniform(300, 940)
        if 380 < x < 650 and 250 < y < 760:
            continue                                     # keep the dog readable
        cv.fluff(x, y, rng.uniform(9, 24), rng)

    # Tail thumping out the side, wagging with total innocence.
    cv.ellipse(700, 736, 96, 34, GOLD, outline=INK, ow=7)
    cv.ellipse(768, 722, 40, 26, GOLD_L)

    # The accused: sitting proud and upright in the middle of it all.
    cv.ellipse(512, 648, 138, 158, GOLD, outline=INK, ow=8)       # body
    cv.ellipse(512, 682, 88, 112, MUZZLE)                          # cream chest
    for i in range(5):                                             # chest feathering
        cv.line(462 + i * 25, 640, 452 + i * 25, 724, GOLD_L, 9)
    cv.rrect(430, 668, 486, 806, 26, GOLD, outline=INK, ow=7)      # front leg L
    cv.ellipse(458, 812, 44, 26, GOLD_L, outline=INK, ow=6)        # paw on the evidence
    for dx in (-22, 0, 22):
        cv.line(458 + dx, 796, 458 + dx, 818, INK, 5)
    # Raised right paw: the universal sign for "talk to the paw".
    cv.line(596, 640, 668, 520, GOLD, 52)
    cv.line(596, 640, 668, 520, INK, 58)
    cv.line(596, 640, 668, 520, GOLD, 46)
    cv.ellipse(678, 492, 46, 54, GOLD_L, outline=INK, ow=7)
    for dx in (-26, 0, 26):                                        # toe beans
        cv.circle(678 + dx, 458, 11, PINK, outline=INK, ow=4)
    cv.ellipse(678, 500, 20, 16, PINK, outline=INK, ow=4)
    cv.fluff(648, 560, 20, rng)                                    # fluff stuck to the paw

    # Head: floppy ears, side-eye, one brow up, smug little smile.
    cv.ellipse(392, 392, 58, 118, GOLD_D, outline=INK, ow=8)       # ear L
    cv.ellipse(632, 392, 58, 118, GOLD_D, outline=INK, ow=8)       # ear R
    cv.ellipse(398, 412, 30, 82, GOLD)
    cv.ellipse(626, 412, 30, 82, GOLD)
    cv.ellipse(512, 398, 142, 128, GOLD, outline=INK, ow=8)        # head
    cv.ellipse(512, 452, 84, 62, MUZZLE, outline=INK, ow=6)        # muzzle
    cv.ellipse(512, 424, 34, 24, INK)                              # nose
    cv.ellipse(500, 416, 11, 7, WHITE)
    cv.line(512, 446, 512, 472, INK, 6)
    cv.line(512, 474, 472, 484, INK, 7)                            # flat unimpressed mouth
    cv.line(512, 474, 548, 478, INK, 7)
    cv.line(548, 478, 566, 464, INK, 7)                            # one corner curls: smirk
    cv.circle(566, 464, 7, INK)
    for ex in (448, 576):                                          # half-lidded side-eye
        cv.ellipse(ex, 368, 27, 24, WHITE, outline=INK, ow=6)
        cv.circle(ex + 13, 372, 11, INK)                           # pupils slid sideways
        cv.circle(ex + 17, 368, 4, WHITE)
        cv.line(ex - 28, 356, ex + 28, 350, GOLD, 14)              # heavy lid
        cv.line(ex - 28, 356, ex + 28, 350, INK, 6)
    cv.line(420, 322, 476, 312, INK, 10)                           # calm brow
    cv.line(548, 306, 606, 322, INK, 10)                           # raised brow
    for dx in (-40, 0, 40):                                        # forehead tuft lines
        cv.line(512 + dx, 282, 512 + dx - 8, 252, GOLD_D, 8)
    cv.fluff(512, 258, 34, rng)                                    # fluff crown (the tell)
    cv.fluff(560, 430, 17, rng)                                    # fluff on the nose
    cv.fluff(402, 300, 20, rng)                                    # fluff on one ear
    # Head-shake denial arcs: he is shaking his head "no" at the evidence.
    for r in (168, 196):
        for a_deg in range(196, 252, 4):
            a = math.radians(a_deg)
            cv.circle(512 + r * math.cos(a), 398 + r * math.sin(a), 5, INK)
        for a_deg in range(288, 344, 4):
            a = math.radians(a_deg)
            cv.circle(512 + r * math.cos(a), 398 + r * math.sin(a), 5, INK)
    # Red collar with a tag that reads as pure confidence.
    cv.line(430, 516, 594, 516, RED, 26)
    cv.line(430, 516, 594, 516, INK, 4)
    cv.circle(512, 548, 22, GOLD_L, outline=INK, ow=6)
    text(cv, "?", 512, 534, 4, INK)

    # Speech bubble: the entire defence, in two words.
    cv.poly([(648, 236), (596, 330), (712, 262)], WHITE, outline=INK, ow=7)
    cv.rrect(636, 84, 966, 252, 44, WHITE, outline=INK, ow=8)
    text(cv, "WHAT", 801, 104, 11, INK)
    text(cv, "CUSHION?", 801, 196, 6, INK)

    # Caption banner: the official statement.
    cv.rect(0, 946, W, H, INK)
    text(cv, "IT WAS LIKE THAT WHEN I SAT DOWN.", 512, 968, 5, WHITE)
    return cv


def main():
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    size = draw().save_png(out)
    print(f"wrote {out}: 1024x1024 PNG, {size} bytes")


if __name__ == "__main__":
    main()
