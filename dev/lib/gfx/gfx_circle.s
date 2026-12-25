; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Midpoint circles, exact C point order and tie rules, one write per pixel.
; Seven stack bytes hold five saved registers and the 16-bit decision
; value. The centre and both offsets survive every call to the backend.
.export _gfx_circle
.import _gfx_plot, _gfx_width, _gfx_height, incsp3, incsp7
.include "gfx_registers.inc"
.code
_gfx_circle:
        sta tmp4
        ldy #1
        sec
        lda (sp),y
        sbc _gfx_width
        sta tmp1
        iny
        lda (sp),y
        sbc _gfx_width+1
        bcc check_y
        bne rejected
        lda tmp1
        cmp tmp4
        bcs rejected
check_y:
        ldy #0
        lda (sp),y
        cmp _gfx_height
        bcc visible
        sbc _gfx_height         ; CMP left C set
        cmp tmp4
        bcs rejected
visible:
        lda tmp4
        bne prepare
        lda (sp),y             ; y=0, original centre y
        inc sp
        bne :+
        inc sp+1
:       jmp _gfx_plot
rejected:
        jmp incsp3
cx = regbank
cy = regbank+2
ox = regbank+3
oy = regbank+4
decision = 5
prepare:
        lda (sp),y              ; Y=0, save yc before reusing its slot
        sta tmp1
        sec
        lda sp
        sbc #4
        sta sp
        bcs :+
        dec sp+1
:       gfx_save_registers 5
        lda tmp1
        sta cy
        ldy #decision
        lda (sp),y
        sta cx
        iny
        lda (sp),y
        sta cx+1
        lda #0
        sta ox
        lda tmp4
        sta oy
        dey
        sec
        lda #1
        sbc tmp4
        sta (sp),y
        iny
        lda #0
        sbc #0
        sta (sp),y

.macro point horizontal, vertical, negative_x, negative_y
        .local skip
        lda cy
        .if negative_y
        sec
        sbc vertical
        bcc skip
        .else
        clc
        adc vertical
        bcs skip
        .endif
        cmp _gfx_height
        bcs skip
        sta tmp1
        lda cx
        .if negative_x
        sec
        sbc horizontal
        tax
        lda cx+1
        sbc #0
        .else
        ; The visible y comparison left C clear.
        adc horizontal
        tax
        lda cx+1
        adc #0
        .endif
        jsr plot_clip
skip:
.endmacro

circle_loop:
        lda ox
        beq axis
        point ox,oy,0,0
        point ox,oy,1,1
axis:
        point ox,oy,1,0
        point ox,oy,0,1
        lda ox
        cmp oy
        bne swap_points
        jmp finish
swap_points:
        point oy,ox,0,0
        point oy,ox,1,0
        lda ox
        beq advance
        point oy,ox,0,1
        point oy,ox,1,1

advance:
        ; d += 2*x'+1 inside or 2*(x'-y')+1 outside.
        inc ox
        ldx #0
        ldy #decision+1
        lda (sp),y
        bmi inside
        dec oy
        lda ox
        sec
        sbc oy
        bcs double
        dex                     ; sign-extend x'-y'
        bne double
inside: lda ox
double:
        asl
        sta tmp2
        txa
        rol
        tax
        dey
        sec                     ; include +1
        lda (sp),y
        adc tmp2
        sta (sp),y
        iny
        txa
        adc (sp),y
        sta (sp),y
        lda oy
        cmp ox
        bcc finish
        jmp circle_loop
finish: gfx_restore_registers 5
        jmp incsp7

; A:X = x high:low, tmp1 = y. Unsigned comparison rejects negative x.
plot_clip:
        cmp _gfx_width+1
        bcc draw
        bne done
        cpx _gfx_width
        bcs done
draw:
        ; No volatile scratch is live across plot.
        tay                     ; park x high until the new frame is ready
        lda sp
        sbc #1                  ; visible x leaves C clear: subtract two
        sta sp
        bcs :+
        dec sp+1
:       tya
        ldy #1
        sta (sp),y
        dey
        txa
        sta (sp),y
        lda tmp1
        jmp _gfx_plot
done:
        rts
