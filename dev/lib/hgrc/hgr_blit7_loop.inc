; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Byte sprites share the row loop. The caller clips to 1..40 bytes
; and 1..192 rows, with x+width <= 40 and y+height <= 192.
.include "hgr_sprite_row.inc"
.import _hgr_rowhi, _hgr_rowlo
.importzp _hgr_b_col, _hgr_b_h, _hgr_b_src, _hgr_b_stride, _hgr_b_w, _hgr_b_y
.importzp ptr1, tmp1

.macro hgr_blit7_loop xor_only
        .local row, col, clear, advance
        ldy _hgr_b_w
        dey
        sty tmp1                ; last offset is constant for all rows
        ldx _hgr_b_y
        clc
row:    lda _hgr_rowlo,x
        adc _hgr_b_col          ; low offset <= $D0, column <= 39: C=0
        sta ptr1
        lda _hgr_rowhi,x
        sta ptr1+1
        ldy tmp1
.if !xor_only
        lda _hgr_b_mode
        beq col
clear:  lda (_hgr_b_src),y
        eor #$ff
        and (ptr1),y
        sta (ptr1),y
        dey
        bpl clear
        bmi advance             ; Y = $FF
.endif
col:    lda (_hgr_b_src),y
.if xor_only
        eor (ptr1),y
.else
        ora (ptr1),y
.endif
        sta (ptr1),y
        dey
        bpl col
advance:
        ; All three operations preserve the clear carry from the row address.
        hgr_add_stride _hgr_b_src, _hgr_b_stride, 1
        inx
        dec _hgr_b_h
        bne row
        stx _hgr_b_y            ; publish the same final row as the byte counter
        rts
.endmacro
