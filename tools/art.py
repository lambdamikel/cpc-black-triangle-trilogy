"""art.py -- BLACK TRIANGLE TRILOGY: the story's pictures, drawn in code.
Mode 0 (160 x up to 200, 16 pens; a pixel is twice as wide as tall), each
picture with its own palette (firmware colours) and ink effects (pics.py's
format: dict pix, mode, pal, border, fx). Pen 7 is the triangles' pulsing red
light. No real people: the figures are silhouettes; our own triangle."""
import math
import sys
import os

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
W, H = 160, 200
YS, XS = np.mgrid[0:H, 0:W]
BAY = BAYER[YS % 4, XS % 4]
RED_PULSE = (1, 7, 25, [6, 3])           # pen 7: the red light


class Canvas:
    def __init__(self, lines=136, seed=1):
        self.p = np.zeros((H, W), dtype=np.int32)
        self.lines = lines
        self.rng = np.random.default_rng(seed)

    # ---- masks
    def mpoly(self, pts):
        im = Image.new('1', (W, H), 0)
        ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in pts], fill=1)
        return np.asarray(im, dtype=bool)

    def mellipse(self, cx, cy, rx, ry):
        return ((XS + 0.5 - cx) / rx) ** 2 + ((YS + 0.5 - cy) / ry) ** 2 <= 1.0

    def mrect(self, x0, y0, x1, y1):
        return (XS >= x0) & (XS < x1) & (YS >= y0) & (YS < y1)

    # ---- painting
    def fill(self, m, pen, pen2=None, level=0.5):
        """pen where m; with pen2: a dither, pen at `level`"""
        if pen2 is None:
            self.p[m] = pen
        else:
            self.p[m] = np.where(BAY[m] < level, pen, pen2)

    def over(self, m, pen, level):
        """pen over what is there, at a dither level (a see-through light)"""
        self.p[m & (BAY < level)] = pen

    def grad(self, y0, y1, pens, m=None):
        """a dithered vertical gradient over the pens (top first)"""
        n = len(pens) - 1
        t = np.clip((YS - y0) / max(1, y1 - y0 - 1), 0, 1) * n
        i = np.floor(t).astype(int)
        f = t - i
        idx = np.minimum(n, i + (f > BAY))
        g = np.array(pens)[idx]
        sel = (YS >= y0) & (YS < y1)
        if m is not None:
            sel &= m
        self.p[sel] = g[sel]

    def rgrad(self, cx, cy, rx, ry, pens, m=None):
        """a dithered radial gradient (pens from the centre out)"""
        n = len(pens) - 1
        r = np.sqrt(((XS + 0.5 - cx) / rx) ** 2 + ((YS + 0.5 - cy) / ry) ** 2)
        sel = r < 1.0
        if m is not None:
            sel &= m
        t = r * n
        i = np.floor(t).astype(int)
        idx = np.minimum(n, i + ((t - i) > BAY))
        self.p[sel] = np.array(pens)[idx][sel]

    def poly(self, pts, pen, pen2=None, level=0.5):
        self.fill(self.mpoly(pts), pen, pen2, level)

    def ellipse(self, cx, cy, rx, ry, pen, pen2=None, level=0.5):
        self.fill(self.mellipse(cx, cy, rx, ry), pen, pen2, level)

    def rect(self, x0, y0, x1, y1, pen, pen2=None, level=0.5):
        self.fill(self.mrect(x0, y0, x1, y1), pen, pen2, level)

    def line(self, x0, y0, x1, y1, pen, every=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        for k in range(0, n + 1, every):
            x = int(round(x0 + (x1 - x0) * k / n))
            y = int(round(y0 + (y1 - y0) * k / n))
            self.px(x, y, pen)

    def px(self, x, y, pen):
        if 0 <= x < W and 0 <= y < H:
            self.p[y][x] = pen

    def stars(self, y0, y1, pens, n, m=None):
        for _ in range(n):
            x = int(self.rng.integers(0, W))
            y = int(self.rng.integers(y0, y1))
            if m is None or m[y][x]:
                self.p[y][x] = pens[int(self.rng.integers(0, len(pens)))]

    def noise(self, m, pens, weights):
        r = self.rng.random((H, W))
        acc = 0.0
        for pen, w in zip(pens, weights):
            sel = m & (r >= acc) & (r < acc + w)
            self.p[sel] = pen
            acc += w

    def done(self, pal, fx=(), border=0, mode=0):
        self.p[self.lines:] = 0
        assert len(pal) == 16
        return dict(pix=self.p, mode=mode, pal=list(pal), border=border, fx=list(fx))


# ======================================================================= parts
def triangle(c, a, b, d, body=0, rim=1, white=15, halo=14, red=7, glow=True):
    """our black triangle: corners a (the far one), b, d (near left, right);
    a white light in each corner, the red one in the middle"""
    c.poly([a, b, d], body)
    cx = (a[0] + b[0] + d[0]) / 3.0
    cy = (a[1] + b[1] + d[1]) / 3.0
    for (x, y) in (a, b, d):                  # the underside's panels
        c.line(x, y, cx, cy, rim, every=2)
    c.line(b[0], b[1], d[0], d[1], rim)
    for (x, y) in (a, b, d):
        lx = x + (cx - x) * 0.12
        ly = y + (cy - y) * 0.12
        if glow:
            c.over(c.mellipse(lx, ly + 0.5, 4.5, 7), halo, 0.3)
        c.rect(int(lx) - 1, int(ly) - 1, int(lx) + 1, int(ly) + 2, white)
    span = max(a[0], b[0], d[0]) - min(a[0], b[0], d[0])
    if span >= 40:                            # a big one: a round red light, glowing
        k = min(1.4, span / 60.0)
        if glow:
            c.over(c.mellipse(cx, cy + 0.5, 4.5 * k, 8 * k), red, 0.3)
        c.ellipse(cx, cy + 0.5, 2.2 * k, 3.8 * k, red)
    else:
        c.rect(int(cx) - 1, int(cy) - 1, int(cx) + 1, int(cy) + 2, red)
    return cx, cy


def beam(c, x, y, x0, x1, yb, pen, level=0.25, fade=0.4):
    """a cone of light from (x, y) down to the span x0..x1 at yb, fading"""
    m = c.mpoly([(x - 1, y), (x + 1, y), (x1, yb), (x0, yb)])
    t = np.clip((YS - y) / max(1, yb - y), 0, 1)
    lev = level * (1.0 - fade * t)
    c.p[m & (BAY < lev)] = pen


def night_sky(c, y1, pens=(0, 0, 1, 1, 2), stars=60):
    c.grad(0, y1, list(pens))
    c.stars(0, y1 - 8, [15, 14], stars)


def hills(c, y0, amp, pen, pen2=None, level=0.5, seed=0, bottom=200):
    r = np.random.default_rng(seed)
    ph = r.random(3) * 6.28
    top = y0 + amp * (np.sin(XS[0] / 23.0 + ph[0]) * 0.6 + np.sin(XS[0] / 9.0 + ph[1]) * 0.3
                      + np.sin(XS[0] / 4.0 + ph[2]) * 0.1)
    m = (YS >= top[None, :]) & (YS < bottom)
    c.fill(m, pen, pen2, level)
    return top


def person(c, x, y, pen, cap=None, arm=None, h=22):
    """a standing silhouette, feet at (x, y); cap: a kepi's colour; arm: 'up'"""
    hy = y - h
    c.ellipse(x + 0.5, hy + 2.5, 1.6, 3, pen)                    # head
    if cap is not None:
        c.rect(x - 1, hy - 1, x + 3, hy + 1, cap)
        c.rect(x - 2, hy + 1, x + 3, hy + 2, cap)
    c.poly([(x - 2, hy + 5), (x + 3, hy + 5), (x + 3, y - 9), (x - 2, y - 9)], pen)  # body
    c.rect(x - 2, y - 9, x, y, pen)                              # legs
    c.rect(x + 1, y - 9, x + 3, y, pen)
    if arm == 'up':
        c.line(x + 3, hy + 6, x + 7, hy - 3, pen)
        c.line(x + 4, hy + 6, x + 8, hy - 3, pen)


def seated(c, x, y, suit, skin, hair, s=1.0, shirt=None):
    """a figure behind a table, from the chest up; (x, y) the chest's bottom"""
    c.poly([(x - 6 * s, y), (x + 7 * s, y), (x + 5 * s, y - 14 * s), (x - 4 * s, y - 14 * s)], suit)
    if shirt is not None:
        c.poly([(x - 1 * s, y - 14 * s), (x + 2 * s, y - 14 * s), (x + 0.5, y - 6 * s)], shirt)
    c.rect(x - 1 * s, y - 16 * s, x + 2 * s, y - 13 * s, skin)  # neck
    c.ellipse(x + 0.5, y - 21 * s, 3 * s, 5.5 * s, skin)        # head
    c.poly([(x - 3 * s, y - 22 * s), (x - 2 * s, y - 27 * s), (x + 3 * s, y - 27 * s),
            (x + 4 * s, y - 22 * s), (x + 3 * s, y - 24.5 * s), (x - 2 * s, y - 24.5 * s)], hair)


# ======================================================================= scenes
def eupen():
    """Eupen, a November night: the town on the hills, the road, the patrol
    car stopped, and the triangle low over a field"""
    c = Canvas(seed=29)
    night_sky(c, 104, (0, 0, 1, 1, 2, 2), stars=50)
    hills(c, 96, 4, 1, 0, 0.5, seed=3)                           # far hills
    for k in range(14):                                          # the town's roofs
        x = 4 + k * 7 + (k % 3)
        hgt = 5 + (k * 7) % 6
        c.rect(x, 100 - hgt, x + 6, 104, 0)
        c.poly([(x - 1, 100 - hgt), (x + 3, 96 - hgt), (x + 7, 100 - hgt)], 0)
        for wx in range(x + 1, x + 6, 2):
            if (wx * 13 + k) % 5 < 2:
                c.px(wx, 101 - hgt + 2, 12)
    c.rect(56, 78, 60, 104, 0)                                   # the church: a tower,
    c.ellipse(58, 76, 3, 4, 0)                                   # an onion dome
    c.rect(57, 69, 59, 73, 0)
    c.px(58, 68, 0)
    c.px(58, 84, 12)
    top = hills(c, 108, 3, 3, 0, 0.5, seed=8)                    # the fields
    c.grad(104, 136, [3, 3, 4, 4], c.mrect(0, 104, 160, 136) & (YS >= top[None, :]))
    for k in range(6):                                           # furrows
        c.line(0, 112 + k * 5, 160, 108 + k * 6, 4, every=2)
    c.poly([(70, 104), (76, 104), (120, 136), (84, 136)], 5, 0, 0.6)   # the road
    c.line(73, 106, 102, 136, 6, every=3)
    c.rect(84, 119, 96, 124, 0)                                  # the car, lights on
    c.rect(86, 116, 94, 119, 0)
    c.rect(84, 121, 86, 123, 12)
    c.over(c.mpoly([(85, 121), (70, 112), (66, 118)]), 12, 0.25)
    c.px(90, 115, 8)
    a, b, d = (122, 34), (86, 62), (156, 68)
    triangle(c, a, b, d)
    pal = [0, 1, 2, 9, 0, 13, 12, 6, 2, 0, 0, 0, 24, 25, 25, 26]
    return c.done(pal, [RED_PULSE, (1, 8, 6, [2, 11])])


def gendarmes():
    """two gendarmes by their car, looking up: the triangle's beam on the field"""
    c = Canvas(seed=30)
    night_sky(c, 96, (0, 0, 1, 1, 2), stars=40)
    hills(c, 90, 3, 1, seed=5, bottom=136)
    top = hills(c, 96, 2, 3, 0, 0.6, seed=11, bottom=136)
    a, b, d = (54, 14), (20, 38), (100, 42)
    beam(c, 58, 36, 22, 104, 108, 13, 0.38, 0.6)
    lit = c.mellipse(62, 108, 44, 10) & (YS >= top[None, :])
    c.fill(lit, 5, 3, 0.6)
    c.fill(c.mellipse(62, 108, 26, 5) & lit, 13, 5, 0.5)
    triangle(c, a, b, d)
    c.grad(114, 136, [4, 0, 0], c.mrect(0, 114, 160, 136))          # the near ground
    c.poly([(104, 132), (108, 120), (114, 114), (136, 114), (142, 120),  # the car
            (156, 122), (158, 132)], 0)
    c.rect(116, 116, 124, 120, 1)                                # its windows,
    c.rect(126, 116, 134, 120, 1)
    c.rect(123, 111, 127, 114, 8)                                # its blue light
    c.over(c.mellipse(125, 112, 9, 7), 8, 0.25)
    c.ellipse(111, 132, 4, 4, 0)
    c.ellipse(150, 132, 4, 4, 0)
    c.rect(155, 124, 158, 127, 12)                               # a headlight
    person(c, 74, 134, 0, cap=0, arm='up', h=34)                 # against the lit field
    person(c, 62, 135, 0, cap=0, h=32)
    pal = [0, 1, 2, 9, 1, 22, 0, 6, 11, 0, 0, 0, 24, 25, 25, 26]
    return c.done(pal, [RED_PULSE, (1, 8, 6, [2, 20])])


def radar():
    """a radar scope (its sweep turns: pens 8-13) and two F-16s chasing"""
    c = Canvas(seed=31)
    night_sky(c, 136, (0, 0, 0, 1, 1, 2), stars=40)
    cx, cy, R = 36, 68, 58                                       # the scope
    c.ellipse(cx, cy, R / 2 + 3, R + 5, 5)
    c.ellipse(cx, cy, R / 2 + 1, R + 2, 6)
    scope = c.mellipse(cx, cy, R / 2, R)
    ang = (np.degrees(np.arctan2((YS + 0.5 - cy), (XS + 0.5 - cx) * 2)) + 360) % 360
    c.p[scope] = (8 + (ang[scope] // 15).astype(int) % 6)
    r = np.sqrt(((XS + 0.5 - cx) * 2) ** 2 + (YS + 0.5 - cy) ** 2)
    for k in (0.33, 0.66):
        ring = scope & (abs(r - R * k) < 0.8)
        c.p[ring] = 14
    c.p[scope & ((abs(XS + 0.5 - cx) < 0.5) | (abs(YS + 0.5 - cy) < 0.5))] = 14
    for (bx, by) in ((44, 40), (46, 43)):                        # the echoes
        c.rect(bx, by, bx + 1, by + 2, 15)
    c.rect(26, 86, 27, 88, 15)
    # the jets, from behind and below, afterburners on
    for (jx, jy, s) in ((104, 92, 1.0), (134, 76, 0.7)):
        pts = [(0, -4), (2, -1), (11, 2), (11, 3), (2, 2), (1, 5), (4, 8), (4, 9),
               (0, 8), (-4, 9), (-4, 8), (-1, 5), (-2, 2), (-11, 3), (-11, 2), (-2, -1)]
        c.poly([(jx + x * s, jy + y * s * 1.6) for x, y in pts], 4)
        c.over(c.mellipse(jx, jy + 10 * s * 1.6, 3 * s + 1, 6 * s), 3, 0.45)
        c.ellipse(jx, jy + 9 * s * 1.6, 1.5 * s + 0.5, 3 * s, 15)
    a, b, d = (118, 16), (106, 24), (130, 25)                    # far ahead
    triangle(c, a, b, d, glow=False)
    pal = [0, 1, 2, 15, 13, 13, 0, 6, 18, 22, 9, 9, 9, 9, 22, 24]
    sweep = (2, 8, 2, [18, 22, 9, 9, 9, 9])
    return c.done(pal, [RED_PULSE, sweep])


def photo():
    """the photograph of April 1990, on a desk, under a magnifying glass"""
    c = Canvas(seed=32)
    c.grad(0, 136, [3, 3, 4, 4], c.mrect(0, 0, 160, 136))       # the desk
    for k in range(12):
        c.line(0, 8 + k * 11, 160, 2 + k * 12, 4, every=1)
    corners = [(30, 14), (118, 6), (128, 120), (40, 128)]
    c.poly([(x + 3, y + 5) for x, y in corners], 0)              # shadow
    c.poly(corners, 13)                                          # the print's border
    inner = [(36, 20), (113, 13), (121, 105), (44, 112)]
    m = c.mpoly(inner)
    c.noise(m, [0, 1, 2], [0.72, 0.22, 0.06])                    # grainy night
    a, b, d = (76, 46), (54, 80), (100, 74)
    c.poly([a, b, d], 0)
    for (x, y) in (a, b, d):
        x += ((76 + 54 + 100) / 3 - x) * 0.15
        y += ((46 + 80 + 74) / 3 - y) * 0.15
        c.over(c.mellipse(x, y, 5, 8), 14, 0.45)
        c.ellipse(x, y, 2, 3.5, 15)
    c.ellipse(76.5, 68, 2, 3.5, 7)
    c.over(c.mellipse(76.5, 68, 5, 8), 7, 0.25)
    c.p[m & (c.rng.random((H, W)) < 0.03)] = 14                  # dust
    c.ellipse(138, 98, 15, 28, 5)                                # the magnifier
    c.ellipse(138, 98, 12, 23, 6)
    c.over(c.mellipse(134, 90, 5, 8), 15, 0.3)
    c.poly([(146, 120), (150, 117), (160, 134), (156, 136)], 5)
    pal = [0, 1, 2, 3, 15, 0, 1, 6, 0, 0, 0, 0, 0, 25, 13, 26]
    pal[5] = 13
    pal[6] = 14
    return c.done(pal, [RED_PULSE])


def tvshow():
    """the TV round table of 1994: a studio, a screen with the triangle, five
    guests at a curved table, the lights, a camera, the audience's heads"""
    c = Canvas(seed=33)
    c.grad(0, 96, [1, 1, 2, 1], c.mrect(0, 0, 160, 96))          # the studio wall
    for x in range(8, 160, 20):                                  # its panels
        c.rect(x, 6, x + 1, 92, 0)
    for x in (24, 136):                                          # spotlights
        c.rect(x - 2, 0, x + 3, 3, 13)
        beam(c, x, 3, x - 16, x + 16, 92, 9, 0.35, 0.7)
    c.rect(54, 6, 108, 44, 13)                                   # the big screen
    c.grad(8, 42, [0, 1, 2], c.mrect(56, 8, 106, 42))
    c.stars(9, 36, [15], 12, c.mrect(56, 8, 106, 42))
    triangle(c, (82, 14), (68, 34), (96, 34), glow=False)
    c.grad(92, 136, [5, 4, 4, 0], c.mrect(0, 92, 160, 136))      # the floor
    guests = [(22, 96, 2, 10, 0, 14), (52, 91, 11, 12, 3, 14), (81, 89, 0, 10, 13, 14),
              (110, 91, 6, 12, 0, 14), (139, 96, 13, 10, 3, 0)]
    for (x, y, suit, skin, hair, shirt) in guests:
        seated(c, x, y, suit, skin, hair, s=1.35, shirt=shirt)
    table = c.mpoly([(4, 98), (40, 86), (80, 84), (120, 86), (156, 98), (150, 112),
                     (112, 104), (80, 102), (48, 104), (10, 112)])
    c.fill(table, 12)
    c.fill(table & (YS > 101), 3, 12, 0.3)
    for (x, y, *_r) in guests:                                   # glasses of water
        c.rect(x + 4, y - 3, x + 5, y, 14)
    for k in range(9):                                           # the audience
        hx = 8 + k * 18 + (k % 2) * 5
        c.ellipse(hx, 132, 5, 8, 0)
        c.rect(hx - 7, 132, hx + 8, 136, 0)
    c.rect(0, 108, 20, 122, 0)                                   # a camera
    c.rect(16, 104, 26, 112, 0)
    c.rect(20, 106, 24, 110, 1)
    c.px(2, 110, 7)
    pal = [0, 1, 2, 3, 5, 14, 3, 6, 0, 13, 16, 25, 15, 13, 26, 26]
    return c.done(pal, [RED_PULSE])


def phoenix():
    """Phoenix, 13 March 1997: the desert mountains, the city's lights, and a
    V of lights a mile wide gliding over them"""
    c = Canvas(seed=34)
    night_sky(c, 100, (0, 0, 1, 1, 4, 5), stars=50)              # the city's glow
    hills(c, 80, 9, 0, seed=21, bottom=100)                      # the mountains
    c.poly([(92, 100), (106, 70), (112, 76), (121, 62), (133, 80), (150, 100)], 0)
    c.grad(96, 136, [0, 0, 1], c.mrect(0, 96, 160, 136))
    for _ in range(460):                                         # the city's grid
        x = int(c.rng.integers(0, 160))
        y = int(97 + (c.rng.random() ** 1.6) * 39)
        if (x + y) % 2 == 0 or c.rng.random() < 0.3:
            c.px(x, y, [12, 13, 6, 15][int(c.rng.integers(0, 4))])
    for k in range(5):                                           # avenues
        c.line(0, 103 + k * 7, 160, 101 + k * 8, 12, every=4)
    cx, cy = 76, 30                                              # the V
    pts = [(cx + dx, cy + abs(dx) * 0.45) for dx in (-60, -40, -20, 0, 20, 40, 60)]
    c.poly([(pts[0][0], pts[0][1] - 2), (cx, cy - 4), (pts[-1][0], pts[-1][1] - 2),
            (pts[-1][0], pts[-1][1] + 2), (cx, cy + 6), (pts[0][0], pts[0][1] + 2)], 1, 0, 0.5)
    for (x, y) in pts:
        c.over(c.mellipse(x, y, 4, 7), 14, 0.35)
        c.ellipse(x, y, 1.5, 3, 15)
    pal = [0, 1, 2, 0, 4, 5, 15, 6, 0, 0, 0, 0, 24, 25, 15, 25]
    return c.done(pal, [])


def mcpc_head(c, cx, top, height, pen, eyepen, glow=None):
    """the MCPC's wire-frame head (The Wrath of the MCPC), in mode 0"""
    from mkboss import load_head
    secs = load_head(os.path.join(HERE, 'mcpchead.txt'))
    sy = height / 135.0
    sx = sy / 2.0
    if glow is not None:
        c.over(c.mellipse(cx, top + height * 0.5, 48 * sx + 6, height * 0.6), glow, 0.25)
    for name, p in (('HEAD', pen), ('EYES', eyepen)):
        for side in (1, -1):
            for pl in secs[name]:
                for a, b in zip(pl, pl[1:]):
                    c.line(cx + side * a[0] * sx, top + (135 - a[1]) * sy,
                           cx + side * b[0] * sx, top + (135 - b[1]) * sy, p)
    for side in (1, -1):                                        # the pupils
        c.rect(int(cx + side * 26 * sx) - 1, int(top + 44 * sy), int(cx + side * 26 * sx) + 1,
               int(top + 44 * sy) + 2, eyepen)


def city(c, y0, pen, lit, seed=5, ruined=False, fire=None):
    """a skyline from y0 down: towers, lit windows; ruined: broken tops, fires"""
    r = np.random.default_rng(seed)
    x = 0
    while x < 160:
        w = int(r.integers(5, 12))
        h = int(r.integers(10, 38))
        if ruined:
            pts = [(x, 136), (x, y0 - h + int(r.integers(0, 8))), (x + w // 3, y0 - h - 3),
                   (x + w // 2, y0 - h + int(r.integers(4, 12))), (x + w, y0 - h + int(r.integers(0, 10))),
                   (x + w, 136)]
            c.poly(pts, pen)
        else:
            c.rect(x, y0 - h, x + w, 136, pen)
            if r.random() < 0.3:
                c.rect(x + w // 2, y0 - h - 6, x + w // 2 + 1, y0 - h, pen)
        for wy in range(y0 - h + 3, 132, 4):
            for wx in range(x + 1, x + w - 1, 2):
                if r.random() < (0.12 if ruined else 0.35):
                    c.px(wx, wy, lit)
        if ruined and fire is not None and r.random() < 0.5:
            fx_, fy = x + w // 2, y0 - h + 6
            c.over(c.mellipse(fx_, fy, 4, 10), fire[0], 0.5)
            c.ellipse(fx_, fy + 2, 1.5, 4, fire[1])
        x += w + int(r.integers(0, 3))


def prize():
    """2021: the special prize for the BEST AI -- a cup on a podium, a
    monitor with the MCPC on it, spotlights, confetti"""
    from cpcgfx import text_pixels0
    c = Canvas(seed=21)
    c.grad(0, 136, [0, 1, 1, 5], c.mrect(0, 0, 160, 136))
    for x in (20, 140):
        beam(c, x, 0, x - 30, x + 30, 120, 2, 0.4, 0.6)
    c.rect(40, 108, 120, 136, 4)                                 # the podium
    c.rect(40, 108, 120, 111, 13)
    c.rect(12, 52, 54, 96, 13)                                   # the monitor
    c.rect(15, 55, 51, 91, 0)
    mcpc_head(c, 33, 57, 32, 9, 10)
    c.rect(28, 96, 38, 104, 13)
    c.rect(22, 104, 44, 108, 13)
    cx = 92                                                      # the cup
    c.ellipse(cx, 50, 16, 26, 12, 3, 0.75)
    c.rect(cx - 16, 24, cx + 17, 50, 0)
    c.rect(cx - 16, 36, cx + 17, 50, 12)
    c.ellipse(cx, 50, 16, 26, 12, 3, 0.75)
    c.fill(c.mellipse(cx, 50, 16, 26) & (YS < 50) & (YS >= 36), 12)
    c.rect(cx - 16, 32, cx + 17, 36, 0)
    c.ellipse(cx, 36, 16, 4, 3)
    c.ellipse(cx, 36, 14, 3, 0)
    c.over(c.mrect(cx - 10, 40, cx - 6, 70), 15, 0.6)             # a shine
    for side in (-1, 1):
        c.ellipse(cx + side * 19, 52, 4, 10, 12)
        c.ellipse(cx + side * 19, 52, 2, 6, 1)
    c.rect(cx - 2, 76, cx + 3, 92, 12)
    c.rect(cx - 9, 92, cx + 10, 100, 3)
    c.rect(cx - 12, 100, cx + 13, 108, 12)
    text_pixels0(c.p, 'BEST AI!', 48, 6, 14, scale=1)
    for _ in range(70):                                          # confetti
        x = int(c.rng.integers(0, 160))
        y = int(c.rng.integers(0, 104))
        if c.p[y][x] in (0, 1, 5):
            c.p[y][x] = int(c.rng.choice([6, 8, 11, 14]))
    pal = [0, 1, 2, 15, 3, 4, 6, 6, 21, 15, 18, 20, 24, 13, 24, 26]
    return c.done(pal, [(2, 8, 5, [21, 20, 24])])


def newjersey():
    """New Jersey, November 2024: a suburban street, and lights over it --
    the drones, and a triangle among them"""
    c = Canvas(seed=24)
    night_sky(c, 108, (0, 0, 1, 1, 2), stars=30)
    for (x, y, k) in [(int(c.rng.integers(0, 160)), int(c.rng.integers(4, 80)), k) for k in range(26)]:
        c.rect(x, y, x + 1, y + 2, 8 + k % 4)                     # drones: blinking
    a, b, d = (104, 26), (84, 42), (130, 44)
    triangle(c, a, b, d)
    c.grad(108, 136, [0, 4], c.mrect(0, 108, 160, 136))          # the lawns, the road
    c.rect(0, 126, 160, 136, 5, 0, 0.5)
    for k in range(6):                                           # houses
        x = 2 + k * 27
        c.rect(x, 94, x + 22, 120, 1)
        c.poly([(x - 2, 95), (x + 11, 82), (x + 24, 95)], 0)
        c.rect(x + 3, 100, x + 8, 106, 12)
        c.rect(x + 14, 100, x + 19, 106, 12 if k % 2 else 1)
        c.rect(x + 9, 108, x + 13, 120, 0)
        for t in range(0, 24, 2):                                # their lights
            c.px(x - 1 + t, 95 - (t if t < 12 else 24 - t) * 13 // 12, 8 + (t // 2) % 4)
    c.rect(150, 60, 152, 120, 0)                                 # a pole
    c.rect(146, 60, 156, 62, 0)
    pal = [0, 1, 2, 0, 9, 13, 0, 6, 6, 18, 26, 24, 24, 25, 25, 26]
    pal[1] = 1
    lights = (2, 8, 8, [6, 18, 26, 24])
    return c.done(pal, [RED_PULSE, lights])


def alien_sky(c, y1):
    c.grad(0, y1, [0, 0, 1, 4, 5, 5])
    c.stars(0, y1 - 20, [15, 14], 40)


def spires(c, y0, pen, hi, n=14, seed=3):
    r = np.random.default_rng(seed)
    for k in range(n):
        depth = r.random()
        x = int(r.integers(0, 160))
        h = int(8 + depth * 40)
        w = 1 + depth * 3
        yb = y0 + int(depth * 30)
        c.poly([(x - w, yb), (x, yb - h), (x + w + 1, yb)], pen)
        c.line(x, yb - h, x, yb - h + 3, hi)


def gate():
    """the MCPC's world: a field of spires, and the gate on the horizon
    (its glow turns: pens 8-13)"""
    c = Canvas(seed=40)
    alien_sky(c, 92)
    cx, cy = 80, 60
    ring = c.mellipse(cx, cy, 22, 40) & ~c.mellipse(cx, cy, 16, 30)
    ang = (np.degrees(np.arctan2(YS + 0.5 - cy, (XS + 0.5 - cx) * 2)) + 360) % 360
    c.p[ring] = 8 + (ang[ring] // 30).astype(int) % 6
    c.rgrad(cx, cy, 16, 30, [15, 14, 2, 1], c.mellipse(cx, cy, 16, 30))
    c.rect(cx - 24, 96, cx + 25, 100, 6)                          # its base
    c.grad(92, 136, [6, 3, 3, 0], c.mrect(0, 92, 160, 136))       # the plain
    for k in range(7):
        c.line(80, 92, -40 + k * 40, 136, 9, every=1)
    for y in (96, 101, 108, 118, 132):
        c.line(0, y, 160, y, 9, every=1)
    spires(c, 100, 0, 9, n=16)
    pal = [0, 1, 2, 3, 4, 5, 6, 6, 18, 9, 9, 22, 18, 20, 23, 26]
    pal[3], pal[4], pal[5], pal[6] = 1, 4, 5, 0
    glow = (2, 8, 3, [26, 20, 18, 9, 9, 18])
    return c.done(pal, [glow])


def mcpc_mad():
    """the MCPC, furious: its head in red, eyes burning"""
    c = Canvas(seed=41)
    c.grad(0, 136, [0, 0, 1, 0], c.mrect(0, 0, 160, 136))
    mcpc_head(c, 80, 6, 124, 6, 7, glow=3)
    for side in (-1, 1):                                         # Wrath's polygons
        ox, oy = 80 + side * 54, 64
        pts = [(ox + 12 * math.sin(k * 2 * math.pi / 7), oy - 24 * math.cos(k * 2 * math.pi / 7))
               for k in range(7)]
        for k in range(7):
            for j in (1, 3):
                x0, y0 = pts[k]
                x1, y1 = pts[(k + j) % 7]
                c.line(x0, y0, x1, y1, 2)
    pal = [0, 1, 2, 3, 0, 0, 6, 15, 0, 0, 0, 0, 0, 0, 0, 0]
    pal[3] = 3
    return c.done(pal, [(1, 7, 4, [6, 24, 15, 26]), (1, 6, 20, [6, 3])])


def invasion():
    """down the tunnel: the triangles come at us"""
    c = Canvas(seed=42)
    cx, cy = 80, 64
    c.rgrad(cx, cy, 100, 90, [0, 4, 4, 5], c.mrect(0, 0, 160, 136))
    for k in range(10):                                         # the tunnel's frames
        f = 0.82 ** k
        hw, hh = 78 * f, 66 * f
        pen = 2 if k < 3 else 3
        c.line(cx - hw, cy - hh, cx + hw, cy - hh, pen)
        c.line(cx - hw, cy + hh, cx + hw, cy + hh, pen)
        c.line(cx - hw, cy - hh, cx - hw, cy + hh, pen)
        c.line(cx + hw, cy - hh, cx + hw, cy + hh, pen)
    for (sx, sy) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        c.line(cx + sx * 78, cy + sy * 66, cx + sx * 78 * 0.13, cy + sy * 66 * 0.13, 3)
    for (x, y, sz) in ((80, 62, 4), (70, 72, 6), (94, 54, 9), (58, 48, 13), (108, 82, 19), (42, 92, 26)):
        a, b, d = (x, y - sz * 0.6), (x - sz, y + sz * 0.5), (x + sz, y + sz * 0.5)
        triangle(c, a, b, d, rim=13, glow=sz > 12)
    pal = [0, 0, 18, 9, 1, 2, 0, 6, 0, 0, 0, 0, 0, 13, 25, 26]
    return c.done(pal, [RED_PULSE])


def earth():
    """they are through: the Earth, and triangles coming out of the portal"""
    c = Canvas(seed=43)
    c.rect(0, 0, 160, 136, 0)
    c.stars(0, 136, [15, 14], 80)
    g = c.mellipse(96, 150, 70, 100)                             # the Earth
    c.rgrad(70, 110, 120, 160, [11, 11, 10, 2, 1], g)
    for _ in range(9):                                           # land
        x, y = int(c.rng.integers(40, 150)), int(c.rng.integers(60, 136))
        c.fill(c.mellipse(x, y, int(c.rng.integers(5, 14)), int(c.rng.integers(6, 16))) & g, 9, 12, 0.6)
    for _ in range(10):                                          # clouds
        x, y = int(c.rng.integers(30, 150)), int(c.rng.integers(56, 136))
        c.over(c.mellipse(x, y, int(c.rng.integers(6, 16)), 4) & g, 13, 0.55)
    c.over(g & ~c.mellipse(96, 150, 67, 96), 14, 0.7)            # the air's glow
    cx, cy = 28, 26                                              # the portal, small
    m = c.mellipse(cx, cy, 14, 22)
    ang = (np.degrees(np.arctan2(YS + 0.5 - cy, (XS + 0.5 - cx) * 2)) + 360) % 360
    r = np.sqrt(((XS + 0.5 - cx) / 14) ** 2 + ((YS + 0.5 - cy) / 22) ** 2)
    c.p[m] = (3 + ((r[m] * 6 + ang[m] / 60).astype(int) % 3))
    for (x, y, sz) in ((44, 38, 4), (58, 52, 6), (74, 46, 5), (66, 70, 8), (88, 62, 7)):
        triangle(c, (x, y - sz * 0.6), (x - sz, y + sz * 0.5), (x + sz, y + sz * 0.5), glow=False)
    pal = [0, 1, 2, 4, 5, 8, 0, 6, 0, 9, 2, 11, 21, 13, 23, 26]
    pal[9], pal[12] = 9, 18
    return c.done(pal, [RED_PULSE, (2, 3, 3, [4, 8, 5])])


def arsenal():
    """our best: laser guns, the golden dome over the city, the quantum bombs"""
    c = Canvas(seed=44)
    night_sky(c, 110, (0, 0, 1, 1, 2), stars=40)
    dome = c.mellipse(80, 112, 74, 100) & (YS < 112)
    c.over(dome, 12, 0.22)
    c.fill(dome & ~c.mellipse(80, 112, 72, 97) & (YS < 112), 12, 3, 0.6)
    city(c, 112, 0, 14, seed=9)
    c.rect(0, 112, 160, 136, 1, 0, 0.5)
    for (x, tx) in ((14, 40), (146, 116)):                       # laser guns
        c.poly([(x - 6, 136), (x - 4, 124), (x + 5, 124), (x + 7, 136)], 13)
        c.rect(x - 1, 112, x + 2, 126, 13)
        c.line(x, 112, tx, 4, 6)
        c.line(x + 1, 112, tx + 1, 4, 15)
    for k, (x, y) in enumerate(((52, 30), (108, 22))):           # quantum bombs, rising
        c.ellipse(x, y, 4, 8, 13)
        c.poly([(x - 4, y + 6), (x + 5, y + 6), (x + 3, y + 12), (x - 2, y + 12)], 5)
        c.over(c.mellipse(x, y + 16, 3, 6), 3, 0.5)
        c.rect(x - 1, y - 2, x + 2, y + 1, 9)
    pal = [0, 1, 2, 15, 0, 13, 6, 6, 0, 20, 0, 0, 24, 13, 24, 26]
    return c.done(pal, [(1, 9, 3, [20, 26, 11])])


def mcpc_face():
    """the sky over the city tears open: the MCPC's face of light"""
    c = Canvas(seed=45)
    night_sky(c, 110, (0, 0, 1, 1, 5), stars=30)
    rift = c.mpoly([(40, 0), (58, 14), (48, 34), (64, 60), (56, 84), (80, 104), (104, 82),
                    (96, 58), (110, 36), (100, 14), (120, 0)])
    c.rgrad(80, 50, 46, 70, [3, 3, 4, 5, 1], rift)
    mcpc_head(c, 80, 4, 98, 15, 9)
    c.fill(rift & ~c.mpoly([(43, 0), (60, 14), (51, 34), (66, 60), (59, 83), (80, 101),
                             (101, 81), (93, 58), (107, 36), (97, 14), (117, 0)]), 14)
    city(c, 128, 0, 12, seed=4)
    pal = [0, 1, 2, 0, 4, 5, 0, 6, 0, 18, 0, 0, 24, 0, 23, 15]
    pal[3] = 0
    return c.done(pal, [(1, 9, 5, [18, 24, 26, 24]), (1, 14, 7, [23, 26, 20])])


def shade_x(c, m, pens, bias=0.0, x0=None, x1=None):
    """the pens across a mask's width, left (lit) to right, dithered"""
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return
    x0 = xs.min() if x0 is None else x0
    x1 = xs.max() if x1 is None else x1
    t = np.clip((XS - x0) / max(1, x1 - x0) + bias, 0, 0.999) * (len(pens) - 1)
    i = np.floor(t).astype(int)
    idx = np.minimum(len(pens) - 1, i + ((t - i) > BAY))
    c.p[m] = np.array(pens)[idx][m]


def limb(c, pts, w):
    """a thick polyline as a mask (w: half-width in pixels, x counted double)"""
    m = np.zeros_like(c.p, dtype=bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = (x1 - x0) * 2.0, (y1 - y0)
        l = max(1e-6, (dx * dx + dy * dy) ** 0.5)
        nx, ny = -dy / l * w / 2.0, dx / l * w
        m |= c.mpoly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)])
        m |= c.mellipse(x1, y1, w / 2.0 + 0.3, w + 0.3)
    return m

def woman_happy(c, cx=126, cy=50):
    """the woman of the covers, happy now: smiling, waving, a hand on her hip,
    in a fitted dress; lit by the dawn from the left. Pens: skin 6 3 4,
    hair 4 7 9, dress 13 12 11 15, sash 7"""
    SKIN = [6, 6, 3, 4]
    # hair, behind: long, to the shoulders
    hair = c.mellipse(cx, cy - 3, 10.5, 20) | c.mpoly(
        [(cx - 10, cy - 6), (cx + 10, cy - 6), (cx + 11, cy + 14), (cx + 13, cy + 30), (cx + 9, cy + 34),
         (cx + 5, cy + 24), (cx - 5, cy + 24), (cx - 9, cy + 35), (cx - 14, cy + 32), (cx - 11, cy + 14)])
    shade_x(c, hair, [4, 7, 7, 7, 9])
    # her figure, in a fitted dress: shoulders, a waist, the hips
    fig = c.mpoly([(cx - 4, cy + 25), (cx - 13, cy + 28), (cx - 17, cy + 33), (cx - 16, cy + 44),
                   (cx - 15, cy + 53), (cx - 11, cy + 62), (cx - 9, cy + 68), (cx - 13, cy + 76),
                   (cx - 17, 136), (cx + 17, 136), (cx + 13, cy + 76), (cx + 9, cy + 68),
                   (cx + 11, cy + 62), (cx + 15, cy + 53), (cx + 16, cy + 44), (cx + 17, cy + 33),
                   (cx + 13, cy + 28), (cx + 4, cy + 25)])
    shade_x(c, fig, SKIN, bias=0.05)
    neck = c.mpoly([(cx - 3.5, cy + 8), (cx + 3.5, cy + 8), (cx + 4, cy + 28), (cx - 4, cy + 28)])
    shade_x(c, neck, [6, 3, 3, 4], bias=0.1)
    c.over(neck & (YS < cy + 18), 4, 0.5)                    # under the chin
    dress = fig & ~c.mellipse(cx, cy + 25, 5.5, 7)            # a round neckline
    dress |= limb(c, [(cx - 15, cy + 34), (cx - 18, cy + 39)], 3.6)   # cap sleeves
    dress |= limb(c, [(cx + 15, cy + 34), (cx + 19, cy + 29)], 3.6)
    shade_x(c, dress, [13, 12, 11, 15], x0=cx - 18, x1=cx + 18)
    c.over(dress & c.mellipse(cx, cy + 52, 14, 3) & (YS > cy + 51), 11, 0.4)   # the bodice's seam
    c.fill(fig & (YS >= cy + 67) & (YS < cy + 70), 7)         # a red sash at the waist
    c.fill(fig & (YS == cy + 69) & (XS > cx), 9)
    for (x0, x1) in ((cx - 4, cx - 7), (cx + 3, cx + 6), (cx + 9, cx + 13)):
        c.line(x0, cy + 72, x1, 135, 15 if x0 > cx else 11, every=2)    # the skirt's folds

    def outlined(parts):
        edge = np.zeros_like(fig)
        for m in parts:
            edge |= m
        ring = np.zeros_like(edge)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ring |= np.roll(np.roll(edge, dy, 0), dx, 1)
        c.fill(ring & ~edge, 9)

    # her right arm, the hand on her hip
    arm2 = limb(c, [(cx - 17, cy + 37), (cx - 23, cy + 53), (cx - 13, cy + 67)], 2.8)
    hand2 = c.mellipse(cx - 12.5, cy + 67, 2.6, 3.5)
    outlined([arm2, hand2])
    shade_x(c, arm2 | hand2, [6, 6, 3, 4])
    c.fill(limb(c, [(cx - 15, cy + 34), (cx - 18, cy + 39)], 3.6), 13, 12, 0.5)
    # the waving arm: shoulder, elbow, the hand up; a dark edge against the sky
    path = [(cx + 16, cy + 33), (cx + 25, cy + 20), (cx + 26, cy + 1)]
    arm = limb(c, path, 3.0)
    hand = c.mellipse(cx + 26, cy - 5, 3.3, 5.5)
    for k, top in enumerate((-12, -15, -15, -13)):            # four fingers, spread a little
        hand |= c.mrect(cx + 24 + k, cy + top, cx + 25 + k, cy - 6)
    thumb = limb(c, [(cx + 23, cy - 3), (cx + 21, cy - 8)], 1.4)
    outlined([arm, hand, thumb])
    shade_x(c, arm, [6, 6, 3, 4], bias=-0.05)
    shade_x(c, hand | thumb, [6, 6, 6, 3])
    for k in (1, 3):
        c.line(cx + 24 + k, cy - 12, cx + 24 + k, cy - 9, 4)  # between the fingers
    sleeve = limb(c, [(cx + 15, cy + 34), (cx + 19, cy + 29)], 3.6)
    shade_x(c, sleeve, [12, 11, 15], x0=cx + 12, x1=cx + 22)
    # the face
    face = c.mellipse(cx, cy - 2, 7, 15.5) | c.mpoly([(cx - 7, cy - 2), (cx - 6, cy + 8), (cx - 2, cy + 14),
                                                       (cx + 2, cy + 14), (cx + 6, cy + 8), (cx + 7, cy - 2)])
    shade_x(c, face, [6, 6, 6, 3], bias=0.0)
    c.over(face & ~c.mellipse(cx - 1.5, cy, 7, 16), 3, 0.6)   # the shaded side
    # bangs, swept from a parting on the right
    bangs = c.mpoly([(cx - 8, cy - 2), (cx - 7, cy - 12), (cx - 2, cy - 17), (cx + 3, cy - 18),
                     (cx + 8, cy - 13), (cx + 8, cy - 5), (cx + 5, cy - 10), (cx + 2, cy - 11),
                     (cx - 2, cy - 9), (cx - 5, cy - 6)])
    shade_x(c, bangs, [4, 7, 7, 9], x0=cx - 10, x1=cx + 10)
    for (x0, y0, x1, y1) in ((cx - 6, cy - 12, cx - 2, cy - 16), (cx - 3, cy - 18, cx - 7, cy - 22),
                             (cx + 2, cy - 21, cx - 2, cy - 24)):
        c.line(x0, y0, x1, y1, 6)                             # the shine on her hair
    for (x0, y0, x1, y1) in ((cx + 9, cy + 2, cx + 11, cy + 26), (cx - 9, cy + 4, cx - 12, cy + 28)):
        c.line(x0, y0, x1, y1, 9)                             # strands
    # eyes: open, smiling, looking at us
    ey = cy - 2
    for e, side in ((cx - 3.5, -1), (cx + 3.5, 1)):
        e = int(round(e))
        for dx in (-1, 0, 1):
            c.px(e + dx, ey - 1, 0)                           # the lash line
        c.px(e + 2 * side, ey - 2, 0)                         # its flick
        c.px(e - 1, ey, 13)
        c.px(e, ey, 1)
        c.px(e + 1, ey, 13)
        c.px(e, ey + 1, 8)
        c.px(e - side, ey + 1, 6)
        for dx, dy in ((-1, -4), (0, -5), (1, -5), (2 * side, -4)):
            c.px(e + dx if side > 0 else e - dx, ey + dy, 9)  # raised brows
    c.px(cx + 1, cy + 2, 3)                                   # the nose
    c.px(cx + 1, cy + 3, 3)
    c.px(cx, cy + 4, 4)
    for bx in (cx - 4.5, cx + 4.5):                           # cheeks
        c.over(c.mellipse(bx, cy + 4.5, 1.6, 2.5), 3, 0.5)
    my = cy + 7                                               # a wide, open smile
    c.px(cx - 4, my, 9)
    c.px(cx + 4, my, 9)
    for dx in range(-3, 4):
        c.px(cx + dx, my + 1, 13 if abs(dx) < 3 else 9)
    for dx in range(-2, 3):
        c.px(cx + dx, my + 2, 9 if abs(dx) == 2 else 7)
    for dx in range(-1, 2):
        c.px(cx + dx, my + 3, 7)

def wreck(c):
    """the triangle, crashed in front of the sun: backlit, its rim catching
    the light, the tip broken off beside it; smoke; embers in pen 15"""
    smoke = c.mpoly([(36, 104), (48, 104), (70, 50), (66, 26), (50, 34), (36, 70)])
    t = np.clip((104 - YS) / 78.0, 0, 1)
    c.p[smoke & (BAY < 0.55 * (1 - t))] = 10
    A, B = (2, 134), (70, 131)
    brk = [(34, 104), (38, 107), (41, 103), (45, 108), (49, 104), (53, 106)]   # the break
    c.poly([A] + brk + [B], 0)
    c.line(A[0], A[1], brk[0][0], brk[0][1], 6)               # the rim, lit from behind
    c.line(B[0], B[1], brk[-1][0], brk[-1][1], 4)
    for (x0, y0), (x1, y1) in zip(brk, brk[1:]):              # embers along the break
        c.line(x0, y0, x1, y1, 14)
    body = c.mpoly([A] + brk + [B])
    c.over(body & (YS < 120), 8, 0.35)                        # the dawn on its hull
    c.over(body & (YS < 112), 8, 0.6)
    ctr = (40, 122)
    for (x, y) in (A, B, (43, 105)):
        c.line(x, y, ctr[0], ctr[1], 10, every=2)             # the panels
    c.over(c.mellipse(44, 104, 9, 6), 4, 0.3)                 # the glow of the break
    c.rect(9, 129, 11, 131, 10)                               # dead lights
    c.rect(61, 127, 63, 129, 10)
    c.ellipse(40, 122.5, 2.2, 3.5, 9)                         # the red one, out
    tip = [(74, 134), (86, 115), (93, 135)]                  # the tip, on its side
    c.poly(tip, 0)
    c.line(tip[0][0], tip[0][1], tip[1][0], tip[1][1], 6)
    c.line(tip[1][0], tip[1][1], tip[2][0], tip[2][1], 4)
    c.rect(85, 119, 87, 121, 10)
    for (x, y) in ((76, 133), (81, 130), (90, 133)):
        c.px(x, y, 14)
    c.poly([(0, 136), (6, 131), (24, 133), (34, 136)], 9)     # the furrow it dug
    c.poly([(56, 136), (66, 132), (74, 136)], 9)


def victory():
    """dawn: the city saved, the woman of the covers waving, happy, and a
    triangle broken on the ground. Pen 14: the embers, flickering"""
    c = Canvas(seed=46)
    c.grad(0, 118, [8, 1, 2, 3, 4, 5])
    c.ellipse(52, 116, 16, 30, 5, 6, 0.5)                     # the sun
    c.ellipse(52, 116, 11, 22, 6)
    for k in range(5):
        c.line(52, 112, 52 + (k - 2) * 36, 0, 6, every=3)
    city(c, 118, 8, 6, seed=4)
    c.grad(116, 136, [8, 0, 0], c.mrect(0, 116, 160, 136))
    for (x, y) in ((18, 30), (26, 24), (32, 33)):             # birds
        c.line(x - 2, y - 1, x, y, 0)
        c.line(x, y, x + 2, y - 1, 0)
    wreck(c)
    woman_happy(c)
    pal = [0, 2, 11, 16, 15, 24, 25, 6, 1, 3, 13, 20, 23, 26, 15, 10]
    return c.done(pal, [(1, 14, 6, [6, 15, 24, 15, 3])])


def again():
    """they regroup: the portal still open, triangles gathering"""
    c = Canvas(seed=47)
    night_sky(c, 120, (0, 0, 1, 4, 4), stars=40)
    cx, cy = 84, 44
    m = c.mellipse(cx, cy, 30, 42)
    ang = (np.degrees(np.arctan2(YS + 0.5 - cy, (XS + 0.5 - cx) * 2)) + 360) % 360
    r = np.sqrt(((XS + 0.5 - cx) / 30) ** 2 + ((YS + 0.5 - cy) / 42) ** 2)
    c.p[m] = 8 + ((r[m] * 8 + ang[m] / 45).astype(int) % 8)
    c.ellipse(cx, cy, 6, 9, 0)
    for (x, y, sz) in ((40, 80, 9), (58, 92, 7), (120, 86, 10), (136, 70, 6), (100, 100, 8), (24, 62, 5)):
        triangle(c, (x, y - sz * 0.6), (x - sz, y + sz * 0.5), (x + sz, y + sz * 0.5), glow=False)
    city(c, 126, 0, 12, seed=7)
    pal = [0, 1, 2, 0, 5, 0, 0, 6, 4, 5, 8, 17, 24, 17, 25, 26]
    pal[12] = 12
    rot = (2, 8, 4, [4, 5, 8, 17, 26, 17, 8, 5])
    return c.done(pal, [RED_PULSE, rot])


def doom():
    """the end of the world: ruins and fires under a red sky, the MCPC's
    heads in the clouds, the triangles hanging silent"""
    c = Canvas(seed=48)
    c.grad(0, 120, [0, 3, 3, 4, 4])
    for k, (x, y, h) in enumerate(((28, 8, 44), (80, 2, 56), (132, 10, 42))):
        mcpc_head(c, x, y, h, 10, 6)
    for (x, y, sz) in ((54, 70, 8), (106, 66, 9), (20, 84, 6), (142, 82, 6)):
        triangle(c, (x, y - sz * 0.6), (x - sz, y + sz * 0.5), (x + sz, y + sz * 0.5), glow=False)
    city(c, 124, 0, 12, seed=11, ruined=True, fire=(9, 12))
    c.rect(0, 128, 160, 136, 0)
    pal = [0, 1, 0, 3, 6, 3, 26, 6, 0, 15, 15, 0, 24, 0, 25, 26]
    return c.done(pal, [RED_PULSE, (1, 12, 3, [24, 15, 6]), (1, 6, 12, [26, 24])])


SCENES = {
    'eupen': eupen,
    'gendarmes': gendarmes,
    'radar': radar,
    'photo': photo,
    'tvshow': tvshow,
    'phoenix': phoenix,
    'prize': prize,
    'newjersey': newjersey,
    'gate': gate,
    'mcpc_mad': mcpc_mad,
    'invasion': invasion,
    'earth': earth,
    'arsenal': arsenal,
    'mcpc_face': mcpc_face,
    'victory': victory,
    'again': again,
    'doom': doom,
}


def sheet(names, path, lines=136):
    """a preview sheet: each picture at its look (a mode 0 pixel 4x2)"""
    from cpcgfx import PAL
    ims = []
    for n in names:
        d = SCENES[n]()
        rgb = PAL[np.array(d['pal'])[d['pix'][:lines]]]
        ims.append(Image.fromarray(rgb.astype(np.uint8)).resize((640, lines * 2), Image.NEAREST))
    cols = 2
    rows = (len(ims) + 1) // 2
    out = Image.new('RGB', (cols * 648, rows * (lines * 2 + 8)))
    for i, im in enumerate(ims):
        out.paste(im, ((i % cols) * 648, (i // cols) * (lines * 2 + 8)))
    out.save(path)


if __name__ == '__main__':
    import sys
    sheet(sys.argv[2:] or list(SCENES), sys.argv[1])
