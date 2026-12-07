; campaign.inc -- BLACK TRIANGLE TRILOGY: the campaign block and the chain
; from one stage to the next. Included by the boot program, the story player
; and the campaign builds of the three games (RASM -DCAMPAIGN=1).
;
; The block lives in #0040-#00FF: no stage touches it, and the firmware's
; restart leaves it alone. A stage ends with "ld hl,name : jp chain": the
; firmware is restarted through the lower ROM's MC START PROGRAM (as after
; a reset, but without one), and the stub in the block starts the disc ROM
; again, loads the next file and runs it. The machine is never reset, so the
; block carries the campaign from stage to stage.
CB      equ #0040
CB_MAGIC equ CB+0               ; "BTT1"
CB_ROM  equ CB+4                ; MC START PROGRAM's address in the lower ROM
CB_GO   equ CB+6                ; 1: set by the stub; a game that sees it plays its stage
CB_STAGE equ CB+7               ; 0 prologue, 1 wave, 2 invasion, 3 siege, 4 verdict
CB_DIFF equ CB+8                ; difficulty step: 0 easy, 1 normal, 2 hard, +1 each round
CB_ROUND equ CB+9               ; 1, 2, ...
CB_RES  equ CB+10               ; the stages' results, 0-100: wave, invasion, siege
CB_SCORE equ CB+13              ; the round's score, 3 bytes BCD, high first
CB_NAME equ CB+16               ; the next file: length, then up to 15 characters
CB_STUB equ CB+32               ; the stub, up to #00FE
CB_SPEECH equ #00FF             ; the story's speech (see the player's speech.inc)
TRAMPA  equ #BF00               ; the trampoline (RAM, no ROM over it)

ST_PRO  equ 0
ST_WAVE equ 1
ST_INV  equ 2
ST_SIEGE equ 3
ST_VERD equ 4

; incampaign: Z if a campaign is running and this program was loaded by it
; (the magic is there and the stub's flag is set). Clears the flag, so that a
; reset and an ordinary RUN later don't find it. Keeps BC, DE.
incampaign:
        ld hl,CB_GO
        ld a,(hl)
        ld (hl),0
        dec a
        ret nz
        ld hl,(CB_MAGIC)
        ld a,l
        cp "B"
        ret nz
        ld a,h
        cp "T"
        ret nz
        ld hl,(CB_MAGIC+2)
        ld a,l
        cp "T"
        ret nz
        ld a,h
        cp "1"
        ret

; addcscore: HL -> the stage's score (3 bytes BCD, high first): added to the round's
addcscore:
        inc hl
        inc hl
        ld de,CB_SCORE+2
        ld b,3
        or a
.a:     ld a,(de)
        adc a,(hl)
        daa
        ld (de),a
        dec hl
        dec de
        djnz .a
        ret

; chain: HL = the next file's name (length byte first). Never returns.
chain:  di
        ld bc,#7F00             ; all inks and the border black: the restart
.k:     out (c),c               ; then shows nothing of the old screen
        ld a,#54
        out (c),a
        inc c
        ld a,c
        cp 17
        jr c,.k
        ld de,CB_NAME
        ld bc,16
        ldir
        ld hl,tramp
        ld de,TRAMPA
        ld bc,trampn
        ldir
        jp TRAMPA
tramp:  ld ix,(CB_ROM)          ; (read while it is still RAM)
        ld bc,#7F89             ; lower ROM on, upper off, mode 1
        out (c),c
        ld hl,CB_STUB
        ld c,#FF                ; a program in RAM
        jp (ix)
trampn  equ $-tramp

NM_STORY: db 9,"STORY.BIN"
