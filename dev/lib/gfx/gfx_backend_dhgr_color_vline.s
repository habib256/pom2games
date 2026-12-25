; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; y1 in A, y0/x on the stack. Clip before converting x to one byte.
.include "../hgrc/hgr_clip_axes.inc"
.export _gfx_vline
.import _dhgr_fill_rect, _dhgr_dot_color, incsp3
.importzp sp, tmp1, tmp2
.code
reject: jmp incsp3
_gfx_vline:
        sta tmp2
        ldy #2
        lda (sp),y
        bne reject
        dey
        lda (sp),y
        cmp #140
        bcs reject
        iny                     ; x low replaces the zero high byte
        sta (sp),y
        ldy #0
        lda (sp),y
        hgr_clip_y tmp1, tmp2, reject
        lda sp
        bne :+
        dec sp+1
:       dec sp
        ldy #2
        lda tmp1
        sta (sp),y
        dey
        lda #1
        sta (sp),y
        dey
        lda tmp2
        sta (sp),y
        lda _dhgr_dot_color
        jmp _dhgr_fill_rect
