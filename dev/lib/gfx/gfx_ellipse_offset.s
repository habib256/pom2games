; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; cc65 entry for the reference renderer and independent scale tests.
; A = signed coefficient, unsigned radius on the software stack.
.export _gfx_ellipse_offset
.import gfx_ellipse_scale, incsp2
.importzp sp, ptr1
.code
_gfx_ellipse_offset:
        tax
        ldy #0
        lda (sp),y
        sta ptr1
        iny
        lda (sp),y
        sta ptr1+1
        txa
        jsr gfx_ellipse_scale
        jmp incsp2
