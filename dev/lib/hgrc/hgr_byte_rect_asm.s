; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_byte_rect_asm.s — Apple II HGR kernel; linked independently from hgrc.lib.
.export _hgr_fill_rect_asm
.exportzp _hgr_f_y0, _hgr_f_rows, _hgr_f_col0, _hgr_f_cols, _hgr_f_val
.import _hgr_rowhi, _hgr_rowlo
.importzp ptr1, tmp2, tmp3

.segment "ZEROPAGE"
_hgr_f_y0:    .res 1        ; top scanline of the rectangle
_hgr_f_rows:  .res 1        ; number of scanlines (>= 1)
_hgr_f_col0:  .res 1        ; first byte column
_hgr_f_cols:  .res 1        ; number of byte columns (>= 1)
_hgr_f_val:   .res 1        ; fill byte (0 = erase)

.segment "CODE"
_hgr_fill_rect_asm:
        ldx _hgr_f_y0         ; physical scanline
        lda _hgr_f_rows
        sta tmp2             ; rows remaining
        lda _hgr_f_cols
        lsr
        ror
        ror                  ; BIT reads width bits 1 and 0 in N and V
        sta tmp3
        clc                  ; stores and loop counters leave C clear
@frow:
        lda _hgr_rowlo,x
        adc _hgr_f_col0       ; clipped row offset + column <= $F7: no carry
        sta ptr1
        lda _hgr_rowhi,x
        sta ptr1+1
        ldy _hgr_f_cols
        dey                  ; Y counts backwards from the last byte
        lda _hgr_f_val
        bit tmp3
        bmi @two_or_three
        bvs @one
@four:  sta (ptr1),y          ; 35 cycles per group of four bytes
        dey
@three: sta (ptr1),y
        dey
@two:   sta (ptr1),y
        dey
@one:   sta (ptr1),y
        dey
        bpl @four
        inx                  ; next scanline
        dec tmp2
        bne @frow
        rts
@two_or_three:
        bvs @three
        bvc @two
