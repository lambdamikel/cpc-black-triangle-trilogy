; music.inc -- the story's music player: three voices, each with its own
; stream of notes and commands (tools/mkstory.py compiles the tunes).
; Runs from the interrupt at VSYNC, 50 times a second.
;
; a tune:       dw voice A, voice B, voice C
; a voice:      note (0-83, C1 up; for a noise instrument the noise period),
;               then its length in frames; or a command:
;   #80 n       wait n frames (the sound goes on)     #81 n  silence, n frames
;   #82 dw i    instrument                            #83 t  transpose
;   #84 g       glide: the period moves g a frame     #85 a  attenuation
;   #86 dw p    jump                                  #87 dw p  call (one level)
;   #88         return                                #89 n  repeat n times ...
;   #8A         ... up to here
; an instrument: flags (1 tone, 2 noise, 4 the hardware envelope), vibrato
;   delay, envelope shape, dw volume table, dw vibrato table
; volume table: 0-15 a frame each; #FF holds; #FE n jumps back n bytes
;   (counted from the n)
; vibrato table: signed period offsets, a frame each; #80 starts it again
M_PTR   equ 0
M_RET   equ 2
M_DUR   equ 4
M_PER   equ 5
M_CPER  equ 7
M_ENV   equ 9
M_VIB   equ 11
M_VDEL  equ 13
M_GL    equ 14
M_TR    equ 15
M_ATT   equ 16
M_INS   equ 17
M_VRAW  equ 19
M_FLG   equ 20
M_RPT   equ 21
M_RPP   equ 22
M_LEN   equ 24

; mstart: HL = the tune
mstart: di
        push ix
        ld ix,mchans
        ld b,3
.c:     ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (ix+M_PTR),e
        ld (ix+M_PTR+1),d
        xor a
        ld (ix+M_DUR),a
        ld (ix+M_TR),a
        ld (ix+M_GL),a
        ld (ix+M_ATT),a
        ld (ix+M_RPT),a
        ld (ix+M_FLG),a
        ld (ix+M_VRAW),a
        ld (ix+M_VDEL),a
        ld de,ENVOFF
        ld (ix+M_ENV),e
        ld (ix+M_ENV+1),d
        ld de,VIBNONE
        ld (ix+M_VIB),e
        ld (ix+M_VIB+1),d
        ld de,INSOFF
        ld (ix+M_INS),e
        ld (ix+M_INS+1),d
        ld de,M_LEN
        add ix,de
        djnz .c
        xor a
        ld (mgatt),a
        ld (mfading),a
        ld (mshape),a
        inc a
        ld (mon),a
        pop ix
        ei
        ret

; mfade: the tune fades out
mfade:  ld a,(mon)
        ld (mfading),a
        ret

; mstop: quiet at once
mstop:  di
        xor a
        ld (mon),a
        call mquiet
        ei
        ret

; mquiet: the three volumes 0, all off in the mixer (interrupts off)
mquiet: ld a,8
.v:     ld c,0
        push af
        call psgw
        pop af
        inc a
        cp 11
        jr c,.v
        ld a,7
        ld c,#3F
        jp psgw

; psgw: A = register, C = value
psgw:   ld b,#F4
        out (c),a
        ld b,#F6
        ld a,#C0
        out (c),a
        xor a
        out (c),a
        ld b,#F4
        out (c),c
        ld b,#F6
        ld a,#80
        out (c),a
        xor a
        out (c),a
        ret

; music: one frame (from the interrupt)
music:  ld a,(mon)
        or a
        ret z
        ld a,(mfading)          ; fading out: a step quieter every 4 frames
        or a
        jr z,.nf
        ld hl,mfcnt
        inc (hl)
        ld a,(hl)
        and 3
        jr nz,.nf
        ld hl,mgatt
        inc (hl)
        ld a,(hl)
        cp 15
        jr c,.nf
        xor a
        ld (mon),a
        ld (mfading),a
        jr mquiet
.nf:    ld a,#3F
        ld (mmix),a
        xor a
        ld (menv),a
        ld ix,mchans
        xor a
.ch:    ld (mch),a
        call mvoice
        ld de,M_LEN
        add ix,de
        ld a,(mch)
        inc a
        cp 3
        jr c,.ch
        ld hl,(mhook)           ; sound effects over the music (the fight's)
        ld a,h
        or l
        call nz,.hk
        ld hl,mregs             ; R0-R6, R8-R10
        ld e,0
.w:     ld a,e
        cp 7
        jr z,.sk
        ld c,(hl)
        push hl
        push de
        call psgw
        pop de
        pop hl
.sk:    inc hl
        inc e
        ld a,e
        cp 11
        jr c,.w
        ld a,(mmix)
        ld c,a
        ld a,7
        call psgw
        ld a,(menv)
        or a
        ret z
        ld a,(mregs+11)
        ld c,a
        ld a,11
        call psgw
        ld a,(mregs+12)
        ld c,a
        ld a,12
        call psgw
        ld a,(mshape)
        or a
        ret z
        ld c,a
        xor a
        ld (mshape),a
        ld a,13
        jp psgw

.hk:    jp (hl)

; mreg: HL = mregs + A
mreg:   ld hl,mregs
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ret

; mvoice: IX = the voice, (mch) = its channel
mvoice: ld a,(ix+M_DUR)
        or a
        call z,mread
        dec (ix+M_DUR)
        ld l,(ix+M_ENV)         ; the volume
        ld h,(ix+M_ENV+1)
.ev:    ld a,(hl)
        cp #FE
        jr c,.vol
        jr nz,.hold
        inc hl
        ld e,(hl)
        ld d,0
        or a
        sbc hl,de
        jr .ev
.vol:   inc hl
        ld (ix+M_ENV),l
        ld (ix+M_ENV+1),h
        ld (ix+M_VRAW),a
.hold:  ld a,(ix+M_VRAW)
        sub (ix+M_ATT)
        jr nc,.v1
        xor a
.v1:    ld hl,mgatt
        sub (hl)
        jr nc,.v2
        xor a
.v2:    or a
        jr z,.v3
        bit 2,(ix+M_FLG)        ; the hardware envelope: volume 16
        jr z,.v3
        ld a,16
.v3:    ld c,a
        ld a,(mch)
        add a,8
        call mreg
        ld (hl),c
        ld a,c                  ; silent: nothing more
        or a
        ret z
        ld l,(ix+M_CPER)        ; the period: glide
        ld h,(ix+M_CPER+1)
        ld a,(ix+M_GL)
        or a
        jr z,.pv
        ld e,a
        ld d,0
        ld c,(ix+M_PER)
        ld b,(ix+M_PER+1)
        push hl
        or a
        sbc hl,bc
        pop hl
        jr z,.pv
        jr c,.up
        or a
        sbc hl,de
        push hl
        or a
        sbc hl,bc
        pop hl
        jr nc,.gs
        ld h,b
        ld l,c
        jr .gs
.up:    add hl,de
        push hl
        or a
        sbc hl,bc
        pop hl
        jr c,.gs
        ld h,b
        ld l,c
.gs:    ld (ix+M_CPER),l
        ld (ix+M_CPER+1),h
.pv:    ld a,(ix+M_VDEL)        ; vibrato
        or a
        jr z,.vb
        dec (ix+M_VDEL)
        jr .po
.vb:    push hl
        ld l,(ix+M_VIB)
        ld h,(ix+M_VIB+1)
        ld a,(hl)
        cp #80
        jr nz,.vb1
        ld l,(ix+M_INS)         ; from the start of the instrument's table
        ld h,(ix+M_INS+1)
        ld de,5
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,(hl)
.vb1:   inc hl
        ld (ix+M_VIB),l
        ld (ix+M_VIB+1),h
        pop hl
        ld e,a
        add a,a
        sbc a,a
        ld d,a
        add hl,de
.po:    bit 1,(ix+M_FLG)        ; noise: the period is the noise's
        jr z,.tn
        ld a,l
        ld (mregs+6),a
        ld a,(mch)              ; noise on in the mixer
        add a,3
        jr .mx
.tn:    ex de,hl                ; DE = the period
        ld a,(mch)
        add a,a
        call mreg
        ld (hl),e
        inc hl
        ld (hl),d
        bit 2,(ix+M_FLG)
        jr z,.t1
        ld b,4                  ; the envelope's period: the tone's / 16
.t2:    srl d
        rr e
        djnz .t2
        ld (mregs+11),de
        ld a,1
        ld (menv),a
.t1:    ld a,(mch)
.mx:    ld b,a                  ; that mixer bit 0 = on
        inc b
        ld a,#7F
.m1:    rlca
        djnz .m1
        ld hl,mmix
        and (hl)
        ld (hl),a
        ret

; mread: the voice's next commands, up to a note, a wait or a silence
mread:  ld l,(ix+M_PTR)
        ld h,(ix+M_PTR+1)
.r:     ld a,(hl)
        inc hl
        cp #80
        jp c,.note
        sub #80
        add a,a
        ld e,a
        ld d,0
        push hl
        ld hl,.tab
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ex (sp),hl
        ret
.tab:   dw .wait,.off,.ins,.tr,.gl,.att,.jmp,.call,.ret,.rep,.erep
.wait:  ld a,(hl)
        inc hl
        jr .dur
.off:   ld de,ENVOFF
        ld (ix+M_ENV),e
        ld (ix+M_ENV+1),d
        ld (ix+M_VRAW),0
        ld a,(hl)
        inc hl
.dur:   ld (ix+M_DUR),a
        ld (ix+M_PTR),l
        ld (ix+M_PTR+1),h
        ret
.ins:   ld a,(hl)
        inc hl
        ld (ix+M_INS),a
        ld a,(hl)
        inc hl
        ld (ix+M_INS+1),a
        jp .r
.tr:    ld a,(hl)
        inc hl
        ld (ix+M_TR),a
        jp .r
.gl:    ld a,(hl)
        inc hl
        ld (ix+M_GL),a
        jp .r
.att:   ld a,(hl)
        inc hl
        ld (ix+M_ATT),a
        jp .r
.jmp:   ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        jp .r
.call:  ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (ix+M_RET),l
        ld (ix+M_RET+1),h
        ex de,hl
        jp .r
.ret:   ld l,(ix+M_RET)
        ld h,(ix+M_RET+1)
        jp .r
.rep:   ld a,(hl)
        inc hl
        ld (ix+M_RPT),a
        ld (ix+M_RPP),l
        ld (ix+M_RPP+1),h
        jp .r
.erep:  dec (ix+M_RPT)
        jp z,.r
        ld l,(ix+M_RPP)
        ld h,(ix+M_RPP+1)
        jp .r
.note:  ld c,a                  ; C = the note
        ld a,(hl)
        inc hl
        ld (ix+M_DUR),a
        ld (ix+M_PTR),l
        ld (ix+M_PTR+1),h
        ld l,(ix+M_INS)         ; the instrument starts again
        ld h,(ix+M_INS+1)
        ld a,(hl)
        ld (ix+M_FLG),a
        inc hl
        ld a,(hl)
        ld (ix+M_VDEL),a
        inc hl
        ld a,(hl)
        bit 2,(ix+M_FLG)
        jr z,.n1
        ld (mshape),a           ; (the envelope starts with the note)
.n1:    inc hl
        ld a,(hl)
        ld (ix+M_ENV),a
        inc hl
        ld a,(hl)
        ld (ix+M_ENV+1),a
        inc hl
        ld a,(hl)
        ld (ix+M_VIB),a
        inc hl
        ld a,(hl)
        ld (ix+M_VIB+1),a
        bit 1,(ix+M_FLG)
        jr z,.n2
        ld (ix+M_PER),c         ; noise: the note is the noise period
        ld (ix+M_PER+1),0
        ld (ix+M_CPER),c
        ld (ix+M_CPER+1),0
        ret
.n2:    ld a,c
        add a,(ix+M_TR)
        add a,a
        ld l,a
        ld h,0
        ld de,NOTES
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (ix+M_PER),e
        ld (ix+M_PER+1),d
        ld a,(ix+M_GL)
        or a
        ret nz
        ld (ix+M_CPER),e
        ld (ix+M_CPER+1),d
        ret

ENVOFF: db 0,#FF
VIBNONE: db 0,#80
INSOFF: db 0,0,0
        dw ENVOFF,VIBNONE

mchans: ds 3*M_LEN
mon:    db 0
mfading: db 0
mfcnt:  db 0
mgatt:  db 0
mch:    db 0
mmix:   db #3F
mhook:  dw 0                    ; called each frame before the PSG is written: may change mregs, mmix
menv:   db 0
mshape: db 0
mregs:  ds 14
