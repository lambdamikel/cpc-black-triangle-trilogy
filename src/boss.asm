; =============================================================================
;  BLACK TRIANGLE TRILOGY -- the final fight: THE LAST STAND
;  The code of a FINALE screen (flag F_CODE), included at the end of the
;  chapter (build/story/finale.asm) and run by the story player, whose
;  interrupt, music, keyboard scan and palette it uses (the SP_ labels:
;  storyapi.inc, made from the player's symbols by tools/build.sh).
;  The MCPC's head (tools/mkboss.py) drifts over the city. When its eyes
;  charge, a target marker follows the gun, locks, and two beams fire at it.
;  The gun needs WINHITS plasma hits; it has SP_SHIELDS shields. From 3 hits
;  on the MCPC also drops bits, and it grows faster and fires twice.
;  Sets SP_OUTCOME: OC_WIN; lost: OC_AGAIN or OC_DOOM, as the verdict says.
;  Mode 1: pen 1 the head, pen 2 its eyes, beams and target, pen 3 the gun,
;  the shots and the panel. Everything that moves is drawn with XOR, except
;  the head, which is blitted (and nothing XOR-drawn may be in its box then).
;  (C) 2026 Claude & LambdaMikel
; =============================================================================
        include "storyapi.inc"
        include "bossdata.inc"

B_GUNY  equ 186                 ; the gun's top line (10 lines)
B_BALLY equ 181                 ; a new shot's top line
B_BEAMY equ 190                 ; where the beams end
B_MARKY equ 196                 ; the target marker's top line
B_BITY  equ HEADY+HEADH+2       ; where the falling bits appear
B_HITY  equ HEADY+HEADH+1       ; a shot at or above this line reaches the head
B_SPKY  equ HEADY+HEADH+2       ; the sparks of a hit (below the head's box)
B_TOP   equ 18                  ; a shot that misses flies up to here
WINHITS  equ 10                  ; hits to win
HXMIN   equ 4                   ; the head's left pixel
HXMAX   equ (79-HEADWB-1)*4      ; its box (a black byte each side) on the screen
PXMIN   equ 4                   ; the gun's left pixel
PXMAX   equ 300
NBALL   equ 2
NBIT    equ 4
NSPARK  equ 5
HBASE   equ #C000+HEADY/8*80

ST_MOVE equ 0
ST_CHRG equ 1
ST_FIRE equ 2

CO_HEAD equ 15                  ; orange
CO_EYES equ 18                  ; bright green
CO_GUN  equ 20                  ; bright cyan

SX_SHOT equ 1
SX_BOOM equ 2
SX_CHRG equ 3
SX_BEAM equ 4
SX_PHIT equ 5
SX_BLAST equ 6
SX_MAT  equ 7
SX_TICK equ 8

; ---------------------------------------------------------------- the fight
BOSS_RUN:
        xor a
        ld (SP_ESCOK),a         ; ESC gives up instead
        ld hl,b_vars
        ld de,b_vars+1
        ld bc,b_varsn-1
        ld (hl),0
        ldir
        ld a,(SP_FRAMES)
        ld (b_lastf),a
        ld l,a
        ld a,r
        ld h,a
        set 0,l
        ld (b_seed),hl
        ld hl,HEADLZ
        ld de,HEADBUF
        call SP_UNLZ
        ld a,(SP_SHIELDS)
        ld (b_shld),a
        ld a,(SP_CB_DIFF)
        cp 4
        jr c,.d
        ld a,4
.d:     ld (b_diff),a
        ld hl,b_hook
        ld (SP_MHOOK),hl
        ld hl,SP_BASEPAL
        ld b,21
.z:     ld (hl),0
        inc hl
        djnz .z
        ld a,CO_HEAD
        ld (SP_BASEPAL+1),a
        ld a,CO_EYES
        ld (SP_BASEPAL+2),a
        ld a,CO_GUN
        ld (SP_BASEPAL+3),a
        ld a,(320-HEADW)/2&#FC  ; the head appears, line by line
        ld (b_hx),a
        ld (b_hxn),a
        ld (b_htx),a
        ld a,SX_MAT
        call b_sfx
        ld a,3
.mat:   push af
        call b_frame
        pop af
        push af
        call b_blitn
        pop af
        add a,3
        cp HEADH
        jr c,.mat
        ld a,HEADH
        call b_blitn
        ld hl,b_tm              ; the panel
        ld de,0*256+1
        ld a,1
        call b_print
        ld hl,b_ts
        ld de,0*256+24
        ld a,3
        call b_print
        call b_hud
        ld hl,b_t1
        ld d,19
        ld a,3
        call b_center
        ld hl,b_t2
        ld d,21
        ld a,1
        call b_center
        ld b,110
        call b_wait
        ld a,19
        call b_clrrow
        ld a,21
        call b_clrrow
        ld hl,152
        ld (b_px),hl
        ld (b_pxn),hl
        call b_gun
        ld a,40
        ld (b_cool),a
.loop:  call b_frame
        ld a,(b_kedge)
        and 8
        jp nz,b_quit
        call b_pens
        call b_sparks
        call b_bits
        call b_gun
        call b_balls
        call b_ai
        call b_hmove
        ld a,(b_end)
        or a
        jr z,.loop
        dec a
        jp z,b_win
        jp b_lose

; b_win: the head breaks up
b_win:  call b_cleanup
        ld a,SX_BLAST
        call b_sfx
        ld b,100
.l:     push bc
        call b_frame
        ld a,(b_fc)
        and 3
        ld hl,b_wcol
        call b_addhl
        ld a,(hl)
        ld (SP_BASEPAL+1),a
        ld (SP_BASEPAL+2),a
        call b_sparks
        ld b,40                 ; dissolve: random bytes of the box thinned
.d:     push bc
        call b_rnd
        ld a,l
        and 127
        cp HEADH
        jr nc,.dn
        add a,HEADY
        ld c,a
        ld a,h
        and 31
        cp HEADWB+2
        jr nc,.dn
        ld b,a
        ld a,(b_hx)
        rrca
        rrca
        and #3F
        dec a
        add a,b
        ld e,a
        ld d,0
        ld a,c
        call b_line0            ; HL = the line
        add hl,de
        push hl
        call b_rnd
        pop hl
        and (hl)
        ld (hl),a
.dn:    pop bc
        djnz .d
        pop bc
        djnz .l
        ld b,HEADH              ; the rest of it
        ld c,HEADY
.c:     push bc
        ld a,c
        call b_line0
        ld a,(b_hx)
        rrca
        rrca
        and #3F
        dec a
        ld e,a
        ld d,0
        add hl,de
        ld b,HEADWB+2
.c2:    ld (hl),0
        inc hl
        djnz .c2
        pop bc
        inc c
        djnz .c
        ld a,CO_HEAD
        ld (SP_BASEPAL+1),a
        ld hl,b_tw
        ld d,12
        ld a,3
        call b_center
        ld b,150
        call b_wait
        ld a,SP_OC_WIN
        ld (SP_OUTCOME),a
        jp b_done

; b_lose: the gun goes up in sparks, the MCPC laughs
b_lose: call b_cleanup
        ld a,(b_gvis)
        or a
        call nz,b_gun.draw
        ld a,SX_BLAST
        call b_sfx
        ld a,6
        ld (SP_BASEPAL+2),a
        ld b,100
.l:     push bc
        call b_frame
        ld a,(b_fc)
        and 3
        ld hl,b_wcol
        call b_addhl
        ld a,(hl)
        ld (SP_BASEPAL+3),a
        ld (SP_BASEPAL+16),a
        pop bc
        push bc
        ld a,b
        cp 40
        jr c,.s
        ld a,(b_fc)
        and 3
        jr nz,.s
        call b_rnd
        and 15
        ld e,a
        ld d,0
        ld hl,(b_px)
        add hl,de
        dec hl
        dec hl
        ld a,(b_seed)
        and 15
        add a,176
        call b_spark
.s:     call b_sparks
        pop bc
        djnz .l
        xor a
        ld (SP_BASEPAL+16),a
        ld a,CO_GUN
        ld (SP_BASEPAL+3),a
        ld hl,b_tl
        ld d,19
        ld a,2
        call b_center
        ld b,150
        call b_wait
; b_quit: lost (ESC: at once)
b_quit: ld b,SP_OC_DOOM
        ld a,(SP_TOTAL)
        cp SP_DOOMED
        jr c,.o
        ld a,(SP_CB_ROUND)
        cp SP_MAXROUND
        jr nc,.o
        ld b,SP_OC_AGAIN
.o:     ld a,b
        ld (SP_OUTCOME),a
; b_done: the story player's again
b_done: di
        xor a
        ld (sx_t),a
        ld hl,0
        ld (SP_MHOOK),hl
        ld (SP_MREGS+10),a
        ld c,a
        ld a,10
        call SP_PSGW
        ei
        ld a,1
        ld (SP_ESCOK),a
        ret

; b_cleanup: the beams, the target, the shots and the bits off the screen
b_cleanup:
        ld a,(b_state)
        cp ST_FIRE
        call z,b_beams
        ld a,(b_mvis)
        or a
        call nz,b_markput
        xor a
        ld (b_state),a
        ld ix,b_ball
        ld b,NBALL
.b:     push bc
        ld a,(ix+0)
        or a
        call nz,b_ballput
        ld (ix+0),0
        ld de,4
        add ix,de
        pop bc
        djnz .b
        ld ix,b_bit
        ld b,NBIT
.t:     push bc
        ld a,(ix+0)
        or a
        call nz,b_bitput
        ld (ix+0),0
        ld de,3
        add ix,de
        pop bc
        djnz .t
        ret

; ---------------------------------------------------------------- frames
; b_frame: the next frame (or at once, if it has begun meanwhile); the
; palette; the keys: b_keys bits 0 left, 1 right, 2 fire, 3 ESC
b_frame:
        ld hl,SP_FRAMES
        ld a,(b_lastf)
.w:     cp (hl)
        jr z,.w
        ld a,(hl)
        ld (b_lastf),a
        call SP_FXTICK
        call SP_PALUPD
        ld c,0
        ld a,(SP_KMAT+1)        ; 0 cursor left, 1 COPY
        rra
        jr c,.k1
        set 0,c
.k1:    rra
        jr c,.k2
        set 2,c
.k2:    ld a,(SP_KMAT)          ; 1 cursor right
        bit 1,a
        jr nz,.k3
        set 1,c
.k3:    ld a,(SP_KMAT+9)        ; joystick: 2 left, 3 right, 4 5 fire
        bit 2,a
        jr nz,.k4
        set 0,c
.k4:    bit 3,a
        jr nz,.k5
        set 1,c
.k5:    and #30
        cp #30
        jr z,.k6
        set 2,c
.k6:    ld a,(SP_KMAT+8)        ; 7 Z, 2 ESC
        bit 7,a
        jr nz,.k7
        set 0,c
.k7:    bit 2,a
        jr nz,.k8
        set 3,c
.k8:    ld a,(SP_KMAT+7)        ; 7 X
        rla
        jr c,.k9
        set 1,c
.k9:    ld a,(SP_KMAT+5)        ; 7 SPACE
        rla
        jr c,.k10
        set 2,c
.k10:   ld a,(b_keys)
        cpl
        and c
        ld (b_kedge),a
        ld a,c
        ld (b_keys),a
        ld hl,b_fc
        inc (hl)
        ret

; b_wait: B frames
b_wait: push bc
        call b_frame
        call b_sparks
        pop bc
        djnz b_wait
        ret

; b_pens: the colours for the next frame
b_pens: ld c,CO_HEAD            ; the head: white when hit, glitches near its end
        ld a,(b_hflash)
        or a
        jr z,.h1
        dec a
        ld (b_hflash),a
        ld c,26
        jr .h2
.h1:    ld a,(b_hits)
        cp 7
        jr c,.h2
        call b_rnd
        and 15
        jr nz,.h2
        ld c,6
.h2:    ld a,c
        ld (SP_BASEPAL+1),a
        ld c,CO_EYES            ; the eyes: charging, firing
        ld a,(b_state)
        cp ST_CHRG
        jr nz,.e1
        ld a,(b_fc)
        rra
        and 3
        ld hl,b_ccol
        call b_addhl
        ld c,(hl)
        jr .e2
.e1:    cp ST_FIRE
        jr nz,.e2
        ld a,(b_fc)
        rra
        ld c,6
        jr c,.e2
        ld c,26
.e2:    ld a,c
        ld (SP_BASEPAL+2),a
        ld bc,CO_GUN            ; the gun and the border: red when hit
        ld a,(b_pflash)
        or a
        jr z,.g1
        dec a
        ld (b_pflash),a
        ld bc,6*256+6
.g1:    ld a,c
        ld (SP_BASEPAL+3),a
        ld a,b
        ld (SP_BASEPAL+16),a
        ret

; ---------------------------------------------------------------- the gun
b_gun:  ld hl,(b_px)
        ld a,(b_keys)
        ld de,0
        rra
        jr nc,.r
        ld de,-3
.r:     rra
        jr nc,.m
        ld de,3
.m:     add hl,de
        bit 7,h
        jr nz,.min
        ld de,PXMIN
        or a
        sbc hl,de
        add hl,de
        jr c,.min
        ld de,PXMAX+1
        or a
        sbc hl,de
        add hl,de
        jr c,.ok
        ld hl,PXMAX
        jr .ok
.min:   ld hl,PXMIN
.ok:    ld (b_pxn),hl
        ld b,1                  ; seen? (blinking while hit)
        ld a,(b_pinv)
        or a
        jr z,.v
        dec a
        ld (b_pinv),a
        and 4
        jr z,.v
        ld b,0
.v:     ld a,(b_gvis)
        cp b
        jr nz,.redraw
        ld hl,(b_pxn)
        ld de,(b_px)
        or a
        sbc hl,de
        ret z
.redraw:
        push bc
        ld a,(b_gvis)
        or a
        call nz,.draw
        ld hl,(b_pxn)
        ld (b_px),hl
        pop bc
        ld a,b
        ld (b_gvis),a
        or a
        ret z
.draw:  ld hl,(b_px)
        ld a,B_GUNY
        ld bc,GUN
        jp b_put

; b_phit: the gun is hit
b_phit: ld a,(b_pinv)
        or a
        ret nz
        ld a,75
        ld (b_pinv),a
        ld a,10
        ld (b_pflash),a
        ld a,SX_PHIT
        call b_sfx
        ld hl,(b_px)
        inc hl
        inc hl
        inc hl
        inc hl
        ld a,B_GUNY-6
        call b_spark
        ld hl,b_shld
        dec (hl)
        call b_hud
        ld a,(b_shld)
        or a
        ret nz
        ld a,2
        ld (b_end),a
        ret

; ---------------------------------------------------------------- the shots
b_balls:
        ld a,(b_fcool)
        or a
        jr z,.f0
        dec a
        ld (b_fcool),a
        jr .mv
.f0:    ld a,(b_keys)
        and 4
        jr z,.mv
        ld ix,b_ball
        ld b,NBALL
.fs:    ld a,(ix+0)
        or a
        jr z,.new
        ld de,4
        add ix,de
        djnz .fs
        jr .mv
.new:   ld (ix+0),1
        ld hl,(b_px)
        ld de,6
        add hl,de
        ld (ix+1),l
        ld (ix+2),h
        ld (ix+3),B_BALLY+6
        call b_ballput
        ld a,15
        ld (b_fcool),a
        ld a,SX_SHOT
        call b_sfx
.mv:    ld ix,b_ball
        ld b,NBALL
.l:     push bc
        ld a,(ix+0)
        or a
        call nz,b_ball1
        pop bc
        ld de,4
        add ix,de
        djnz .l
        ret

; b_ball1: IX = a shot: up, into a bit or the head
b_ball1:
        call b_ballput          ; off
        ld a,(ix+3)
        sub 6
        ld (ix+3),a
        cp B_TOP
        jr c,.kill
        call b_ballbits
        jr c,.kill
        ld a,(ix+3)
        cp B_HITY+1
        jr nc,b_ballput
        ld l,(ix+1)             ; in the head's lines: near its box?
        ld h,(ix+2)
        ld a,(b_hx)
        ld e,a
        ld d,0
        or a
        sbc hl,de
        ld de,14
        add hl,de               ; x - hx + 14: 0 .. HEADW+24 is near
        bit 7,h
        jr nz,b_ballput
        ld a,h
        or a
        jr nz,b_ballput
        ld a,l
        cp HEADW+25
        jr nc,b_ballput
        sub 22+(HEADW-77)/2     ; on the face: its middle 61 pixels (as the
        jr c,.miss              ; smaller head's, so it is no easier to hit)
        cp 61
        jr nc,.miss
        ld (ix+0),0
        ld l,(ix+1)
        ld h,(ix+2)
        dec hl
        ld a,B_SPKY
        call b_spark
        jp b_hhit
.miss:  ld (ix+0),0
        ld l,(ix+1)
        ld h,(ix+2)
        dec hl
        ld a,B_SPKY
        call b_spark
        ld a,SX_TICK
        jp b_sfx
.kill:  ld (ix+0),0
        ret

b_ballput:
        ld l,(ix+1)
        ld h,(ix+2)
        ld a,(ix+3)
        ld bc,BALL
        jp b_put

; b_ballbits: IX = a shot: into a bit? (C: yes; both are gone)
b_ballbits:
        ld iy,b_bit
        ld b,NBIT
.l:     ld a,(iy+0)
        or a
        jr z,.n
        ld a,(ix+3)             ; shot y <= bit y + 7 and shot y + 4 >= bit y
        sub (iy+2)
        jr nc,.p
        cp 252
        jr c,.n
        jr .x
.p:     cp 8
        jr nc,.n
.x:     ld l,(iy+1)             ; shot x - bit x: -3 .. 7
        ld h,0
        add hl,hl
        add hl,hl
        ex de,hl
        ld l,(ix+1)
        ld h,(ix+2)
        or a
        sbc hl,de
        inc hl
        inc hl
        inc hl
        ld a,h
        or a
        jr nz,.n
        ld a,l
        cp 11
        jr nc,.n
        push ix                 ; a hit: the bit off
        push iy
        pop ix
        call b_bitput
        ld (ix+0),0
        ld l,(ix+1)
        ld h,0
        add hl,hl
        add hl,hl
        ld a,(ix+2)
        pop ix
        call b_spark
        ld a,SX_TICK
        call b_sfx
        scf
        ret
.n:     inc iy
        inc iy
        inc iy
        djnz .l
        or a
        ret

; b_hhit: the head is hit
b_hhit: ld a,6
        ld (b_hflash),a
        ld a,SX_BOOM
        call b_sfx
        ld hl,b_hits
        inc (hl)
        call b_hud
        ld a,(b_hits)
        cp WINHITS
        ret c
        ld a,1
        ld (b_end),a
        ret

; ---------------------------------------------------------------- the bits
b_bits: ld a,(b_state)          ; new ones while the head moves
        or a
        jr nz,.mv
        ld a,(b_hits)
        cp 3
        jr c,.mv
        sub 2
        ld c,a
        add a,a
        add a,c
        ld c,a
        ld a,(b_diff)
        add a,a
        add a,c
        ld c,a                  ; (hits-2)*3 + diff*2 in 256 a frame
        call b_rnd
        cp c
        jr nc,.mv
        ld ix,b_bit
        ld b,NBIT
.f:     ld a,(ix+0)
        or a
        jr z,.new
        inc ix
        inc ix
        inc ix
        djnz .f
        jr .mv
.new:   ld a,(b_seed+1)
        and 1
        inc a
        ld (ix+0),a             ; 1: "0", 2: "1"
        ld a,(b_hx)
        rrca
        rrca
        and #3F
        add a,(HEADW-8)>>3
        ld (ix+1),a
        ld (ix+2),B_BITY
        call b_bitput
.mv:    ld ix,b_bit
        ld b,NBIT
.l:     push bc
        ld a,(ix+0)
        or a
        call nz,b_bit1
        pop bc
        inc ix
        inc ix
        inc ix
        djnz .l
        ret

b_bit1: call b_bitput           ; off
        ld a,(b_hits)
        cp 7
        ld a,2
        jr c,.s
        inc a
.s:     add a,(ix+2)
        ld (ix+2),a
        cp B_GUNY+2
        jr nc,.gone
        cp B_GUNY-6
        jr c,b_bitput
        ld a,(b_pinv)           ; at the gun's height: does it hit?
        or a
        jr nz,b_bitput
        ld l,(ix+1)
        ld h,0
        add hl,hl
        add hl,hl
        ld de,(b_px)
        or a
        sbc hl,de
        ld de,5
        add hl,de               ; bit x - gun x + 5: 0-18 hits
        ld a,h
        or a
        jr nz,b_bitput
        ld a,l
        cp 19
        jr nc,b_bitput
        ld (ix+0),0
        jp b_phit
.gone:  ld (ix+0),0
        ret

b_bitput:
        ld a,(ix+2)
        call b_line0
        ld e,(ix+1)
        ld d,0
        add hl,de
        ex de,hl
        ld hl,BIT0
        ld a,(ix+0)
        dec a
        jp z,b_xor
        ld hl,BIT1
        jp b_xor

; ---------------------------------------------------------------- the sparks
; b_spark: HL = x, A = y: a spark (if there is room)
b_spark:
        push hl
        ld hl,b_spk
        ld b,NSPARK
.f:     ld c,a
        ld a,(hl)
        or a
        ld a,c
        jr z,.new
        inc hl
        inc hl
        inc hl
        inc hl
        djnz .f
        pop hl
        ret
.new:   ld (hl),8
        inc hl
        pop de
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (hl),a
        ex de,hl
        ld bc,SPARK
        jp b_put

b_sparks:
        ld ix,b_spk
        ld b,NSPARK
.l:     ld a,(ix+0)
        or a
        jr z,.n
        dec (ix+0)
        jr nz,.n
        push bc
        ld l,(ix+1)
        ld h,(ix+2)
        ld a,(ix+3)
        ld bc,SPARK
        call b_put
        pop bc
.n:     ld de,4
        add ix,de
        djnz .l
        ret

; ---------------------------------------------------------------- the head
b_ai:   ld a,(b_cool)
        or a
        jr z,.c
        dec a
        ld (b_cool),a
.c:     ld a,(b_state)
        or a
        jr z,b_aimove
        dec a
        jp z,b_aichrg
        jp b_aifire

; MOVE: towards the target (every other frame); there, charge or a new target
b_aimove:
        ld a,(b_fc)
        rra
        ret c
        ld a,(b_htx)
        ld c,a
        ld a,(b_hx)
        cp c
        jr z,.arr
        jr c,.right
        sub c                   ; left
        ld b,a
        call b_hspeed
        cp b
        jr c,.l1
        ld a,b
.l1:    ld b,a
        ld a,(b_hx)
        sub b
        ld (b_hxn),a
        ret
.right: ld a,c
        ld hl,b_hx
        sub (hl)
        ld b,a
        call b_hspeed
        cp b
        jr c,.r1
        ld a,b
.r1:    ld hl,b_hx
        add a,(hl)
        ld (b_hxn),a
        ret
.arr:   ld a,(b_cool)           ; charge, if the gun is in reach
        or a
        jr nz,.new
        ld a,(b_hx)
        ld e,a
        ld d,0
        ld hl,(HEADW-16)>>1     ; the head's centre - the gun's
        add hl,de
        ld de,(b_px)
        or a
        sbc hl,de
        call b_abs
        ld a,h
        or a
        jr nz,.new
        ld a,l
        cp 100
        jr nc,.new
        call b_chparm
        jp b_charge
.new:   call b_rnd              ; a new target: near the gun, now and then anywhere
        and 3
        jr nz,.near
        call b_rnd
        cp HXMAX-HXMIN+1
        jr nc,.new
        add a,HXMIN
        ld (b_htx),a
        ret
.near:  call b_rnd
        and 63
        sub 32
        ld e,a
        ld d,0
        bit 7,a
        jr z,.p
        dec d
.p:     ld hl,(b_px)
        add hl,de
        ld de,-((HEADW-16)>>1)
        add hl,de
        bit 7,h
        jr nz,.min
        ld a,h
        or a
        jr nz,.max
        ld a,l
        cp HXMIN
        jr c,.min
        cp HXMAX+1
        jr c,.set
.max:   ld a,HXMAX
        jr .set
.min:   ld a,HXMIN
.set:   ld (b_htx),a
        ret

; b_hspeed: A = pixels a move: 2, 3 from 3 hits, 4 from 6 (+1 from HARD)
b_hspeed:
        ld a,(b_hits)
        ld c,2
        cp 3
        jr c,.d
        inc c
        cp 6
        jr c,.d
        inc c
.d:     ld a,(b_diff)
        cp 2
        jr c,.x
        inc c
.x:     ld a,c
        cp 5
        ret c
        ld a,4
        ret

; b_chparm: B = the charge's frames, C = of them locked
b_chparm:
        ld a,(b_hits)
        ld c,a
        add a,a
        add a,c
        ld c,a
        ld a,(b_diff)
        add a,a
        add a,a
        add a,c
        ld c,a
        ld a,50
        sub c
        jr c,.m
        cp 20
        jr nc,.b
.m:     ld a,20
.b:     ld b,a
        ld a,(b_hits)
        ld c,a
        ld a,(b_diff)
        add a,c
        ld c,a
        ld a,20
        sub c
        jr c,.m2
        cp 8
        jr nc,.l
.m2:    ld a,8
.l:     ld c,a
        ret

; b_charge: B = frames, C = locked frames: the eyes charge, the target appears
b_charge:
        ld a,b
        ld (b_timer),a
        ld a,c
        ld (b_lock),a
        ld a,ST_CHRG
        ld (b_state),a
        ld hl,(b_px)
        ld de,8
        add hl,de
        ld (b_mx),hl
        call b_mclamp
        xor a
        ld (b_mvis),a
        call b_markput
        ld a,SX_CHRG
        call b_sfx
        ld a,(sx_prio)
        cp 2
        ret nz
        ld a,(b_timer)
        ld (sx_t),a
        ret

; CHARGE: the target follows the gun, then locks (and blinks); then FIRE
b_aichrg:
        ld hl,b_timer
        dec (hl)
        jr z,.fire
        ld a,(b_lock)
        cp (hl)
        jr nc,.lock
        call b_markput          ; follow the gun
        ld hl,(b_px)
        ld de,8
        add hl,de
        ld de,(b_mx)
        or a
        sbc hl,de
        bit 7,h
        jr nz,.neg
        ld a,h
        or a
        jr nz,.p4
        ld a,l
        cp 5
        jr c,.pa
.p4:    ld a,4
.pa:    ld l,a
        ld h,0
        jr .add
.neg:   ld a,h
        inc a
        jr nz,.n4
        ld a,l
        cp 252
        jr nc,.add
.n4:    ld hl,-4
.add:   ld de,(b_mx)
        add hl,de
        ld (b_mx),hl
        call b_mclamp
        jp b_markput
.lock:  ld a,(b_fc)
        and 3
        ret nz
        jp b_markput
.fire:  ld a,(b_mvis)
        or a
        call z,b_markput
        call b_beams
        ld a,ST_FIRE
        ld (b_state),a
        ld a,16
        ld (b_timer),a
        ld a,SX_BEAM
        jp b_sfx

; FIRE: the beams burn; the gun under them is hit
b_aifire:
        ld hl,(b_px)
        ld de,8
        add hl,de
        ld de,(b_mx)
        or a
        sbc hl,de
        call b_abs
        ld a,h
        or a
        jr nz,.t
        ld a,l
        cp 10
        call c,b_phit
.t:     ld hl,b_timer
        dec (hl)
        ret nz
        call b_beams
        ld a,(b_mvis)
        or a
        call nz,b_markput
        ld a,(b_hits)           ; from 5 hits: a second shot at once
        cp 5
        jr c,.mv
        ld a,(b_dbl)
        or a
        jr nz,.mv
        inc a
        ld (b_dbl),a
        ld bc,22*256+10
        jp b_charge
.mv:    xor a
        ld (b_dbl),a
        ld (b_state),a
        ld a,(b_hits)           ; the rest: 60 - 5 hits - 6 diff, at least 12
        ld c,a
        add a,a
        add a,a
        add a,c
        ld c,a
        ld a,(b_diff)
        ld b,a
        add a,a
        add a,b
        add a,a
        add a,c
        ld c,a
        ld a,60
        sub c
        jr c,.m
        cp 12
        jr nc,.s
.m:     ld a,12
.s:     ld (b_cool),a
        ret

; b_mclamp: the target within the beams' reach and the screen
b_mclamp:
        ld a,(b_hx)
        ld e,a
        ld d,0
        ld hl,EYERX-124
        add hl,de               ; the lowest
        bit 7,h
        jr nz,.l4
        ld a,h
        or a
        jr nz,.lo
        ld a,l
        cp 4
        jr nc,.lo
.l4:    ld hl,4
.lo:    ld de,(b_mx)
        or a
        sbc hl,de
        add hl,de
        jr c,.hi
        jr z,.hi
        ld (b_mx),hl
.hi:    ld a,(b_hx)
        ld e,a
        ld d,0
        ld hl,EYELX+124
        add hl,de               ; the highest
        ld de,314
        or a
        sbc hl,de
        add hl,de
        jr c,.h2
        ex de,hl
.h2:    ld de,(b_mx)
        or a
        sbc hl,de
        add hl,de
        ret nc
        ld (b_mx),hl
        ret

b_markput:
        ld a,(b_mvis)
        xor 1
        ld (b_mvis),a
        ld hl,(b_mx)
        dec hl
        dec hl
        dec hl
        ld a,B_MARKY
        ld bc,MARK
        jp b_put

; b_beams: the two beams, from the eyes to the target (XOR: on and off)
b_beams:
        ld a,(b_hx)
        ld e,a
        ld d,0
        ld hl,EYELX
        add hl,de
        ld a,HEADY+EYELY+2
        call b_line
        ld a,(b_hx)
        ld e,a
        ld d,0
        ld hl,EYERX
        add hl,de
        ld a,HEADY+EYERY+2
; b_line: HL = x0, A = y0, to (b_mx, B_BEAMY): pen 2, XOR, one pixel a
; line (it is steep: the target is kept within reach)
b_line: ld (b_ly),a
        ld (b_lx),hl
        ex de,hl
        ld hl,(b_mx)
        or a
        sbc hl,de               ; dx
        ld b,0                  ; B: 0 right, 1 left
        bit 7,h
        jr z,.p
        call b_abs
        inc b
.p:     ld a,h
        or a
        jr z,.q
        ld l,255
.q:     ld h,l
        ld l,0                  ; |dx| * 256
        ld a,(b_ly)
        ld c,a
        ld a,B_BEAMY
        sub c
        ld c,a                  ; dy
        push bc
        call b_div
        pop bc
        ld a,h
        or a
        ld a,l
        jr z,.r
        ld a,255
.r:     push af                 ; the step
        push bc
        ld hl,(b_lx)
        ld a,(b_ly)
        call b_scr
        ld hl,b_m2
        call b_addhl
        ld c,(hl)               ; the pixel's mask
        ex de,hl                ; HL = the screen
        pop de                  ; D = the direction
        pop af
        push de
        ld d,a                  ; D = the step
        ld a,(b_ly)
        ld b,a
        ld a,B_BEAMY+1
        sub b
        ld b,a                  ; rows
        ld e,#80                ; E: the error
        pop af                  ; A = the direction
        or a
        jr nz,.left
.rl:    ld a,(hl)
        xor c
        ld (hl),a
        ld a,e
        add a,d
        ld e,a
        jr nc,.rn
        srl c
        jr nz,.rn
        ld c,#08
        inc hl
.rn:    ld a,h
        add a,8
        ld h,a
        jr nc,.rw
        ld a,l
        add a,#50
        ld l,a
        ld a,h
        adc a,#C0
        ld h,a
.rw:    djnz .rl
        ret
.left:
.ll:    ld a,(hl)
        xor c
        ld (hl),a
        ld a,e
        add a,d
        ld e,a
        jr nc,.ln
        sla c
        bit 4,c
        jr z,.ln
        ld c,#01
        dec hl
.ln:    ld a,h
        add a,8
        ld h,a
        jr nc,.lw
        ld a,l
        add a,#50
        ld l,a
        ld a,h
        adc a,#C0
        ld h,a
.lw:    djnz .ll
        ret

; b_hmove: the head to its new place (after the beam has passed its top)
b_hmove:
        ld a,(b_hxn)
        ld c,a
        ld a,(b_hx)
        cp c
        ret z
        ld a,c
        ld (b_hx),a
.w:     ld a,(SP_ICOUNT)        ; interrupt 2: the beam is at line ~34
        cp 2
        jr c,.w
        ld a,HEADH
; b_blitn: A = rows: the head's first rows at b_hx. Per row: the offset
; from the head's base, the LDI chain's entry, the bytes (a black one at
; each end, so that a move of up to 4 pixels leaves nothing behind)
b_blitn:
        exx
        ld b,a
        exx
        ld a,(b_hx)
        ld c,a
        and 3
        add a,a
        ld hl,HSHIFT
        call b_addhl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,c
        rrca
        rrca
        and #3F
        add a,HBASE&255
        ld (.b+1),a
        ld a,HBASE>>8           ; (not /256: RASM rounds)
        adc a,0
        ld (.b+2),a
.row:   ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
.b:     ld bc,0
        ex de,hl
        add hl,bc
        ex de,hl
        ld a,(hl)
        inc hl
        ld (.j+1),a
.j:     jp LDIC
.ret:   exx
        dec b
        exx
        jr nz,.row
        ret

; ---------------------------------------------------------------- the panel
b_hud:  ld hl,LINETAB+2         ; lines 1-6: the MCPC's bar, the shields
        ld b,6
.l:     push bc
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        push de
        ld hl,12
        add hl,de
        ex de,hl
        ld a,(b_hits)
        ld c,a
        ld a,WINHITS
        sub c
        ld c,a
        ld b,WINHITS
        ld hl,#F0C0
        call b_bar
        pop de
        ld hl,64
        add hl,de
        ex de,hl
        ld a,(b_shld)
        ld c,a
        ld b,SP_MAXSHLD
        ld hl,#FFCC
        call b_bar
        pop hl
        pop bc
        djnz .l
        ret

; b_bar: DE = screen, B = segments, C = of them full, H, L = their bytes
b_bar:  ld a,c
        or a
        jr z,.e
        dec c
        ld a,h
        ld (de),a
        inc de
        ld a,l
        ld (de),a
        inc de
        djnz b_bar
        ret
.e:     xor a
        ld (de),a
        inc de
        ld (de),a
        inc de
        djnz b_bar
        ret

; b_print: HL = text, D = row, E = column, A = pen
b_print:
        ld (SP_TPEN),a
        ld (SP_TCOL),de
.l:     ld a,(hl)
        or a
        ret z
        push hl
        call SP_PUTC
        pop hl
        inc hl
        jr .l

; b_center: HL = text, D = row, A = pen
b_center:
        push af
        push hl
        ld b,0
.n:     ld a,(hl)
        or a
        jr z,.c
        inc hl
        inc b
        jr .n
.c:     ld a,40
        sub b
        srl a
        ld e,a
        pop hl
        pop af
        jr b_print

; b_clrrow: A = text row: cleared
b_clrrow:
        add a,a
        add a,a
        add a,a
        ld l,a
        ld h,0
        add hl,hl
        ld de,LINETAB
        add hl,de
        ld b,8
.l:     ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        push bc
        ld h,d
        ld l,e
        inc de
        ld (hl),0
        ld bc,79
        ldir
        pop bc
        pop hl
        djnz .l
        ret

; ---------------------------------------------------------------- tools
; b_line0: A = y: HL = the line's address
b_line0:
        ld l,a
        ld h,0
        add hl,hl
        push de
        ld de,LINETAB
        add hl,de
        pop de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret

; b_scr: HL = x, A = y: DE = the byte's address, A = x & 3
b_scr:  push hl
        call b_line0
        ex de,hl
        pop hl
        ld a,l
        and 3
        srl h
        rr l
        srl h
        rr l
        add hl,de
        ex de,hl
        ret

; b_put: HL = x, A = y, BC = a sprite's 4 shifts: XOR drawn
b_put:  push bc
        call b_scr
        pop hl
        add a,a
        call b_addhl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
; b_xor: HL = sprite (width, height, bytes), DE = screen: XOR drawn
b_xor:  ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
.r:     push bc
        push de
.c:     ld a,(de)
        xor (hl)
        ld (de),a
        inc hl
        inc de
        dec c
        jr nz,.c
        pop de
        pop bc
        ld a,d
        add a,8
        ld d,a
        jr nc,.n
        ld a,e
        add a,#50
        ld e,a
        ld a,d
        adc a,#C0
        ld d,a
.n:     djnz .r
        ret

; b_addhl: HL += A
b_addhl:
        add a,l
        ld l,a
        ret nc
        inc h
        ret

; b_abs: HL = |HL|
b_abs:  bit 7,h
        ret z
        ex de,hl
        ld hl,0
        or a
        sbc hl,de
        ret

; b_div: HL = HL / C
b_div:  xor a
        ld b,16
.l:     add hl,hl
        rla
        jr c,.s
        cp c
        jr c,.n
.s:     sub c
        inc l
.n:     djnz .l
        ret

; b_rnd: HL, A = H: the next random number (xorshift)
b_rnd:  ld hl,(b_seed)
        ld a,h
        rra
        ld a,l
        rra
        xor h
        ld h,a
        ld a,l
        rra
        ld a,h
        rra
        xor l
        ld l,a
        xor h
        ld h,a
        ld (b_seed),hl
        ret

; ---------------------------------------------------------------- sound
; b_sfx: A = the effect: started, unless a more important one is playing
b_sfx:  dec a
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl               ; * 12
        ld de,b_sxtab
        add hl,de
        ld a,(sx_t)
        or a
        jr z,.go
        push hl
        ld de,11
        add hl,de
        ld a,(sx_prio)
        cp (hl)
        pop hl
        jr z,.go
        ret nc
.go:    di
        ld de,sx_t
        ld bc,12
        ldir
        ei
        ret

; b_hook: in the interrupt, after the music: the effect on channel C
b_hook: ld a,(sx_t)
        or a
        ret z
        dec a
        ld (sx_t),a
        jr nz,.on
        ld (SP_MREGS+10),a
        ret
.on:    ld hl,(sx_per)
        ld (SP_MREGS+4),hl
        ld de,(sx_dper)
        add hl,de
        ld (sx_per),hl
        ld a,(sx_wob)
        or a
        jr z,.nw
        ld hl,0
        or a
        sbc hl,de
        ld (sx_dper),hl
.nw:    ld a,(sx_noi)
        ld (SP_MREGS+6),a
        ld c,a
        ld a,(sx_dnoi)
        add a,c
        and 31
        ld (sx_noi),a
        ld a,(sx_vol)
        rrca
        rrca
        rrca
        rrca
        and 15
        ld (SP_MREGS+10),a
        ld a,(sx_dvol)
        ld c,a
        ld a,(sx_vol)
        sub c
        jr nc,.v
        xor a
.v:     ld (sx_vol),a
        ld a,(sx_mix)
        cpl
        ld c,a
        ld a,(SP_MMIX)
        and c
        ld (SP_MMIX),a
        ret

; the effects: frames, mixer (#04 tone, #20 noise), period, its change,
; noise period, its change, volume*16, its fall, wobble, importance
b_sxtab:
        db 9,#04
        dw 50,22
        db 0,0,224,22,0,1               ; SHOT
        db 28,#24
        dw 700,25
        db 4,1,240,9,0,3                ; BOOM
        db 60,#04
        dw 420,-5
        db 0,0,176,0,0,2                ; CHRG (frames: the charge's)
        db 18,#24
        dw 36,10
        db 1,0,240,3,1,4                ; BEAM
        db 36,#24
        dw 1800,40
        db 18,0,240,7,0,5               ; PHIT
        db 120,#20
        dw 0,0
        db 6,0,240,2,0,6                ; BLAST
        db 70,#04
        dw 900,-12
        db 0,0,160,1,0,2                ; MAT
        db 6,#20
        dw 0,0
        db 2,0,192,32,0,1               ; TICK

; ---------------------------------------------------------------- data
b_m2:   db #08,#04,#02,#01      ; pen 2's pixel masks
b_ccol: db 18,24,26,24          ; the eyes charging
b_wcol: db 26,6,24,15           ; flashes
b_tm:   db "MCPC",0
b_ts:   db "SHIELDS",0
b_t1:   db "THE LAST STAND",0
b_t2:   db "10 HITS TO DESTROY THE MCPC",0
b_tw:   db "THE MCPC IS DESTROYED!",0
b_tl:   db "HA HA HA! YOUR WORLD IS MINE.",0

        align 256
LDIC:   repeat LDIN
        ldi
        rend
        jp b_blitn.ret

; ---------------------------------------------------------------- variables
b_vars:
b_lastf: db 0
b_seed: dw 0
b_keys: db 0
b_kedge: db 0
b_fc:   db 0                    ; frames
b_hx:   db 0                    ; the head: where it is drawn
b_hxn:  db 0                    ; where it goes this frame
b_htx:  db 0                    ; where it is heading
b_state: db 0
b_timer: db 0
b_lock: db 0
b_cool: db 0                    ; frames until it may charge again
b_dbl:  db 0
b_mx:   dw 0                    ; the target's centre
b_mvis: db 0
b_px:   dw 0                    ; the gun
b_pxn:  dw 0
b_gvis: db 0
b_pinv: db 0                    ; frames safe after a hit
b_pflash: db 0
b_fcool: db 0
b_hits: db 0
b_shld: db 0
b_hflash: db 0
b_diff: db 0
b_end:  db 0                    ; 1 won, 2 lost
b_lx:   dw 0
b_ly:   db 0
b_ball: ds NBALL*4              ; on, x (2), y
b_bit:  ds NBIT*3               ; glyph (0: none), x byte, y
b_spk:  ds NSPARK*4             ; frames, x (2), y
sx_t:   db 0                    ; the effect playing: as in b_sxtab
sx_mix: db 0
sx_per: dw 0
sx_dper: dw 0
sx_noi: db 0
sx_dnoi: db 0
sx_vol: db 0
sx_dvol: db 0
sx_wob: db 0
sx_prio: db 0
b_varsn equ $-b_vars

HEADBUF equ $                   ; the head's shifts, unpacked (not in the file)
        assert HEADBUF+HEADSZ <= #9E00
