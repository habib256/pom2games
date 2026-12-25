; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.include "apple2.inc"
.importzp ptr1,ptr2,ptr3,tmp2,tmp3,tmp4,aux_read
.import _dhgr_sprite_mask,dhgr_block_setup
.export _dhgr_sprite_asm
.code
; Partial bytes: dst=(dst & (mask|$80)) | (data & (~mask & $7F)).
; A fully opaque byte stores data&$7F without reading its old palette bit.
; All shared parameters stay intact; A/X/Y, ptr1..ptr3/tmp2..tmp4 are scratch.
; IRQ I is preserved and masked for the row. Count zero means 256; raw bank
; values >=2 keep the historical auxiliary-only, fixed-screen-address path.
.macro MASKED_BYTE bank
        .local next,write
        lda (ptr3),y
        ora #$80
        sta tmp3                ; keep mask, preserving the palette bit
        eor #$FF                ; write mask is exactly (~raw)&$7F
        beq next
        cmp #$7F                ; AND preserves C, set only for opaque bytes
        and (ptr2),y
        bcs write
        sta tmp4
.if bank
        jsr aux_read
.else
        lda (ptr1),y
.endif
        and tmp3
        ora tmp4
write:
.if bank
        sta RAMWRTON
.endif
        sta (ptr1),y
.if bank
        sta RAMWRTOFF
.endif
next:
.endmacro
_dhgr_sprite_asm:
        php
        sei
        jsr dhgr_block_setup
        stx tmp2
        tax
        lda _dhgr_sprite_mask
        sta ptr3
        lda _dhgr_sprite_mask+1
        sta ptr3+1
; Y indexes the buffer and optional mask, wrapping after byte 256.
; Screen = ptr1 + Y. After an auxiliary byte, cancel the index increment
; on the screen only. After main it advances both addresses together.
        txa
        bne aux
        inx
        bne main
aux:
        MASKED_BYTE 1
        iny
        cpy tmp2
        beq done
        lda ptr1
        bne :+
        dec ptr1+1
:       dec ptr1
        cpx #1                  ; raw bank values >=2 historically stay auxiliary
        bne aux
main:
        MASKED_BYTE 0
        iny
        cpy tmp2
        bne aux
done:
        plp
        rts
