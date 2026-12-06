"""cpcgfx.py -- CPC screens for the trilogy's tools: the palette, mode 0 and
mode 1 pictures to screen memory, the ROM's character set, previews."""
import os
import zipfile

import numpy as np
from PIL import Image

LEV = (0, 128, 255)


def rgb(c):
    """firmware colour 0-26 -> (r, g, b)"""
    return (LEV[c // 3 % 3], LEV[c // 9], LEV[c % 3])


PAL = np.array([rgb(c) for c in range(27)], dtype=np.uint8)

# firmware colour -> the gate array's hardware colour byte
HW = [0x54, 0x44, 0x55, 0x5C, 0x58, 0x5D, 0x4C, 0x45, 0x4D, 0x56, 0x46, 0x57,
      0x5E, 0x40, 0x5F, 0x4E, 0x47, 0x4F, 0x52, 0x42, 0x53, 0x5A, 0x59, 0x5B,
      0x4A, 0x43, 0x4B]

ROMS = os.environ.get('CPC_ROMS', os.path.expanduser('~/.mame/roms'))   # cpc464.zip: the font


def font():
    """the 464's character set: 256 x 8 bytes"""
    z = zipfile.ZipFile(os.path.join(ROMS, 'cpc464.zip'))
    f = bytearray(z.read('cpc464.rom')[0x3800:0x4000])
    f[127 * 8:128 * 8] = f[164 * 8:165 * 8]       # the (C) sign as 127, as the player has it
    return bytes(f)


FONT = font()


def lineaddr(y):
    return (y // 8) * 80 + (y % 8) * 2048


def encode(pix, mode):
    """pix: 200 rows of pens (160 wide in mode 0, 320 in mode 1) -> 16K"""
    scr = bytearray(16384)
    pix = np.asarray(pix, dtype=np.int32)
    for y in range(200):
        row = pix[y]
        a = lineaddr(y)
        if mode == 0:
            for x in range(80):
                p0, p1 = int(row[2 * x]), int(row[2 * x + 1])
                b = 0
                for bit, (s0, s1) in enumerate(((7, 6), (3, 2), (5, 4), (1, 0))):
                    if p0 >> bit & 1:
                        b |= 1 << s0
                    if p1 >> bit & 1:
                        b |= 1 << s1
                scr[a + x] = b
        else:
            for x in range(80):
                b = 0
                for j in range(4):
                    p = int(row[4 * x + j])
                    if p & 1:
                        b |= 0x80 >> j
                    if p & 2:
                        b |= 0x08 >> j
                scr[a + x] = b
    return bytes(scr)


def text_pixels(pix, s, col, row, pen, mode=1):
    """draws s with the ROM font into a mode 1 (320 wide) pixel array"""
    for i, ch in enumerate(s):
        g = FONT[ord(ch) * 8:ord(ch) * 8 + 8]
        for k in range(8):
            for b in range(8):
                if g[k] & (0x80 >> b):
                    pix[row * 8 + k][(col + i) * 8 + b] = pen


def text_pixels0(pix, s, x, y, pen, scale=1):
    """the ROM font into a mode 0 (160 wide) array: a character 8 mode 0
    pixels wide (twice the width of mode 1's), at pixel x, line y"""
    for i, ch in enumerate(s):
        g = FONT[ord(ch) * 8:ord(ch) * 8 + 8]
        for k in range(8):
            for b in range(8):
                if g[k] & (0x80 >> b):
                    for dy in range(scale):
                        yy = y + k * scale + dy
                        xx = x + (i * 8 + b) * scale
                        for dx in range(scale):
                            if 0 <= yy < 200 and 0 <= xx + dx < 160:
                                pix[yy][xx + dx] = pen


def preview(top, topmode, toppal, split_line=None, bot=None, botpal=None, scale=2):
    """an RGB preview (640x400 at scale 2): the upper part in its mode and
    palette, from split_line on the lower part (mode 1, 320 wide)"""
    out = np.zeros((200, 640, 3), dtype=np.uint8)
    def put(pix, mode, pal, y0, y1):
        pix = np.asarray(pix)
        cols = PAL[np.asarray(pal)]
        for y in range(y0, y1):
            r = cols[pix[y]]
            out[y] = np.repeat(r, 640 // r.shape[0], axis=0)
    y1 = 200 if split_line is None else split_line
    put(top, topmode, toppal, 0, y1)
    if split_line is not None:
        put(bot, 1, botpal, split_line, 200)
    im = Image.fromarray(out).resize((640, 400), Image.NEAREST)
    return im
