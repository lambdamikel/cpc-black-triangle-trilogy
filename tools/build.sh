#!/bin/bash
# build.sh -- BLACK TRIANGLE TRILOGY: the boot, the story player and its
# chapters, and the campaign builds of the three games and their loaders
# (from the games' own folders, -DCAMPAIGN=1) -> dsk/trilogy.dsk
set -e
cd "$(dirname "$0")/.."
. tools/config.sh
T=$PWD
# the three games' repos, checked out next to this one (or say where they are,
# in the environment or in tools/config.local.sh)
: "${WAVE:=$T/../cpc-black-triangle-wave}"
: "${INVASION:=$T/../cpc-black-triangle-invasion}"
: "${SIEGE:=$T/../cpc-black-triangle-siege}"
mkdir -p build dsk
asm() {   # asm dir file.asm out.raw [defines...]
  local d=$1 f=$2 o=$3; shift 3
  rm -f "$o"
  ( cd "$d" && "$RASM" "$f" -ob "$o" -I"$T/src" "$@" 2>&1 | sed 's/\x1b\[[0-9;]*m//g' | grep -v -E '^(Pre-processing|Assembling|Write|curpath|$)' || true )
  [ -f "$o" ] || { echo "build: $f failed" >&2; exit 1; }
}
hdr() { python3 -I tools/amsdos.py "$@" >/dev/null; }

# the story: tables, chapters, pictures, previews
python3 -I tools/mkstory.py
python3 -I tools/mkboss.py
asm src boot.asm "$T/build/boot.raw"
asm src story.asm "$T/build/story.raw" -s -sz -sq -os "$T/build/story.sym"
# the player's labels for the code in the chapters (the final fight): SP_name
python3 -I - build/story.sym > build/story/storyapi.inc <<'EOF'
import sys
for line in open(sys.argv[1]):
    t = line.split()
    if len(t) == 2 and '.' not in t[1]:
        print('SP_%s equ #%s' % (t[1], t[0].split(':')[-1]))
EOF
hdr build/boot.raw TRILOGY.BIN build/TRILOGY.BIN 4000 4000
hdr build/story.raw STORY.BIN build/STORY.BIN 0200 0200
CHAPS=""
for c in PROLOG PROLOG2 INTER1 INTER2 FINALE ENDING; do
  l=$(echo $c | tr A-Z a-z)
  asm build/story $l.asm "$T/build/story/$l.raw" -I"$T/build/story"
  hdr build/story/$l.raw $c.DAT build/$c.DAT 2000 2000
  CHAPS="$CHAPS $c.DAT"
done

# The three games: loaders that unpack the cover and the game, both packed
game() {   # game dir main.asm NAME
  local d=$1 m=$2 n=$3 l
  l=$(echo $n | tr A-Z a-z)
  asm "$d/src" $m "$T/build/$l.raw" -DCAMPAIGN=1 -s -sz -sq -os "$T/build/$l.sym"
  local at
  at=$(python3 -I tools/lz.py build/$l.raw build/$l.gaz 0200)    # packed, and where it unpacks in place
  [ $((16#$at + $(stat -c %s build/$l.gaz))) -le $((16#8800)) ] || { echo "build: $n.GAZ too high" >&2; exit 1; }
  hdr build/$l.gaz $n.GAZ build/$n.GAZ $at $at
  asm "$d/src" loader.asm "$T/build/$l-loader.raw" -DCAMPAIGN=1 -DGAZADDR=$((16#$at))
  hdr build/$l-loader.raw $n.BIN build/$n.BIN 9000 9000
  tail -c 16384 "$d/build/$n.SCR" > build/$l-cover.scr
  python3 -I tools/lz.py build/$l-cover.scr build/$l-cover.lz >/dev/null
  hdr build/$l-cover.lz $n.SCZ build/$n.SCZ 1000 1000
}
game "$WAVE" spire.asm TRIANGLE
game "$INVASION" invasion.asm INVASION
game "$SIEGE" siege.asm SIEGE

FILES="TRILOGY.BIN STORY.BIN $CHAPS TRIANGLE.BIN TRIANGLE.SCZ TRIANGLE.GAZ INVASION.BIN INVASION.SCZ INVASION.GAZ SIEGE.BIN SIEGE.SCZ SIEGE.GAZ"
rm -f build/trilogy.dsk
"$IDSK" build/trilogy.dsk -n >/dev/null
for f in $FILES; do "$IDSK" build/trilogy.dsk -i build/$f >/dev/null 2>&1 || { echo "build: iDSK failed on $f (disc full?)" >&2; exit 1; }; done
cp build/trilogy.dsk dsk/trilogy.dsk
# a test disc that boots straight into the final fight (not for release)
asm src boot.asm "$T/build/boot-fin.raw" -DTESTFIN=1
mkdir -p build/testfin
hdr build/boot-fin.raw TRILOGY.BIN build/testfin/TRILOGY.BIN 4000 4000
cp build/trilogy.dsk build/test-boss.dsk
"$IDSK" build/test-boss.dsk -r TRILOGY.BIN >/dev/null 2>&1
"$IDSK" build/test-boss.dsk -i build/testfin/TRILOGY.BIN >/dev/null 2>&1
python3 -I - $FILES <<'EOF'
import os, sys
k = 0
for f in sys.argv[1:]:
    n = os.path.getsize('build/' + f)
    k += (n + 1023) // 1024
    print('  %-13s %6d' % (f, n))
print('  %d K of 178 K used, %d K free' % (k, 178 - k))
EOF
echo "  dsk/trilogy.dsk ready"
