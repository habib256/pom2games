; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Card-neutral outline. Keep the normalized corners in the caller's frame:
; y1,x1lo,x1hi,y0,x0lo,x0hi. Backends may destroy every cc65 scratch byte.
; Far edges stay at their original coordinates; only visible edges are sent.
.export _gfx_rect
.import _gfx_width, _gfx_height, _gfx_hline, _gfx_vline
.import pusha, incsp2, incsp3, incsp6
.importzp sp
.code
_gfx_rect:
        ; Sort y while the far endpoint is still in A.
        ldy #2
        cmp (sp),y
        bcs y_ready
        tax
        lda (sp),y
        pha
        txa
        sta (sp),y
        pla
y_ready:
        jsr pusha
        ldx #0                  ; keep zero for a vertical line
        ldy #2
        lda (sp),y
        ldy #5
        cmp (sp),y
        bcc swap_x
        bne x_ready
        dey
        lda (sp),y
        ldy #1
        cmp (sp),y
        bcc x_ready
        beq bounds
swap_x:
        ldy #1
        lda (sp),y
        tax
        ldy #4
        lda (sp),y
        pha
        txa
        sta (sp),y
        ldy #1
        pla
        sta (sp),y
        iny
        lda (sp),y
        tax
        ldy #5
        lda (sp),y
        pha
        txa
        sta (sp),y
        ldy #2
        pla
        sta (sp),y
x_ready:
        ldx #1                  ; nonzero width
bounds:
        ldy #5
        lda (sp),y
        cmp _gfx_width+1
        bcc check_y
        bne rejected
        dey
        lda (sp),y
        cmp _gfx_width
        bcs rejected
check_y:
        ldy #3
        lda (sp),y
        cmp _gfx_height
        bcs rejected
        ldy #0
        cpx #0                  ; reuse the sorting comparison
        bne check_flat_y
        lda (sp),y
        jsr incsp3              ; preserves A
        jmp _gfx_vline
rejected:
        jmp incsp6
check_flat_y:
        cmp (sp),y              ; A still holds the top edge
        bne outline
        tax
        ldy #2
        lda (sp),y
        iny
        sta (sp),y
        ldy #1
        lda (sp),y
        iny
        sta (sp),y
        jsr incsp2
        txa
        jmp _gfx_hline
outline:
        jsr horizontal
        ldy #0
        lda (sp),y
        cmp _gfx_height
        bcs sides
        jsr horizontal
sides:
        ldy #3
        lda (sp),y
        clc
        adc #1
        ldy #0
        cmp (sp),y
        bcs rejected
        ldy #7
        jsr vertical
        ldy #2
        lda (sp),y
        cmp _gfx_width+1
        bcc right
        bne rejected
        dey
        lda (sp),y
        cmp _gfx_width
        bcs rejected
right:
        ldy #4
        jsr vertical
        jmp incsp6

; Prepare each argument frame directly; no nested runtime pushes are needed.
horizontal:
        tax
        sec
        lda sp
        sbc #4
        sta sp
        bcs :+
        dec sp+1
:
        ldy #9
        lda (sp),y
        ldy #3
        sta (sp),y
        ldy #8
        lda (sp),y
        ldy #2
        sta (sp),y
        ldy #6
        lda (sp),y
        ldy #1
        sta (sp),y
        ldy #5
        lda (sp),y
        ldy #0
        sta (sp),y
        txa
        jmp _gfx_hline

; Y selects the low byte of x after reserving the three slots below.
vertical:
        sec
        lda sp
        sbc #3
        sta sp
        bcs :+
        dec sp+1
:
        lda (sp),y
        tax
        iny
        lda (sp),y
        ldy #2
        sta (sp),y
        dey
        txa
        sta (sp),y
        ldy #6
        lda (sp),y
        clc
        adc #1
        ldy #0
        sta (sp),y
        ldy #3
        lda (sp),y
        sec
        sbc #1
        jmp _gfx_vline
