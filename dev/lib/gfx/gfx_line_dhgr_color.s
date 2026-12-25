; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Fixed 140x192 backend. Dispatch spans before rejecting diagonal endpoints,
; just as in gfx_line.s. The color kernel preserves ptr2+1, ptr3, ptr4 and tmp4.
.export _gfx_line
.import _gfx_filled_rect, _dhgr_dot_x, _dhgr_dot_color
.import dhgr_color_dot_valid
.importzp sp, ptr2, ptr3, ptr4, tmp3, tmp4
.include "gfx_line_axes.inc"
px      = _dhgr_dot_x
py      = tmp4
err     = ptr3
dir     = ptr3+1                ; right/left = 0/1, minus two for steep
dx      = ptr4
dy      = ptr4+1
finish  = ptr2+1                ; major-axis endpoint across dot calls
sy      = 1

.code
axis:   txa                     ; line and filled rectangle share a frame
        jmp _gfx_filled_rect
_gfx_line:
        gfx_line_classify axis, axis, diagonal
diagonal:
        cpx #192
        bcs done
        ldy #2
        lda (sp),y
        cmp #192
        bcs done
        sta py
        ldy #4
        lda (sp),y
        bne done
        ldy #1
        lda (sp),y
        bne done
        dey
        lda (sp),y
        cmp #140
        bcs done
        ldy #3
        lda (sp),y
        cmp #140
        bcc accepted
done:
        clc
        lda sp
        adc #5
        sta sp
        bcc :+
        inc sp+1
:       rts
accepted:
        sta px                  ; only a valid line may change dot_x
        ldy #0
        lda (sp),y
        sta finish
        sec
        sbc px
        bcs :+
        iny
        eor #$ff
        adc #1
:       sty dir
        sta dx
        txa
        sec
        sbc py
        ldy #1
        bcs :+
        ldy #$ff
        eor #$ff
        adc #1
:       sta dy
        tya
        ldy #sy
        sta (sp),y
        lda dx
        cmp dy
        bcs shallow
        dec dir
        dec dir
        stx finish              ; steep lines stop at y1
        lda dy
shallow:
        ; Start at -floor(major/2)-1. Carry on adding minor means
        ; take the minor step too, retaining the generic strict ties.
        lsr
        eor #$ff
        sta err
        lda _dhgr_dot_color
        asl
        asl
        sta tmp3
plot:
        ldy py
        ldx px
        jsr dhgr_color_dot_valid
        ldx dir
        bmi steep
        lda px
        cmp finish
        beq done
        clc
        lda err
        adc dy
        sta err
        bcc step_x
        sbc dx
        bcc step_y              ; crossing remainder < dy <= dx
steep:
        lda py
        cmp finish
        beq done
        clc
        lda err
        adc dx
        bcc step_y
        sbc dy
        inx
        inx
step_y: sta err
        ldy #sy                 ; negative remainder leaves C clear
        lda py
        adc (sp),y
        sta py
step_x: txa
        bmi plot
        bne left
        inc px
        bne plot                ; right step ends at x >= 1
left:   dec px
        jmp plot
