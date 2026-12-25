; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; dhgr_hline(x0,x1,y,set): A=set, stack=y,x1lo,x1hi,x0lo,x0hi.
.include "dhgr_mono.inc"
.export _dhgr_hline
.import _dhgr_span_x, _dhgr_span_end, _dhgr_span_asm, addysp
.code
_dhgr_hline:
        dhgr_mono_pattern
        ldy #0
        lda (sp),y
        cmp #192
        bcs reject
        ; Compare x1 - x0 without moving either word. Select the lower
        ; endpoint by its stack offset, then toggle to the opposite one.
        iny
        lda (sp),y
        ldy #3
        cmp (sp),y
        dey
        lda (sp),y
        ldy #4
        sbc (sp),y
        bcs :+
        ldy #2
:       dhgr_axis_x reject
        sta _dhgr_span_x
        stx _dhgr_span_x+1
        tya
        eor #2                  ; low byte offsets 1 and 3
        tay
        lda (sp),y
        tax
        iny
        lda (sp),y
        cmp #2
        bcc within
        bne clip
        cpx #48
        bcc within
clip:   lda #2                  ; inclusive right edge = 559
        ldx #47
within: stx _dhgr_span_end
        sta _dhgr_span_end+1
        ldy #0
        lda (sp),y
        ldx #1
        ldy #5
        jsr addysp
        jmp _dhgr_span_asm
reject: dhgr_axis_reject 5
