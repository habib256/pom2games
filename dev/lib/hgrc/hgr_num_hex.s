; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_putx(x,y,value), cc65 fastcall: A/X=value, C stack=y,xlo,xhi.
.include "hgr_num_frame.inc"
.export _hgr_putx
.import addysp, gfx_hex_to_ptr1, _hgr_puts
.importzp sp, ptr1, tmp1, tmp2
.code
_hgr_putx:
        sta tmp1
        stx tmp2
        ; Leave the coordinates at the top for puts, followed by buffer[5].
        hgr_reserve_stack 5
        hgr_move_coords 5, 0
        clc
        lda sp
        adc #3
        sta ptr1
        lda sp+1
        adc #0
        sta ptr1+1
        jsr gfx_hex_to_ptr1
        lda ptr1                ; converter leaves its destination intact
        ldx ptr1+1
        hgr_draw_number _hgr_puts, 5
