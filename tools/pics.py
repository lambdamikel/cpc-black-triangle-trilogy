"""pics.py -- the story's pictures. Each is a function returning a dict:
pix (200 rows of pens; 160 wide in mode 0, 320 in mode 1), mode, pal (16
firmware colours), border, fx (ink effects: (type, pen, period, colours)).
Step 2: simple placeholder scenes; the real pictures come next."""
import os

import numpy as np
from PIL import Image

from cpcgfx import PAL, text_pixels0

rng = np.random.default_rng(1989)

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def gradient(pix, y0, y1, pens, x0=0, x1=160):
    """a dithered vertical gradient over the pens (first at the top)"""
    n = len(pens) - 1
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0 - 1) * n
        i = int(t)
        f = t - i
        for x in range(x0, x1):
            p = pens[min(n, i + (1 if f > BAYER[y % 4][x % 4] else 0))]
            pix[y][x] = p


def stars(pix, y0, y1, pen, n, pen2=None):
    for _ in range(n):
        x = int(rng.integers(0, 160))
        y = int(rng.integers(y0, y1))
        pix[y][x] = pen if pen2 is None or rng.random() < 0.7 else pen2


def tri(pix, cx, cy, w, h, pen, lights=None):
    """a triangle pointing at the viewer's top (apex up), filled"""
    for y in range(cy, cy + h):
        half = (y - cy + 1) * w / (2.0 * h)
        for x in range(int(cx - half), int(cx + half) + 1):
            if 0 <= x < 160 and 0 <= y < 200:
                pix[y][x] = pen
    if lights:
        wl, rl = lights
        for (x, y) in ((cx, cy + 3), (int(cx - w / 2 + 4), cy + h - 2),
                       (int(cx + w / 2 - 4), cy + h - 2)):
            for dx in (0, 1):
                pix[y][x + dx] = wl
                pix[y - 1][x + dx] = wl
        ry = cy + h * 2 // 3                     # the red light: round, with a glow
        for dy in range(-7, 8):
            for dx in range(-4, 6):
                r = ((dx - 0.5) / 2.3) ** 2 + (dy / 3.6) ** 2
                g = ((dx - 0.5) / 4.6) ** 2 + (dy / 7.5) ** 2
                bay = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)[(ry + dy) % 4 * 4 + (cx + dx) % 4]
                if r <= 1.0 or (g <= 1.0 and bay < 5):
                    pix[ry + dy][cx + dx] = rl


def hills(pix, y0, pen, amp=6, seed=0):
    r = np.random.default_rng(seed)
    ph = r.random(3) * 6.28
    for x in range(160):
        top = y0 + int(amp * (np.sin(x / 23.0 + ph[0]) * 0.6 + np.sin(x / 9.0 + ph[1]) * 0.3
                              + np.sin(x / 4.0 + ph[2]) * 0.1))
        for y in range(top, 136):
            pix[y][x] = pen


def label(pix, s, y=4, pen=15):
    x = max(0, (160 - 8 * len(s)) // 2)
    text_pixels0(pix, s, x, y, pen)


def blank0():
    return np.zeros((200, 160), dtype=np.int32)


NIGHT = [0, 1, 1, 2, 3, 13, 26, 6, 24, 0, 0, 0, 0, 0, 25, 26]


def placeholder(name, sky=(1, 2), subject='tri', lines=136):
    """a night sky, hills, the subject and a label saying what goes here"""
    p = blank0()
    gradient(p, 0, 110, [1, 1, 2, 3])
    stars(p, 0, 90, 6, 40)
    hills(p, 104, 4, seed=len(name))
    if subject == 'tri':
        tri(p, 80, 30, 70, 40, 0, lights=(6, 7))
    label(p, '[%s]' % name, y=lines - 12, pen=14)
    pal = [0, 1, 2, 3, 0, 0, 13, 6, 0, 0, 0, 0, 0, 0, 25, 26]
    pal = [0, 1, 1, 2, 0, 0, 26, 6, 0, 0, 0, 0, 0, 0, 25, 26]
    fx = [(1, 7, 25, [6, 3])]          # the red light pulses
    p[lines:] = 0
    return dict(pix=p, mode=0, pal=pal, border=0, fx=fx)


def title():
    p = blank0()
    gradient(p, 0, 120, [1, 1, 2, 3])
    stars(p, 0, 100, 6, 50)
    hills(p, 112, 4, amp=4, seed=7)
    tri(p, 80, 46, 96, 48, 0, lights=(6, 7))
    text_pixels0(p, 'BLACK TRIANGLE', 24, 6, 14)
    text_pixels0(p, 'TRILOGY', 24, 20, 15, scale=2)
    p[136:] = 0
    pal = [0, 1, 1, 2, 0, 0, 26, 6, 0, 0, 0, 0, 0, 0, 25, 24]
    return dict(pix=p, mode=0, pal=pal, border=0, fx=[(1, 7, 25, [6, 3])])


def portal():
    """the portal: rings of pens 8-15 that the ink rotation turns"""
    p = blank0()
    gradient(p, 0, 136, [1, 1, 2])
    stars(p, 0, 136, 6, 50)
    cx, cy = 80, 64
    for y in range(136):
        for x in range(160):
            dx = (x - cx) * 2.0
            dy = (y - cy) * 1.0
            r = np.hypot(dx, dy)
            a = np.arctan2(dy, dx)
            if r < 100:
                k = int((r / 6.0 + a * 8 / 6.283) % 8)
                if r > 18 or (x + y) % 2:
                    p[y][x] = 8 + k
                else:
                    p[y][x] = 0
    pal = [0, 1, 1, 2, 0, 0, 26, 6, 2, 11, 20, 26, 20, 11, 2, 1]
    pal[14] = 25
    rot = (2, 8, 3, [1, 2, 11, 20, 26, 20, 11, 2])
    return dict(pix=p, mode=0, pal=pal, border=0, fx=[rot])


def wrath(name):
    """a screenshot of The Wrath of the MCPC (MAME, 768x544) -> mode 1"""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wrath', '%s.png' % name)
    im = np.asarray(Image.open(path).convert('RGB'))
    scr = im[72:472:2, 64:704:2].astype(np.int32)          # 200 x 320
    cols = PAL.astype(np.int32)
    d = ((scr[:, :, None, :] - cols[None, None, :, :]) ** 2).sum(-1)
    fw = d.argmin(-1)                                       # firmware colours
    used, cnt = np.unique(fw, return_counts=True)
    order = [int(c) for c in used[np.argsort(-cnt)]][:4]
    if 0 in order:
        order.remove(0)
        order.insert(0, 0)
    pix = np.zeros((200, 320), dtype=np.int32)
    for pen, c in enumerate(order):
        pix[fw == c] = pen
    if name == 'title':               # the title line, centred (it is 12 pixels left)
        band = pix[186:200]
        xs = np.nonzero(band.any(0))[0]
        shift = (320 - (xs[0] + xs[-1] + 1)) // 2
        pix[186:200] = np.roll(band, shift, axis=1)
    pal = order + [0] * (16 - len(order))
    return dict(pix=pix, mode=1, pal=pal, border=0, fx=[])


def mcpc_terminal():
    return dict(pix=np.zeros((200, 320), dtype=np.int32), mode=1,
                pal=[3, 24, 20, 2] + [0] * 12, border=3, fx=[])


import art     # noqa: E402  (the drawn pictures, step 3)

PICTURES = {
    'title': title,
    'eupen': lambda: placeholder('Eupen 1989'),
    'gendarmes': lambda: placeholder('the gendarmes'),
    'radar': lambda: placeholder('F-16s, radar'),
    'photo': lambda: placeholder('the photo, 1990'),
    'tvshow': lambda: placeholder('TV round table', subject=None),
    'phoenix': lambda: placeholder('Phoenix 1997'),
    'wrath_title': lambda: wrath('title'),
    'wrath_game': lambda: wrath('level4'),
    'prize': lambda: placeholder('BEST AI 2021', subject=None),
    'newjersey': lambda: placeholder('New Jersey 2024'),
    'portal': portal,
    'gate': lambda: placeholder('the gate'),
    'mcpc_mad': lambda: placeholder('the MCPC, furious', subject=None),
    'mcpc_face': lambda: placeholder('the MCPC appears', subject=None),
    'invasion': lambda: placeholder('down the tunnel'),
    'earth': lambda: placeholder('they are through'),
    'arsenal': lambda: placeholder('guns, domes, bombs', subject=None),
    'victory': lambda: placeholder('dawn: saved', subject=None),
    'again': lambda: placeholder('they regroup'),
    'doom': lambda: placeholder('ruins, MCPC heads'),
}
PICTURES.update(art.SCENES)
