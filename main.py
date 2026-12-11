#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A single 1024x1024 PNG drawn with a small pure-Python rasteriser.
Standard library only: the PNG container is written by hand with
zlib (IDAT) and struct (chunk headers), so no Pillow is needed.

Scene: inside a dark blue fridge at night, the leftovers are holding
a secret meeting around a tiny table under the warm fridge light.
A milk carton stands guard with a flashlight, and the cake -- halo
and all -- is pretending it has never been touched.  A wall clock
reads three o'clock, so the joke needs no words at all.
"""

import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024


# --------------------------------------------------------------------------
# Canvas: a flat RGB bytearray plus a handful of drawing primitives.
# --------------------------------------------------------------------------

class Canvas:
    def __init__(self, width=W, height=H, colour=(7, 18, 38)):
        self.w = width
        self.h = height
        self.px = bytearray(colour * (width * height))

    # -- low level ---------------------------------------------------------
    def blend(self, x, y, colour, alpha=255):
        """Blend one pixel.  alpha 255 is opaque, 0 is invisible."""
        if 0 <= x < self.w and 0 <= y < self.h and alpha > 0:
            i = (y * self.w + x) * 3
            if alpha >= 255:
                self.px[i:i + 3] = bytes(colour)
            else:
                a = alpha / 255.0
                b = 1.0 - a
                self.px[i] = int(colour[0] * a + self.px[i] * b)
                self.px[i + 1] = int(colour[1] * a + self.px[i + 1] * b)
                self.px[i + 2] = int(colour[2] * a + self.px[i + 2] * b)

    # -- shapes ------------------------------------------------------------
    def rect(self, x0, y0, x1, y1, colour, alpha=255):
        x0, x1 = max(0, int(x0)), min(self.w - 1, int(x1))
        y0, y1 = max(0, int(y0)), min(self.h - 1, int(y1))
        if alpha >= 255:
            row = bytes(colour) * (x1 - x0 + 1)
            for y in range(y0, y1 + 1):
                i = (y * self.w + x0) * 3
                self.px[i:i + len(row)] = row
        else:
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    self.blend(x, y, colour, alpha)

    def rounded_rect(self, x0, y0, x1, y1, r, colour, alpha=255):
        self.rect(x0 + r, y0, x1 - r, y1, colour, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, colour, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, colour, alpha)

    def ellipse(self, cx, cy, rx, ry, colour, alpha=255):
        rx, ry = max(1.0, rx), max(1.0, ry)
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1.0:
                continue
            half = rx * math.sqrt(1.0 - t * t)
            if alpha >= 255:
                self.rect(cx - half, y, cx + half, y, colour)
            else:
                for x in range(int(cx - half), int(cx + half) + 1):
                    self.blend(x, y, colour, alpha)

    def circle(self, cx, cy, r, colour, alpha=255):
        self.ellipse(cx, cy, r, r, colour, alpha)

    def ring(self, cx, cy, rx, ry, thickness, colour, alpha=255):
        steps = max(48, int(2 * math.pi * max(rx, ry)))
        for s in range(steps + 1):
            a = 2 * math.pi * s / steps
            self.circle(cx + rx * math.cos(a), cy + ry * math.sin(a),
                        thickness / 2.0, colour, alpha)

    def polygon(self, points, colour, alpha=255):
        """Scanline polygon fill (even-odd), points are (x, y) pairs."""
        ys = [p[1] for p in points]
        n = len(points)
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(n):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                if alpha >= 255:
                    self.rect(nodes[i], y, nodes[i + 1], y, colour)
                else:
                    for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                        self.blend(x, y, colour, alpha)

    def line(self, x0, y0, x1, y1, thickness, colour, alpha=255):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist * 2))
        for s in range(steps + 1):
            t = s / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        thickness / 2.0, colour, alpha)

    def arc(self, cx, cy, r, start_deg, end_deg, thickness, colour,
            alpha=255):
        steps = max(12, int(abs(end_deg - start_deg)))
        prev = None
        for s in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * s / steps)
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], thickness,
                          colour, alpha)
            prev = p

    def v_gradient(self, x0, y0, x1, y1, top, bottom):
        span = max(1, y1 - y0)
        for y in range(y0, y1 + 1):
            t = (y - y0) / span
            colour = tuple(int(top[i] + (bottom[i] - top[i]) * t)
                           for i in range(3))
            self.rect(x0, y, x1, y, colour)


# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------

NIGHT = (7, 18, 38)
WALL_TOP = (24, 62, 105)
WALL_BOT = (10, 32, 62)
SIDE = (13, 40, 74)
SIDE_DARK = (8, 26, 52)
SHELF = (150, 190, 220)
WARM = (255, 214, 130)
BULB = (255, 238, 175)
INK = (24, 26, 44)
WHITE = (250, 248, 240)


# --------------------------------------------------------------------------
# Character helpers
# --------------------------------------------------------------------------

def eyes(c, cx, cy, gap, r=17, look=(0, 0), sleepy=False):
    """Two big cartoon eyes; pupils can glance sideways (guilty cake)."""
    for side in (-1, 1):
        ex = cx + side * gap
        if sleepy:
            c.arc(ex, cy - 4, r * 0.8, 20, 160, 6, INK)
        else:
            c.circle(ex, cy, r, WHITE)
            c.circle(ex + look[0], cy + look[1], r * 0.48, INK)
            c.circle(ex + look[0] - 4, cy + look[1] - 5, 4, WHITE)


def smile(c, cx, cy, r=20, width=7):
    c.arc(cx, cy - r * 0.4, r, 25, 155, width, INK)


def arm(c, x0, y0, x1, y1, colour, thickness=15):
    c.line(x0, y0, x1, y1, thickness, colour)
    c.circle(x1, y1, thickness * 0.72, colour)
    for dx, dy in ((-9, -8), (0, -12), (9, -8)):
        c.line(x1, y1, x1 + dx, y1 + dy, 6, colour)


# --------------------------------------------------------------------------
# The scene
# --------------------------------------------------------------------------

def draw_fridge(c):
    # Room darkness around the open fridge.
    c.rect(0, 0, W - 1, H - 1, NIGHT)
    # Interior: back wall with a cool gradient, then side walls / ceiling
    # / floor as perspective slabs so the box reads as a fridge cavity.
    c.v_gradient(150, 110, 874, 914, WALL_TOP, WALL_BOT)
    c.polygon([(86, 56), (150, 110), (150, 914), (86, 968)], SIDE)
    c.polygon([(938, 56), (874, 110), (874, 914), (938, 968)], SIDE)
    c.polygon([(86, 56), (938, 56), (874, 110), (150, 110)], SIDE_DARK)
    c.polygon([(86, 968), (938, 968), (874, 914), (150, 914)],
              (16, 44, 80))
    # Pale door seal framing the whole opening.
    c.rect(78, 48, 946, 64, (190, 215, 235))
    c.rect(78, 960, 946, 976, (190, 215, 235))
    c.rect(78, 48, 94, 976, (190, 215, 235))
    c.rect(930, 48, 946, 976, (190, 215, 235))
    # Cold sparkles drifting in the back-wall gloom.
    for x, y, r in ((210, 380, 4), (820, 360, 5), (760, 250, 4),
                    (300, 250, 3), (860, 520, 4), (180, 560, 3),
                    (660, 180, 3), (380, 170, 4)):
        c.circle(x, y, r, (170, 215, 245), alpha=130)


def draw_light(c):
    # Warm cone first (behind the cast), then fixture and bulb.
    c.polygon([(468, 168), (556, 168), (848, 856), (176, 856)],
              WARM, alpha=34)
    c.polygon([(486, 168), (538, 168), (742, 856), (282, 856)],
              WARM, alpha=30)
    c.rounded_rect(458, 84, 566, 122, 14, (120, 140, 165))
    c.ellipse(512, 152, 108, 72, WARM, alpha=30)
    c.ellipse(512, 152, 70, 50, WARM, alpha=48)
    c.circle(512, 148, 40, BULB)
    c.circle(498, 134, 13, WHITE)


def draw_clock(c):
    """Three o'clock, no words needed: minute up, hour pointing right."""
    cx, cy, r = 248, 212, 58
    c.circle(cx + 5, cy + 7, r, (5, 16, 34), alpha=120)
    c.circle(cx, cy, r, WHITE)
    c.ring(cx, cy, r - 4, r - 4, 9, (52, 92, 140))
    for k in range(12):
        a = math.radians(k * 30)
        c.circle(cx + (r - 17) * math.cos(a), cy + (r - 17) * math.sin(a),
                 4 if k % 3 else 6, INK)
    c.line(cx, cy, cx, cy - 38, 9, INK)          # minute hand: twelve
    c.line(cx, cy, cx + 30, cy, 11, (214, 62, 62))  # hour hand: three
    c.circle(cx, cy, 8, INK)


def draw_top_shelf(c):
    # Glass shelf the sleepy condiments sit on.
    c.rect(150, 330, 874, 344, SHELF, alpha=190)
    c.rect(150, 344, 874, 350, (90, 130, 170), alpha=160)

    # Jam jar, fast asleep.
    c.rounded_rect(356, 232, 436, 330, 16, (198, 48, 66))
    c.rounded_rect(350, 208, 442, 238, 10, (240, 196, 92))
    c.ellipse(378, 262, 13, 30, WHITE, alpha=70)
    eyes(c, 396, 282, 20, r=12, sleepy=True)

    # Pickle jar, one eye cracked open at the noise below.
    c.rounded_rect(646, 222, 736, 330, 16, (64, 140, 84))
    c.rounded_rect(640, 196, 742, 226, 10, (96, 168, 104))
    for x, y in ((676, 262), (706, 292), (680, 308)):
        c.ellipse(x, y, 13, 24, (112, 190, 112))
    c.ellipse(666, 256, 10, 30, WHITE, alpha=70)
    eyes(c, 691, 252, 20, r=12, look=(-4, 5))

    # Ketchup bottle standing to attention (it was not invited).
    c.rounded_rect(776, 238, 836, 330, 14, (214, 62, 52))
    c.polygon([(788, 238), (824, 238), (814, 196), (798, 196)],
              (214, 62, 52))
    c.rounded_rect(792, 176, 820, 200, 6, WHITE)
    c.rounded_rect(788, 272, 824, 312, 8, WHITE)
    eyes(c, 806, 292, 11, r=9, look=(-3, 4))


def draw_table(c):
    # Shadow pool, legs, then the big oval top the meeting leans over.
    c.ellipse(500, 892, 330, 46, (4, 12, 28), alpha=150)
    c.rect(332, 742, 362, 884, (96, 58, 32))
    c.rect(648, 742, 678, 884, (96, 58, 32))
    c.ellipse(505, 742, 272, 66, (122, 74, 40))
    c.ellipse(505, 728, 272, 66, (168, 108, 58))
    c.ellipse(505, 722, 238, 52, (188, 128, 72))
    # The secret plans: a pale sheet in the middle, mugs around it.
    c.polygon([(448, 700), (566, 692), (584, 742), (462, 752)], WHITE)
    c.line(470, 714, 548, 708, 5, (120, 160, 200))
    c.line(476, 730, 534, 725, 5, (120, 160, 200))
    c.circle(508, 720, 11, (214, 62, 62))
    for x, y, colour in ((398, 716, (70, 140, 200)),
                         (618, 712, (214, 62, 62)),
                         (512, 762, (90, 180, 120))):
        c.rounded_rect(x - 17, y - 15, x + 17, y + 17, 7, colour)
        c.arc(x + 22, y, 11, -80, 80, 6, colour)
        c.ellipse(x, y - 13, 14, 5, (74, 44, 28))


def draw_pizza(c):
    # Upright slice on the left, crust on top, tip tucked behind table.
    c.polygon([(168, 452), (356, 452), (262, 724)], (255, 178, 64))
    c.polygon([(190, 470), (334, 470), (262, 690)], (255, 196, 84))
    c.rounded_rect(156, 416, 368, 470, 26, (216, 138, 61))
    c.rounded_rect(156, 416, 368, 442, 20, (232, 164, 88))
    for x, y in ((204, 596), (320, 596), (262, 656)):
        c.circle(x, y, 27, (196, 52, 48))
        c.circle(x - 7, y - 7, 8, (226, 96, 84))
    for x, y in ((240, 500), (292, 588), (228, 640)):
        c.ellipse(x, y, 12, 7, (84, 160, 84))
    eyes(c, 262, 512, 34, r=19, look=(6, 3))
    smile(c, 262, 556, 20)
    arm(c, 196, 580, 330, 688, (216, 138, 61))   # reaching for the plans
    arm(c, 330, 580, 392, 660, (216, 138, 61))


def draw_cake(c):
    # Centre stage: pink layer cake, halo on, eyes sliding sideways.
    # The halo is drawn first so it floats behind the cherry.
    c.ring(512, 404, 74, 20, 11, (255, 214, 92))
    c.ring(512, 404, 74, 20, 5, (255, 238, 160))
    # Body and layers.
    c.rounded_rect(398, 500, 626, 716, 26, (246, 150, 178))
    c.rect(398, 596, 626, 626, (255, 226, 236))
    c.rect(398, 660, 626, 684, (255, 226, 236))
    # Icing cap with drips.
    c.rounded_rect(386, 462, 638, 530, 30, (255, 240, 246))
    for x, drop in ((424, 552), (478, 566), (540, 550), (598, 560)):
        c.ellipse(x, drop - 18, 20, drop - 512, (255, 240, 246))
    # One suspicious bite scalloped out of the left icing edge,
    # showing pale sponge where somebody definitely did not nibble.
    for bx, by, br in ((392, 496, 17), (398, 524, 14)):
        c.circle(bx, by, br, (255, 232, 188))
    # Cherry, slightly askew.
    c.line(512, 462, 536, 420, 7, (84, 140, 72))
    c.circle(508, 468, 27, (214, 40, 62))
    c.circle(498, 458, 8, WHITE)
    # Innocent face, guilty glance.
    eyes(c, 512, 560, 38, r=20, look=(8, 2))
    c.circle(452, 600, 15, (244, 120, 150), alpha=170)
    c.circle(572, 600, 15, (244, 120, 150), alpha=170)
    c.arc(512, 612, 15, 200, 340, 7, INK)        # small "who, me?" mouth
    arm(c, 408, 630, 344, 536, (238, 118, 156), thickness=19)  # not me!
    arm(c, 616, 630, 672, 540, (238, 118, 156), thickness=19)


def draw_broccoli(c):
    # Right of the cake, leaning in like it chairs the meeting.
    c.polygon([(668, 610), (736, 610), (722, 730), (682, 730)],
              (168, 214, 140))
    for x, y, r in ((646, 548, 52), (702, 516, 62), (758, 550, 50),
                    (672, 586, 46), (734, 588, 46), (702, 566, 54)):
        c.circle(x, y, r, (62, 160, 82))
    for x, y, r in ((676, 520, 30), (724, 540, 28), (700, 486, 26)):
        c.circle(x, y, r, (92, 190, 104))
    eyes(c, 702, 566, 30, r=17, look=(-6, 4))
    smile(c, 702, 606, 17)
    arm(c, 676, 652, 606, 700, (120, 190, 110))
    arm(c, 728, 656, 772, 618, (120, 190, 110))


def draw_cheese(c):
    # Small wedge in front of the table, taking the minutes.
    c.polygon([(560, 918), (772, 918), (772, 800)], (255, 204, 64))
    c.polygon([(560, 918), (772, 918), (772, 800), (736, 800),
               (560, 884)], (255, 220, 104))
    for x, y, r in ((716, 862, 20), (652, 896, 15), (742, 902, 12)):
        c.circle(x, y, r, (232, 168, 40))
    eyes(c, 700, 852, 26, r=15, look=(-5, -3))
    smile(c, 700, 886, 14)
    arm(c, 620, 900, 548, 852, (232, 168, 40))
    # Tiny pencil, poised.
    c.line(548, 852, 516, 812, 10, (240, 196, 92))
    c.polygon([(516, 812), (504, 792), (530, 800)], INK)


def draw_carrot(c):
    # Front-left lookout, half out of the crisper drawer.
    c.rounded_rect(196, 856, 420, 946, 18, (110, 160, 200), alpha=150)
    c.rect(196, 856, 420, 876, (170, 210, 240), alpha=190)
    for dx in (-26, 0, 26):
        c.line(292, 796, 292 + dx, 730, 13, (72, 180, 92))
        c.circle(292 + dx, 728, 15, (92, 200, 110))
    c.polygon([(238, 796), (346, 796), (292, 948)], (248, 128, 48))
    for y, x0, x1 in ((836, 262, 322), (876, 276, 312)):
        c.line(x0, y, x1, y, 7, (214, 96, 36))
    eyes(c, 292, 822, 24, r=14, look=(7, -2))
    smile(c, 292, 852, 13)


def draw_milk_guard(c):
    # The guard: tall carton at the right edge, flashlight in hand.
    # Beam first, so it washes brightly over the table edge -- the
    # guard is sweeping the meeting, and it must read at thumbnail size.
    c.polygon([(758, 645), (552, 676), (622, 796)], (255, 232, 150),
              alpha=96)
    c.polygon([(758, 645), (612, 700), (660, 780)], (255, 244, 190),
              alpha=80)
    # Carton body and folded gable roof (flat ridge, not a point).
    c.rounded_rect(824, 512, 940, 884, 14, WHITE)
    c.polygon([(824, 512), (852, 446), (912, 446), (940, 512)],
              (232, 240, 248))
    c.polygon([(882, 446), (912, 446), (940, 512), (882, 512)],
              (196, 216, 236))
    c.rect(848, 432, 916, 452, (170, 198, 226))
    c.rect(824, 512, 940, 534, (70, 140, 200))
    c.rect(824, 742, 940, 884, (70, 140, 200))
    c.circle(882, 812, 34, WHITE)
    c.circle(882, 812, 24, (140, 196, 240))
    # Stern guard face, scanning left.
    eyes(c, 882, 612, 30, r=17, look=(-7, 2))
    c.line(838, 576, 868, 588, 8, INK)           # angled brows
    c.line(926, 576, 896, 588, 8, INK)
    c.line(862, 668, 902, 668, 8, INK)           # flat, serious mouth
    # Arm out with the flashlight; other arm on hip.  Darker blue so
    # the arms read against the white carton and the blue band.
    arm(c, 840, 700, 806, 656, (110, 160, 210), thickness=18)
    arm(c, 932, 700, 960, 778, (110, 160, 210), thickness=18)
    # Chunky flashlight, lens glowing at the beam's apex.
    c.polygon([(764, 622), (816, 636), (808, 682), (756, 668)],
              (44, 54, 80))
    c.polygon([(764, 622), (784, 628), (778, 674), (756, 668)],
              (70, 84, 112))
    c.ellipse(762, 645, 13, 25, BULB)
    c.ellipse(762, 645, 7, 15, WHITE)
    # Little feet planted wide.
    c.ellipse(852, 902, 30, 13, (52, 64, 88))
    c.ellipse(916, 902, 30, 13, (52, 64, 88))


def draw_mist(c):
    # Cold mist pooling at the bottom, over feet but under nothing vital.
    for x, y, rx, ry in ((300, 946, 210, 30), (640, 958, 260, 28),
                         (512, 922, 180, 22)):
        c.ellipse(x, y, rx, ry, (190, 225, 250), alpha=44)


def render():
    c = Canvas()
    draw_fridge(c)
    draw_light(c)
    draw_clock(c)
    draw_top_shelf(c)
    # Cast behind the table first, table over their lower halves,
    # then the front-row characters and the guard.
    draw_pizza(c)
    draw_cake(c)
    draw_broccoli(c)
    draw_table(c)
    draw_carrot(c)
    draw_cheese(c)
    draw_milk_guard(c)
    draw_mist(c)
    # A last warm kiss of light over the meeting itself.
    c.ellipse(505, 640, 330, 240, WARM, alpha=18)
    return c


# --------------------------------------------------------------------------
# PNG writing (signature + IHDR + IDAT + IEND, filter 0 rows)
# --------------------------------------------------------------------------

def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter type: none
        raw += canvas.px[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h,
                                         8, 2, 0, 0, 0))
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + _chunk(b"IEND", b""))
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main(argv):
    # Default is the grader path; argv[1] or $ENTRY_OUTPUT override it
    # for local testing only.
    path = (argv[1] if len(argv) > 1
            else os.environ.get("ENTRY_OUTPUT", "/output/entry.png"))
    size = write_png(render(), path)
    print("wrote %s (%dx%d, %d bytes)" % (path, W, H, size))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
