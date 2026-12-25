; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; dhgr_bit_rect(x,y,width,height): A=height, stack=widthlo,widthhi,y,xlo,xhi.
; Subtract one to reject zero width and obtain the inclusive offset.
; Validate before changing span parameters and clip the 17-bit sum at 559.
.export _dhgr_bit_rect
.import _dhgr_span_x, _dhgr_span_end, _dhgr_span_asm, addysp
.importzp sp, tmp1, tmp2, tmp3
.code
reject:
        clc
        lda sp
        adc #5
        sta sp
        bcc :+
        inc sp+1
:       rts
_dhgr_bit_rect:
        tax                    ; requested height, no local stack frame
        beq reject
        ldy #4
        lda (sp),y
        cmp #2
        bcc x_valid
        bne reject
        dey
        lda (sp),y
        cmp #48                ; x < 560 ($230)
        bcs reject
x_valid:
        ldy #2
        lda (sp),y
        cmp #192
        bcs reject
        ldy #0
        lda (sp),y
        sbc #0                 ; y < 192 leaves C clear: subtract one
        sta tmp2
        iny
        lda (sp),y
        sbc #0
        bcc reject             ; only zero width borrows from bit 16
        sta tmp3
        ldy #3
        lda (sp),y
        sta _dhgr_span_x
        clc
        adc tmp2
        sta _dhgr_span_end
        iny
        lda (sp),y
        sta _dhgr_span_x+1
        adc tmp3
        bcs right_edge         ; full 16-bit width can carry into bit 16
        cmp #2
        bcc store_high
        bne right_edge
        ldy _dhgr_span_end
        cpy #48
        bcc store_high
right_edge:
        lda #47
        sta _dhgr_span_end
        lda #2
store_high:
        sta _dhgr_span_end+1
        ldy #2
        lda #192
        sec
        sbc (sp),y
        sta tmp1
        cpx tmp1
        bcc rows_ready
        tax                    ; high byte: clipped row count
rows_ready:
        lda (sp),y             ; low byte: first row
        ldy #5
        jsr addysp             ; preserve A/X and discard all arguments
        jmp _dhgr_span_asm
