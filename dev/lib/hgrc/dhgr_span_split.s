; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.include "dhgr_pixel_address.inc"
.export dhgr_span_split
.import _dhgr_cellbyte, _dhgr_cellphase
.importzp tmp2
.code
; Bit x in A/X -> interleaved byte in A, Y = bit 0..9.
; Shared by spans, verticals and monochrome lines. Clobbers X, tmp2 and flags.
dhgr_span_split:
        dhgr_pixel_cell
        dhgr_pixel_phase
        cpy #7
        lda _dhgr_cellbyte,x
        adc #0
        rts
