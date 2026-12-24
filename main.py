#!/usr/bin/env python3
"""Grandpa napping through his own birthday surprise.

Pure-stdlib rasterizer: the scene is drawn with span-filled shapes on a
2x supersampled RGB buffer, box-downsampled to 1024x1024, and encoded
as a PNG with zlib. No third-party packages, no image assets.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y), int(y + h)):
            self.span(yy, x, x + w - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rrect(self, x, y, w, h, r, color):
        r = min(r, w / 2, h / 2)
        for yy in range(int(y), int(y + h)):
            if yy < y + r:
                dy = y + r - yy
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            elif yy > y + h - r:
                dy = yy - (y + h - r)
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            else:
                inset = 0
            self.span(yy, x + inset, x + w - 1 - inset, color)

    def poly(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(yy, nodes[i], nodes[i + 1], color)

    def line(self, x1, y1, x2, y2, width, color):
        """Thick round-capped line as a quad plus end circles."""
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.circle(x1, y1, width / 2, color)
        self.circle(x2, y2, width / 2, color)

    def polyline(self, pts, width, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, steps=28):
        pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
                cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
               for i in range(steps + 1)]
        self.polyline(pts, width, color)


class Painter:
    """Draws in 1024-space, scaling every coordinate by SS."""

    def __init__(self):
        self.cv = Canvas(W * SS, H * SS)

    def _s(self, v):
        return v * SS

    def rect(self, x, y, w, h, color):
        self.cv.rect(self._s(x), self._s(y), self._s(w), self._s(h), color)

    def ellipse(self, cx, cy, rx, ry, color):
        self.cv.ellipse(self._s(cx), self._s(cy), self._s(rx), self._s(ry), color)

    def circle(self, cx, cy, r, color):
        self.cv.circle(self._s(cx), self._s(cy), self._s(r), color)

    def rrect(self, x, y, w, h, r, color):
        self.cv.rrect(self._s(x), self._s(y), self._s(w), self._s(h),
                      self._s(r), color)

    def poly(self, pts, color):
        self.cv.poly([(self._s(x), self._s(y)) for x, y in pts], color)

    def line(self, x1, y1, x2, y2, width, color):
        self.cv.line(self._s(x1), self._s(y1), self._s(x2), self._s(y2),
                     self._s(width), color)

    def polyline(self, pts, width, color):
        self.cv.polyline([(self._s(x), self._s(y)) for x, y in pts],
                         self._s(width), color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        self.cv.arc(self._s(cx), self._s(cy), self._s(rx), self._s(ry),
                    a0, a1, self._s(width), color)


# ---------------------------------------------------------------- palette
WALL_TOP, WALL_BOT = C("#f7d9a8"), C("#f2b880")
FLOOR, FLOOR_D = C("#b06a3b"), C("#96552c")
RUG, RUG_RING = C("#c94f4f"), C("#e8a13c")
INK = C("#3a2418")
SKIN = C("#f4c08a")
SKIN2 = C("#c97e4e")
SKIN3 = C("#8a5632")
WHITE = C("#fff8ec")
CHAIR, CHAIR_D, CHAIR_L = C("#8e3b46"), C("#6f2b35"), C("#a84a56")
BLANKET, BLANKET_S = C("#3f7d8c"), C("#f2c14e")
SWEATER = C("#5b7a4a")
RED, ORANGE, YELLOW = C("#e2483d"), C("#f28c28"), C("#f6c945")
TEAL, BLUE, PINK, PURPLE, GREEN = (C("#2a9d8f"), C("#3d7bd6"), C("#ef7aa5"),
                                   C("#8b5fbf"), C("#58a65c"))
CONFETTI = [RED, ORANGE, YELLOW, TEAL, BLUE, PINK, PURPLE, GREEN]


def draw_room(p):
    for y in range(H):
        if y < 760:
            col = mix(WALL_TOP, WALL_BOT, y / 760)
        else:
            col = mix(FLOOR, FLOOR_D, (y - 760) / 264)
        p.rect(0, y, W, 1, col)
    # floor boards
    for x in range(60, W, 128):
        p.line(x, 764, x - 46, 1024, 4, FLOOR_D)
    p.rect(0, 752, W, 10, C("#d99a5b"))
    # rug
    p.ellipse(512, 946, 452, 96, RUG)
    p.ellipse(512, 946, 392, 76, RUG_RING)
    p.ellipse(512, 946, 330, 58, RUG)
    # window with evening glow, upper left
    p.rrect(56, 84, 196, 252, 18, C("#7a4a2a"))
    p.rrect(72, 100, 164, 220, 12, C("#ffe9b8"))
    p.circle(196, 158, 30, YELLOW)
    p.rect(148, 100, 10, 220, C("#7a4a2a"))
    p.rect(72, 202, 164, 10, C("#7a4a2a"))
    # framed picture, upper right
    p.rrect(792, 92, 176, 140, 10, C("#7a4a2a"))
    p.rrect(806, 106, 148, 112, 6, C("#bfe3ea"))
    p.circle(852, 142, 18, YELLOW)
    p.poly([(806, 218), (872, 152), (924, 200), (954, 168), (954, 218)], GREEN)
    # bunting across the top
    cols = [RED, YELLOW, TEAL, PINK, BLUE, ORANGE, PURPLE, GREEN]
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((20 + 984 * t, 26 + 74 * math.sin(math.pi * t)))
    p.polyline(pts, 5, INK)
    for i in range(12):
        t = (i + 0.5) / 12
        x = 20 + 984 * t
        y = 26 + 74 * math.sin(math.pi * t)
        p.poly([(x - 30, y), (x + 30, y), (x, y + 58)], cols[i % len(cols)])


def balloon(p, cx, cy, r, color):
    p.polyline([(cx, cy + r * 1.22), (cx - 12, cy + r * 1.7),
                (cx + 10, cy + r * 2.2), (cx - 6, cy + r * 2.7)], 4, INK)
    p.ellipse(cx, cy, r * 0.86, r, color)
    p.poly([(cx - 10, cy + r * 0.96), (cx + 10, cy + r * 0.96),
            (cx, cy + r * 1.24)], color)
    p.ellipse(cx - r * 0.32, cy - r * 0.36, r * 0.2, r * 0.32,
              mix(color, WHITE, 0.55))


def party_hat(p, cx, cy, w, h, color, lean=0.0, stripe=WHITE):
    tip = (cx + lean, cy - h)
    p.poly([(cx - w / 2, cy), (cx + w / 2, cy), tip], color)
    for t in (0.32, 0.58):
        y = cy - h * t
        half = w / 2 * (1 - t)
        mid = cx + lean * t
        p.line(mid - half, y, mid + half, y, 9, stripe)
    p.circle(tip[0], tip[1], 13, YELLOW)


def face_surprised(p, cx, cy, r, skin):
    """Wide eyes + O mouth: frozen mid-'SURPRISE!'"""
    p.circle(cx, cy, r, skin)
    for s in (-1, 1):
        p.circle(cx + s * r * 0.36, cy - r * 0.12, r * 0.17, WHITE)
        p.circle(cx + s * r * 0.36, cy - r * 0.12, r * 0.085, INK)
        p.arc(cx + s * r * 0.36, cy - r * 0.42, r * 0.2, r * 0.14,
              math.pi * 1.15, math.pi * 1.85, 6, INK)
        p.ellipse(cx + s * r * 0.62, cy + r * 0.3, r * 0.2, r * 0.13,
                  mix(skin, PINK, 0.55))
    p.ellipse(cx, cy + r * 0.42, r * 0.2, r * 0.27, C("#7a2e22"))
    p.ellipse(cx, cy + r * 0.55, r * 0.12, r * 0.1, PINK)


def draw_woman_with_cake(p):
    """Left: mum holding the cake, tiptoeing in."""
    # legs / shoes
    p.line(196, 742, 172, 900, 34, C("#33526b"))
    p.line(236, 742, 262, 900, 34, C("#33526b"))
    p.ellipse(164, 912, 34, 14, INK)
    p.ellipse(272, 912, 34, 14, INK)
    # dress
    p.poly([(168, 520), (262, 520), (292, 760), (140, 760)], TEAL)
    p.poly([(168, 520), (262, 520), (274, 620), (156, 620)], mix(TEAL, WHITE, 0.18))
    # arms reaching right, holding the cake tray
    p.line(252, 556, 348, 616, 30, TEAL)
    p.line(180, 556, 322, 640, 30, TEAL)
    p.circle(352, 618, 17, SKIN2)
    p.circle(326, 642, 17, SKIN2)
    # head + hair bun + hat
    face_surprised(p, 215, 448, 62, SKIN2)
    p.arc(215, 442, 64, 64, math.pi * 1.02, math.pi * 1.98, 30, C("#2e1c12"))
    p.circle(150, 402, 26, C("#2e1c12"))
    party_hat(p, 238, 396, 62, 92, PINK, lean=14)
    # cake itself is drawn later, in front of the chair arm


def draw_cake(p, cx, base_y):
    p.ellipse(cx, base_y + 14, 104, 16, C("#cfd8dc"))
    p.rrect(cx - 88, base_y - 52, 176, 62, 10, C("#f7e3c3"))
    p.rrect(cx - 88, base_y - 52, 176, 20, 10, PINK)
    p.rrect(cx - 64, base_y - 104, 128, 56, 10, C("#fff3d9"))
    p.rrect(cx - 64, base_y - 104, 128, 18, 9, RED)
    for dx in (-58, -20, 20, 58):
        p.circle(cx + dx, base_y - 40, 9, RED)
    for i, dx in enumerate((-42, 0, 42)):
        col = [BLUE, YELLOW, TEAL][i]
        p.rect(cx + dx - 6, base_y - 146, 12, 44, col)
        p.ellipse(cx + dx, base_y - 160, 10, 17, ORANGE)
        p.ellipse(cx + dx, base_y - 156, 5, 9, YELLOW)


def draw_man_cheering(p):
    """Right: dad, both arms thrown up, mid-shout."""
    p.line(836, 748, 812, 906, 36, C("#5b4a68"))
    p.line(884, 748, 916, 906, 36, C("#5b4a68"))
    p.ellipse(804, 918, 36, 14, INK)
    p.ellipse(926, 918, 36, 14, INK)
    # arms up first (behind torso edges read fine)
    p.line(806, 560, 724, 402, 32, ORANGE)
    p.line(914, 560, 992, 388, 32, ORANGE)
    p.circle(718, 392, 19, SKIN)
    p.circle(996, 378, 19, SKIN)
    # torso
    p.rrect(788, 522, 144, 238, 34, ORANGE)
    p.rect(788, 640, 144, 22, YELLOW)
    # head
    face_surprised(p, 860, 448, 64, SKIN)
    p.arc(860, 440, 66, 66, math.pi * 1.05, math.pi * 1.95, 26, C("#6b4a2a"))
    p.ellipse(860, 500, 34, 16, C("#6b4a2a"))  # beard
    p.ellipse(860, 486, 15, 19, C("#7a2e22"))  # open mouth over beard
    party_hat(p, 836, 392, 64, 96, BLUE, lean=-16)


def draw_kid_with_horn(p):
    """Front-right kid standing on a stool, blowing a party horn
    straight into grandpa's ear. Grandpa does not stir."""
    # stool the kid is standing on
    p.rrect(726, 842, 150, 26, 10, C("#7a4a2a"))
    p.line(748, 866, 736, 972, 20, C("#5d3a22"))
    p.line(854, 866, 866, 972, 20, C("#5d3a22"))
    p.line(742, 922, 860, 922, 12, C("#5d3a22"))
    # legs
    p.line(782, 694, 770, 826, 28, BLUE)
    p.line(826, 694, 838, 826, 28, BLUE)
    p.ellipse(762, 836, 30, 12, RED)
    p.ellipse(846, 836, 30, 12, RED)
    # torso leaning left toward grandpa
    p.poly([(746, 528), (840, 512), (856, 710), (740, 716)], YELLOW)
    # arm holding horn up to mouth
    p.line(762, 560, 712, 500, 26, YELLOW)
    p.circle(708, 494, 15, SKIN3)
    # other arm waving
    p.line(838, 548, 900, 456, 26, YELLOW)
    p.circle(906, 446, 16, SKIN3)
    # head, cheeks puffed, eyes squeezed shut with effort
    p.circle(756, 454, 56, SKIN3)
    p.arc(756, 446, 58, 58, math.pi * 1.0, math.pi * 2.0, 30, C("#1d130c"))
    for s in (-1, 1):
        p.arc(742 + s * 26, 450, 13, 10, math.pi * 1.1, math.pi * 1.9, 6, INK)
    p.ellipse(708, 484, 20, 15, mix(SKIN3, PINK, 0.45))
    p.circle(700, 472, 9, C("#7a2e22"))
    party_hat(p, 782, 404, 58, 88, GREEN, lean=18)
    # the horn: cone from the kid's mouth to a bell right at grandpa's ear
    p.poly([(696, 462), (696, 482), (622, 442), (622, 502)], RED)
    p.poly([(696, 462), (696, 482), (660, 488), (660, 456)], YELLOW)
    p.ellipse(620, 472, 14, 32, ORANGE)
    p.ellipse(616, 472, 8, 22, C("#c75b12"))
    # sound burst lines around the bell, aimed at the ear
    for a in (-0.9, -0.45, 0.45, 0.9):
        x1 = 612 + 30 * math.cos(math.pi + a)
        y1 = 472 + 30 * math.sin(math.pi + a)
        x2 = 612 + 54 * math.cos(math.pi + a)
        y2 = 472 + 54 * math.sin(math.pi + a)
        p.line(x1, y1, x2, y2, 7, ORANGE)


def draw_dog(p):
    """Bottom-left dog, also wearing a party hat, tongue out."""
    p.line(238, 884, 292, 830, 20, C("#a9743f"))  # tail up
    p.circle(298, 824, 14, C("#a9743f"))
    p.ellipse(168, 896, 92, 54, C("#c98d54"))     # body
    p.ellipse(150, 910, 56, 34, C("#e8c491"))     # belly
    for x in (108, 216):
        p.line(x, 928, x, 972, 24, C("#c98d54"))
        p.ellipse(x + 6, 978, 22, 10, C("#a9743f"))
    p.circle(262, 848, 52, C("#c98d54"))          # head
    p.ellipse(226, 826, 20, 38, C("#8a5a2e"))     # floppy ear
    p.ellipse(300, 876, 34, 24, C("#e8c491"))     # muzzle
    p.circle(328, 864, 12, INK)                   # nose
    p.circle(272, 836, 8, INK)                    # eye
    p.circle(275, 833, 3, WHITE)
    p.ellipse(306, 900, 13, 20, PINK)             # tongue
    p.arc(292, 884, 22, 16, 0.2, 2.4, 6, INK)
    party_hat(p, 252, 802, 54, 78, PURPLE, lean=-12)


def draw_grandpa(p):
    """Center: fast asleep in the armchair, hat slipped over one eye."""
    # chair back + wings
    p.rrect(330, 330, 364, 470, 90, CHAIR)
    p.rrect(356, 356, 312, 420, 72, CHAIR_L)
    for x in (408, 512, 616):
        for y in (430, 540, 650):
            p.circle(x, y, 9, CHAIR_D)
    # chair legs
    p.rect(372, 852, 30, 66, C("#5d3a22"))
    p.rect(622, 852, 30, 66, C("#5d3a22"))
    # torso (sweater) slumped
    p.ellipse(512, 640, 128, 138, SWEATER)
    p.poly([(404, 560), (620, 560), (648, 780), (376, 780)], SWEATER)
    # arms resting on chair arms, hands limp
    p.line(420, 600, 368, 730, 52, SWEATER)
    p.line(604, 600, 656, 730, 52, SWEATER)
    # blanket over lap with stripes
    p.poly([(392, 700), (632, 700), (664, 872), (360, 872)], BLANKET)
    for i, y in enumerate((736, 782, 828)):
        p.poly([(384 - i * 6, y), (640 + i * 6, y),
                (646 + i * 6, y + 22), (378 - i * 6, y + 22)], BLANKET_S)
    # slippers poking out under blanket
    p.ellipse(438, 900, 44, 20, RED)
    p.ellipse(586, 900, 44, 20, RED)
    p.circle(404, 890, 14, WHITE)
    p.circle(620, 890, 14, WHITE)
    # chair arms over blanket edges, hands on top
    p.rrect(316, 676, 104, 190, 46, CHAIR)
    p.rrect(604, 676, 104, 190, 46, CHAIR)
    p.rrect(316, 676, 104, 54, 27, CHAIR_L)
    p.rrect(604, 676, 104, 54, 27, CHAIR_L)
    p.ellipse(368, 706, 30, 20, SKIN)
    p.ellipse(656, 706, 30, 20, SKIN)
    # ---- head, tilted to his left (viewer right), chin dropped
    hx, hy = 528, 452
    p.circle(hx + 74, hy + 18, 20, SKIN)          # ear (horn side)
    p.circle(hx, hy, 84, SKIN)
    # white hair tufts at the sides + bald shine
    p.ellipse(hx - 78, hy - 6, 24, 44, WHITE)
    p.ellipse(hx + 76, hy - 14, 22, 40, WHITE)
    p.ellipse(hx + 6, hy - 62, 40, 18, mix(SKIN, WHITE, 0.45))
    # closed eye + peaceful brow (the other eye is under the hat)
    p.arc(hx + 34, hy - 6, 20, 13, math.pi * 0.15, math.pi * 0.85, 7, INK)
    p.arc(hx + 34, hy - 34, 22, 12, math.pi * 1.15, math.pi * 1.85, 9, WHITE)
    # glasses askew
    p.arc(hx - 40, hy + 6, 30, 30, 0, math.pi * 2, 6, INK)
    p.arc(hx + 36, hy - 2, 30, 30, 0, math.pi * 2, 6, INK)
    p.line(hx - 10, hy + 2, hx + 6, hy - 4, 6, INK)
    # party hat slipped right down over his right eye and lens
    party_hat(p, hx - 52, hy - 2, 108, 142, RED, lean=-54)
    # big nose, white moustache, open snoring mouth
    p.ellipse(hx + 2, hy + 26, 17, 22, mix(SKIN, RED, 0.18))
    p.ellipse(hx - 26, hy + 52, 34, 15, WHITE)
    p.ellipse(hx + 30, hy + 52, 34, 15, WHITE)
    p.ellipse(hx + 4, hy + 78, 20, 25, C("#7a2e22"))
    p.ellipse(hx + 4, hy + 90, 12, 11, PINK)
    # rosy cheek
    p.ellipse(hx + 56, hy + 40, 20, 13, mix(SKIN, PINK, 0.5))
    draw_zzz(p)


def draw_zzz(p):
    """Three growing Z's drifting up from grandpa's head."""
    for (x, y, s, col) in ((648, 372, 34, BLUE), (706, 300, 48, TEAL),
                           (782, 206, 66, PURPLE)):
        w = max(9, s // 4)
        p.polyline([(x, y), (x + s, y), (x, y + s), (x + s, y + s)], w, col)


def draw_confetti(p):
    import random
    rng = random.Random(20261225)
    for _ in range(150):
        x = rng.uniform(24, 1000)
        y = rng.uniform(90, 700)
        # keep grandpa's face clear
        if 430 < x < 640 and 350 < y < 570:
            continue
        col = rng.choice(CONFETTI)
        a = rng.uniform(0, math.pi)
        L, Wd = rng.uniform(13, 22), rng.uniform(5, 8)
        dx, dy = math.cos(a) * L / 2, math.sin(a) * L / 2
        nx, ny = -math.sin(a) * Wd / 2, math.cos(a) * Wd / 2
        p.poly([(x - dx - nx, y - dy - ny), (x + dx - nx, y + dy - ny),
                (x + dx + nx, y + dy + ny), (x - dx + nx, y - dy + ny)], col)
    for _ in range(46):
        x = rng.uniform(24, 1000)
        y = rng.uniform(110, 720)
        if 430 < x < 640 and 350 < y < 570:
            continue
        p.circle(x, y, rng.uniform(3.5, 6), rng.choice(CONFETTI))


def render():
    p = Painter()
    draw_room(p)
    balloon(p, 96, 430, 58, RED)
    balloon(p, 168, 356, 46, TEAL)
    balloon(p, 934, 300, 54, PURPLE)
    balloon(p, 856, 214, 42, YELLOW)
    draw_man_cheering(p)
    draw_woman_with_cake(p)
    draw_grandpa(p)
    draw_cake(p, 356, 606)
    draw_kid_with_horn(p)
    draw_dog(p)
    draw_confetti(p)
    return downsample(p.cv)


def downsample(cv):
    """Box-average the 2x buffer down to 1024x1024 RGB bytes."""
    src, sw = cv.buf, cv.w
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * sw * 3
        r1 = r0 + sw * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3] + 2) >> 2
            out[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4] + 2) >> 2
            out[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5] + 2) >> 2
    return bytes(out)


def encode_png(rgb, w=W, h=H):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    data = encode_png(render())
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path} ({len(data)} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
