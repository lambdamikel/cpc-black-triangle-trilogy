"""tunes.py -- the trilogy's music (our own) and its compiler for the story
player's music.inc.

A voice is a string of tokens:
  c4/8  d#5/4  bb3/16   a note and its length in units (c1 = note 0)
  r/8                   wait (the note goes on sounding)
  x/8                   silence
  n5/2                  a noise instrument's note: noise period 5
  i:name  t:n  g:n  a:n instrument, transpose, glide, attenuation
  3[ ... ]              repeat
  |:                    where the voice starts again at its end
A tune: unit (frames per unit) and three voices that last equally long.
"""

NOTES = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}


def note_num(tok):
    n = NOTES[tok[0]]
    i = 1
    if tok[i] == '#':
        n += 1
        i += 1
    elif tok[i] == 'b' and len(tok) > 2:
        n -= 1
        i += 1
    octv = int(tok[i:])
    return octv * 12 + n - 12


def period(n):
    f = 440.0 * 2 ** ((n - 45) / 12.0)
    return int(round(1e6 / (16 * f)))


def notes_table():
    return [period(n) for n in range(84)]


# instruments: flags (1 tone, 2 noise, 4 hardware envelope), vibrato delay,
# envelope shape, volumes (attack), volumes looped (or None: hold the last),
# vibrato
TRI3 = [0, 1, 2, 3, 3, 2, 1, 0, -1, -2, -3, -3, -2, -1]
TRI2 = [0, 1, 2, 2, 1, 0, -1, -2, -2, -1]
INSTR = {
    'drone': (1, 0, 0, [3, 5, 7, 8, 9, 10],
              [10, 10, 10, 10, 9, 9, 9, 9, 8, 8, 8, 8, 9, 9, 9, 9], [0]),
    'bell': (1, 0, 0, [14, 12, 11, 10, 9, 9, 8, 8, 7, 7, 7, 6, 6, 6, 5, 5, 5, 5,
                       4, 4, 4, 4, 3, 3, 3, 3, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 0],
             None, [0]),
    'theremin': (1, 10, 0, [2, 4, 6, 8, 9, 10, 11, 11, 12], None, TRI3),
    'lead': (1, 16, 0, [9, 12, 13, 12, 12, 11, 11, 11, 10], None, TRI2),
    'pluck': (1, 0, 0, [13, 11, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0], None, [0]),
    'chip': (1, 0, 0, [9, 7, 6, 5, 4, 3, 2, 0], None, [0]),
    'beep': (1, 0, 0, [11, 11, 11, 11, 0], None, [0]),
    'buzz': (5, 0, 8, [15], None, [0]),
    'toll': (1, 0, 0, [15, 14, 13, 12, 12, 11, 11, 10, 10, 10, 9, 9, 9, 9, 8, 8, 8,
                       8, 7, 7, 7, 7, 7, 6, 6, 6, 6, 6, 5, 5, 5, 5, 5, 5, 4, 4, 4,
                       4, 4, 4, 3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1,
                       1, 1, 1, 1, 1, 0], None, [0]),
    'wind': (2, 0, 0, [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 6, 7, 7, 7],
             [7, 7, 6, 6, 5, 5, 6, 6, 7, 7, 8, 8, 7, 7], [0, 1, 0, -1]),
}


def instr_asm(name):
    fl, vd, sh, att, loop, vib = INSTR[name]
    L = ['INS_%s: db %d,%d,%d' % (name, fl, vd, sh),
         '        dw ENV_%s,VIB_%s' % (name, name)]
    env = list(att)
    if loop:
        env += loop
        n = len(loop)         # #FE n: back n bytes from the n byte -> the loop's start
        env += [0xFE, n + 1]
    else:
        env += [0xFF]
    L.append('ENV_%s: db %s' % (name, ','.join(str(v) for v in env)))
    L.append('VIB_%s: db %s' % (name, ','.join(str(v & 255) for v in vib + [0x80 - 256])))
    return L


def voice_bytes(src, unit, used):
    """-> list of asm lines (db/dw) for one voice"""
    out = []
    loop_here = False
    toks = src.split()
    stack = []
    for t in toks:
        if t == '|:':
            out.append(('label',))
            loop_here = True
        elif t.endswith('['):
            out.append(('db', [0x89, int(t[:-1])]))
        elif t == ']':
            out.append(('db', [0x8A]))
        elif ':' in t:
            k, v = t.split(':')
            if k == 'i':
                used.add(v)
                out.append(('ins', v))
            else:
                code = {'t': 0x83, 'g': 0x84, 'a': 0x85}[k]
                out.append(('db', [code, int(v) & 255]))
        else:
            what, ln = t.split('/')
            fr = int(round(float(ln) * unit))
            if what == 'r':
                first = [0x80]
            elif what == 'x':
                first = [0x81]
            elif what[0] == 'n' and what[1:].isdigit():
                first = [int(what[1:])]
            else:
                first = [note_num(what)]
            while fr > 255:
                out.append(('db', first + [255]))
                fr -= 255
                first = [0x80]
            if fr > 0:
                out.append(('db', first + [fr]))
    return out, loop_here


def voice_len(src):
    n = 0.0
    mult = [1]
    stack = []
    total = 0.0
    for t in src.split():
        if t.endswith('['):
            stack.append((total, int(t[:-1])))
            total = 0.0
        elif t == ']':
            t0, k = stack.pop()
            total = t0 + total * k
        elif '/' in t:
            total += float(t.split('/')[1])
    return total


def tune_asm(name, tune):
    unit = tune['unit']
    used = set()
    L = ['TUNE_%s: dw %s' % (name, ','.join('%s_%d' % (name, v) for v in range(3)))]
    lens = []
    for v, src in enumerate(tune['voices']):
        lens.append(voice_len(src))
        body, loop = voice_bytes(src, unit, used)
        lab = '%s_%d' % (name, v)
        L.append(lab + ':')
        looplab = lab
        for item in body:
            if item[0] == 'label':
                looplab = lab + 'L'
                L.append(looplab + ':')
            elif item[0] == 'ins':
                L.append('        db #82 : dw INS_%s' % item[1])
            else:
                L.append('        db ' + ','.join(str(b) for b in item[1]))
        L.append('        db #86 : dw ' + looplab)
    if len(set(lens)) != 1:
        raise SystemExit('tune %s: voices of different lengths %s' % (name, lens))
    return L, used


# ------------------------------------------------------------------ the tunes
# EUPEN: D minor, slow. Drone bass, bells with an echo, then a theremin.
_E_BASS = 'i:drone 2[ d2/32 d2/32 bb1/32 a1/32 d2/32 eb2/32 c2/32 a1/32 ]'
_E_BELLS = ('d5/4 a4/4 f5/4 e5/4 d5/4 a4/4 c5/8 '
            'd5/4 a4/4 f5/4 a5/4 g5/4 e5/4 f5/8 '
            'd5/4 bb4/4 f5/4 d5/4 c5/4 bb4/4 f4/8 '
            'c#5/4 a4/4 e5/4 c#5/4 e5/4 a5/4 g5/8 '
            'd5/4 a4/4 f5/4 e5/4 d5/4 a4/4 c5/8 '
            'eb5/4 bb4/4 g5/4 eb5/4 d5/4 bb4/4 g4/8 '
            'e5/4 c5/4 g5/4 e5/4 d5/4 c5/4 g4/8 '
            'e5/4 c#5/4 a4/4 e4/4 a4/4 c#5/4 ')
_E_THER = ('i:theremin g:3 a:0 '
           'a4/8 d5/8 f5/12 e5/4 d5/24 x/8 '
           'f5/8 e5/8 d5/8 c5/8 c#5/16 a4/12 x/4 '
           'a4/4 bb4/4 a4/8 g#4/16 g4/8 bb4/8 eb5/16 '
           'd5/8 e5/8 g5/8 e5/8 c#5/24 x/8')
EUPEN = {'unit': 9, 'voices': [
    _E_BASS,
    'i:bell ' + _E_BELLS + 'e5/8 ' + _E_BELLS + 'e5/8',
    'i:bell a:6 x/2 ' + _E_BELLS + 'e5/6 ' + _E_THER,
]}

# MCPC: A minor, the machine: plucked bass, fast arpeggios, beeps, a theremin
_M_BASS = ('a1/2 a1/2 a2/2 a1/2 a1/2 a2/2 a1/2 e2/2 ')
_M_BASSF = ('f1/2 f1/2 f2/2 f1/2 f1/2 f2/2 f1/2 c2/2 ')
_M_BASSE = ('e1/2 e1/2 e2/2 e1/2 e1/2 e2/2 e1/2 b1/2 ')
_M_ARPA = '4[ a3/1 c4/1 e4/1 a4/1 ] '
_M_ARPF = '4[ f3/1 g#3/1 c4/1 f4/1 ] '
_M_ARPE = '4[ e3/1 g#3/1 b3/1 e4/1 ] '
_M_SEQ = lambda a, f, e: (a + a + f + f + a + a + e + e)
MCPC = {'unit': 6, 'voices': [
    'i:pluck 2[ ' + _M_SEQ(_M_BASS, _M_BASSF, _M_BASSE) + ']',
    'i:chip a:3 2[ ' + _M_SEQ(_M_ARPA, _M_ARPF, _M_ARPE) + ']',
    'i:beep a:4 a5/1 x/3 e6/1 x/7 c6/1 x/3 '
    'g#5/1 x/7 a5/1 x/1 a5/1 x/5 f6/1 x/7 e6/1 x/15 '
    'b5/1 x/3 e5/1 x/7 a5/1 x/15 x/16 x/16 x/12 '
    'i:theremin g:4 a:1 '
    'e5/8 a5/8 g#5/16 f5/8 e5/8 c5/16 e5/4 f5/4 e5/8 a4/16 b4/8 g#4/8 e4/16',
]}

# VICTORY: D major, warm
_V_BASS = 'i:drone d2/32 a1/32 b1/32 g1/32 d2/32 a1/32 g1/32 d2/32'
_V_BELLS = ('i:bell d5/4 a4/4 f#5/4 a5/4 d6/4 a5/4 f#5/8 '
            'c#5/4 a4/4 e5/4 a5/4 c#6/4 a5/4 e5/8 '
            'b4/4 f#5/4 d5/4 b5/4 d6/4 b5/4 f#5/8 '
            'g4/4 d5/4 b4/4 g5/4 b5/4 g5/4 d5/8 '
            'd5/4 a4/4 f#5/4 a5/4 d6/4 a5/4 f#5/8 '
            'c#5/4 a4/4 e5/4 a5/4 c#6/4 a5/4 e5/8 '
            'g4/4 d5/4 b4/4 g5/4 b5/4 g5/4 d5/8 '
            'd5/4 a4/4 f#5/4 a5/4 d6/16')
_V_LEAD = ('i:lead a:0 a4/8 d5/8 f#5/16 e5/8 c#5/8 a4/16 '
           'b4/8 d5/8 f#5/8 b5/8 a5/16 g5/16 '
           'f#5/8 a5/8 d6/16 e5/8 a5/8 c#6/16 '
           'b5/8 g5/8 e5/8 c#5/8 d5/32')
VICTORY = {'unit': 9, 'voices': [_V_BASS, _V_BELLS, _V_LEAD]}

# DOOM: the hardware envelope's saw for the bass, a toll, falling glides
DOOM = {'unit': 12, 'voices': [
    'i:buzz d1/32 d1/32 eb1/32 d1/32',
    'i:toll d3/16 x/16 a2/16 x/16 bb2/16 x/16 d3/16 g#2/16',
    'i:theremin g:6 a:2 d5/16 g#4/16 x/16 f4/8 e4/8 d4/32 a4/8 g#4/8 d4/16',
]}

# BOSS: E minor, the final fight: a driving bass and arpeggios; channel C
# stays silent for the fight's sound effects
_B_BAR = lambda r, o, f5: 2 * ('%s1/1 %s1/1 %s2/1 %s1/1 %s1/1 %s2/1 %s1/1 %s/1 ' % (r, r, r, r, r, o, r, f5))
BOSS = {'unit': 5, 'voices': [
    'i:pluck ' + _B_BAR('e', 'd', 'b1') + _B_BAR('c', 'b', 'g1') + _B_BAR('d', 'c', 'a1')
    + _B_BAR('b', 'a', 'f#2'),
    'i:chip a:3 4[ e3/1 g3/1 b3/1 e4/1 ] 4[ c3/1 e3/1 g3/1 c4/1 ] '
    '4[ d3/1 f#3/1 a3/1 d4/1 ] 4[ b2/1 d#3/1 f#3/1 b3/1 ]',
    'x/64',
]}

# SIGHTING: the 1994 documentary and the sightings after it. A slow, hypnotic
# arpeggio (root, fifth, octave, third, fifth, ninth) with its echo, over a
# drone; the chords move by thirds and half steps (E minor, C minor, G# minor,
# F minor, C# minor, B major) so it never settles. On the second time round
# a theremin floats over it instead of the echo.
_NAMES = ['c', 'c#', 'd', 'd#', 'e', 'f', 'f#', 'g', 'g#', 'a', 'a#', 'b']


def _nn(n):
    """note number -> name (as note_num reads it)"""
    return '%s%d' % (_NAMES[n % 12], n // 12 + 1)


_S_CHORDS = [('e', 3), ('c', 3), ('e', 3), ('g#', 3), ('e', 3), ('f', 3), ('c#', 3), ('b', 4)]   # (root, third)


def _s_arp():
    out = []
    for r, t in _S_CHORDS:
        R = note_num(r + '3')
        out += 2 * [_nn(R + k) for k in (0, 7, 12, 12 + t, 19, 26, 19, 12 + t)]
    return out


_S_ARP = _s_arp()                                    # 128 notes of 1 unit
_S_BASS = ' '.join('%s/16' % _nn(note_num(r + '2')) for r, t in _S_CHORDS)
_S_THER = ('i:theremin g:4 a:1 '
           'b4/8 e5/8 '          # E minor
           'd#5/12 d5/4 '        # C minor
           'e5/8 g5/8 '          # E minor
           'd#5/16 '             # G# minor
           'b4/8 g4/8 '          # E minor
           'g#4/8 c5/8 '         # F minor
           'e5/12 g#4/4 '        # C# minor
           'f#4/8 d#5/4 x/4')    # B major
SIGHTING = {'unit': 6, 'voices': [
    'i:drone ' + _S_BASS + ' ' + _S_BASS,
    'i:pluck a:2 ' + ' '.join(n + '/1' for n in _S_ARP + _S_ARP),
    'i:pluck a:7 x/3 ' + ' '.join(n + '/1' for n in _S_ARP[:-3]) + ' ' + _S_THER,
]}

TUNES = {'EUPEN': EUPEN, 'MCPC': MCPC, 'VICTORY': VICTORY, 'DOOM': DOOM, 'BOSS': BOSS,
         'SIGHTING': SIGHTING}


def tunes_asm(names):
    """asm source for the named tunes and their instruments"""
    L = []
    used = set()
    for n in names:
        lines, u = tune_asm(n, TUNES[n])
        L += lines
        used |= u
    for i in sorted(used):
        L += instr_asm(i)
    return L
