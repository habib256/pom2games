; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; dhgr_vline(x,y0,y1,set): A=set, stack=y1,y0,xlo,xhi.
.include "dhgr_mono.inc"
.export _dhgr_vline
.import dhgr_vline_run, addysp
.importzp tmp1, tmp3
.code
_dhgr_vline:
        dhgr_mono_pattern
        ; Keep the smaller y in A and index the other endpoint in place.
        ldy #1
        lda (sp),y
        dey
        cmp (sp),y
        bcc :+
        lda (sp),y
        iny
:       cmp #192
        bcs reject
        sta tmp1
        lda (sp),y
        cmp #192
        bcc :+
        lda #191
:       sec
        sbc tmp1
        adc #0                  ; C=1, inclusive height
        sta tmp3
        ldy #3
        dhgr_axis_x reject
        ldy #4
        jsr addysp
        jmp dhgr_vline_run
reject: dhgr_axis_reject 4
