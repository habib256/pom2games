; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; y in A, x1/x0 on the stack. Reuse those four slots for a one-row fill.
.export _gfx_hline
.import _dhgr_fill_rect, _dhgr_dot_color, incsp4
.importzp sp, tmp1, tmp2
.code
; Every x >= 256 lies to the right of the viewport. Saturate to $FF
; before sorting so even two wide endpoints are rejected.
.macro endpoint slot
        ldy #slot+1
        lda (sp),y
        beq :+
        lda #$ff
:       dey
        ora (sp),y
.endmacro

reject: jmp incsp4
_gfx_hline:
        cmp #192
        bcs reject
        sta tmp1
        endpoint 0
        sta tmp2
        endpoint 2
        cmp tmp2
        bcc ordered
        tax
        lda tmp2
        stx tmp2
ordered:
        cmp #140
        bcs reject
        iny                     ; Y=3, write x before subtracting it
        sta (sp),y
        lda tmp2
        cmp #140
        bcc :+
        lda #139
:       sec
        sbc (sp),y
        adc #0                  ; inclusive width
        ldy #1
        sta (sp),y
        iny
        lda tmp1
        sta (sp),y
        ldy #0
        lda #1
        sta (sp),y
        lda _dhgr_dot_color
        jmp _dhgr_fill_rect
