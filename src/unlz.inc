; unlz.inc -- unpacks what tools/lz.py packs (see there for the stream).
; HL = packed data, DE = destination. Returns DE past the output.
; Uses AF, BC, DE, HL and 2 words of stack; no other memory, so it runs
; from anywhere.
unlz:   ld bc,-1                ; the last offset: 1, kept negative
        push bc
        ld a,#80                ; the bit buffer: empty
.lit:   call .gam               ; a literal run
        ldir
        call .bit
        jr c,.new
        call .gam               ; a match at the last offset
.cp:    ex (sp),hl              ; HL = -offset, the source on the stack
        push hl
        add hl,de
        ldir
        pop hl
        ex (sp),hl
        call .bit
        jr nc,.lit
.new:   pop bc                  ; (the old offset)
        call .gam               ; the offset's high byte + 1; 256: the end
        inc b
        dec b
        ret nz
        push af
        xor a
        sub c
        ld b,a                  ; B = ~high
        ld a,(hl)
        inc hl
        cpl
        ld c,a                  ; C = ~low: BC = -offset
        pop af
        push bc
        call .gam
        inc bc                  ; the length
        jr .cp
.bit:   add a,a                 ; the next bit into carry
        ret nz
        ld a,(hl)
        inc hl
        rla
        ret
.gam:   ld bc,1                 ; an interlaced Elias gamma code
.g:     call .bit
        ret nc
        call .bit
        rl c
        rl b
        jr .g
