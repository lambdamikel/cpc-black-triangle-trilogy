# BLACK TRIANGLE TRILOGY

*The three Black Triangle games as one campaign, with a story, for the Amstrad CPC 464.*

<p align="center">
<img src="docs/story.gif" width="80%" alt="The story screens: Eupen 1989, the radar, the photo, the TV round table, Phoenix, the MCPC, the prize, the terminal, New Jersey, the gate, the tunnel, Earth, the city's guns, the MCPC's face, the last stand and the endings">
</p>

<p align="center">
<a href="https://youtu.be/Z_b5pHQb7N8"><img src="https://img.youtube.com/vi/Z_b5pHQb7N8/hqdefault.jpg" width="40%" alt="Video: The Black Triangle Trilogy - An AI Concept Game for the Amstrad CPC"></a>
<br><b>Video:</b> <a href="https://youtu.be/Z_b5pHQb7N8">The Black Triangle Trilogy - An AI Concept Game for the Amstrad CPC</a> (YouTube)
</p>

One disc, one campaign: WAVE, INVASION and SIEGE played in a row, joined by
story screens with pictures, typed text and music, and the story can be
spoken (an SSA-1, a DK'tronics or LambdaSpeak). After SIEGE, the
MCPC itself comes for the last stand: its wire-frame head fires laser beams
from its eyes, and you are the gun at the bottom. How well you did in the
three games decides your chances, and the last stand decides how it ends:
the Earth saved, another round one step harder, or the MCPC ruling the Earth.

The story starts from real reports of black triangles (Belgium 1989-90,
Phoenix 1997, the Hudson Valley, Illinois, New Jersey 2024) and turns into
fiction: the triangles are the MCPC's craft, sent back through time from the
quantum realm. The people in it are unnamed, and every picture is drawn in
code. Our own triangle, our own music.
It does not reproduce any existing game's name, graphics, sound or levels.

**The Black Triangle games** for the Amstrad CPC:

1. [**BLACK TRIANGLE WAVE**](https://github.com/lambdamikel/cpc-black-triangle-wave):
   a first-person spire-field shooter, where the black triangle first appears
2. [**BLACK TRIANGLE INVASION**](https://github.com/lambdamikel/cpc-black-triangle-invasion):
   a first-person vector tunnel shooter: the triangles come down their tunnel towards Earth
3. [**BLACK TRIANGLE SIEGE**](https://github.com/lambdamikel/cpc-black-triangle-siege):
   they come out of the tunnel and lay siege to the city
4. **BLACK TRIANGLE TRILOGY** (this one): all three as one campaign, with the story and the last stand

© 2026 Claude & LambdaMikel. Written in Z80 assembly by Claude (Anthropic),
in Claude Code, with LambdaMikel. The MCPC and its wire-frame head come from
LambdaMikel's
[*The Wrath of the MCPC*](https://github.com/lambdamikel/the-wrath-of-the-mcpc).

## Download and play

| file | what |
|---|---|
| **[trilogy.dsk](https://github.com/lambdamikel/cpc-black-triangle-trilogy/releases/download/v1.2/trilogy.dsk)** | the campaign disc (release 1.2, with speech). The latest build is [dsk/trilogy.dsk](dsk/trilogy.dsk) |

Put it in drive A of a CPC 464 with a disc drive (DDI-1), a 664 or a 6128,
or any CPC emulator, or a Gotek, and type

    RUN"TRILOGY

Runs on a plain CPC 464 64K (and 664/6128). Classic CRTC types 0/1/2 only;
no Plus features, no RAM expansion needed. There is no tape version.

In MAME:

    mame cpc464 -exp ddi1 -flop trilogy.dsk -autoboot_delay 3 -autoboot_command 'run"trilogy\n'

With an Amstrad SSA-1 on the disc interface's expansion port (or
`-exp:ddi1:exp dkspeech` for the DK'tronics), and S on the title:

    mame cpc464 -exp ddi1 -exp:ddi1:exp ssa1 -flop trilogy.dsk -autoboot_delay 3 -autoboot_command 'run"trilogy\n'

## Screenshots

| | |
|---|---|
| <img src="docs/title.png" alt="Title screen"><br>The title: 1, 2 or 3 picks the level, S the speech, SPACE starts the story, ESC skips it | <img src="docs/eupen.png" alt="Eupen, 1989"><br>Eupen, Belgium, 29 November 1989: the first triangle |
| <img src="docs/tvshow.png" alt="The TV round table"><br>1994: a German TV documentary, and the studio laughs | <img src="docs/wrath.png" alt="The Wrath of the MCPC"><br>2021: *The Wrath of the MCPC* |
| <img src="docs/terminal.png" alt="The MCPC's terminal"><br>The MCPC tells its plan | <img src="docs/newjersey.png" alt="New Jersey 2024"><br>New Jersey, 2024: drones, they say |
| <img src="docs/arsenal.png" alt="The city's guns"><br>Before SIEGE: the dome and the new guns | <img src="docs/report.png" alt="The report"><br>The report: each stage's result, the Earth's chances, the shields for the last stand |
| <img src="docs/boss.png" alt="The last stand"><br>The last stand: the MCPC fires from its eyes, the gun answers with plasma | <img src="docs/victory.png" alt="Victory"><br>EARTH IS SAVED |
| <img src="docs/again.png" alt="Another round"><br>Not beaten: another round, one step harder | <img src="docs/doom.png" alt="Doom"><br>THE MCPC RULES THE EARTH |

Taken in MAME (CPC 464 with DDI-1), every scanline doubled, except the
report, New Jersey, the city's guns and the doom ending: those are the
previews `tools/mkstory.py` renders from the same data. All 31 story
screens: [docs/screens.png](docs/screens.png).

## The campaign

* **Prologue**: the story so far, from Eupen 1989 to the MCPC's portal.
  SPACE goes on, ESC skips a chapter.
* **WAVE**: one sector, the reconnaissance. Reach the gate and get through
  the tunnel: 50%, plus up to 50% for the shield you have left. Lose the
  ship (or press ESC) and you get up to 40% for the drones you shot.
* **INVASION**: two waves of the tunnel. The result is the share of the
  triangles you shot down (halved if you lose your ships).
* **SIEGE**: three waves over the city. The result is how much of the city
  is left (halved if you lose your guns).
* **The report**: the Earth's chances are (WAVE + INVASION + 2 × SIEGE) / 4.
  They give your shields for the last stand: 1, plus 1 for every 20%, plus
  1 on EASY, at most 6.
* **The last stand**: 10 hits destroy the MCPC. Z and X or the joystick
  move the gun, SPACE fires.
  * Its eyes lock on to you, a marker shows where, and then they fire.
    From 5 hits on they fire twice in a row.
  * From 3 hits on it sheds bits, the 0s and 1s that fall towards you.
    Dodge them, or shoot them.
  * From 3 hits on it also moves faster.
  * A beam or a bit that hits the gun costs a shield. When the shields are
    gone, the last stand is lost.
  * ESC during the fight gives it up, and it counts as lost. ESC on the
    report skips the fight, and then your chances alone decide: 75% or more
    wins.
* **The endings**:
  * Win the last stand and the Earth is saved.
  * Lose, and with chances under 40%, or in round 3, the MCPC rules the
    Earth.
  * Otherwise it pulls back, wounded: another round starts with WAVE, one
    level harder.

The games each have their own controls (see their pages). In a game, ESC
ends that stage, and you keep what you made of it.

## Speech

S on the title picks how the story is spoken, and says the title in it as a
test. The choice holds for the whole campaign.

| | |
|---|---|
| **OFF** | no speech (the start-up setting) |
| **SSA-1** | the Amstrad SSA-1 speech synthesiser (SP0256-AL2) |
| **DK'TRONICS** | the DK'tronics speech synthesiser (SP0256-AL2) |
| **LAMBDA SP0256** | LambdaSpeak as an SSA-1: its own SP0256 |
| **LAMBDA DECTALK** | LambdaSpeak's DECtalk, with voices: Paul tells the story, Harry is the MCPC, Frank the TV professor, Dennis the officials |

The SSA-1 and the DK'tronics have no text-to-speech of their own: they speak
allophones. So the story is turned into allophones when the disc is built,
by the NRL letter-to-sound rules (Naval Research Laboratory, 1976) in
LambdaSpeak 4's C version (`tools/nrl/`), with respellings for the words
the rules get wrong. The player only feeds them to the chip, one whenever
it asks for the next. The numbers in the reports are spoken from small
tables of words. For DECtalk the player sends the text itself, a line at a
time, with a voice byte in front of each.

The speech starts with each page of text and stops at the next key, so
wait for it before pressing SPACE.

## How it works (short)

* **Chaining**: the files run one after another without a reset. The
  campaign's state sits in a block at #0040-#00FF: the stage, the level,
  the round, the three results, the score and the next file's name. A
  stage ends by jumping through a trampoline into the firmware's MC START
  PROGRAM, which loads and starts the next file.
* **The games** are built from their own repositories with `CAMPAIGN=1`.
  Built that way, a game reads the block, skips its title, plays its stage
  at the campaign's level, writes its result and chains on. The normal
  builds don't change. In the campaign build, the covers and the games are
  packed (`tools/lz.py`), and the loaders unpack them in place.
* **The story player** (STORY.BIN) has its own interrupt:
  * a split screen: a mode 0 picture with its own 16 colours, over mode 1
    text;
  * fades, ink effects (blinking lights, the radar's sweep, the turning
    portal), text typed out with colours and values filled in from the
    results;
  * three-voice AY music;
  * the speech (`src/speech.inc`): the interrupt feeds the synthesiser.
  The chapters (PROLOG, PROLOG2, INTER1, INTER2, FINALE, ENDING) are data
  files loaded at #2000.
* **The pictures** are drawn in code by `tools/art.py`: polygons, ellipses,
  ordered dither and gradients in mode 0. The woman of the covers returns
  for the happy ending. The two Wrath screens are screenshots of the
  original, converted.
* **The music** is our own: six tunes in `tools/tunes.py` (Eupen, the
  sightings' eerie arpeggio, the MCPC, victory, doom and the last stand),
  played by a small driver in `src/music.inc`.
* **The last stand** is code inside FINALE.DAT:
  * The MCPC's head, from *The Wrath of the MCPC*, is four pre-shifted
    sprites made of horizontal spans (`tools/mkboss.py`). A chain of 28
    LDIs copies them just behind the raster beam, so the head never
    flickers.
  * The gun, the shots, the bits and the beams are drawn with XOR.
  * The sound effects play on the music's third channel.

## Building

Needs [RASM](https://github.com/EdouardBERGE/rasm),
[iDSK](https://github.com/cpcsdk/idsk), gcc (for the NRL rules) and Python 3 with numpy and Pillow,
the `cpc464` ROM set (for the font), and the three games' repositories next
to this one, each built once with its own `tools/build.sh` (the campaign
takes their cover pictures from there):

    cpc-black-triangle-wave/
    cpc-black-triangle-invasion/
    cpc-black-triangle-siege/
    cpc-black-triangle-trilogy/

Say where the tools are, and the games if they are elsewhere, in the
environment or in `tools/config.local.sh` (not in git), for example

    RASM=$HOME/cpc/rasm/rasm
    IDSK=$HOME/cpc/idsk/iDSK
    CPC_ROMS=$HOME/cpc/mame-roms
    WAVE=$HOME/src/cpc-black-triangle-wave

and run

    tools/build.sh                 # -> dsk/trilogy.dsk

It also writes `build/test-boss.dsk`, a disc that starts the last stand
straight away, and previews of every story screen in `build/story/`.
`src/storytab.inc` is generated (it is in git too).

## Tools

| | |
|---|---|
| `tools/mkstory.py` | the whole story: every screen's picture, layout, text, spoken text, music and conditions. Writes the chapters' sources, `src/storytab.inc` and the previews |
| `tools/speech.py` | the spoken story: allophones for the SP0256 (with the NRL rules) and DECtalk lines with voices (`python3 tools/speech.py "text"` shows what it makes of it) |
| `tools/nrl/` | the NRL letter-to-sound rules, from LambdaSpeak 4 (GPL-3.0-or-later), compiled into `build/nrl.so` |
| `tools/art.py` | draws the story's pictures (`python3 tools/art.py out.png [names]` makes a preview sheet) |
| `tools/pics.py` | the title picture, the portal and the two Wrath screens (`tools/wrath/`) |
| `tools/tunes.py` | the six tunes and their instruments |
| `tools/mkboss.py` | the last stand's data: the head's pre-shifted span sprites (packed), the gun, the shots, the sparks, the line table |
| `tools/mcpchead.txt` | the MCPC's head as polylines (from *The Wrath of the MCPC*) |
| `tools/lz.py` | the packer, and the address at which a file can be unpacked in place |
| `tools/cpcgfx.py` | the CPC's colours, its font and text in pictures |
| `tools/amsdos.py` | AMSDOS headers |
| `tools/build.sh` | everything above, the three games' campaign builds, the disc image |
| `tools/run.lua` | headless MAME runs: `S_KEYS="from-to:key,..."` (CPC key numbers), `S_SHOTS` and `S_EVERY` for snapshots, `S_RUN` the command typed |

## Licence

GPL-3.0, see [LICENSE](LICENSE).
