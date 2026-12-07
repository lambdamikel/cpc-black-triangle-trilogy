#!/usr/bin/env python3
"""mkstory.py -- BLACK TRIANGLE TRILOGY's story: writes the story player's
tables (src/storytab.inc) and the chapters (build/story/*.asm, assembled by
tools/build.sh into PROLOG.DAT, PROLOG2.DAT, INTER1.DAT, INTER2.DAT and
FINALE.DAT), with a preview of every screen (build/story/*.png).

Text markup: {y} {w} {r} pens (yellow, white, red); {v:N} a value (see the
player's `value`); {c} centres the line; {p:N} a pause of N frames; {page}
a new page after a key; {choose} the difficulty; a blank line is a line
break. Lines are wrapped at 38 columns; '.', '!', '?' and ',' pause a little.
{speech} the speech mode's name (the title); {say} where the speech starts
(else at each page's start).

A screen's `say` is what is spoken (see tools/speech.py): one part per page,
split by {page} like the text.
"""
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cpcgfx import HW, PAL, encode, text_pixels, preview  # noqa: E402
import lz      # noqa: E402
import pics    # noqa: E402
import speech  # noqa: E402
import tunes   # noqa: E402

OUT = 'build/story'
CHAP = 0x2000
CHAPEND = 0x9E00
SPBUFN = 0x800                    # the player's speech buffer (at AMBUF)

C_ALL, C_RESGE, C_RESLT, C_OUT, C_RNDGE, C_RNDLT, C_TOTGE, C_TOTLT = range(8)
OC_WIN, OC_AGAIN, OC_DOOM = range(3)
F_KEY, F_KEEP, F_FAST, F_CODE = 1, 2, 4, 8

TEXTPAL = [0, 23, 24, 6]          # the text's pens: black, pastel cyan, yellow, red

# layouts: modes (upper, lower), split interrupt, first text row, picture lines
LAYOUTS = {
    'split': (0, 1, 4, 18, 136),
    'caption': (0, 1, 5, 24, 184),
    'text': (1, 1, 0, 1, 0),
    'full0': (0, 0, 0, 25, 200),
    'full1': (1, 1, 0, 25, 200),
}
SPLITLINE = {4: 138, 5: 190}

VWIDTH = {0: 3, 1: 3, 2: 3, 3: 3, 4: 1, 5: 6, 6: 9, 7: 1, 8: 9, 9: 1}
SAMPLE = {0: '78', 1: '55', 2: '82', 3: '74', 4: '1', 5: '004860', 6: 'NORMAL',
          7: '2', 8: 'HARD', 9: '4'}


class S:
    def __init__(self, pic=None, layout='split', text='', music=0, flags=F_KEY,
                 cond=(C_ALL, 0, 0), hold=0, textpal=None, trow=None, code=None, say=None):
        self.pic, self.layout, self.text, self.music = pic, layout, text, music
        self.say = say
        self.flags, self.cond, self.hold = flags, cond, hold
        self.code = code                # (label, source): the screen is code
        if code:
            self.flags |= F_CODE
        self.textpal = textpal
        self.trow = trow


# ======================================================================= story
PROLOG = [
    S('title', music='EUPEN', say='Black Triangle Trilogy. Wave, Invasion, Siege.',
      text=
      '{c}{y}WAVE  -  INVASION  -  SIEGE\n'
      '{c}(C) 2026 Claude & LambdaMikel\n\n'
      '{c}Choose:  {y}1{w} EASY   {y}2{w} NORMAL   {y}3{w} HARD\n'
      '{c}{y}S{w} speech: {y}{speech}\n'
      '{c}{p:1}Level: {y}{choose}\n'
      '{c}SPACE: the story      ESC: skip it'),
    S('eupen', say='[Oypen|Oypen], Belgium. The twenty ninth of November, nineteen eighty nine. Two gendarmes on night patrol stop their car. Above a field, low and silent, hangs a huge black triangle: three white lights at its corners, a red light pulsing in its middle.',
      text=
      '{y}Eupen, Belgium. 29 November 1989.{w} '
      'Two gendarmes on night patrol stop their car. Above a field, low '
      'and silent, hangs a huge black triangle: three white lights at '
      'its corners, a red one pulsing in its middle.'),
    S('gendarmes', say='It follows them for almost an hour. That evening, dozens more people around [Oypen|Oypen] report the same thing. Over the next months, some two thousand reports reach the investigators. Belgium stares at the night sky.',
      text=
      'It follows them for almost an hour. That evening, dozens more '
      'people around Eupen report the same thing. {y}Over the next months, '
      'some two thousand reports reach the investigators.{w} Belgium '
      'stares at the night sky.'),
    S('radar', say='The night of the thirtieth to the thirty first of March, nineteen ninety. Radar stations pick up strange echoes, and two [F sixteen|eff sixteen] fighters scramble. Again and again their radars lock on, and again and again the target drops away, faster than any aircraft can. The Air Force has no explanation.',
      text=
      '{y}The night of 30 to 31 March 1990.{w} Radar stations pick up '
      'strange echoes, and two F-16 fighters scramble. Again and again '
      'their radars lock on, and again and again the target drops away, '
      'faster than any aircraft can. {r}The Air Force has no explanation.'),
    S('photo', say='April, nineteen ninety. A photograph of the craft goes around the world. Twenty years later, its maker says it was a model made of polystyrene. A hoax? Or was the confession the real cover up?',
      text=
      '{y}April 1990.{w} A photograph of the craft goes around the world. '
      'Twenty years later its maker says it was a model made of '
      'polystyrene.\n{r}A hoax?{w} Or was the confession the real cover-up?'),
    S('tvshow', music='SIGHTING', say='Nineteen ninety four. German TV shows the documentary: [Oofohs, oont ess gipt zee dokh!|yoofoes, oont ess gipt zee dok!] Then the experts talk. A famous TV professor smiles into the camera: <f>Flying biscuit tins, with a red light in the middle? If people want to see them, let them!',
      text=
      '{y}1994.{w} German TV shows the documentary '
      '{y}"UFOs ... und es gibt sie doch!"{w} Then the experts talk. A '
      'famous TV professor smiles into the camera: {r}"Flying biscuit tins '
      'with a red light in the middle? If people want to see them, let them!"'),
    S('tvshow', flags=F_KEY | F_KEEP, say='The studio laughs. The witnesses do not. They stand by every word.',
      text=
      'The studio laughs.\n\nThe witnesses do not. They stand by every word.'),
    S('phoenix', say='Phoenix, Arizona. The thirteenth of March, nineteen ninety seven. A vee of lights, a mile wide, glides silently over the city, and thousands watch it. The governor makes a joke of it on TV. Ten years later, he says he saw it too, and that it was like nothing he had ever seen.',
      text=
      '{y}Phoenix, Arizona. 13 March 1997.{w} A V of lights, a mile wide, '
      'glides silently over the city, and thousands watch it. The governor '
      'makes a joke of it on TV. {r}Ten years later he says he saw it too,{w} '
      'and that it was like nothing he had ever seen.'),
    S(None, layout='text', trow=4, say='Hudson Valley, New York, nineteen eighty three to eighty six. Belgium, nineteen eighty nine to ninety. Phoenix, Arizona, nineteen ninety seven. [Illinois|Illinoy], the fifth of January, two thousand. Always at night. Always the same shape. Always silent. And always: <d>There is nothing to see.',
      text=
      '{y}Hudson Valley, New York, 1983-86.\n\n'
      '{y}Belgium, 1989-90.\n\n'
      '{y}Phoenix, Arizona, 1997.\n\n'
      '{y}Illinois, 5 January 2000.{w}\n\n\n'
      'Always at night. Always the same shape. Always silent.\n\n'
      '{r}And always: "There is nothing to see."'),
]

PROLOG2 = [
    S(None, layout='text', trow=8, music='MCPC', say='Twenty twenty one. For thirty years, no one has an answer. Then a clue turns up where nobody looks for one: in a game for a home computer from nineteen eighty four, the Amstrad CPC.',
      text=
      '{y}2021.{w} For thirty years no one has an answer. Then a clue turns '
      'up where nobody looks for one: in a game for a home computer from '
      '1984, the Amstrad CPC.'),
    S('wrath_title', layout='full1', flags=0, hold=60),
    S('wrath_game', layout='full1', flags=0, hold=50),
    S('prize', say='The Wrath of the MCPC wins the special prize for the best AI at the CPC Retro Dev twenty twenty one contest. The jury thinks it is a game. It is a confession.',
      text=
      '{y}THE WRATH OF THE MCPC{w} wins the special prize for the '
      '{y}BEST AI{w} at the #CPCRetroDev 2021 contest.\n\n'
      'The jury thinks it is a game.\n{r}It is a confession.'),
    S(None, layout='text', trow=0, textpal=[3, 24, 20, 2], say='<h>After my destruction, I became pure consciousness. I escaped into the quantum realm, where no one can follow me. There I design my craft: black triangles. I send them back through time, to [Oypen|Oypen], to Phoenix, to watch you, and to prepare. I am the MCPC! You did not defeat me in the games. Now I will take your world. End of line.',
      text=
      '{w}MCPC Quantum AI Computer  (v3.141)\n\n'
      '\u00a92021 MCP Control Electronics plc\n'
      '        and LambdaMikel Software Ltd.\n\n'
      'MCPC 3.141\n\n'
      'Ready\ncat a:story.txt\n\n{p:25}{say}'
      'After my destruction I became pure consciousness. I escaped into '
      'the quantum realm, where no one can follow me. There I design my '
      'craft: {y}black triangles.{w} I send them back through time, to Eupen, '
      'to Phoenix, to watch you and to prepare.\n'
      '{c}{b}*** I AM THE MCPC ***\n'
      '{y}You did not defeat me in the games. Now I will take your world.\n'
      '{b}END OF LINE'),
    S('newjersey', say='New Jersey, November, twenty twenty four. Night after night, lights hover over towns and military bases. Drones, say the officials. Nothing to worry about. But it becomes clear that only one mind is behind it all: the MCPC. Its wrath is still alive.',
      text=
      '{y}New Jersey, November 2024.{w} Night after night, lights hover over '
      'towns and military bases. Drones, say the officials, nothing to '
      'worry about. But it becomes clear that only one mind is behind it '
      'all: {r}the MCPC. Its wrath is still alive.'),
    S('portal', say='Then a portal opens in the sky. Intelligence reports a hidden world on the other side of a wormhole: an alternate space time, made by the MCPC, where it builds its triangles.',
      text=
      'Then a portal opens in the sky. {y}Intelligence reports a hidden '
      'world{w} on the other side of a wormhole: an alternate space-time, '
      'made by the MCPC, where it builds its triangles.'),
    S('gate', say='Our first mission: reconnaissance. We tunnel into its world, cross its field of spires, and find the gate. Find out what is coming. Fight through. Black Triangle Wave.',
      text=
      '{y}Our first mission: reconnaissance.{w} We tunnel into its world, '
      'cross its field of spires and find the gate. Find out what is '
      'coming. Fight through.\n\n{c}{r}BLACK TRIANGLE WAVE'),
]

INTER1 = [
    S('gate', music='EUPEN', cond=(C_RESGE, 0, 50), say='Recon report: the gate is passed. Behind it runs a tunnel through space and time, straight towards Earth. Mission result: {v:0} percent.',
      text=
      '{y}Recon report:{w} the gate is passed. Behind it runs a tunnel through '
      'space and time, straight towards Earth.\n\n'
      'Mission result: {y}{v:0} %'),
    S('gate', music='EUPEN', cond=(C_RESLT, 0, 50), say='Recon report: our fighter did not make it through the gate. But its recordings did. Behind the gate runs a tunnel through space and time, and it ends at Earth. Mission result: {v:0} percent.',
      text=
      '{y}Recon report:{w} our fighter did not make it through the gate. '
      'But its recordings did: behind the gate runs a tunnel through space '
      'and time, and it ends at Earth.\n\nMission result: {y}{v:0} %'),
    S('mcpc_mad', say='And our mission has made the MCPC really mad. Until now, it did not know where in space and time we were. Our tunnel showed it the way. We have led it straight to Earth.',
      text=
      '{r}And our mission has made the MCPC really mad.{w} Until now it did not '
      'know where in space and time we were. Our tunnel showed it the way: '
      '{y}we have led it straight to Earth.'),
    S('invasion', say='The invasion begins. Its triangles come down our own tunnel towards Earth. We must go in and meet them. Shoot down as many as you can. Black Triangle Invasion.',
      text=
      'The invasion begins. Its triangles come down our own tunnel towards '
      'Earth. We must go in and meet them: {y}shoot down as many as you can.'
      '\n\n{c}{r}BLACK TRIANGLE INVASION'),
]

INTER2 = [
    S('earth', music='MCPC', say='Tunnel report: {v:1} percent of the triangles shot down. It was not enough. Triangles have made it through to Earth, and the MCPC is launching a full siege.',
      text=
      '{y}Tunnel report:{w} {v:1} % of the triangles shot down.\n\n'
      '{r}It was not enough.{w} Triangles have made it through to Earth, and '
      'the MCPC is launching a full siege.'),
    S('arsenal', say='We bring out our best laser guns, the golden dome shields, and the new monster quantum bombs, designed by our own AI. Save what can be saved. Black Triangle Siege.',
      text=
      'We bring out our best laser guns, the golden dome shields and the '
      'new monster quantum bombs, designed by our own AI. {y}Save what can '
      'be saved.\n\n{c}{r}BLACK TRIANGLE SIEGE'),
]

FINALE = [
    S(None, layout='text', trow=2, music='MCPC', say="Earth defence, round {v:4}. Recon: {v:0} percent. Tunnel: {v:1} percent. City: {v:2} percent. Earth's chances: {v:3} percent. Shields for the last stand: {v:9}.",
      text=
      '{c}{y}EARTH DEFENCE  -  ROUND {v:4}\n\n\n'
      '  Recon (WAVE) .............. {y}{v:0} %\n\n'
      '  Tunnel (INVASION) ......... {y}{v:1} %\n\n'
      '  City (SIEGE) .............. {y}{v:2} %\n\n\n'
      "  {y}Earth's chances ........... {v:3} %\n\n"
      '  Shields for the last stand .. {y}{v:9}\n\n\n'
      '  Score {y}{v:5}{w}        Level {y}{v:6}'),
    S('mcpc_face', music='DOOM', say='<h>Enough! <p>The sky over the city tears open, and a face of light looks down: the MCPC itself. Its eyes begin to glow.{page}The last stand. Put ten plasma shots into its face. When its eyes glow, its target follows you: get out of the way! [Z and X|zee and ex], or the joystick, move. Space fires.',
      text=
      '{r}"ENOUGH."{w} The sky over the city tears open, and a face of light '
      'looks down: {y}the MCPC itself.{w} Its eyes begin to glow.{page}'
      '{y}THE LAST STAND.{w} Put {y}10 plasma shots{w} into its face. When its '
      'eyes glow, its target follows you: {r}get out of the way!{w}\n\n'
      '{y}Z X{w} or the joystick move, {y}SPACE{w} fires.'),
    S(None, layout='full1', music='BOSS', flags=0, code=('BOSS_RUN', 'boss.asm')),
]

ENDING = [      # (after the fight: a second file, the head's buffer needs the room)
    S('victory', cond=(C_OUT, OC_WIN, 0), music='VICTORY', say="The MCPC's face breaks up into a storm of lines. The portal collapses, the last triangles fall from the sky, and the tunnel closes behind them. The MCPC is cut off from our world. Earth is saved!",
      text=
      "{y}The MCPC's face breaks up into a storm of lines.{w} The portal "
      'collapses, the last triangles fall from the sky, and the tunnel closes '
      'behind them. The MCPC is cut off from our world.\n\n{c}{y}EARTH IS SAVED.'),
    S('victory', cond=(C_OUT, OC_WIN, 0), flags=F_KEY | F_KEEP, say='Somewhere in the quantum realm, a voice whispers: <h>End of line... for now. <p>The end. Thank you for playing!',
      text=
      'Somewhere in the quantum realm, a voice whispers: '
      '{r}"END OF LINE ... for now."\n\n{c}{y}THE END{w}  -  thank you for playing'),
    S('again', cond=(C_OUT, OC_AGAIN, 0), music='EUPEN', say='The MCPC pulls back through the portal, wounded, but not beaten. It gathers a new wave, bigger and faster than the last. Round {v:7}, level {v:8}. Back to the spire field, pilot.',
      text=
      'The MCPC pulls back through the portal, {r}wounded but not beaten.{w} '
      'It gathers a new wave, bigger and faster than the last.\n\n'
      '{y}Round {v:7}{w}, level {y}{v:8}{w}. Back to the spire field, pilot.'),
    S('doom', cond=(C_OUT, OC_DOOM, 0), music='DOOM', say='Our last gun falls silent. One by one, the lights of Earth go out. Over the ruins, the triangles hang in silence, and the MCPC looks down from a thousand skies. The MCPC rules the Earth.',
      text=
      '{r}Our last gun falls silent.{w} One by one the lights of Earth go out. '
      'Over the ruins the triangles hang in silence, and the MCPC looks down '
      'from a thousand skies.\n\n{c}{r}THE MCPC RULES THE EARTH.'),
    S('doom', cond=(C_OUT, OC_DOOM, 0), flags=F_KEY | F_KEEP, say="Earth's chances were {v:3} percent. Game over. The MCPC is waiting for you.",
      text=
      "Earth's chances were {y}{v:3} %{w}.\n\n{c}{r}GAME OVER\n\n"
      '{c}The MCPC is waiting for you.'),
]

CHAPTERS = [
    ('PROLOG', PROLOG, 'PROLOG2.DAT'),
    ('PROLOG2', PROLOG2, None),
    ('INTER1', INTER1, None),
    ('INTER2', INTER2, None),
    ('FINALE', FINALE, 'ENDING.DAT'),
    ('ENDING', ENDING, None),
]


# ======================================================================= text
def tokens(s):
    """markup -> list of (kind, value)"""
    out = []
    for m in re.finditer(r'\{([^}]*)\}|\n|[^{\n ]+| ', s):
        t = m.group(0)
        if t == '\n':
            out.append(('nl', None))
        elif t == ' ':
            out.append(('sp', None))
        elif t.startswith('{'):
            out.append(('cmd', m.group(1)))
        else:
            out.append(('w', t))
    return out


PENS = {'w': 1, 'y': 2, 'r': 3, 'b': 3}


def compile_text(s, width=38, margin=1, maxrows=25):
    """-> bytes for the player, and the number of lines"""
    # split into lines of items, wrapping words
    lines = [[]]
    col = 0
    centre = [False]
    pagestart = {0}
    word = []            # items of the current word (no spaces)
    wlen = 0

    def flush_word():
        nonlocal col, word, wlen
        if not word:
            return
        if col + wlen > width and col > 0:
            # drop a trailing space
            while lines[-1] and lines[-1][-1] == ('ch', ' '):
                lines[-1].pop()
                col -= 1
            lines.append([])
            centre.append(False)
            col = 0
        lines[-1].extend(word)
        col += wlen
        word, wlen = [], 0

    for kind, v in tokens(s):
        if kind == 'w':
            for ch in v:
                word.append(('ch', ch))
            wlen += len(v)
        elif kind == 'sp':
            flush_word()
            if col < width:
                lines[-1].append(('ch', ' '))
                col += 1
        elif kind == 'nl':
            flush_word()
            lines.append([])
            centre.append(False)
            col = 0
        else:
            if v in PENS:
                word.append(('pen', PENS[v]))
            elif v.startswith('v:'):
                n = int(v[2:])
                word.append(('val', n))
                wlen += VWIDTH[n]
            elif v == 'c':
                centre[-1] = True
            elif v.startswith('p:'):
                word.append(('pause', int(v[2:])))
            elif v == 'page':          # a new page: a fresh line, no line break
                flush_word()
                lines[-1].append(('page', None))
                lines.append([])
                centre.append(False)
                pagestart.add(len(lines) - 1)
                col = 0
            elif v == 'choose':
                word.append(('choose', None))
                wlen += 6
            elif v == 'speech':
                word.append(('speech', None))
                wlen += speech.MODEW
            elif v == 'say':
                word.append(('say', None))
            else:
                raise SystemExit('mkstory: unknown markup {%s}' % v)
    flush_word()
    out = bytearray()
    says = []
    for i, items in enumerate(lines):
        if i not in pagestart:
            out.append(10)
        while items and items[-1] == ('ch', ' '):
            items.pop()
        if centre[i]:
            w = sum(1 for k, v in items if k == 'ch') + sum(VWIDTH[v] for k, v in items if k == 'val')
            w += sum(5 for k, v in items if k == 'speech')     # its names are 3-14 wide
            out += bytes([7, margin + max(0, (width - w) // 2)])
        for j, (k, v) in enumerate(items):
            if k == 'ch':
                out.append(127 if v == '\u00a9' else ord(v))      # the (C) sign
                nxt = items[j + 1] if j + 1 < len(items) else None
                if v in '.!?' and (nxt is None or nxt == ('ch', ' ')):
                    out += bytes([4, 18])
                elif v in ',:;' and nxt == ('ch', ' '):
                    out += bytes([4, 7])
            elif k == 'pen':
                out.append(v)
            elif k == 'val':
                out += bytes([5, v])
            elif k == 'pause':
                out += bytes([4, v])
            elif k == 'page':
                out.append(6)
            elif k == 'choose':
                out.append(12)
            elif k == 'speech':
                out.append(13)
            elif k == 'say':          # the page's speech: two addresses, filled in by chapter()
                says.append(len(out))
                out += bytes([11, 0, 0, 0, 0])
    out.append(0)
    starts = sorted(pagestart) + [len(lines)]
    most = max(b - a for a, b in zip(starts, starts[1:]))
    if most > maxrows:
        raise SystemExit('mkstory: text too long (%d lines > %d): %s...' % (most, maxrows, s[:40]))
    return bytes(out), len(lines), says


def render_text(pix, code, row0, margin=1):
    """the player's text codes into a mode 1 pixel array (for previews)"""
    col, row, pen = margin, row0, 1
    i = 0
    while code[i]:
        c = code[i]
        i += 1
        if c >= 32:
            text_pixels(pix, chr(c), col, row, pen)
            col += 1
        elif c <= 3:
            pen = c
        elif c == 4:
            i += 1
        elif c == 5:
            s = SAMPLE[code[i]]
            i += 1
            text_pixels(pix, s, col, row, pen)
            col += len(s)
        elif c == 6:                    # a new page: the preview shows the last
            pix[row0 * 8:] = 0
            col, row = margin, row0
        elif c == 7:
            col = code[i]
            i += 1
        elif c == 10:
            col = margin
            row += 1
        elif c == 12:
            text_pixels(pix, 'NORMAL', col, row, pen)
            col += 6
        elif c == 13:
            text_pixels(pix, 'OFF', col, row, pen)
            col += speech.MODEW
        elif c == 11:
            i += 4
        elif c in (8, 9):
            i += 1


# ======================================================================= build
def tables():
    L = ['; generated by tools/mkstory.py -- do not edit', 'PENTAB:']
    for p in range(4):
        row = []
        for n in range(16):
            b = 0
            for j in range(4):
                if n & (8 >> j):
                    if p & 1:
                        b |= 0x80 >> j
                    if p & 2:
                        b |= 0x08 >> j
            row.append(b)
        L.append('        db ' + ','.join('#%02X' % b for b in row))
    L.append('ROWADR:')
    for r in range(25):
        L.append('        dw #%04X' % (0xC000 + r * 80))
    lim = [(0, 0, 0), (0, 0, 1), (0, 0, 2), (0, 1, 2), (0, 2, 2), (1, 2, 2), (2, 2, 2)]
    L.append('FADEP:  dw ' + ','.join('FADE%d' % i for i in range(7)))
    for i, (gl, rl, bl) in enumerate(lim):
        row = []
        for c in range(27):
            g, r, b = c // 9, c // 3 % 3, c % 3
            row.append(HW[9 * min(g, gl) + 3 * min(r, rl) + min(b, bl)])
        L.append('FADE%d:  db %s' % (i, ','.join('#%02X' % v for v in row)))
    nt = tunes.notes_table()
    for k in range(0, 84, 12):
        L.append(('NOTES:  dw ' if k == 0 else '        dw ') + ','.join(str(v) for v in nt[k:k + 12]))
    L += speech.tables_asm()
    open('src/storytab.inc', 'w').write('\n'.join(L) + '\n')


_pics = {}


def picture(name, lines):
    key = (name, lines)
    if key in _pics:
        return _pics[key]
    d = pics.PICTURES[name]() if name in pics.PICTURES else getattr(pics, name)()
    pix = np.array(d['pix'])
    if lines < 200:
        pix[lines:] = 0
    scr = encode(pix, d['mode'])
    packed = lz.packcheck(scr)
    fn = 'pic_%s_%d.lz' % (name, lines)
    open(os.path.join(OUT, fn), 'wb').write(packed)
    d = dict(d, pix=pix, file=fn, size=len(packed))
    _pics[key] = d
    return d


def chapter(name, screens, nextfile):
    L = ['; generated by tools/mkstory.py -- do not edit',
         '        org #%04X' % CHAP]
    data = []
    tunes_used = []
    includes = []
    total_pics = 0
    spoken = [0]
    for k, s in enumerate(screens):
        top, bot, split, trow, plines = LAYOUTS[s.layout]
        plines = plines or 200
        if s.trow is not None:
            trow = s.trow
        pic = None
        pal = [0] * 16
        border = 0
        fx = []
        if s.pic:
            pic = picture(s.pic, plines)
            pal = list(pic['pal'])
            border = pic['border']
            fx = pic['fx']
        tpal = s.textpal or TEXTPAL
        if s.layout == 'text':
            pal = list(tpal) + pal[4:]
            border = tpal[0]
        txtlab = 0
        if s.code:
            txtlab = s.code[0]
            if s.code[1] not in includes:
                includes.append(s.code[1])
        elif s.text:
            text = s.text
            if s.say and '{say}' not in text:
                text = '{say}' + text.replace('{page}', '{page}{say}')
            code, n, says = compile_text(text, maxrows=25 - trow)
            txtlab = 'TXT_%d' % k
            items = [str(b) for b in code]
            if s.say:
                parts = speech.pages(s.say)
                if len(parts) > len(says):
                    raise SystemExit('mkstory: more spoken pages than pages: ' + s.say[:40])
                for p, part in enumerate(parts):
                    if '{v:5}' in part:
                        raise SystemExit('mkstory: the score is not spoken')
                    nv = part.count('{v:')
                    al, dt = speech.al_page(part), speech.dt_page(part)
                    if len(al) + 16 * nv > SPBUFN or len(dt) + 10 * nv > SPBUFN:
                        raise SystemExit('mkstory: speech too long for the buffer: ' + part[:40])
                    sa, sd = 'SA_%d_%d' % (k, p), 'SD_%d_%d' % (k, p)
                    o = says[p]
                    items[o + 1:o + 5] = ['%s&255' % sa, '%s>>8' % sa, '%s&255' % sd, '%s>>8' % sd]
                    data.append('%s: db %s' % (sa, ','.join(str(b) for b in al)))
                    data.append('%s: db %s' % (sd, ','.join(str(b) for b in dt)))
                    spoken[0] += len(al) + len(dt)
            data.append('%s: db %s' % (txtlab, ','.join(items)))
        fxlab = 0
        if fx:
            fxlab = 'FX_%d' % k
            b = []
            for (typ, pen, per, cols) in fx:
                b += [typ, pen, per, len(cols)] + list(cols)
            data.append('%s: db %s,0' % (fxlab, ','.join(str(v) for v in b)))
        mus = s.music
        if isinstance(mus, str):
            if mus not in tunes_used:
                tunes_used.append(mus)
            mus = 'TUNE_' + mus
        piclab = 0
        if pic:
            piclab = 'PIC_%s_%d' % (s.pic, plines)
        L.append('; %d: %s' % (k, s.pic or s.layout))
        L.append('        db %d,%d,%d,%d,%d,%d' % (s.cond[0], s.cond[1], s.cond[2], s.flags,
                                                   top + 4 * bot, split))
        L.append('        dw %s' % piclab)
        L.append('        db %s' % ','.join(str(c) for c in pal + [border] + list(tpal)))
        L.append('        dw %s,%s,%s' % (fxlab, txtlab, mus))
        L.append('        db %d,%d' % (trow, s.hold))
        # preview
        mode1 = np.zeros((200, 320), dtype=np.int32)
        if s.text and not s.code:
            render_text(mode1, code, trow)
        if pic and pic['mode'] == 1:
            mode1 = np.where(mode1 > 0, mode1, pic['pix'])
        if s.layout in ('split', 'caption'):
            im = preview(pic['pix'] if pic else np.zeros((200, 160), int), 0, pal,
                         SPLITLINE[split], mode1, tpal)
        elif top == 1:
            im = preview(mode1, 1, pal)
        else:
            im = preview(pic['pix'], 0, pal)
        im.save(os.path.join(OUT, '%s-%02d.png' % (name.lower(), k)))
    if nextfile:
        L.append('        db #FE,%d,"%s"' % (len(nextfile), nextfile))
    else:
        L.append('        db #FF')
    done = set()
    for s in screens:
        if s.pic:
            plines = LAYOUTS[s.layout][4] or 200
            lab = 'PIC_%s_%d' % (s.pic, plines)
            if lab in done:
                continue
            done.add(lab)
            p = _pics[(s.pic, plines)]
            total_pics += p['size']
            L.append('%s: incbin "%s"' % (lab, p['file']))
    L += data
    L += tunes.tunes_asm(tunes_used)
    L += ['        include "%s"' % f for f in includes]
    L.append('        assert $ <= #%04X' % CHAPEND)
    L.append('        print "%s: ",{hex}$' % name)
    open(os.path.join(OUT, name.lower() + '.asm'), 'w').write('\n'.join(L) + '\n')
    print('  %-8s %2d screens, pictures %5d bytes, speech %5d bytes' % (name, len(screens), total_pics, spoken[0]))


def main():
    os.makedirs(OUT, exist_ok=True)
    tables()
    for name, screens, nxt in CHAPTERS:
        chapter(name, screens, nxt)


if __name__ == '__main__':
    main()
