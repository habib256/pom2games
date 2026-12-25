; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Y = scanline. Return the draw-page address in ptr1 (low byte) and A (high).
.macro dhgr_scanline_address
        lda dhgr_rowlo,y
        sta ptr1
        lda dhgr_rowhi,y
        ora _dhgr_base
.endmacro

; Validated pixel x in X:A, 0..559. Keep x & 3 in tmp2. Rotate the
; two bits of X into the low byte, first bit 0, then bit 1. X = 0..2
; makes the second bit equivalent to X >= 2. Y is scratch.
.macro dhgr_pixel_cell
        tay
        and #3
        sta tmp2
        txa
        lsr
        tya
        ror
        cpx #2
        ror
        tax
.endmacro

; X = four-pixel cell. Y = bit offset in its first byte (0..9).
.macro dhgr_pixel_phase
        lda _dhgr_cellphase,x
        clc
        adc tmp2
        tay
.endmacro
