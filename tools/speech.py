"""speech.py -- BLACK TRIANGLE TRILOGY's spoken story. A screen's spoken
text (mkstory.py's `say`) becomes two streams for the story player:

  * SP0256-AL2 allophones, for an Amstrad SSA-1, a DK'tronics speech
    synthesiser, or LambdaSpeak in its SSA-1 mode. Made here, at build time,
    with the NRL rules: tools/nrl/nrl.c, LambdaSpeak 4's own letter-to-sound
    rules (NRL Report 7948, 1976), compiled into build/nrl.so. So the CPC
    needs no text-to-speech code at all, only a feeder.
  * DECtalk lines, for LambdaSpeak in DECtalk mode: plain text, a voice byte
    in front of each line.

The spoken-text markup:
  {v:N}       a value, filled in by the player (as in the screen text)
  {page}      the next utterance: it starts with the screen text's next page
  <p> <h> ..  the DECtalk voice from here on (p Paul, h Harry, b Betty,
              u Ursula, d Dennis, k Kit, f Frank, r Rita, w Wendy)
  [dec|nrl]   one way for DECtalk, another for the NRL rules
  MCPC, TV .. (ABBREV) spelled out, letter by letter

The streams:
  allophones  0-63 an allophone, #C0+N value N, #FF the end
  DECtalk     lines: a voice byte (#B1-#B9), text (#05 N: value N), #0D;
              #00 the end
"""
import ctypes
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NRL_SRC = os.path.join(HERE, 'nrl', 'nrl.c')
NRL_LIB = os.path.join(ROOT, 'build', 'nrl.so')

# LambdaSpeak's &Bn: 1 Paul 2 Harry 3 Betty 4 Ursula 5 Dennis 6 Kit 7 Frank 8 Rita 9 Wendy
VOICES = {'p': 1, 'h': 2, 'b': 3, 'u': 4, 'd': 5, 'k': 6, 'f': 7, 'r': 8, 'w': 9}
NARRATOR = 'p'
LINEMAX = 160             # the card collects 200 characters a line; values add a few

PA1, PA2, PA3, PA4, PA5 = range(5)      # the SP0256's pauses: 10, 30, 50, 100, 200 ms

ABBREV = {'MCPC', 'CPC', 'MCP', 'TV', 'AI', 'UFO'}
LETTER = {'A': 'AY', 'B': 'BEE', 'C': 'SEE', 'D': 'DEE', 'E': 'EE', 'F': 'EFF', 'G': 'JEE',
          'H': 'AYCH', 'I': 'I', 'J': 'JAY', 'K': 'KAY', 'L': 'ELL', 'M': 'EM', 'N': 'EN',
          'O': 'OH', 'P': 'PEE', 'Q': 'KYOO', 'R': 'AR', 'S': 'ESS', 'T': 'TEE', 'U': 'YOO',
          'V': 'VEE', 'W': 'DUBBUL YOO', 'X': 'EKS', 'Y': 'WY', 'Z': 'ZEE'}

# what the NRL rules get wrong, respelled (checked against their ARPAbet)
NRL_SAY = {
    'seven': 'sevun', 'eleven': 'ilevun', 'seventeen': 'sevun teen', 'nineteen': 'nine teen',
    'seventy': 'sevunty', 'ninety': 'nine dee', 'hundred': 'hundrid', 'level': 'levul',
    'shields': 'sheelds', 'hopeless': 'hope less', 'phoenix': 'feenix', 'siege': 'seej',
    'polystyrene': 'polly sty reen', 'reconnaissance': 'ree kon uh sense',
    'consciousness': 'kon shus ness', 'gendarmes': 'puh leece men', 'every': 'evry',
    'evening': 'eevning', 'people': 'peepul', 'live': 'liv', 'gives': 'givz',
    'world': 'wurld', 'eyes': 'ize', 'its': 'its', 'move': 'moov', 'through': 'throo',
    'one': 'wun', 'once': 'wunss', 'only': 'ownly', 'again': 'uh guen', 'above': 'uh buv',
    'about': 'uh bout', 'alive': 'uh lyve', 'arizona': 'arry zohnuh', 'breaks': 'brakes',
    'camera': 'kammruh', 'echoes': 'eckoze', 'field': 'feeld', 'invasion': 'invayshun',
    'jury': 'joo ree', 'laughs': 'laffs', 'led': 'ledd', 'patrol': 'patrole',
    'pilot': 'pie lut', 'prepare': 'pree pair', 'silence': 'sigh lence', 'tears': 'tares',
    'thirtieth': 'thirtee eth', 'towards': 'tords', 'towns': 'touns',
    'triangle': 'try angle', 'triangles': 'try angles', 'valley': 'val lee',
    'dozens': 'duzzens', 'biscuit': 'biskit', 'realm': 'relm', 'alternate': 'awlternut',
    'belgium': 'beljum', 'wounded': 'woonded', 'escaped': 'iskaped',
    'destruction': 'distruction', 'radar': 'ray dar', 'radars': 'ray darz',
}

_lib = None


def lib():
    """the NRL rules, compiled for this machine (again when nrl.c changes)"""
    global _lib
    if _lib is None:
        if not os.path.exists(NRL_LIB) or os.path.getmtime(NRL_LIB) < os.path.getmtime(NRL_SRC):
            os.makedirs(os.path.dirname(NRL_LIB), exist_ok=True)
            subprocess.check_call(['gcc', '-O2', '-shared', '-fPIC', '-o', NRL_LIB, NRL_SRC])
        _lib = ctypes.CDLL(NRL_LIB)
        _lib.nrl_text_to_al2.restype = ctypes.c_size_t
        _lib.nrl_text_to_arpa.restype = ctypes.c_size_t
    return _lib


def nrl(text):
    """English text -> SP0256-AL2 allophones (the rules end it with PA5)"""
    buf = (ctypes.c_uint8 * 4096)()
    n = lib().nrl_text_to_al2(text.encode('ascii'), buf, 4096)
    return list(buf[:n])


def arpa(text):
    buf = ctypes.create_string_buffer(8192)
    lib().nrl_text_to_arpa(text.encode('ascii'), buf, 8192)
    return buf.value.decode()


# --------------------------------------------------------------- the markup
def pick(text, engine):
    """[dec|nrl] -> the one for this engine"""
    k = 0 if engine == 'dec' else 1
    return re.sub(r'\[([^|\]]*)\|([^\]]*)\]', lambda m: m.group(1 + k), text)


def spell(text, engine):
    """the abbreviations, letter by letter (keeping a 's or s)"""
    def one(m):
        w, tail = m.group(1), m.group(2) or ''
        if engine == 'dec':                       # (a lone A would be the article)
            return ' '.join('ay' if c == 'A' else c for c in w) + tail
        s = ' '.join(LETTER[c] for c in w)
        return s + ('Z' if tail else '')
    return re.sub(r"\b(%s)('s|s)?\b" % '|'.join(sorted(ABBREV, key=len, reverse=True)), one, text)


def pages(say):
    return say.split('{page}')


def segments(page):
    """a page -> [(voice, text)], the voice marks taken out"""
    out = []
    voice = NARRATOR
    for part in re.split(r'(<[a-z]>)', page):
        m = re.fullmatch(r'<([a-z])>', part)
        if m:
            voice = m.group(1)
            if voice not in VOICES:
                raise SystemExit('speech: unknown voice <%s>' % voice)
        elif part.strip():
            out.append((voice, part.strip()))
    return out


# --------------------------------------------------------------- allophones
def al_page(page):
    """one page of spoken text -> the allophone stream (a list, #FF at the end)"""
    text = ' '.join(t for v, t in segments(page))
    text = spell(pick(text, 'nrl'), 'nrl')
    text = text.replace('...', ',').replace('"', '').replace("'", '')
    text = re.sub(r'\{v:(\d+)\}', r'{v\1}', text)     # (no colon: the clauses split at one)
    out = [PA3]
    # clauses: the rules between the punctuation; their pauses ours
    for m in re.finditer(r'([^.,;:!?]+)([.,;:!?]*)', text):
        words, punct = m.group(1).strip(), m.group(2)
        if not words:
            continue
        for chunk in re.split(r'(\{v\d+\})', words):
            vm = re.fullmatch(r'\{v(\d+)\}', chunk)
            if vm:
                out.append(0xC0 + int(vm.group(1)))
                continue
            chunk = chunk.strip()
            if not chunk:
                continue
            said = ' '.join(NRL_SAY.get(w.lower(), w) for w in chunk.split())
            al = nrl(said)
            while al and al[-1] <= PA5:          # its own pause at the end: ours instead
                al.pop()
            out += al + [PA2]
        if any(c in punct for c in '.!?'):
            out += [PA5, PA4]
        elif punct:
            out += [PA4, PA3]
    while out and out[-1] <= PA5:
        out.pop()
    out += [PA5, 0xFF]
    for b in out:
        assert b < 64 or b == 0xFF or 0xC0 <= b < 0xCA, b
    return out


def al_word(text):
    """a word for the player's own tables (numbers, levels): allophones, PA2"""
    said = ' '.join(NRL_SAY.get(w.lower(), w) for w in text.split())
    al = nrl(said)
    while al and al[-1] <= PA5:
        al.pop()
    return al + [PA2]


# --------------------------------------------------------------- DECtalk
def dt_page(page):
    """one page -> the DECtalk stream: lines, each a voice byte, text, CR"""
    out = []
    for voice, text in segments(page):
        text = spell(pick(text, 'dec'), 'dec')
        text = text.replace('...', ',').replace('"', '')
        text = re.sub(r'\s+', ' ', text).strip()
        # sentences, packed into lines of at most LINEMAX characters
        sent = re.findall(r'[^.!?]+[.!?]*', text)
        line = ''
        lines = []
        for s in sent:
            s = s.strip()
            if line and len(line) + 1 + len(s) > LINEMAX:
                lines.append(line)
                line = ''
            line = (line + ' ' + s).strip()
            if len(line) > LINEMAX:
                raise SystemExit('speech: a sentence too long for one DECtalk line: ' + s)
        if line:
            lines.append(line)
        for ln in lines:
            out.append(0xB0 + VOICES[voice])
            for part in re.split(r'(\{v:\d+\})', ln):
                vm = re.fullmatch(r'\{v:(\d+)\}', part)
                if vm:
                    out += [5, int(vm.group(1))]
                else:
                    for ch in part:
                        assert 32 <= ord(ch) < 127, (ch, ln)
                        out.append(ord(ch))
            out.append(13)
    out.append(0)
    return out


# --------------------------------------------------------------- the player's tables
NUMS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten',
        'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen',
        'nineteen']
TENS = ['twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety']
LEVELS = ['easy', 'normal', 'hard', 'very hard', 'brutal', 'hopeless']   # the player's DNAMES
MODES = ['OFF', 'SSA-1', "DK'TRONICS", 'LAMBDA SP0256', 'LAMBDA DECTALK']
MODEW = 14


def tables_asm():
    """number words and level names as allophones, and the speech modes' names"""
    L = ['; speech (tools/speech.py): words for the values, the modes\' names']

    def words(label, items):
        L.append('%s: dw %s' % (label, ','.join('%s_%d' % (label, i) for i in range(len(items)))))
        for i, w in enumerate(items):
            L.append('%s_%d: db %s,#FF' % (label, i, ','.join(str(b) for b in al_word(w))))
    words('AL_NUM', NUMS)
    words('AL_TENS', TENS)
    L.append('AL_HUND: db %s,#FF' % ','.join(str(b) for b in al_word('hundred')))
    words('AL_LEVEL', LEVELS)
    L.append('SPNAMES:')
    for m in MODES:
        assert len(m) <= MODEW
        L.append('        db "%s"' % m.ljust(MODEW))
    L.append('SPNAMEW equ %d' % MODEW)
    return L


if __name__ == '__main__':
    import sys
    for t in sys.argv[1:] or ['Black Triangle Trilogy. Wave, Invasion, Siege.']:
        print(t)
        print('  arpa:', arpa(re.sub(r'<[a-z]>|\{[^}]*\}', ' ', spell(pick(t, 'nrl'), 'nrl'))))
        print('  al2 :', al_page(t))
        print('  dec :', bytes(b if b < 128 else 0x7C for b in dt_page(t)))
