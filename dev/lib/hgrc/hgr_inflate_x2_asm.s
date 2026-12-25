; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; See hgr_x2_target.s for the private ABI. Bytewise 7-dot to 14-dot conversion,
; with duplicate output rows and palette bits only on nonzero output bytes.
; All cc65 scratch may be destroyed. No new RAM, ZP or hardware-stack locals.
.export _hgr_inflate_x2_asm
.importzp sp, ptr1, ptr2, ptr3, ptr4, tmp1, tmp2, tmp3, tmp4
.rodata
spread: .byte 0,1,4,5,16,17,20,21,64,65,68,69,80,81,84,85
.code
_hgr_inflate_x2_asm:
        lda tmp3
        cmp #6
        bcc valid_color
        lda #0                  ; every unknown color is black, like the C
valid_color:
        cmp #4
        bcc color_ready
        sbc #2                  ; blue/orange -> left/right, C stays set
color_ready:
        sta tmp4                ; direction, 0..3
        lda #0
        ror
        sta tmp3                ; palette is $80 only for blue/orange
row:
        ldy #3
        clc
        lda (sp),y
        adc ptr2
        sta ptr3
        iny
        lda (sp),y
        adc ptr2+1
        sta ptr3+1
        ldy #0
pixel:
        lda (ptr1),y
        and #15
        tax
        lda spread,x
        sta ptr4
        lda (ptr1),y
        lsr
        lsr
        lsr
        lsr
        and #7                  ; source bit 7 never contributes pixels
        tax
        lda spread,x
        sta ptr4+1
        ; Keep the input column in X while Y indexes the two output rows.
        tya
        tax
        asl
        tay
        lda tmp4
        cmp #2
        beq decode
        bcs right               ; only 3 remains above 2
        lsr                     ; remaining colors are 0 (black) and 1 (white)
        bcc black
white:
        lda ptr4
        asl
        ora ptr4
        sta ptr4
        lda ptr4+1
        rol
        ora ptr4+1
        sta ptr4+1
        bcc decode              ; high spread uses only bits 0, 2 and 4
right:
        asl ptr4
        rol ptr4+1
decode:
        lda ptr4
        asl                     ; move bit 7 to bit 0 of the second HGR byte
        rol ptr4+1
        lsr                     ; keep bits 0..6 in A and clear C
        beq low_ready
        ora tmp3
low_ready:
        sta (ptr2),y
        sta (ptr3),y
        iny
        lda ptr4+1
        beq high_ready
        ora tmp3
high_ready:
        sta (ptr2),y
        sta (ptr3),y
        iny
        bne :+
        ; At column 128 both destination windows advance by a page.
        ; Do this even at width 128 so the next row pair starts correctly.
        inc ptr2+1
        inc ptr3+1
:       inx
        txa
        tay
        cpx tmp1
        bne pixel
row_done:
        dec tmp2
        beq done
        ; A/X = width. The high bit of the stride was handled above.
        asl
        clc
        adc ptr3
        sta ptr2
        lda ptr3+1
        adc #0
        sta ptr2+1
        txa
        clc
        adc ptr1
        sta ptr1
        bcc :+
        inc ptr1+1
:       jmp row
done:
        rts
black:
        sta ptr4+1              ; A=0 and C=0, both output bytes are zero
        beq low_ready
