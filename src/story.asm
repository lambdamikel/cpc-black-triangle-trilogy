; =============================================================================
;  BLACK TRIANGLE TRILOGY -- the story player (STORY.BIN)
;  Plays the story between the stages: the chapter for CB_STAGE (a file made
;  by tools/mkstory.py) holds the screens: packed pictures, palettes, ink
;  effects, typed text and the music. Then it keeps the campaign's books and
;  chains to the next stage.
;  The chapter is loaded with the firmware; then the player takes the machine
;  over (its own interrupt, as the games do) for the split screen: a mode 0
;  picture on top and mode 1 text below, switched by the interrupt in the
;  middle of the frame, with the inks of each part. The music runs from the
;  interrupt too. The firmware is only needed again for a chapter's second
;  file, and is given back for that while the screen is black.
;  (C) 2026 Claude & LambdaMikel
; =============================================================================
CHAP    equ #2000               ; the chapter (up to AMBUF)
AMBUF   equ #9E00               ; AMSDOS's 2K while a file loads
SCREEN  equ #C000
MARGIN  equ 1                   ; the text's left column

CAS_IN_OPEN   equ #BC77
CAS_IN_CLOSE  equ #BC7A
CAS_IN_DIRECT equ #BC83

; a screen record (made by mkstory.py)
R_COND  equ 0                   ; condition (C_...), #FF the end, #FE the next file
R_CA    equ 1
R_CB    equ 2
R_FLAGS equ 3                   ; F_...
R_MODES equ 4                   ; the upper part's mode, the lower part's mode * 4
R_SPLIT equ 5                   ; the interrupt (1-5 after VSYNC) that switches to the lower part, 0: none
R_PIC   equ 6                   ; packed picture, 0: a blank screen
R_PAL   equ 8                   ; 17 colours: pens 0-15, border
R_TPAL  equ 25                  ; 4 colours: the lower part's pens 0-3
R_FX    equ 29                  ; ink effects, 0: none
R_TEXT  equ 31                  ; text, 0: none
R_MUS   equ 33                  ; 0 keep the music, 1 fade it out, else a tune
R_TROW  equ 35                  ; the text's first row
R_HOLD  equ 36                  ; without F_KEY: frames/4 to wait after the text
R_LEN   equ 37

F_KEY   equ 1                   ; wait for a key at the end
F_KEEP  equ 2                   ; keep the picture, only new text
F_FAST  equ 4                   ; quicker fades
F_CODE  equ 8                   ; R_TEXT is code to run (the final fight)

C_ALL   equ 0
C_RESGE equ 1                   ; result CA >= CB
C_RESLT equ 2
C_OUT   equ 3                   ; outcome = CA
C_RNDGE equ 4                   ; round >= CA
C_RNDLT equ 5
C_TOTGE equ 6                   ; total >= CA
C_TOTLT equ 7

OC_WIN  equ 0                   ; the outcomes
OC_AGAIN equ 1
OC_DOOM equ 2
VICTORY equ 75                  ; the total that wins
DOOMED  equ 40                  ; below it the Earth is lost
MAXROUND equ 3                  ; and after this many rounds without a victory
MAXSHLD equ 6                   ; the shields for the final fight: 1 + total/20

        org #0200
start:  call incampaign         ; (clears the stub's flag)
        ld a,(CB_STAGE)
        cp ST_VERD+1            ; (a test disc: the finale from the fight on)
        jr nz,.nt
        ld a,ST_VERD
        ld (CB_STAGE),a
        ld (bossonly),a
.nt:    ld a,(CB_STAGE)
        ld hl,NM_PRO
        or a
        jr z,.f
        ld hl,NM_I1
        cp ST_INV
        jr z,.f
        ld hl,NM_I2
        cp ST_SIEGE
        jr z,.f
        call verdict            ; the outcome first: the screens depend on it
        ld hl,NM_FIN
.f:     call fload
        call takeover
        call spinit
        ld hl,CHAP
        call play
        call spstop
        xor a
        ld (escok),a
        call mfade
        call fadeout
        ld b,20
        call waitf
        call mstop
        ld a,(CB_STAGE)
        or a
        jr z,.pro
        cp ST_VERD
        jr z,.fin
        jp gostage
.pro:   ld a,1                  ; the prologue: a new campaign
        ld (CB_ROUND),a
        jr newround
.fin:   ld a,(outcome)
        cp OC_AGAIN
        jr nz,.over
        ld hl,CB_DIFF           ; another round, one step harder
        inc (hl)
        ld hl,CB_ROUND
        inc (hl)
        jr newround
.over:  xor a                   ; won or lost: the title again
        ld (CB_STAGE),a
        ld hl,NM_STORY
        jp chain

newround:
        xor a
        ld hl,CB_RES
        ld b,6
.c:     ld (hl),a
        inc hl
        djnz .c
        ld a,ST_WAVE
        ld (CB_STAGE),a
; gostage: A = stage: its loader
gostage:
        ld hl,NM_WAVE
        cp ST_WAVE
        jr z,.g
        ld hl,NM_INV
        cp ST_INV
        jr z,.g
        ld hl,NM_SIEGE
.g:     jp chain

; verdict: the total and the outcome
verdict:
        ld hl,CB_RES+2          ; T = (wave + invasion + 2 siege) / 4
        ld e,(hl)
        ld d,0
        ex de,hl
        add hl,hl
        ld a,(CB_RES)
        call .add
        ld a,(CB_RES+1)
        call .add
        srl h
        rr l
        srl h
        rr l
        ld a,l
        ld (total),a
        ld c,0                  ; shields: 1 + total / 20, one more on EASY
.s20:   inc c
        sub 20
        jr nc,.s20
        ld a,(CB_DIFF)
        or a
        jr nz,.s1
        inc c
.s1:    ld a,c
        cp MAXSHLD+1
        jr c,.s2
        ld a,MAXSHLD
.s2:    ld (shields),a
        ld a,l
        ld b,OC_WIN
        cp VICTORY
        jr nc,.o
        ld b,OC_DOOM
        cp DOOMED
        jr c,.o
        ld a,(CB_ROUND)
        cp MAXROUND
        jr nc,.o
        ld b,OC_AGAIN
.o:     ld a,b
        ld (outcome),a
        ret
.add:   add a,l
        ld l,a
        ret nc
        inc h
        ret

; ---------------------------------------------------------------- loading
; fload: HL = file name (length first): loaded where its header says
; (the firmware must be running)
fload:  ld b,(hl)
        inc hl
        ld de,AMBUF
        call CAS_IN_OPEN
        jr nc,.err
        ex de,hl
        call CAS_IN_DIRECT
        jp CAS_IN_CLOSE
.err:   rst 0

; nextfile: HL = file name: the firmware back for a moment (the screen is
; black and blank), the file over the chapter, the machine taken over again
nextfile:
        push hl
        call spstop
        call mstop
        call cls
        di
        ld hl,(save38)
        ld (#0038),hl
        ld a,(save38+2)
        ld (#003A),a
        ei
        pop hl
        call fload
        jr grab

; takeover: our interrupt; the ROM font copied; the screen black
takeover:
        di
        ld hl,(#0038)
        ld (save38),hl
        ld a,(#003A)
        ld (save38+2),a
        ld hl,fcopy             ; the character set from the lower ROM: by
        ld de,AMBUF             ; code above it (the ROM hides this code)
        ld bc,fcopyn
        ldir
        call AMBUF
        ld hl,hwtop             ; all black
        ld b,21
.b:     ld (hl),#54
        inc hl
        djnz .b
        xor a
        ld (split),a
        ld (fadelev),a
        ld a,#8D
        ld (toprmr),a
        ld (botrmr),a
        call cls
        xor a
        ld (mon),a
        call mquiet
grab:   di
        ld a,#C3
        ld (#0038),a
        ld hl,isr
        ld (#0039),hl
        im 1
        ei
        ret

fcopy:  ld bc,#7F89             ; the lower ROM on
        out (c),c
        ld hl,#3800+32*8
        ld de,FONT
        ld bc,96*8
        ldir
        ld hl,#3800+164*8       ; and the (C) sign (164) as character 127
        ld de,FONT+95*8
        ld bc,8
        ldir
        ld bc,#7F8D             ; both ROMs off
        out (c),c
        ret
fcopyn  equ $-fcopy

; ---------------------------------------------------------------- interrupt
; 6 a frame; the one in VSYNC is number 0. Number 0 sets the upper part's
; mode and inks and runs the music and the keyboard; number SPLIT (if any)
; sets the lower part's mode and its pens 0-3.
isr:    push af
        push bc
        push hl
        ld b,#F5
        in a,(c)
        rra
        ld hl,icount
        jr c,.vs
        inc (hl)
        ld a,(split)
        cp (hl)
        jr nz,.out
        ld b,#7F
        ld a,(botrmr)
        out (c),a
        ld hl,hwbot
        ld c,0
.p:     out (c),c
        ld a,(hl)
        out (c),a
        inc hl
        inc c
        ld a,c
        cp 4
        jr c,.p
.out:   call spfeed
        pop hl
        pop bc
        pop af
        ei
        ret
.vs:    ld (hl),0
        ld b,#7F
        ld a,(toprmr)
        out (c),a
        ld hl,hwtop
        ld c,0
.t:     out (c),c
        ld a,(hl)
        out (c),a
        inc hl
        inc c
        ld a,c
        cp 17
        jr c,.t
        ld hl,frames
        inc (hl)
        push de
        push ix
        call music
        call kscan
        pop ix
        pop de
        jr .out

; kscan: the keyboard matrix into KMAT (a bit 0 = pressed)
kscan:  ld bc,#F40E
        out (c),c
        ld bc,#F6C0
        out (c),c
        ld bc,#F600
        out (c),c
        ld bc,#F792
        out (c),c
        ld hl,KMAT
        ld a,#40
.r:     ld b,#F6
        out (c),a
        ld b,#F4
        ini
        inc a
        cp #4A
        jr c,.r
        ld bc,#F782
        out (c),c
        ld bc,#F600
        out (c),c
        ret

; ---------------------------------------------------------------- frames
; frame: wait for the next frame; then the ink effects, the palette and the keys
frame:  ld hl,frames
        ld a,(hl)
.w:     cp (hl)
        jr z,.w
        call fxtick
        call palupd
        ld c,0                  ; bit 0: SPACE, RETURN, ENTER, COPY or fire
        ld a,(KMAT+5)           ; SPACE
        rla
        jr nc,.a
        ld a,(KMAT+2)           ; RETURN
        and 4
        jr z,.a
        ld a,(KMAT)             ; ENTER
        and #40
        jr z,.a
        ld a,(KMAT+1)           ; COPY
        and 2
        jr z,.a
        ld a,(KMAT+9)           ; fire 1, fire 2
        and #30
        cp #30
        jr z,.n
.a:     ld c,1
.n:     ld a,(KMAT+8)           ; bit 1: ESC
        and 4
        jr nz,.e
        set 1,c
.e:     ld a,(kdown)
        cpl
        and c
        ld (kedge),a
        ld a,c
        ld (kdown),a
        ld a,(kedge)
        and 2
        ret z
        ld a,(escok)
        or a
        ret z
        ld (escf),a
        ld (tskip),a
        ret

; waitf: B frames
waitf:  push bc
        call frame
        pop bc
        djnz waitf
        ret

; waitfk: B frames, or until a key: then the text is typed at once
waitfk: push bc
        call frame
        pop bc
        ld a,(kedge)
        rra
        jr c,.k
        ld a,(escf)
        or a
        ret nz
        djnz waitfk
        ret
.k:     ld a,1
        ld (tskip),a
        ret

; waitkey: a new key press (a blinking prompt in the corner meanwhile)
waitkey:
        ld a,(escf)
        or a
        ret nz
        ld b,0
.l:     push bc
        call frame
        pop bc
        inc b
        ld a,b
        and 15
        jr nz,.k
        ld a,b
        and 16
        ld a,">"
        jr z,.d
        ld a," "
.d:     push bc
        call prompt
        pop bc
.k:     ld a,(escf)
        or a
        jr nz,.x
        ld a,(kedge)
        rra
        jr nc,.l
.x:     ld a," "
; prompt: A = the character in the bottom right corner, pen 1
prompt: ld hl,(tcol)            ; (tcol, trow)
        push hl
        ld hl,24*256+39
        ld (tcol),hl
        ld hl,tpen
        ld c,(hl)
        ld (hl),1
        push bc
        call putc
        pop bc
        ld a,c
        ld (tpen),a
        pop hl
        ld (tcol),hl
        ret

; ---------------------------------------------------------------- palette
; fxtick: the screen's colours, then its ink effects over them. An effect:
; type (1: one pen cycles, 2: pens rotate), pen, period, n, n colours
fxtick: ld hl,basepal
        ld de,tgt
        ld bc,21
        ldir
        ld hl,(fxp)
        ld a,h
        or l
        ret z
        ld de,fxst
.e:     ld a,(hl)
        or a
        ret z
        ld (fxtype),a
        inc hl
        ld a,(hl)
        ld (fxpen),a
        inc hl
        ld c,(hl)               ; C = period
        inc hl
        ld b,(hl)               ; B = n
        inc hl                  ; HL = the colours
        ld a,(de)               ; the counter
        inc a
        cp c
        jr c,.c1
        xor a
        ld (de),a
        inc de
        ld a,(de)               ; the next phase
        inc a
        cp b
        jr c,.c2
        xor a
        jr .c2
.c1:    ld (de),a
        inc de
        ld a,(de)
.c2:    ld (de),a               ; A = phase
        inc de
        push de
        push hl
        ld c,a
        ld a,(fxtype)
        cp 2
        jr z,.rot
        ld a,c                  ; one pen: colour[phase]
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld c,(hl)
        ld hl,tgt
        ld a,(fxpen)
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld (hl),c
        jr .nx
.rot:   ld a,(fxpen)            ; pens pen..pen+n-1: colour[(i + phase) mod n]
        ld hl,tgt
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ex de,hl                ; DE = tgt + pen
        pop hl
        push hl                 ; HL = the colours
        ld a,b
        ld (fxcnt),a
.r:     push hl
        ld a,c
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld a,(hl)
        ld (de),a
        pop hl
        inc de
        inc c
        ld a,c
        cp b
        jr c,.r2
        ld c,0
.r2:    ld a,(fxcnt)
        dec a
        ld (fxcnt),a
        jr nz,.r
.nx:    pop hl
        pop de
        ld c,b                  ; past the n colours
        ld b,0
        add hl,bc
        jp .e

; palupd: the colours at the current fade level, for the interrupt
palupd: ld a,(fadelev)
        add a,a
        ld l,a
        ld h,0
        ld de,FADEP
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)               ; DE = this level's table
        ld hl,tgt
        ld bc,hwtop
        ld a,21
.l:     push af
        ld a,(hl)
        push hl
        ld l,a
        ld h,0
        add hl,de
        ld a,(hl)
        ld (bc),a
        pop hl
        inc hl
        inc bc
        pop af
        dec a
        jr nz,.l
        ret

fadein: ld a,(fadelev)
        cp 6
        ret z
        inc a
        ld (fadelev),a
        call fstep
        jr fadein
fadeout:
        ld a,(fadelev)
        or a
        ret z
        dec a
        ld (fadelev),a
        call fstep
        jr fadeout
fstep:  ld b,4
        ld a,(sflags)
        and F_FAST
        jr z,.w
        ld b,2
.w:     jp waitf

; ---------------------------------------------------------------- screens
; play: HL = the first screen record of a chapter
play:   ld a,(hl)
        cp #FF
        ret z
        cp #FE
        jr nz,.s
        inc hl                  ; the chapter goes on in another file
        push hl
        call fadeout
        pop hl
        call nextfile
        ld hl,CHAP
        jr play
.s:     push hl
        call cond
        pop hl
        jr nz,.nx
        ld a,(bossonly)         ; (test) the screens before the first code one skipped
        or a
        jr z,.go
        push hl
        ld de,R_FLAGS
        add hl,de
        bit 3,(hl)
        pop hl
        jr z,.nx
        xor a
        ld (bossonly),a
.go:    ld (scrp),hl
        push hl
        pop ix
        call show
        ld a,(escf)
        or a
        ret nz
        ld hl,(scrp)
.nx:    ld de,R_LEN
        add hl,de
        jr play

; cond: HL = record: Z if it is to be shown
cond:   ld a,(hl)
        inc hl
        ld c,(hl)               ; CA
        inc hl
        ld b,(hl)               ; CB
        or a
        ret z
        cp C_OUT
        jr nz,.r
        ld a,(outcome)
        cp c
        ret
.r:     ld d,a                  ; D = the kind
        cp C_RNDGE
        jr c,.res
        cp C_TOTGE
        jr nc,.tot
        ld a,(CB_ROUND)
        cp c
        jr .cmp
.tot:   ld a,(total)
        cp c
        jr .cmp
.res:   ld hl,CB_RES
        ld a,c
        add a,l
        ld l,a
        ld a,(hl)
        cp b
.cmp:   ld a,d                  ; NC: the value >= the threshold
        jr c,.lt
        cp C_RESGE
        ret z
        cp C_RNDGE
        ret z
        cp C_TOTGE
        ret
.lt:    cp C_RESLT
        ret z
        cp C_RNDLT
        ret z
        cp C_TOTLT
        ret

; show: IX = the record: one screen
show:   call spstop
        ld a,(ix+R_FLAGS)
        ld (sflags),a
        bit 1,a                 ; F_KEEP
        jr nz,.keep
        call fadeout
        ld a,(ix+R_MODES)
        and 3
        or #8C
        ld (toprmr),a
        ld a,(ix+R_MODES)
        rrca
        rrca
        and 3
        or #8C
        ld (botrmr),a
        ld a,(ix+R_SPLIT)
        ld (split),a
        push ix
        pop hl
        ld de,R_PAL
        add hl,de
        ld de,basepal
        ld bc,21
        ldir
        ld l,(ix+R_FX)
        ld h,(ix+R_FX+1)
        ld (fxp),hl
        ld hl,fxst
        ld b,16
.z:     ld (hl),0
        inc hl
        djnz .z
        ld l,(ix+R_PIC)
        ld h,(ix+R_PIC+1)
        ld a,h
        or l
        jr z,.blank
        ld de,SCREEN
        call unlz
        jr .shown
.blank: call cls
.shown: ld a,(ix+R_TROW)
        ld (trow0),a
        call fadein
        jr .text
.keep:  ld a,(ix+R_TROW)
        ld (trow0),a
        call clrtext
.text:  ld l,(ix+R_MUS)
        ld h,(ix+R_MUS+1)
        ld a,h
        or a
        jr nz,.tune
        or l
        jr z,.tx
        call mfade
        jr .tx
.tune:  call mstart
.tx:    bit 3,(ix+R_FLAGS)      ; F_CODE: run it, and that is the screen
        jr z,.tx2
        ld l,(ix+R_TEXT)
        ld h,(ix+R_TEXT+1)
        push ix
        call jphl
        pop ix
        ret
.tx2:   xor a
        ld (tskip),a
        ld a,MARGIN
        ld (tcol),a
        ld a,(trow0)
        ld (trow),a
        ld a,1
        ld (tspeed),a
        ld a,1
        ld (tpen),a
        ld l,(ix+R_TEXT)
        ld h,(ix+R_TEXT+1)
        ld a,h
        or l
        push ix
        call nz,typetext
        pop ix
        ld a,(escf)
        or a
        ret nz
        bit 0,(ix+R_FLAGS)
        jp nz,waitkey
        ld a,(ix+R_HOLD)
        or a
        ret z
        add a,a
        add a,a
        ld b,a
        xor a
        ld (tskip),a
        jp waitfk

jphl:   jp (hl)

; ---------------------------------------------------------------- text
; typetext: HL = text: characters 32-127, and
;   1-3 pen, 4 n pause n frames, 5 n a value, 6 a new page (after a key),
;   7 n column, 8 n frames per character, 9 n row, 10 new line,
;   11 nn nn the page's speech (see speech.inc), 12 the difficulty (waits
;   for 1, 2 or 3), 13 the speech mode's name, 0 the end
typetext:
        ld a,(hl)
        inc hl
        or a
        ret z
        cp 32
        jp nc,.ch
        cp 4
        jr nc,.c4
        ld (tpen),a
        jr typetext
.c4:    jr nz,.c5
        ld b,(hl)
        inc hl
        ld a,(tskip)
        or a
        jr nz,typetext
        push hl
        call waitfk
        pop hl
        jr typetext
.c5:    cp 5
        jr nz,.c6
        ld a,(hl)
        inc hl
        push hl
        call value
        ld hl,vbuf
        call typetext
        pop hl
        jr typetext
.c6:    cp 6
        jr nz,.c7
        push hl
        call waitkey
        call spstop
        call clrtext
        pop hl
        ld a,(trow0)
        ld (trow),a
        ld a,MARGIN
        ld (tcol),a
        ld a,(escf)
        ld (tskip),a
        jr typetext
.c7:    cp 7
        jr nz,.c8
        ld a,(hl)
        inc hl
        ld (tcol),a
        jr typetext
.c8:    cp 8
        jr nz,.c9
        ld a,(hl)
        inc hl
        ld (tspeed),a
        jr typetext
.c9:    cp 9
        jr nz,.c10
        ld a,(hl)
        inc hl
        ld (trow),a
        jp typetext
.c10:   cp 10
        jr nz,.c11
        ld a,MARGIN
        ld (tcol),a
        ld a,(trow)
        inc a
        ld (trow),a
        jp typetext
.c11:   cp 11
        jr nz,.c12
        call spsay
        jp typetext
.c12:   cp 12
        jr nz,.c13
        push hl
        call choose
        pop hl
        jp typetext
.c13:   cp 13
        jp nz,typetext
        push hl
        ld hl,(tcol)
        ld (spnpos),hl
        call spname
        pop hl
        ld a,(tcol)
        add a,SPNAMEW
        ld (tcol),a
        jp typetext
.ch:    push hl
        call putc
        ld a,(tskip)
        or a
        jr nz,.nd
        ld a,(tspeed)
        or a
        jr z,.nd
        ld b,a
        call waitfk
.nd:    pop hl
        jp typetext

; choose: the difficulty: 1, 2 or 3 (fire: NORMAL); then its name
choose: xor a
        ld (escok),a
.l:     call frame
        call spkey
        ld a,(KMAT+8)
        ld c,0
        rra
        jr nc,.k                ; 1
        inc c
        rra
        jr nc,.k                ; 2
        ld a,(KMAT+7)
        inc c
        and 2
        jr z,.k                 ; 3
        ld a,(kedge)
        rra
        jr nc,.l
        ld c,1
.k:     ld a,c
        ld (CB_DIFF),a
        ld a,1
        ld (escok),a
        ld a,6
        call value
        ld hl,vbuf
        xor a
        ld (tskip),a
        jp typetext

; value: A = which: into vbuf as text (0 at the end)
;   0-2 a result, 3 the total, 4 the round, 5 the score, 6 the difficulty,
;   7 the next round, 8 the next difficulty, 9 the shields
value:  ld de,vbuf
        cp 5
        jr z,.v5
        call vget
        jr nc,.num
        ld hl,DNAMES            ; a difficulty: its name
        or a
        jr z,.n3
        ld b,a
.n2:    ld a,(hl)
        inc hl
        or a
        jr nz,.n2
        djnz .n2
.n3:    ld a,(hl)
        ld (de),a
        or a
        ret z
        inc hl
        inc de
        jr .n3
.v5:    ld hl,CB_SCORE
        ld b,3
.s:     ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        call .dig
        ld a,(hl)
        call .dig
        inc hl
        djnz .s
        jr .end
.num:   ld c,0                  ; A as a number, no leading zeros
        ld b,100
        call .d
        ld b,10
        call .d
        ld c,1
        ld b,1
        call .d
.end:   xor a
        ld (de),a
        ret
.d:     ld l,"0"                ; the digit for B (not shown if a leading 0)
.dl:    sub b
        jr c,.dd
        inc l
        jr .dl
.dd:    add a,b
        ld h,a
        ld a,l
        cp "0"
        jr nz,.ds
        ld a,c
        or a
        jr z,.dz
        ld a,l
.ds:    ld (de),a
        inc de
        ld c,1
.dz:    ld a,h
        ret
.dig:   and 15
        add a,"0"
        ld (de),a
        inc de
        ret

; vget: A = which value (not the score): A = it; carry: a difficulty (0-5)
vget:   cp 3
        jr nc,.v3
        ld hl,CB_RES
        add a,l
        ld l,a
        ld a,(hl)
        or a
        ret
.v3:    ld hl,total
        jr z,.m                 ; 3
        ld hl,CB_ROUND
        cp 4
        jr z,.m
        cp 7
        jr z,.r1
        ld hl,shields
        cp 9
        jr z,.m
        cp 6
        ld a,(CB_DIFF)
        jr z,.n
        inc a                   ; 8: the next round's
.n:     cp 5
        jr c,.n1
        ld a,5
.n1:    scf
        ret
.r1:    ld a,(hl)
        inc a
        or a
        ret
.m:     ld a,(hl)
        or a
        ret

DNAMES: db "EASY",0,"NORMAL",0,"HARD",0,"VERY HARD",0,"BRUTAL",0,"HOPELESS",0

; putc: A = character at (tcol, trow) in pen tpen (mode 1); tcol moves on
putc:   sub 32
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,FONT
        add hl,de
        ex de,hl                ; DE = the glyph
        ld a,(trow)
        add a,a
        ld l,a
        ld h,0
        ld bc,ROWADR
        add hl,bc
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,(tcol)
        add a,a
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a                  ; HL = the screen
        ld a,(tpen)
        add a,a
        add a,a
        add a,a
        add a,a
        ld c,a
        ld b,8
.l:     push bc
        ld a,(de)
        push de
        push hl
        ld e,a
        rrca
        rrca
        rrca
        rrca
        and 15
        or c
        ld l,a
        ld h,PENTAB/256
        ld d,(hl)
        ld a,e
        and 15
        or c
        ld l,a
        ld e,(hl)
        pop hl
        ld (hl),d
        inc hl
        ld (hl),e
        dec hl
        ld a,h
        add a,8
        ld h,a
        pop de
        inc de
        pop bc
        djnz .l
        ld hl,tcol
        inc (hl)
        ret

; clrtext: rows trow0..24 cleared
clrtext:
        ld a,(trow0)
        cp 25
        ret nc
        ld b,a
        ld a,25
        sub b
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl               ; rows * 80
        dec hl
        ld (.n+1),hl
        ld a,b
        add a,a
        ld l,a
        ld h,0
        ld de,ROWADR
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld b,8
.l:     push bc
        push hl
        ld d,h
        ld e,l
        inc de
        ld (hl),0
.n:     ld bc,0
        ldir
        pop hl
        ld a,h
        add a,8
        ld h,a
        pop bc
        djnz .l
        ret

; cls: the whole screen 0
cls:    ld hl,SCREEN
        ld de,SCREEN+1
        ld bc,#3FFF
        ld (hl),0
        ldir
        ret

        include "music.inc"
        include "unlz.inc"
        include "campaign.inc"
        include "speech.inc"

NM_PRO: db 10,"PROLOG.DAT"
NM_I1:  db 10,"INTER1.DAT"
NM_I2:  db 10,"INTER2.DAT"
NM_FIN: db 10,"FINALE.DAT"
NM_WAVE: db 12,"TRIANGLE.BIN"
NM_INV: db 12,"INVASION.BIN"
NM_SIEGE: db 9,"SIEGE.BIN"

; ---------------------------------------------------------------- variables
save38: ds 3
icount: db 0
frames: db 0
split:  db 0
toprmr: db #8D
botrmr: db #8D
hwtop:  ds 17                   ; pens 0-15, border: hardware colours
hwbot:  ds 4
basepal: ds 21                  ; the screen's colours (firmware numbers)
tgt:    ds 21                   ; with the effects
fadelev: db 0
fxp:    dw 0
fxst:   ds 16
fxtype: db 0
fxpen:  db 0
fxcnt:  db 0
KMAT:   ds 10,#FF
kdown:  db 0
kedge:  db 0
escf:   db 0
escok:  db 1
tskip:  db 0
tcol:   db 0                    ; (tcol, trow together)
trow:   db 0
trow0:  db 0
tpen:   db 1
tspeed: db 2
sflags: db 0
scrp:   dw 0
outcome: db 0
total:  db 0
shields: db 3
bossonly: db 0
vbuf:   ds 16

        align 256
        include "storytab.inc"  ; (tools/mkstory.py) PENTAB first, ROWADR, FADEP, NOTES
FONT:   ds 96*8
        assert $ <= CHAP
