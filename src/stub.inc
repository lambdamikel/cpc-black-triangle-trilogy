; the stub: assembled for CB_STUB, copied there by the boot program. The
; firmware has just been restarted; both ROMs are off.
stub:   ld hl,CB_STUB+.crtc-stub        ; the CRTC back to the standard screen
        xor a
.c:     ld b,#BC
        out (c),a
        ld b,#BE
        outi
        inc a
        cp 12
        jr c,.c
        ld bc,0                 ; black while loading
        call #BC38              ; SCR SET BORDER
        xor a
        ld bc,0
        call #BC32              ; SCR SET INK
        ld a,1
        ld bc,0
        call #BC32
        ld c,7                  ; the disc ROM (ROM 7), as the games' loaders do
        ld de,#0100
        ld hl,#B0FF
        call #BCCE              ; KL INIT BACK
        ld hl,CB_NAME+1
        ld a,(CB_NAME)
        ld b,a
        ld de,#8000             ; a 2K buffer
        call #BC77              ; CAS IN OPEN
        jr nc,.err
        ex de,hl
        call #BC83              ; CAS IN DIRECT
        push hl
        call #BC7A              ; CAS IN CLOSE
        ld a,1
        ld (CB_GO),a
        pop hl
        jp (hl)
.err:   rst 0
.crtc:  db 63,40,46,#8E,38,0,25,30,0,7,0,0
stubn   equ $-stub
