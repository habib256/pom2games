; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Generic Bresenham; the same strict ties and axis shortcuts as gfx_line_ref.c.
; Persistent state uses the C frame and cc65's callee-saved register bank.
; gfx_plot may destroy every scratch byte. Each iteration takes one major
; step and at most one minor step. Axes keep the original argument order.
.export _gfx_line
.import _gfx_plot, _gfx_hline, _gfx_vline, _gfx_width, _gfx_height
.import pushax, incsp5, addysp
.include "gfx_registers.inc"
.include "gfx_line_axes.inc"
.code
rejected:
        jmp incsp5
        gfx_line_spans horizontal, vertical

_gfx_line:
        gfx_line_classify horizontal, vertical, diagonal
diagonal:
        cpx _gfx_height
        bcs rejected
        ldy #2
        lda (sp),y
        cmp _gfx_height
        bcs rejected
        ldy #4
check_x:
        lda (sp),y
        cmp _gfx_width+1
        bcc x_ready
        bne rejected
        dey
        lda (sp),y
        cmp _gfx_width
        bcs rejected
x_ready:
        cpy #2                  ; x0 used slots 3..4, x1 uses 0..1
        ldy #1
        bcs check_x
accepted:
        stx tmp4                ; only a valid diagonal needs y1 after dispatch

; The twelve-byte frame holds six saved registers, sy, the major endpoint
; and the deltas. Reuse the caller's y0/x0 slots after copying them into
; the register bank. A steep line needs only y1 as its endpoint.
sy      = 6                     ; +1 or -1
finish  = 7
dy      = 9
dx      = 10
err     = regbank               ; negative remainder, two bytes for x-major
dir     = regbank+2             ; right/left = 0/1, minus two for steep
py      = regbank+3
px      = regbank+4

        ; Compute both magnitudes before reserving any local storage.
        ldy #0
        sec
        lda (sp),y
        ldy #3
        sbc (sp),y
        sta tmp1
        ldy #1
        lda (sp),y
        ldy #4
        sbc (sp),y
        sta tmp2
        ldx #0
        bcs dx_ready
        inx
        sec
        lda #0
        sbc tmp1
        sta tmp1
        lda #0
        sbc tmp2
        sta tmp2
dx_ready:
        ldy #2
        sec
        lda tmp4
        sbc (sp),y
        ldy #1
        bcs dy_ready
        ldy #$ff
        eor #$ff
        adc #1
dy_ready:
        sta tmp3
        ora tmp1                ; both deltas are nonzero on a diagonal
        cmp #2
        bcs prepare
        lda tmp2
        bne prepare
        ; Adjacent endpoints. Send x0 first and replace y0 with y1
        ; before the backend can clobber scratch. x1 is already stacked.
        ldy #4
        lda (sp),y
        tax
        dey
        lda (sp),y
        jsr pushax
        ldy #4
        lda (sp),y
        tax
        lda tmp4
        sta (sp),y
        txa
        jsr _gfx_plot
        ldy #2
        lda (sp),y
        jsr _gfx_plot
        ldy #3
        jmp addysp

prepare:
        sec
        lda sp
        sbc #7
        sta sp
        bcs :+
        dec sp+1
:       tya
        ldy #sy
        sta (sp),y
        gfx_save_registers 6
        ldy #dy
        lda (sp),y
        sta py
        lda tmp3
        sta (sp),y
        iny
        lda (sp),y
        sta px
        lda tmp1
        sta (sp),y
        iny
        lda (sp),y
        sta px+1
        lda tmp2
        sta (sp),y
        bne shallow
        lda tmp1
        cmp tmp3
        bcs shallow
        dex
        dex
        ldy #finish
        lda tmp4
        sta (sp),y
        lda tmp3
        bcc initial_low         ; C=0 from dx < dy

; Start at -floor(major/2)-1. Adding minor crosses zero on exactly
; the original strict Bresenham test (2*minor - major - 1 >= 0).
; On a crossing, subtract major to bring the error back to [-major,-1].
shallow:
        lda tmp2
        lsr
        eor #$ff
        sta err+1
        lda tmp1
initial_low:
        ror
        eor #$ff
        sta err
        stx dir
plot:
        lda px
        ldx px+1
        jsr pushax
        lda py
        jsr _gfx_plot
        ldx dir
        bmi steep
        ldy #finish
        lda px
        cmp (sp),y
        bne advance
        iny
        lda px+1
        cmp (sp),y
        beq done
advance:
        ; dy fits one byte. Reaching zero in the high byte is exactly
        ; the minor-axis step. INC keeps both carry and the new low byte.
        lda err
        ldy #dy
        clc
        adc (sp),y
        sta err
        bcc step_x
        inc err+1
        bne step_x
        iny                     ; dx
        sbc (sp),y
        sta err
        lda #0
        iny
        sbc (sp),y
        sta err+1
        bcc step_y              ; crossing remainder < dy <= dx
done:
        gfx_restore_registers 6
        ldy #12
        jmp addysp
steep:
        ldy #finish
        lda py
        cmp (sp),y
        beq done
        ; For steep lines dx < dy. Only a crossing advances both axes.
        lda err
        ldy #dx
        clc
        adc (sp),y
        bcc store
        dey                     ; dy
        sbc (sp),y
        inx
        inx
store:  sta err
step_y: ldy #sy                 ; remainder is negative, C = 0
        lda py
        adc (sp),y
        sta py
step_x: txa
        bmi plot
        bne x_left
        inc px
        bne plot
        inc px+1
        jmp plot
x_left:
        lda px
        bne :+
        dec px+1
:       dec px
        jmp plot
