; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Native 64-chord ellipse, exact C ordering, truncation and endpoint clipping.
; Initial six-byte frame: y1,x1lo,x1hi,y0,x0lo,x0hi. Ordinary ellipses
; reuse it in a ten-byte private frame; backend cc65 scratch is free.
; Degenerate boxes reuse five slots and tail-call their single gfx_line.
.export _gfx_ellipse
.import _gfx_line, _gfx_width, _gfx_height, gfx_ellipse_scale
.import pusha, incsp6, addysp
.include "gfx_registers.inc"
.code
_gfx_ellipse:
        jsr pusha
        ldy #4
        lda (sp),y
        sta ptr1
        iny
        lda (sp),y
        sta ptr1+1
        ldy #1
        lda (sp),y
        sta ptr2
        iny
        lda (sp),y
        sta ptr2+1
        cmp ptr1+1
        bcc swap
        bne sorted
        lda ptr2
        cmp ptr1
        bcs sorted
swap:
        ldx ptr1
        lda ptr2
        sta ptr1
        stx ptr2
        ldx ptr1+1
        lda ptr2+1
        sta ptr1+1
        stx ptr2+1
sorted:
        lda ptr1+1
        cmp _gfx_width+1
        bcc check_y
        bne reject
        lda ptr1
        cmp _gfx_width
        bcs reject
check_y:
        ldy #0
        lda (sp),y
        cmp _gfx_height
        bcc visible
        ldy #3
        lda (sp),y
        cmp _gfx_height
        bcc visible
reject:
        jmp incsp6
visible:
        sec
        lda ptr2
        sbc ptr1
        sta tmp1
        lda ptr2+1
        sbc ptr1+1
        lsr
        sta tmp2
        ror tmp1
        ; C retains the original extent bit zero: rx=0 means width 0 or 1.
        ora tmp1
        bne dimensions
        bcc vertical
        ldy #0
        lda (sp),y
        ldy #3
        cmp (sp),y
        bne vertical
        ; A one-pixel horizontal extent and equal y falls through to ry=0.
dimensions:
        ; ADC carry supplies the ninth bit of y0+y1 to the centre shift.
        ldy #0
        clc
        lda (sp),y
        ldy #3
        adc (sp),y
        ror
        sta tmp3
        ldy #0
        sec
        lda (sp),y
        ldy #3
        sbc (sp),y
        bcs magnitude
        eor #$ff
        adc #1
magnitude:
        lsr
        sta tmp4
        bne ordinary
        lda tmp3
        jsr clamp_y
        sta tmp1
        sta tmp2
        jmp horizontal
vertical:
        ; The smaller x passed the viewport check.
        lda ptr1
        sta ptr2
        lda ptr1+1
        sta ptr2+1
        ldy #3
        lda (sp),y
        jsr clamp_y
        sta tmp1
        ldy #0
        lda (sp),y
        jsr clamp_y
        sta tmp2
        jmp degenerate
horizontal:
        ; Only the larger x may still require clamping.
        lda ptr2
        ldx ptr2+1
        jsr clamp_x
        sta ptr2
        stx ptr2+1
degenerate:
        ; Discard the saved y1 slot, then rebuild gfx_line's five-byte frame.
        inc sp
        bne :+
        inc sp+1
:       ldy #0
        lda ptr2
        sta (sp),y
        iny
        lda ptr2+1
        sta (sp),y
        iny
        lda tmp1
        sta (sp),y
        iny
        lda ptr1
        sta (sp),y
        iny
        lda ptr1+1
        sta (sp),y
        lda tmp2
        jmp _gfx_line
ordinary:
        ; Keep the iterator, previous point and vertical geometry in the
        ; callee-saved bank. The ten-byte frame holds its original six
        ; bytes, then rx(2),xc(2). A backend may itself use the bank.
phase   = regbank
ay      = regbank+1
ax      = regbank+2
ry      = regbank+4
yc      = regbank+5
        clc
        lda ptr1
        adc tmp1
        sta ptr1
        lda ptr1+1
        adc tmp2
        sta ptr1+1
        sec
        lda sp
        sbc #4
        sta sp
        bcs :+
        dec sp+1
:       gfx_save_registers 6
        lda tmp4
        sta ry
        lda tmp3
        sta yc
        ldy #6
        lda tmp1
        sta (sp),y
        iny
        lda tmp2
        sta (sp),y
        iny
        lda ptr1
        sta (sp),y
        iny
        lda ptr1+1
        sta (sp),y
        ; Initial point is (xc+rx,yc), clamped.
        clc
        lda ptr1
        adc tmp1
        sta tmp1
        lda ptr1+1
        adc tmp2
        tax
        lda tmp1
        jsr clamp_x
        sta ax
        stx ax+1
        lda yc
        jsr clamp_y
        sta ay
        lda #0
        sta phase
ellipse_loop:
        ; Sample angles 1..63,0: the previous point is already clamped.
        ; Scale both radii directly from this frame. The first result
        ; lives in ptr2 until the line frame and its successor are ready.
        ldy #6
        lda (sp),y
        sta ptr1
        iny
        lda (sp),y
        sta ptr1+1
        lda phase
        clc
        adc #16
        and #63
        tay
        lda wave,y
        jsr gfx_ellipse_scale
        ldy #8
        clc
        adc (sp),y
        sta ptr2
        txa
        iny
        adc (sp),y
        tax
        lda ptr2
        jsr clamp_x
        sta ptr2
        stx ptr2+1
        lda ry
        sta ptr1
        lda #0
        sta ptr1+1
        ldy phase
        lda wave,y
        jsr gfx_ellipse_scale
        ; yc +/- ry lies between the original byte coordinates, so the
        ; low-byte result is exact even for a negative scaled offset.
        clc
        adc yc
        jsr clamp_y
        ldx ay
        sta ay
        ; Five outgoing arguments. Update ax/ay before entering the backend;
        ; neither the next point nor the iterator may live in scratch there.
        sec
        lda sp
        sbc #5
        sta sp
        bcs :+
        dec sp+1
:       ldy #4
        lda ax+1
        sta (sp),y
        dey
        lda ax
        sta (sp),y
        dey
        txa                     ; previous y
        sta (sp),y
        dey
        lda ptr2+1
        sta ax+1
        sta (sp),y
        dey
        lda ptr2
        sta ax
        sta (sp),y
        lda ay
        jsr _gfx_line
        inc phase
        lda phase
        cmp #64
        bcc ellipse_loop
        gfx_restore_registers 6
        ldy #10
        jmp addysp
clamp_x:
        cpx _gfx_width+1
        bcc done_x
        bne max_x
        cmp _gfx_width
        bcc done_x
max_x:
        sec
        lda _gfx_width
        sbc #1
        tay
        lda _gfx_width+1
        sbc #0
        tax
        tya
done_x:
        rts
clamp_y:
        cmp _gfx_height
        bcc :+
        lda _gfx_height
        sbc #1                  ; C=1 from CMP
:       rts
.rodata
; One sine period in chord order (1..63,0). Cosine leads by 16.
wave:
        .byte 6,12,19,24,30,36,41,45,49,53,56,59,61,63,64,64
        .byte 64,63,61,59,56,53,49,45,41,36,30,24,19,12,6,0
        .byte 250,244,237,232,226,220,215,211,207,203,200,197,195,193,192,192
        .byte 192,193,195,197,200,203,207,211,215,220,226,232,237,244,250,0
