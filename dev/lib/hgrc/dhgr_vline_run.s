; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Validated x in X:A, first y in tmp1, clipped height in tmp3.
.include "apple2.inc"
.export dhgr_vline_run, dhgr_bitmask
.import dhgr_span_split, dhgr_rowlo, dhgr_rowhi, _dhgr_base, _dhgr_pattern
.importzp ptr1, tmp1, tmp2, tmp3, tmp4, aux_read
.rodata
; Cell phase + x % 4 includes three positions in the following byte.
dhgr_bitmask: .byte 1,2,4,8,16,32,64,1,2,4
.code
dhgr_vline_run:
        jsr dhgr_span_split
        lsr                     ; C = main. Keep it through the entire loop.
        ldx dhgr_bitmask,y
        tay                     ; Y = page column
        txa
        eor #$ff
        sta tmp4                ; bits to keep, including bit 7
        eor #$ff
        and _dhgr_pattern
        sta tmp2                ; bits to set
        ldx tmp1                ; X = scanline
        lda _dhgr_base
        sta tmp1                ; cache the page for the whole column
@row:   lda dhgr_rowlo,x
        sta ptr1
        lda dhgr_rowhi,x
        ora tmp1
        sta ptr1+1
        php
        sei
        bcs @main
        jsr aux_read            ; preserves carry and both indices
        sta RAMWRTON
        bcc @merge
@main:  lda (ptr1),y
@merge: and tmp4
        ora tmp2
        sta (ptr1),y
        bcs @done
        sta RAMWRTOFF
@done:  plp
        inx
        dec tmp3
        bne @row
        rts
