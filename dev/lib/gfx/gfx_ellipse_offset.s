; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; cc65 entry for the reference renderer and independent scale tests.
; A = signed coefficient, unsigned radius on the software stack.
.export _gfx_ellipse_offset
.export gfx_ellipse_scale
.import gfx_ellipse_magnitude, incsp2
.importzp sp, ptr1, tmp3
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

; The reference caller passes a signed coefficient. Keep this conversion
; out of the renderer, whose half-wave table already supplies magnitudes.
gfx_ellipse_scale:
        tax
        lsr
        sta tmp3                ; sign in bit 6
        txa
        bpl :+
        eor #$ff
        clc
        adc #1
:       jmp gfx_ellipse_magnitude
