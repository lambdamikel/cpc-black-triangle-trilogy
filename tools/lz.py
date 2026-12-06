#!/usr/bin/env python3
"""lz.py -- the trilogy's LZ packer (an LZ77 in the style of ZX0) and its
reference unpacker, bit for bit what src/unlz.inc does on the Z80.

Stream: interlaced Elias gamma codes and flag bits, read MSB first from
bytes that are fetched when the bit buffer runs empty; literal bytes and
offset bytes sit between them where the unpacker reads them.
  literal run:  gamma(n), n bytes
  after a run:  0 = match at the last offset, gamma(length)
                1 = match at a new offset
  after a match: 0 = literal run, 1 = match at a new offset
  new offset:   gamma(hi+1), byte lo (offset-1 = hi*256+lo), gamma(length-1)
                gamma 256 instead of hi+1 ends the stream
The stream starts with a literal run; the last offset starts at 1.

As a tool:  lz.py in out   (packs a file; prints the sizes)
"""
import sys


class BitWriter:
    def __init__(self):
        self.out = bytearray()
        self.pos = -1
        self.mask = 0

    def bit(self, b):
        if self.mask == 0:
            self.out.append(0)
            self.pos = len(self.out) - 1
            self.mask = 0x80
        if b:
            self.out[self.pos] |= self.mask
        self.mask >>= 1

    def gamma(self, v):
        assert v >= 1
        bits = bin(v)[3:]
        for c in bits:
            self.bit(1)
            self.bit(c == '1')
        self.bit(0)

    def byte(self, b):
        self.out.append(b)


def gbits(v):
    return 2 * (v.bit_length() - 1) + 1


def pack(data, window=16384, depth=48):
    """Greedy parse with one step of lazy look-ahead and a preference for
    the last offset."""
    data = bytes(data)
    n = len(data)
    heads = {}
    prev = [-1] * n

    def insert(i):
        if i + 2 < n:
            k = data[i:i + 3]
            prev[i] = heads.get(k, -1)
            heads[k] = i

    def mlen(i, off):
        j = i - off
        if j < 0:
            return 0
        m = 0
        lim = n - i
        while m < lim and data[i + m] == data[j + m]:
            m += 1
        return m

    def best(i, last, rep):
        """(length, offset) of the best match at i, scored in bits saved;
        rep: a match at the last offset is possible (after a literal run)"""
        cands = {}
        for off in (last, 1, 2, 4, 80, 160, 2048):
            if 0 < off <= i:
                cands[off] = None
        if i + 2 < n:
            p = heads.get(data[i:i + 3], -1)
            d = 0
            while p >= 0 and d < depth and i - p <= window:
                cands[i - p] = None
                p = prev[p]
                d += 1
        bl, bo, bs = 0, 0, 0
        for off in cands:
            m = mlen(i, off)
            if m < 2 and not (m == 1 and rep and off == last):
                continue
            cost = 1 + (gbits(m) if rep and off == last else
                        gbits(((off - 1) >> 8) + 1) + 8 + gbits(m - 1))
            s = 9 * m - cost
            if s > bs:
                bl, bo, bs = m, off, s
        return bl, bo, bs

    toks = []        # ('L', start, n) / ('M', off, len)
    i = 0
    last = 1
    lit0 = 0
    hashed = 0
    while i < n:
        while hashed < i:
            insert(hashed)
            hashed += 1
        if i == 0:
            i = 1
            continue
        m, off, s = best(i, last, i > lit0)
        if m and i + 1 < n:
            insert(i)
            hashed = i + 1
            m2, off2, s2 = best(i + 1, last, True)
            if s2 > s + 9:
                m = 0
        if m == 0:
            i += 1
            continue
        if i > lit0:
            toks.append(('L', lit0, i - lit0))
        toks.append(('M', off, m))
        last = off
        i += m
        lit0 = i
    if lit0 < n:
        toks.append(('L', lit0, n - lit0))

    # encode; a rep match is only possible right after a literal run, so a
    # match at the last offset after a match is sent as a new offset
    w = BitWriter()
    last = 1
    after = None
    for t in toks:
        if t[0] == 'L':
            if after is not None:
                w.bit(0)
            w.gamma(t[2])
            for b in data[t[1]:t[1] + t[2]]:
                w.byte(b)
            after = 'L'
        else:
            off, m = t[1], t[2]
            if after == 'L' and off == last:
                w.bit(0)
                w.gamma(m)
            else:
                if m < 2:     # (only a rep match can be 1 long)
                    raise ValueError('short match')
                w.bit(1)
                w.gamma(((off - 1) >> 8) + 1)
                w.byte((off - 1) & 255)
                w.gamma(m - 1)
            last = off
            after = 'M'
    w.bit(1)
    w.gamma(256)
    return bytes(w.out)


def unpack(src, gap=None):
    """The Z80 unpacker, step by step. gap: a list that gets the largest
    (output written - input read): for unpacking in place, the packed data
    must start at least that + 1 bytes after the output's start"""
    out = bytearray()
    st = {'a': 0x80, 'p': 0}
    worst = [0]

    def put(b):
        worst[0] = max(worst[0], len(out) - st['p'])
        out.append(b)

    def bit():
        a = (st['a'] << 1) & 0x1FF
        c = a >> 8
        a &= 0xFF
        if a == 0:
            b = src[st['p']]
            st['p'] += 1
            c = b >> 7
            a = ((b << 1) | 1) & 0xFF
        st['a'] = a
        return c

    def gamma():
        v = 1
        while bit():
            v = (v << 1) | bit()
        return v

    last = 1
    while True:
        n = gamma()
        for _ in range(n):
            st['p'] += 1
            put(src[st['p'] - 1])
        if not bit():
            m = gamma()
            for _ in range(m):
                put(out[-last])
            if not bit():
                continue
        while True:
            hi = gamma()
            if hi == 256:
                if gap is not None:
                    gap.append(worst[0])
                return bytes(out)
            lo = src[st['p']]
            st['p'] += 1
            last = (hi - 1) * 256 + lo + 1
            m = gamma() + 1
            for _ in range(m):
                put(out[-last])
            if not bit():
                break


def packcheck(data):
    p = pack(data)
    if unpack(p) != bytes(data):
        raise SystemExit('lz.py: round trip failed')
    return p


if __name__ == '__main__':
    # lz.py in out [dest]: with dest (hex), also where to load the packed
    # data to unpack it in place over dest.. (printed as hex)
    d = open(sys.argv[1], 'rb').read()
    p = packcheck(d)
    open(sys.argv[2], 'wb').write(p)
    if len(sys.argv) > 3:
        g = []
        unpack(p, g)
        dest = int(sys.argv[3], 16)
        print('%04X' % (dest + max(g[0] + 1, len(d) - len(p))))
    else:
        print('%s: %d -> %d' % (sys.argv[1], len(d), len(p)))
