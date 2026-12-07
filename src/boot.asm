; =============================================================================
;  BLACK TRIANGLE TRILOGY -- boot (TRILOGY.BIN, RUN"TRILOGY)
;  Sets up the campaign block in #0040-#00FF (see campaign.inc) while the
;  firmware is intact, and chains to the story player for the prologue.
;  (C) 2026 Claude & LambdaMikel
; =============================================================================
        org #4000
        ld hl,(#BD17)           ; MC START PROGRAM: the jump block's LOW JUMP
        ld a,h                  ; address, without its ROM state bits
        and #3F
        ld h,a
        ld (CB_ROM),hl
        ld hl,stubsrc
        ld de,CB_STUB
        ld bc,stubn
        ldir
        ld hl,"B"+256*"T"
        ld (CB_MAGIC),hl
        ld hl,"T"+256*"1"
        ld (CB_MAGIC+2),hl
        xor a
        ld (CB_STAGE),a
        ld (CB_SPEECH),a
        ifdef TESTFIN           ; a test disc: straight to the final fight
        ld a,ST_VERD+1
        ld (CB_STAGE),a
        ld a,1
        ld (CB_ROUND),a
        ld (CB_DIFF),a
        ld hl,CB_RES
        ld (hl),70
        inc hl
        ld (hl),60
        inc hl
        ld (hl),80
        endif
        ld hl,NM_STORY
        jp chain

        include "campaign.inc"
stubsrc:
        org CB_STUB,$
        include "stub.inc"
        assert $ <= CB_SPEECH
