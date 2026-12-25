; VERHILLE Arnaud — GPL-3.0. One 140x192 color pixel: four bits of the
; color's byte pattern, in one byte or across an aux/main pair. Off-screen
; pixels are ignored. IRQs are masked only around auxiliary accesses.
.include "dhgr_pixel_address.inc"
.include "apple2.inc"
.export _dhgr_color_dot, dhgr_color_dot_checked, dhgr_color_dot_valid
.import _dhgr_dot_x, _dhgr_dot_color
.import _dhgr_base, dhgr_rowlo, dhgr_rowhi, _dhgr_cellbyte, _dhgr_cellphase
.import dhgr_color_patterns
.importzp ptr1, ptr2, tmp1, tmp2, tmp3, aux_read
.rodata
; Bits outside the cell, including the palette. Only phases 4..6 spill.
low_keep:
.repeat 7,P
.byte $ff ^ (($0F<<P)&$7F)
.endrepeat
high_keep:
.repeat 3,P
.byte $ff ^ (($0F<<(P+4))>>7)
.endrepeat
.code
; void __fastcall__ dhgr_color_dot(unsigned char y): at dhgr_dot_x, pen
; dhgr_dot_color (unmasked, 0..15).
_dhgr_color_dot:
        tay
        lda _dhgr_dot_color
        asl
        asl
        sta tmp3
        ldx _dhgr_dot_x
; X = x, Y = y, tmp3 = color*4. A/X/Y, ptr1, ptr2, tmp1-tmp3 destroyed.
dhgr_color_dot_checked:
        cpx #140
        bcs outside
        cpy #192
        bcs outside
; Private line entry: X, Y in range. Preserve ptr2+1 (the line endpoint),
; tmp3 (color*4), tmp4, ptr3 and ptr4. Only the low byte of ptr2 is scratch.
dhgr_color_dot_valid:
        dhgr_scanline_address
        sta ptr1+1
        lda _dhgr_cellbyte,x
        sta tmp1
        ldy _dhgr_cellphase,x
        lda low_keep,y
        cpy #4
        bcc put                 ; one byte: no extra return address
        sty ptr2
        jsr put
        inc tmp1
        ldx ptr2
        lda high_keep-4,x
; A = keep mask. Merge as pattern XOR ((old XOR pattern) AND keep)
; using a single video read. aux_read restores main reads and preserves X.
put:    sta tmp2
        lda tmp1
        and #3
        ora tmp3
        tax
        lda tmp1
        lsr                     ; C = main
        tay
        bcs @main
        php
        sei
        jsr aux_read
        eor dhgr_color_patterns,x
        and tmp2
        eor dhgr_color_patterns,x
        sta RAMWRTON
        sta (ptr1),y
        sta RAMWRTOFF
        plp
        rts
@main:  lda (ptr1),y
        eor dhgr_color_patterns,x
        and tmp2
        eor dhgr_color_patterns,x
        sta (ptr1),y
outside: rts
