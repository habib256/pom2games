; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.include "dhgr_transfer_row.inc"
.export _dhgr_sprite
.import incsp7, _dhgr_cellbyte, _dhgr_cellphase, dhgr_rowlo, dhgr_rowhi
.import _dhgr_addr, _dhgr_aux, _dhgr_base, _dhgr_buffer, _dhgr_sprite_mask, _dhgr_count
.import _dhgr_sprite_asm
.importzp sp, ptr1, ptr2, tmp1, tmp2, tmp3, tmp4
.code
; fastcall AX=mask; caller frame: data low/high, stride, height, width, y, x.
; Keep the mask in scratch until acceptance. Once published, both source
; pointers survive the row kernel. The last caller slot holds the column.
_dhgr_sprite:
        sta ptr2
        stx ptr2+1
        ldy #6
        lda (sp),y
        cmp #140
        bcs @reject
        tax
        dey
        lda (sp),y
        cmp #192
        bcs @reject
        dey
        lda (sp),y
        beq @reject
        dey
        lda (sp),y
        beq @reject
        lda _dhgr_cellphase,x
        sta tmp1
        lda _dhgr_cellbyte,x
        sta tmp2
        iny
        lda (sp),y
        cmp #140
        bcc @narrow
        sbc #140
        tax
        lda #80
        bne @base
@narrow:
        tax
        lda #0
@base: clc
        adc _dhgr_cellbyte,x
        sta tmp3
        lda _dhgr_cellphase,x
        clc
        adc tmp1
        beq @extent
        cmp #8
        lda tmp3
        adc #1                  ; one extra byte, or two when phase sum > 7
        sta tmp3
@extent:
        ldy #2
        lda tmp3
        cmp (sp),y
        bcc @valid
        beq @valid
@reject: jmp incsp7
@valid:
        lda #80
        sec
        sbc tmp2
        cmp tmp3
        bcc @count
        lda tmp3
@count: sta _dhgr_count
        lda tmp2
        lsr
        ldy #6
        sta (sp),y
        dhgr_select_byte_bank
        ; Bank offsets use the original height, before bottom clipping.
        ldx tmp1
        beq @zero_offset
        ldy #2
        lda (sp),y
        sta tmp4
        iny
        lda (sp),y
        sta tmp3
        lda #0
        ldy #8
        lsr tmp3
@multiply:
        bcc @no_add
        clc
        adc tmp4
@no_add:
        ror a
        ror tmp3
        dey
        bne @multiply
        sta ptr1+1
        sta tmp4
        lda tmp3
        dex
        beq @apply_offset
        ; Accumulate phase * bank with its low byte in A.
@phase:
        clc
        adc tmp3
        tay
        lda ptr1+1
        adc tmp4
        sta ptr1+1
        tya
        dex
        bne @phase
        beq @apply_offset
@zero_offset:
        stx ptr1+1
        txa
@apply_offset:
        sta ptr1
        clc
        adc ptr2
        sta _dhgr_sprite_mask
        lda ptr1+1
        adc ptr2+1
        sta _dhgr_sprite_mask+1
        ldy #0
        lda (sp),y
        clc
        adc ptr1
        sta _dhgr_buffer
        iny
        lda (sp),y
        adc ptr1+1
        sta _dhgr_buffer+1
        ldy #5
        lda (sp),y
        tax
        sta tmp4
        lda #192
        sec
        sbc tmp4
        ldy #3
        cmp (sp),y
        bcs @row
        sta (sp),y
@row:
        ldy #6
        lda (sp),y
        dhgr_set_row_address
        jsr _dhgr_sprite_asm
        dhgr_next_transfer_row 3, 5, @done
        ldy #2
        lda (sp),y
        tay
        adc _dhgr_sprite_mask
        sta _dhgr_sprite_mask
        bcc :+
        inc _dhgr_sprite_mask+1
        clc
:       tya
        adc _dhgr_buffer
        sta _dhgr_buffer
        bcc @row
        inc _dhgr_buffer+1
        jmp @row
@done:  jmp incsp7
