; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; C must be clear on entry. Advance a row pointer by the full source
; stride, including bytes clipped from the right edge.
; Optional third argument leaves carry clear for the next row.
.macro hgr_add_stride pointer, stride, keep_clear
        lda pointer
        adc stride
        sta pointer
        bcc :+
        inc pointer+1
.ifnblank keep_clear
        clc
.endif
:
.endmacro

; Advance to the next bitmap row and return after the last visible row.
.macro hgr_blit_next_row row
        clc
        hgr_add_stride _hgr_b_src, _hgr_b_stride
        inc _hgr_b_y
        dec _hgr_b_h
        bne row
        rts
.endmacro
