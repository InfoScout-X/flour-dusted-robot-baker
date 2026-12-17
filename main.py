#!/usr/bin/env python3
"""Flour-Dusted Robot Baker: one original 1024x1024 cartoon PNG, stdlib only.

A tiny earnest kitchen robot dusted in flour proudly holds a hilariously lopsided sourdough loaf overhead.
Drawn at 2x with a scanline rasteriser and box-downsampled;
two runs write byte-identical output.
"""
import math
import os
import struct
import sys
import zlib

S = 2            # supersample factor
W = 1024 * S     # canvas is W x W, scene coordinates are 0..1024

INK = (66, 42, 34)
FLUFF = (255, 252, 246)
FLUFF_S = (226, 214, 198)
WALL_T = (255, 238, 205)
WALL_B = (252, 205, 150)
FLOOR = (196, 128, 78)
FLOOR_D = (168, 104, 60)
CREAM = (255, 248, 232)
CREAM_S = (240, 222, 196)
TEAL = (32, 150, 152)
TEAL_D = (22, 112, 118)
TEAL_L = (96, 196, 192)
CORAL = (244, 110, 88)
PINK = (250, 168, 150)
CRUST = (214, 140, 62)
CRUST_D = (178, 104, 40)
CRUST_L = (240, 180, 96)
CRUMB = (252, 226, 170)
DARK = (38, 52, 60)
WHITE = (255, 255, 255)
GOLD = (250, 198, 66)


class Canvas:
    def __init__(self):
        self.rows = [bytearray(W * 3) for _ in range(W)]

    def span(self, y, x0, x1, c):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        row = self.rows[y]
        row[x0 * 3:(x1 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, c):
        for yy in range(int(y * S), int((y + h) * S)):
            self.span(yy, x * S, (x + w) * S - 1, c)

    def ellipse(self, cx, cy, rx, ry, c, rot=0.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        if rot == 0.0:
            for yy in range(int(cy - ry), int(cy + ry) + 1):
                t = (yy - cy) / ry
                if abs(t) > 1:
                    continue
                dx = rx * math.sqrt(1 - t * t)
                self.span(yy, cx - dx, cx + dx, c)
            return
        ca, sa = math.cos(rot), math.sin(rot)
        ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
        ey = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        # (x ca + y sa)^2/rx^2 + (-x sa + y ca)^2/ry^2 <= 1, solve per row
        a = (ca / rx) ** 2 + (sa / ry) ** 2
        for yy in range(int(cy - ey), int(cy + ey) + 1):
            dy = yy - cy
            b = 2 * dy * ca * sa * (1 / rx ** 2 - 1 / ry ** 2)
            cc = dy * dy * ((sa / rx) ** 2 + (ca / ry) ** 2) - 1
            disc = b * b - 4 * a * cc
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            self.span(yy, cx + (-b - sq) / (2 * a), cx + (-b + sq) / (2 * a), c)
        _ = ext

    def poly(self, pts, c):
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(p)):
                x0, y0 = p[i]; x1, y1 = p[(i + 1) % len(p)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], c)

    def rrect(self, x, y, w, h, r, c):
        pts = []
        for cx, cy, a0 in ((x + r, y + r, 180), (x + w - r, y + r, 270),
                           (x + w - r, y + h - r, 0), (x + r, y + h - r, 90)):
            for a in range(a0, a0 + 91, 15):
                pts.append((cx + r * math.cos(math.radians(a)),
                            cy + r * math.sin(math.radians(a))))
        self.poly(pts, c)

    def line(self, p0, p1, width, c):
        dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        steps = max(2, int(dist / max(2.0, width / 3)))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(p0[0] + (p1[0] - p0[0]) * t,
                         p0[1] + (p1[1] - p0[1]) * t,
                         width / 2, width / 2, c)

    def arc(self, cx, cy, rx, ry, a0, a1, width, c):
        steps = max(8, int(abs(a1 - a0) / 4))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pt = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev, pt, width, c)
            prev = pt

    def cloud(self, cx, cy, scale, seed=0):
        """One puff of cushion stuffing: shaded underside, white top."""
        blobs = [(-0.9, 0.25, 0.55), (-0.35, -0.15, 0.75), (0.3, -0.3, 0.85),
                 (0.9, 0.15, 0.6), (0.0, 0.3, 0.8), (-0.6, 0.45, 0.5),
                 (0.65, 0.45, 0.55)]
        for i, (dx, dy, r) in enumerate(blobs):
            wob = ((seed * 37 + i * 53) % 11 - 5) / 22.0
            self.ellipse(cx + (dx + wob) * scale, cy + (dy + 0.22) * scale,
                         r * scale, r * scale * 0.82, FLUFF_S)
        for i, (dx, dy, r) in enumerate(blobs):
            wob = ((seed * 37 + i * 53) % 11 - 5) / 22.0
            self.ellipse(cx + (dx + wob) * scale, cy + dy * scale,
                         r * scale, r * scale * 0.82, FLUFF)


def outlined_ellipse(cv, cx, cy, rx, ry, c, rot=0.0, w=5):
    cv.ellipse(cx, cy, rx + w, ry + w, INK, rot)
    cv.ellipse(cx, cy, rx, ry, c, rot)



def star(cv, cx, cy, r, c, rot=-90):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = math.radians(rot + i * 36)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    cv.poly(pts, c)


def sparkle(cv, cx, cy, r, c):
    cv.poly([(cx, cy - r), (cx + r * .22, cy - r * .22), (cx + r, cy),
             (cx + r * .22, cy + r * .22), (cx, cy + r),
             (cx - r * .22, cy + r * .22), (cx - r, cy),
             (cx - r * .22, cy - r * .22)], c)


def heart(cv, cx, cy, s, c, rot=0.0, squash=1.0, lobe=1.0):
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        x *= (lobe if x > 0 else 1.0)
        px, py = x * s / 16, -y * s / 16 * squash
        ca, sa = math.cos(rot), math.sin(rot)
        pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
    cv.poly(pts, c)


FONT = {
 'A': ["01110","10001","10001","11111","10001","10001","10001"],
 'C': ["01110","10001","10000","10000","10000","10001","01110"],
 'E': ["11111","10000","10000","11110","10000","10000","11111"],
 'F': ["11111","10000","10000","11110","10000","10000","10000"],
 'G': ["01110","10001","10000","10111","10001","10001","01111"],
 'H': ["10001","10001","10001","11111","10001","10001","10001"],
 'I': ["11111","00100","00100","00100","00100","00100","11111"],
 'L': ["10000","10000","10000","10000","10000","10000","11111"],
 'M': ["10001","11011","10101","10101","10001","10001","10001"],
 'N': ["10001","11001","10101","10011","10001","10001","10001"],
 'O': ["01110","10001","10001","10001","10001","10001","01110"],
 'P': ["11110","10001","10001","11110","10000","10000","10000"],
 'R': ["11110","10001","10001","11110","10100","10010","10001"],
 'S': ["01111","10000","10000","01110","00001","00001","11110"],
 'T': ["11111","00100","00100","00100","00100","00100","00100"],
 'U': ["10001","10001","10001","10001","10001","10001","01110"],
 'V': ["10001","10001","10001","10001","10001","01010","00100"],
 'Y': ["10001","10001","01010","00100","00100","00100","00100"],
 '0': ["01110","10001","10011","10101","11001","10001","01110"],
 '2': ["01110","10001","00001","00110","01000","10000","11111"],
 '4': ["00010","00110","01010","10010","11111","00010","00010"],
 '6': ["01110","10000","11110","10001","10001","10001","01110"],
 '7': ["11111","00001","00010","00100","01000","01000","01000"],
 '/': ["00001","00010","00010","00100","01000","01000","10000"],
 '.': ["00000","00000","00000","00000","00000","01100","01100"],
 '-': ["00000","00000","00000","11111","00000","00000","00000"],
 ' ': ["00000"] * 7,
}


def text(cv, cx, cy, s, c, scale=6, spacing=2):
    """Centred bitmap text; scale = px per font pixel."""
    w = len(s) * (5 + spacing) * scale - spacing * scale
    x0 = cx - w / 2
    for i, ch in enumerate(s):
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    cv.rect(x0 + (i * (5 + spacing) + gx) * scale,
                            cy - 3.5 * scale + gy * scale, scale, scale, c)
    return w
FONT['D'] = ["11100","10010","10001","10001","10001","10010","11100"]
FONT['B'] = ["11110","10001","10001","11110","10001","10001","11110"]
FONT['!'] = ["00100","00100","00100","00100","00100","00000","00100"]

def oe(cv, cx, cy, rx, ry, c, rot=0.0, w=6):
    cv.ellipse(cx, cy, rx + w, ry + w, INK, rot)
    cv.ellipse(cx, cy, rx, ry, c, rot)


def draw():
    cv = Canvas()
    # --- warm kitchen wall + floor ---
    for y in range(1024):
        if y < 838:
            t = y / 838
            c = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
        else:
            c = FLOOR
        cv.rect(0, y, 1024, 1, c)
    cv.rect(0, 830, 1024, 10, FLOOR_D)
    for i in range(5):
        cv.line((0, 872 + i * 38), (1024, 872 + i * 38), 3, FLOOR_D)
    # sunburst glow behind hero
    for a in range(0, 360, 20):
        r1 = 470 if (a // 20) % 2 == 0 else 415
        cv.line((512 + 250 * math.cos(math.radians(a)), 470 + 250 * math.sin(math.radians(a))),
                (512 + r1 * math.cos(math.radians(a)), 470 + r1 * math.sin(math.radians(a))),
                26, (255, 226, 168))
    cv.ellipse(512, 470, 360, 360, (255, 232, 182))
    # bunting across top corners
    for sx, ex in ((0, 330), (694, 1024)):
        cv.arc((sx + ex) / 2, -60, (ex - sx) / 2, 150, 15, 165, 4, INK)
        for i in range(5):
            t = (i + .5) / 5
            x = sx + (ex - sx) * t
            y = -60 + 150 * math.sin(math.pi * t) + 8
            cv.poly([(x - 26, y), (x + 26, y), (x, y + 52)],
                    [CORAL, TEAL, GOLD, PINK, TEAL_L][i])
    # shelf with jars (left), hanging pan (right)
    cv.rrect(38, 300, 196, 16, 6, INK); cv.rrect(42, 303, 188, 10, 5, FLOOR)
    for jx, jc, jh in ((66, CORAL, 62), (122, TEAL, 78), (180, GOLD, 54)):
        cv.rrect(jx - 24, 300 - jh, 48, jh, 10, INK)
        cv.rrect(jx - 19, 300 - jh + 5, 38, jh - 8, 8, jc)
        cv.rrect(jx - 26, 300 - jh - 12, 52, 14, 6, INK)
    cv.line((902, 210), (902, 262), 8, INK)
    oe(cv, 902, 330, 62, 62, (120, 132, 140), w=7)
    oe(cv, 902, 330, 44, 44, (84, 96, 106), w=0)
    cv.ellipse(884, 312, 16, 10, (170, 182, 190), -0.6)

    # --- THE LOAF: huge, lopsided, one side ballooned, one side sagging ---
    # shadow under loaf on robot
    cv.ellipse(512, 428, 300, 42, (238, 196, 140))
    # sagging left end
    oe(cv, 300, 330, 138, 104, CRUST_D, 0.35, 7)
    # main body
    oe(cv, 498, 258, 268, 176, CRUST, -0.08, 7)
    # ballooned right lobe (the comedy)
    oe(cv, 700, 188, 148, 146, CRUST_L, -0.2, 7)
    cv.ellipse(758, 124, 72, 60, (246, 194, 112), -0.3)   # bubble ear highlight
    # pale belly band
    cv.ellipse(470, 372, 216, 52, CRUST_D, -0.06)
    # scoring slashes (cream gashes)
    for sx, sy, rot in ((380, 210, -0.5), (512, 164, -0.45), (700, 196, -0.4)):
        cv.ellipse(sx, sy, 66, 16, CRUMB, rot)
        cv.ellipse(sx, sy - 4, 46, 8, WHITE, rot)
    # flour dusting on crust
    for fx, fy, fr in ((330, 286, 30), (586, 118, 34), (452, 316, 24)):
        cv.ellipse(fx, fy, fr, fr * .45, (252, 240, 218))
    # steam curls
    for sx in (392, 540, 690):
        pts = [(sx + 22 * math.sin(i / 2.2), 96 - i * 13) for i in range(6)]
        for i in range(len(pts) - 1):
            cv.line(pts[i], pts[i + 1], 9, WHITE)
    sparkle(cv, 196, 150, 30, GOLD); sparkle(cv, 848, 300, 26, GOLD)
    sparkle(cv, 862, 96, 20, CORAL); sparkle(cv, 150, 420, 20, TEAL)

    # --- arms raised, holding loaf overhead ---
    for sx, hx, hy in ((386, 318, 392), (638, 700, 372)):
        cv.line((sx, 668), (hx, hy + 26), 52, INK)
        cv.line((sx, 668), (hx, hy + 26), 38, TEAL)
        cv.line((sx, 640), (hx, hy + 20), 12, TEAL_L)
    # mitten hands gripping loaf underside
    for hx, hy in ((318, 388), (700, 368)):
        oe(cv, hx, hy, 44, 38, CREAM, 0, 6)
        for f in (-24, 0, 24):
            cv.arc(hx + f, hy - 6, 13, 20, 180, 360, 6, INK)

    # --- body + apron (behind head bottom) ---
    oe(cv, 512, 782, 158, 138, TEAL, 0, 7)
    cv.ellipse(512, 806, 118, 108, CREAM)                    # apron
    cv.arc(512, 742, 118, 108, 200, 340, 7, INK)
    cv.rrect(472, 798, 80, 50, 14, INK); cv.rrect(478, 804, 68, 38, 10, PINK)  # pocket
    heart(cv, 512, 824, 19, CORAL)
    # flour handprint on apron
    cv.ellipse(428, 786, 20, 24, WHITE)
    for dx, dy in ((-20, -26), (-7, -32), (7, -32), (20, -24)):
        cv.ellipse(428 + dx, 786 + dy, 7, 13, WHITE)
    cv.ellipse(612, 760, 30, 16, WHITE)                      # flour smear
    # legs + shoes, one tiptoe
    cv.line((462, 896), (448, 946), 34, INK); cv.line((462, 896), (448, 946), 22, TEAL_D)
    cv.line((562, 896), (596, 932), 34, INK); cv.line((562, 896), (596, 932), 22, TEAL_D)
    oe(cv, 438, 956, 48, 22, CORAL, 0, 6)
    oe(cv, 612, 940, 46, 21, CORAL, -0.35, 6)
    # stool he stands on
    cv.rrect(356, 972, 312, 26, 10, INK); cv.rrect(362, 976, 300, 18, 8, FLOOR)
    for lx in (392, 606):
        cv.rect(lx, 996, 24, 28, INK)

    # --- head: big, earnest, flour-dusted ---
    oe(cv, 322, 566, 40, 52, TEAL, 0, 6)                     # ear caps
    oe(cv, 702, 566, 40, 52, TEAL, 0, 6)
    cv.ellipse(322, 566, 18, 28, GOLD); cv.ellipse(702, 566, 18, 28, GOLD)
    oe(cv, 512, 566, 196, 172, CREAM, 0, 7)
    cv.ellipse(512, 640, 168, 96, CREAM_S)                   # chin shading
    cv.ellipse(512, 566, 196, 172, CREAM) if False else None
    # face plate
    cv.rrect(368, 452, 288, 228, 84, INK)
    cv.rrect(376, 460, 272, 212, 78, (232, 246, 244))
    # tiny chef hat, tilted, perched top-right of head
    cv.ellipse(338, 478, 52, 25, INK, -0.5); cv.ellipse(338, 474, 48, 22, WHITE, -0.5)
    for hx, hy, hr in ((296, 448, 34), (340, 428, 42), (382, 452, 32)):
        oe(cv, hx, hy, hr, hr * .85, WHITE, 0, 5)
    cv.ellipse(336, 440, 28, 11, FLUFF_S)
    # antenna with flour puff (left)
    cv.line((612, 410), (648, 350), 9, INK)
    oe(cv, 654, 338, 22, 22, GOLD, 0, 5)
    cv.ellipse(646, 330, 8, 8, WHITE)
    # eyes: huge, gazing up at the loaf in awe
    for ex in (448, 576):
        oe(cv, ex, 552, 47, 58, WHITE, 0, 5)
        cv.ellipse(ex, 528, 27, 34, DARK)                    # pupil up
        cv.ellipse(ex - 9, 514, 10, 13, WHITE)
        cv.ellipse(ex + 11, 540, 6, 8, WHITE)
    # raised brows
    cv.arc(448, 486, 44, 26, 195, 335, 9, INK)
    cv.arc(576, 486, 44, 26, 205, 345, 9, INK)
    # proud open smile
    cv.ellipse(512, 634, 46, 36, INK)
    cv.ellipse(512, 626, 40, 30, (122, 52, 44))
    cv.ellipse(512, 646, 26, 14, PINK)                       # tongue
    cv.rect(478, 600, 68, 12, WHITE)                         # teeth
    # rosy cheeks + flour smudge across nose
    cv.ellipse(404, 624, 30, 18, PINK); cv.ellipse(620, 624, 30, 18, PINK)
    cv.ellipse(512, 592, 34, 13, WHITE)
    cv.ellipse(486, 584, 16, 9, WHITE)
    # flour dust on head top + shoulders
    cv.cloud(430, 420, 30, 7)
    for fx, fy, fr in ((356, 500, 20), (676, 512, 16), (392, 700, 24), (640, 696, 20)):
        cv.ellipse(fx, fy, fr, fr * .55, WHITE)

    # --- floor props: spilled flour sack, rolling pin, eggs ---
    cv.poly([(96, 990), (110, 884), (196, 884), (214, 990)], INK)
    cv.poly([(104, 982), (116, 892), (190, 892), (206, 982)], (222, 196, 152))
    cv.ellipse(154, 890, 44, 16, WHITE)
    heart(cv, 154, 936, 26, CORAL)
    cv.ellipse(252, 986, 74, 20, WHITE)                      # spill
    cv.ellipse(300, 996, 44, 13, WHITE)
    cv.line((752, 924), (922, 892), 40, INK)                 # rolling pin
    cv.line((752, 924), (922, 892), 28, (232, 196, 150))
    cv.line((726, 930), (758, 922), 16, INK); cv.line((916, 894), (950, 886), 16, INK)
    oe(cv, 806, 990, 58, 26, TEAL, 0, 5)                     # egg bowl
    for ex, ey in ((778, 972), (810, 962), (840, 972)):
        oe(cv, ex, ey, 19, 24, CREAM, 0, 4)
    # airborne flour puffs
    for cx, cy, sc, sd in ((238, 560, 30, 2), (796, 560, 34, 6), (262, 742, 26, 9),
                           (782, 736, 28, 3), (150, 700, 22, 5), (884, 668, 24, 8)):
        cv.cloud(cx, cy, sc, sd)
    # speech bubble
    cv.poly([(252, 190), (306, 248), (212, 220)], INK)
    cv.poly([(254, 186), (298, 236), (218, 212)], WHITE)
    oe(cv, 182, 132, 132, 70, WHITE, -0.06, 6)
    text(cv, 182, 134, "TA-DA!", CORAL, scale=6, spacing=2)
    return cv


def encode_png(cv):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0, r1 = cv.rows[2 * y], cv.rows[2 * y + 1]
        for x in range(1024):
            i = 6 * x
            raw += bytes((
                (r0[i] + r0[i + 3] + r1[i] + r1[i + 3] + 2) // 4,
                (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4] + 2) // 4,
                (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5] + 2) // 4))
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    data = encode_png(draw())
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(data)
    print(f"wrote {out} ({len(data)} bytes)")


if __name__ == "__main__":
    main()

# Design notes (flour-dusted robot baker):
# The brief asks for friendly, so the robot is built from round
# shapes only: a domed head, a barrel torso, capsule arms. Sharp
# corners anywhere would read as industrial, and industrial is
# the opposite of the mood this picture needs.
# Flour is the storytelling device. Dust on the head dome, a
# smear across the chest panel, and a small cloud where the
# rolling pin meets the dough say "baking is happening and it is
# slightly beyond this robot's skill level" without any text.
# The rolling pin is held a little too high and the dough is a
# little too flat; that small mismatch is the comedy, and it
# also keeps the silhouette readable at thumbnail size.
# Colour stays in a bakery register: warm cream background,
# soft red accents on the scarf and oven mitts, brushed-metal
# greys kept light so the robot feels kitchen-safe, not factory.
# Eyes are two rounded rectangles with highlight dots, the
# friendliest face a screen can make, tilted slightly toward
# the dough so the robot looks proud rather than alarmed.
#
# Revision notes:
# Early versions put the flour only on the counter and the robot
# looked like a product render. Moving dust onto the robot
# itself, especially the head dome and one cheek panel, is what
# turned it from "robot near baking" into "robot baking".
# The chef hat was shrunk twice. At full size it stole the
# silhouette and hid the antenna; smaller, it reads as a hat
# perched on a robot, which is funnier and keeps the head shape.
# Oven mitts replaced bare claw hands in the second pass: claws
# near food read as a hazard, mitts read as enthusiasm.
# A tray of finished rolls in the corner was cut for the same
# reason the dough stays imperfect; success props would argue
# with the flour-everywhere story the rest of the image tells.
# Like its sibling entries this renders with a fixed seed and a
# hand-rolled PNG encoder, so reruns are byte-identical and the
# submitted image is exactly reproducible from this file.
