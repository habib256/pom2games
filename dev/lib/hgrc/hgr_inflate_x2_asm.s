; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; See hgr_x2_target.s for the private ABI. Double seven dots into two
; seven-bit bytes and write both output rows. No new RAM or stack space.
.export _hgr_inflate_x2_asm
.importzp ptr1, ptr2, ptr3, ptr4, tmp1, tmp2, tmp3, tmp4
.rodata
; Duplicate every bit of a nibble. Source bit 3 straddles the two bytes.
doubled: .byte $00,$03,$0c,$0f,$30,$33,$3c,$3f,$c0,$c3,$cc,$cf,$f0,$f3,$fc,$ff
; Black, white, violet, green, blue, orange. Parity swaps at dot seven.
low_mask:  .byte 0,$7f,$55,$2a,$55,$2a
high_mask: .byte 0,$7f,$2a,$55,$2a,$55
.code
_hgr_inflate_x2_asm:
        ldx tmp3
        cpx #6
        bcc valid_color
        ldx #0                  ; unknown colors are black
valid_color:
        lda low_mask,x
        sta tmp4
        lda high_mask,x
        sta ptr4
        cpx #4
        lda #0
        ror
        sta tmp3                ; palette is $80 only for blue/orange
row:
        ; ptr3 = ptr2 + 2 * width. X holds bit 8 of the stride.
        ldx #0
        lda tmp1
        asl
        bcc :+
        inx
        clc
:       adc ptr2
        sta ptr3
        txa
        adc ptr2+1
        sta ptr3+1
        ldy #0
pixel:
        lda (ptr1),y
        and #15
        tax
        lda doubled,x
        and tmp4
        beq :+
        ora tmp3                ; blank bytes keep the palette bit clear
:       sta ptr4+1
        lda (ptr1),y
        lsr
        lsr
        lsr
        and #15                 ; dots 3..6, ignoring the source palette
        tax
        lda doubled,x
        lsr                     ; discard the first half of dot 3
        and ptr4
        beq :+
        ora tmp3
:       tax
        tya
        asl                     ; keep the ninth output index bit in carry
        tay
        lda ptr4+1
        sta (ptr2),y
        sta (ptr3),y
        iny
        txa
        sta (ptr2),y
        sta (ptr3),y
        iny
        bne :+
        ; The output crossed a page at input column 128. Even when
        ; width=128, the next pair of rows requires the adjusted base.
        inc ptr2+1
        inc ptr3+1
        sec
:       tya
        ror                     ; restore the next input index
        tay
        cpy tmp1
        bne pixel
        dec tmp2
        beq done
        ; A = width. The high bit of the stride was handled above.
        asl
        clc
        adc ptr3
        sta ptr2
        lda ptr3+1
        adc #0
        sta ptr2+1
        lda tmp1
        clc
        adc ptr1
        sta ptr1
        bcc :+
        inc ptr1+1
:       jmp row
done:
        rts
