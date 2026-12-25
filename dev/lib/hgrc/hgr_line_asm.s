; VERHILLE Arnaud — GPL-3.0. Full-width HGR Bresenham, same ties as gfx_line.
; Inputs hgr_l_x0/x1=0..279, hgr_l_y0/y1=0..191; tables built by public entry.
; OR drawing, bit 7 and holes preserved. Current draw-page row tables.
; Main RAM/ZP, non-reentrant. A/X/Y, flags, ptr1-ptr4, tmp1-tmp4 destroyed.
; No self modification, no bank/IRQ changes. Endpoints/scratch overwritten.
;
; gfx_line steps x when 2*err > -dy and y when 2*err < dx (both tests on the
; same err). Along the major axis the first test always holds when dx >= dy,
; the second when dy > dx, so only the minor step is decided, by the sign of
; 2*minor - major - 1, adding 2*minor per pixel and subtracting 2*major
; per minor step. All increments are even, so flooring the initial value
; after division by two preserves its sign and every subsequent tie.
; The pixel moves incrementally: mask shift, row reloaded on y steps only.
.export _hgr_line_asm, _hgr_l_x0, _hgr_l_x1, _hgr_l_y0, _hgr_l_y1
.import _hgr_col7, _hgr_mask7, _hgr_rowlo, _hgr_rowhi
.importzp ptr1, ptr2, ptr3, ptr4, tmp1, tmp2, tmp3, tmp4
mask = tmp1
endcol = tmp2                   ; x-major: last pixel's column and mask
endmask = tmp3
sy = tmp4                      ; bit 7: y decreases; no nested calls
d = ptr2
flat = ptr3                     ; x-major: dy
sx = ptr3+1                    ; bit 7: x decreases
dx = ptr4
minor = ptr4                   ; replaces dx with dy - dx for x-major
.bss
_hgr_l_x0: .res 2
_hgr_l_x1: .res 2
_hgr_l_y0: .res 1
_hgr_l_y1: .res 1
.code
_hgr_line_asm:
        lda #0
        sta sx
        sta sy
        sec
        lda _hgr_l_x1
        sbc _hgr_l_x0
        sta dx
        lda _hgr_l_x1+1
        sbc _hgr_l_x0+1
        sta dx+1
        bcs @dx_done
        dec sx
        lda #0
        sec
        sbc dx
        sta dx
        lda #0
        sbc dx+1
        sta dx+1
@dx_done:
        sec
        lda _hgr_l_y1
        sbc _hgr_l_y0
        bcs @dy_done
        dec sy
        eor #$FF
        adc #1                  ; C=0 here
@dy_done:
        sta tmp2                ; dy, 0..191
        ; Start pixel and row.
        ldx _hgr_l_x0
        lda _hgr_l_x0+1
        beq @start_low
        lda _hgr_mask7+256,x
        sta mask
        ldy _hgr_col7+256,x
        bne @start_row          ; high-x columns start at 36
@start_low:
        lda _hgr_mask7,x
        sta mask
        ldy _hgr_col7,x
@start_row:
        lda dx+1
        bne @x_major
        lda dx
        cmp tmp2
        bcs @x_major
        jmp y_major
@x_major:
        ; D = dy - floor(dx/2) - 1. Its nonnegative values are
        ; always below dy <= 191, so their high byte is zero.
        lda tmp2
        sta flat
        lda dx+1
        lsr
        lda dx
        ror
        eor #$ff
        clc
        adc flat
        sta d
        lda #$ff
        adc #0
        sta d+1
        sec
        lda flat
        sbc dx
        sta minor
        lda #0
        sbc dx+1
        sta minor+1
        ; Last pixel.
        ldx _hgr_l_x1
        lda _hgr_l_x1+1
        beq @end_low
        lda _hgr_mask7+256,x
        sta endmask
        lda _hgr_col7+256,x
        bne @end_col            ; high-x columns start at 36
@end_low:
        lda _hgr_mask7,x
        sta endmask
        lda _hgr_col7,x
@end_col:
        sta endcol
        ldx _hgr_l_y0
        lda _hgr_rowlo,x
        sta ptr1
        lda _hgr_rowhi,x
        sta ptr1+1
        bit sx
        bpl x_right
        jmp x_left

; Two directions share the same source. Keep a separate shift instruction
; in each loop so no per-pixel direction test is needed.
.macro x_loop entry, right
entry:
        lda mask
        ora (ptr1),y
        sta (ptr1),y
        cpy endcol
        beq @maybe_end
@next:
        ; Going right, CPY leaves carry clear before the final column.
        ; Within it CMP does the same for every mask before the last.
.if !right
        clc
.endif
        lda d+1
        bmi @flat
        lda d
        adc minor
        sta d
        lda #0                  ; nonnegative D had high byte zero
        adc minor+1
        sta d+1
        bit sy
        bmi @up
        inx
        bne @row
@up:    dex
@row:   lda _hgr_rowlo,x
        sta ptr1
        lda _hgr_rowhi,x
        sta ptr1+1
        bne @step               ; draw-page addresses are never in page 0
@flat:  lda d
        adc flat
        sta d
        bcc @step
        inc d+1
@step:
.if right
        asl mask
        bpl entry
        lda #1
        sta mask
        iny
        bne entry
.else
        lsr mask
        bne entry
        lda #$40
        sta mask
        dey
        jmp entry
.endif
@maybe_end:
        lda mask
        cmp endmask
        bne @next
        rts
.endmacro
        x_loop x_right, 1
        x_loop x_left, 0

; y-major: dx < dy <= 191. Keep the error just before adding dx in
; [-dy,-1]. ADC carries exactly when x must move. SBC then subtracts
; dy, restoring the negative bias without a separate sign byte.
y_major:
        ldx _hgr_l_y0
        lda tmp2                ; dy
        lsr
        eor #$ff
        sta d
@row:   lda _hgr_rowlo,x
        sta ptr1
        lda _hgr_rowhi,x
        sta ptr1+1
        lda mask
        ora (ptr1),y
        sta (ptr1),y
        cpx _hgr_l_y1
        beq @done
        clc
        lda d
        adc dx
        sta d
        bcc @y
        sbc tmp2                ; C=1
        sta d
        bit sx
        bmi @left
        asl mask
        bpl @y
        lda #1
        sta mask
        iny
        bne @y
@left:  lsr mask
        bne @y
        lda #$40
        sta mask
        dey
@y:     bit sy
        bmi @up
        inx
        bne @row
@up:    dex
        jmp @row
@done:  rts
