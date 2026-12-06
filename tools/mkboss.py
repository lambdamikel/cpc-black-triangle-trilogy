#!/usr/bin/env python3
"""mkboss.py -- the data of the final fight (src/boss.asm): the MCPC's head
in mode 1 from its wire-frame (tools/mcpchead.txt, from The Wrath of the
MCPC), pre-shifted to the 4 pixel positions of a byte and stored as row
spans for the blit; the small sprites; the screen's line table.
Writes build/story/bossdata.inc, build/story/bosshead.lz and a preview."""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lz            # noqa: E402
from cpcgfx import PAL, FONT   # noqa: E402

OUT = 'build/story'
HERE = os.path.dirname(os.path.abspath(__file__))
SX, SY = 0.936, 0.924          # the head's scale: units -> mode 1 pixels
HALF = 45                      # the head's centre column in its picture
HW = 2 * HALF + 1              # the picture's width (91 pixels)
HH = 126                       # its height (rows)
HEADY = 16                     # its top line on the screen (a character row)
LDIN = 28                      # the LDI chain's length: the longest span


def load_head(path):
    secs, cur = {}, None
    for line in open(path):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if line in ('HEAD', 'EYES'):
            cur = secs.setdefault(line, [])
            continue
        tok = [t.strip() for t in line.split(',')]
        i = 0
        while i + 1 < len(tok):
            if tok[i] == 'origin':
                cur.append([])
                i += 2
                continue
            x, y = float(tok[i]), float(tok[i + 1])
            i += 2
            if x == -1:
                break
            cur[-1].append((x, y))
    return secs


def line(img, x0, y0, x1, y1, pen):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for k in range(n + 1):
        x = int(round(x0 + (x1 - x0) * k / n))
        y = int(round(y0 + (y1 - y0) * k / n))
        if 0 <= y < img.shape[0] and 0 <= x < img.shape[1]:
            img[y][x] = pen


def pt(x, y, side):
    return int(round(HALF + side * x * SX)), int(round((135 - y) * SY))


def head():
    secs = load_head(os.path.join(HERE, 'mcpchead.txt'))
    img = np.zeros((HH, HW), dtype=np.int32)
    for name, pen in (('HEAD', 1), ('EYES', 2)):
        for side in (1, -1):
            for pl in secs[name]:
                for (a, b) in zip(pl, pl[1:]):
                    line(img, *pt(*a, side), *pt(*b, side), pen)
    eyes = []
    for side in (-1, 1):                 # the pupils, and where the beams start
        ex, ey = pt(26, 91, side)
        img[ey][ex - 1:ex + 2] = 2
        eyes.append((ex, ey))
    return img, eyes


def encode1(pix):
    """mode 1 rows (width a multiple of 4) -> bytes"""
    h, w = pix.shape
    out = np.zeros((h, w // 4), dtype=np.int32)
    for p in range(4):
        v = pix[:, p::4]
        out |= ((v & 1) << (7 - p)) | (((v >> 1) & 1) << (3 - p))
    return out


def shifted(img, s, wbytes):
    h, w = img.shape
    big = np.zeros((h, wbytes * 4), dtype=np.int32)
    big[:, s:s + w] = img
    return encode1(big)


def sprite(rows, s, wbytes):
    """a small sprite (list of strings, '.' blank, '1'-'3' pens) at shift s"""
    img = np.array([[0 if c == '.' else int(c) for c in r] for r in rows], dtype=np.int32)
    b = shifted(img, s, wbytes)
    return [wbytes, len(rows)] + [int(v) for v in b.flatten()]


GUN = ['.......33.......',
       '.......33.......',
       '......3333......',
       '......3..3......',
       '..33333..33333..',
       '.33333333333333.',
       '3333333333333333',
       '33.3.3.33.3.3.33',
       '3333333333333333',
       '.33..........33.']
BALL = ['.33.',
        '3333',
        '3333',
        '3333',
        '.33.']
SPARK = ['...3...',
         '3..3..3',
         '.3.3.3.',
         '3333333',
         '.3.3.3.',
         '3..3..3',
         '...3...']
MARK = ['...2...',
        '..222..',
        '.2.2.2.',
        '2..2..2']


def db(label, vals):
    L = []
    for k in range(0, len(vals), 24):
        L.append(('%-8s db ' % (label + ':' if k == 0 else '')) + ','.join(str(v) for v in vals[k:k + 24]))
    return L


def main():
    os.makedirs(OUT, exist_ok=True)
    img, eyes = head()
    wb = (HW + 3 + 3) // 4                # bytes wide, room for the shift
    # spans: per shift, per row: the dest offset from the head's base
    # (its top-left byte), the LDI chain entry, then the bytes; each span
    # is the row's drawn bytes with a black byte either side
    blob = bytearray()
    offs = []
    total = 0
    for s in range(4):
        offs.append(len(blob))
        b = shifted(img, s, wb)
        for r in range(HH):
            nz = np.nonzero(b[r])[0]
            a, z = (int(nz[0]), int(nz[-1])) if len(nz) else (wb // 2, wb // 2)
            a -= 1
            z += 1
            n = z - a + 1
            total += n
            rel = (r % 8) * 0x800 + (r // 8) * 80 + a     # a >= -1
            rel &= 0xFFFF
            blob += bytes([rel & 255, rel >> 8, 2 * (LDIN - n)])
            for x in range(a, z + 1):
                blob.append(int(b[r][x]) if 0 <= x < wb else 0)
            assert n <= LDIN, n
    packed = lz.packcheck(bytes(blob))
    open(os.path.join(OUT, 'bosshead.lz'), 'wb').write(packed)
    L = ['; generated by tools/mkboss.py -- do not edit',
         'HEADW   equ %d' % HW, 'HEADH   equ %d' % HH, 'HEADY   equ %d' % HEADY,
         'HEADWB  equ %d' % wb, 'HEADSZ  equ %d' % len(blob), 'LDIN    equ %d' % LDIN,
         'EYELX   equ %d' % eyes[0][0], 'EYELY   equ %d' % eyes[0][1],
         'EYERX   equ %d' % eyes[1][0], 'EYERY   equ %d' % eyes[1][1],
         'HSHIFT: dw %s' % ','.join('HEADBUF+%d' % o for o in offs),
         'HEADLZ: incbin "bosshead.lz"']
    lt = [0xC000 + (y // 8) * 80 + (y % 8) * 0x800 for y in range(200)]
    for k in range(0, 200, 10):
        L.append(('LINETAB: dw ' if k == 0 else '        dw ') + ','.join('#%04X' % v for v in lt[k:k + 10]))
    for name, rows in (('GUN', GUN), ('BALL', BALL), ('SPARK', SPARK), ('MARK', MARK)):
        w = (len(rows[0]) + 3 + 3) // 4
        L.append('%s:%s dw %s' % (name, ' ' * (6 - len(name)), ','.join('%s%d' % (name, s) for s in range(4))))
        for s in range(4):
            L += db('%s%d' % (name, s), sprite(rows, s, w))
    for ch in '01':                     # the falling bits: pen 1, byte aligned
        g = FONT[ord(ch) * 8:ord(ch) * 8 + 8]
        rows = [''.join('1' if (v >> (7 - i)) & 1 else '.' for i in range(8)) for v in g]
        L += db('BIT%s' % ch, sprite(rows, 0, 2))
    open(os.path.join(OUT, 'bossdata.inc'), 'w').write('\n'.join(L) + '\n')
    # preview: the head on the arena, 2x
    pal = [PAL[0], PAL[15], PAL[18], PAL[20]]
    im = np.zeros((200, 320, 3), dtype=np.uint8)
    x0 = 120
    for y in range(HH):
        for x in range(HW):
            if img[y][x]:
                im[HEADY + y][x0 + x] = pal[img[y][x]]
    Image.fromarray(im).resize((640, 400), Image.NEAREST).save(os.path.join(OUT, 'boss-head.png'))
    print('  boss head %dx%d, %d bytes a blit (avg %.1f a row), data %d -> %d packed' %
          (HW, HH, total // 4, total / 4 / HH, len(blob), len(packed)))


if __name__ == '__main__':
    main()
