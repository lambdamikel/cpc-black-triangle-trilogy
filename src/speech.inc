; speech.inc -- BLACK TRIANGLE TRILOGY: the story, spoken. CB_SPEECH says how:
;   0 off, 1 an Amstrad SSA-1, 2 a DK'tronics speech synthesiser, 3 LambdaSpeak
;   as an SSA-1 (its SP0256), 4 LambdaSpeak's DECtalk.
; A page of text starts with code 11 and the addresses of its two streams
; (tools/speech.py made them from the page's spoken text at build time):
;   SP0256-AL2 allophones: 0-63, #C0+n value n, #FF the end
;   DECtalk lines: a voice byte (#B1-#B9), text, CR; #05 n value n; 0 the end
; spsay copies the mode's stream into SPBUF with the values filled in, and
; the interrupt feeds it on: an allophone whenever the SP0256 asks for the
; next one, or a character a time to LambdaSpeak, which queues DECtalk's lines.
SPBUF   equ AMBUF               ; 2K, free while no file loads
SP_SSA  equ #FBEE               ; the SSA-1: status bit 6 /LRQ
SP_DK   equ #FBFE               ; the DK'tronics: status bit 7 /LRQ
SP_LS   equ #FBEE               ; LambdaSpeak

; spinit: LambdaSpeak into the mode's own (and its spoken confirmations off).
; Nothing for the SSA-1 and the DK'tronics: they would say the bytes
spinit: ld a,(CB_SPEECH)
        cp 3
        ret c
        ld e,#E2                ; its SSA-1, the SP0256
        jr z,.s
        ld e,#EE                ; DECtalk
.s:     ld bc,SP_LS
        ld a,#E8
        out (c),a
        call sppace
        out (c),e
sppace: push bc                 ; about a millisecond
        ld b,0
.w:     djnz .w
        pop bc
        ret

; spstop: the speech stopped (DECtalk's queue too)
spstop: xor a
        ld (spst),a
        ld a,(CB_SPEECH)
        cp 4
        ret nz
        ld bc,SP_LS
        ld a,#DF
        out (c),a
        ret

; spsay: HL -> a page's two streams: spoken from now on; HL past them
spsay:  ld (spcur),hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        push bc
        push de
        call spstop
        pop hl                  ; the allophones
        pop de                  ; DECtalk
        ld a,(CB_SPEECH)
        or a
        jr z,.x
        cp 4
        jr z,.dt
        ld bc,SP_SSA
        cp 2
        ld a,#40
        jr nz,.p
        ld bc,SP_DK
        ld a,#80
.p:     ld (spmask),a
        ld (spport),bc
        ld a,h
        or l
        jr z,.x
        call alexp
        ld a,1
        jr .go
.dt:    ex de,hl
        ld bc,SP_LS
        ld (spport),bc
        ld a,h
        or l
        jr z,.x
        call dtexp
        ld a,255                ; at most this many interrupts for the stop
        ld (spwait),a
        ld a,2
.go:    ld hl,SPBUF
        ld (spptr),hl
        ld (spst),a
.x:     pop hl
        ret

; spfeed (from the interrupt, 300 times a second). Keeps DE, IX
spfeed: ld a,(spst)
        or a
        ret z
        ld bc,(spport)
        dec a
        jr nz,.dt
        in a,(c)                ; the SP0256's /LRQ low: it takes the next
        ld hl,spmask
        and (hl)
        ret nz
        ld hl,(spptr)
        ld a,(hl)
        inc a
        jr z,.end
        dec a
        out (c),a
        inc hl
        ld (spptr),hl
        ret
.end:   ld (spst),a             ; (A = 0)
        ret
.dt:    dec a
        jr nz,.tx
        ld hl,spwait            ; DECtalk: quiet first, after the stop
        dec (hl)
        jr z,.go                ; (it never says so: no card)
        ld a,(hl)
        cp 240
        ret nc
        in a,(c)
        cp 32                   ; READY
        ret nz
.go:    ld a,3
        ld (spst),a
        ret
.tx:    ld hl,(spptr)
        ld a,(hl)
        or a
        jr z,.end
        out (c),a
        inc hl
        ld (spptr),hl
        ret

; alexp: HL = allophones: into SPBUF, with the values as words
alexp:  ld de,SPBUF
.l:     ld a,(hl)
        inc hl
        ld (de),a
        cp #C0
        jr nc,.v
        inc de
        jr .l
.v:     inc a
        ret z                   ; #FF: the end
        dec a
        and #0F
        push hl
        call vget
        jr nc,.num
        ld hl,AL_LEVEL          ; a difficulty: its name
        call alword
        jr .nx
.num:   call alnum
.nx:    pop hl
        jr .l

; alnum: A (0-199) as words at DE
alnum:  cp 100
        jr c,.t
        sub 100
        push af
        ld a,1
        ld hl,AL_NUM
        call alword
        ld hl,AL_HUND
        call alcpy
        pop af
        ret z
.t:     ld hl,AL_NUM
        cp 20
        jr c,alword
        ld c,#FF
.tl:    inc c
        sub 10
        jr nc,.tl
        add a,10                ; A the units, C the tens
        push af
        ld a,c
        sub 2
        ld hl,AL_TENS
        call alword
        pop af
        or a
        ret z
        ld hl,AL_NUM
; alword: HL = a table of words, A = which: copied to DE (without its #FF)
alword: add a,a
        add a,l
        ld l,a
        jr nc,.n
        inc h
.n:     ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
alcpy:  ld a,(hl)
        cp #FF
        ret z
        ld (de),a
        inc hl
        inc de
        jr alcpy

; dtexp: HL = DECtalk lines: into SPBUF, with the values as text
dtexp:  ld de,SPBUF
.l:     ld a,(hl)
        inc hl
        cp 5
        jr z,.v
        ld (de),a
        inc de
        or a
        jr nz,.l
        ret
.v:     ld a,(hl)
        inc hl
        push hl
        push de
        call value              ; into vbuf
        pop de
        ld hl,vbuf
.c:     ld a,(hl)
        or a
        jr z,.e
        cp "A"
        jr c,.s
        or #20                  ; lower case: "hard" is a word, not letters
.s:     ld (de),a
        inc hl
        inc de
        jr .c
.e:     pop hl
        jr .l

; spkey (the title, every frame): S, the next mode: its name, and the speech
; again in it
spkey:  ld a,(KMAT+7)
        and #10
        ld hl,sdown
        jr z,.d
        ld (hl),0
        ret
.d:     ld a,(hl)
        ld (hl),1
        or a
        ret nz
        call spstop
        ld hl,CB_SPEECH
        ld a,(hl)
        inc a
        cp 5
        jr c,.s
        xor a
.s:     ld (hl),a
        call spinit
        call spname
        ld hl,(spcur)
        ld a,h
        or l
        ret z
        jp spsay

; spname: the mode's name at spnpos, in yellow (the text's place kept)
spname: ld hl,(tcol)
        push hl
        ld a,(tpen)
        push af
        ld hl,(spnpos)
        ld (tcol),hl
        ld a,2
        ld (tpen),a
        ld hl,SPNAMES
        ld de,SPNAMEW
        ld a,(CB_SPEECH)
        or a
        jr z,.n
        ld b,a
.m:     add hl,de
        djnz .m
.n:     ld b,SPNAMEW
.l:     ld a,(hl)
        push hl
        push bc
        call putc
        pop bc
        pop hl
        inc hl
        djnz .l
        pop af
        ld (tpen),a
        pop hl
        ld (tcol),hl
        ret

spst:   db 0                    ; 0 quiet, 1 SP0256, 2 DECtalk: the stop first, 3 DECtalk
spport: dw 0
spmask: db 0
spptr:  dw 0
spwait: db 0
spcur:  dw 0                    ; the page being spoken (S says it again)
spnpos: dw 0                    ; where the title shows the mode's name
sdown:  db 0
