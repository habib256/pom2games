; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; dhgr_vline(x,y0,y1,set): A=set; stack=y1,y0,xlo,xhi.
.export _dhgr_vline
.import _dhgr_fill_bits
.importzp sp, tmp1
.code
_dhgr_vline:
        tax                     ; preserve set while shaping the frame
        ldy #1
        lda (sp),y
        dey
        cmp (sp),y
        bcc forward
        sta tmp1
        lda (sp),y
        iny
        sta (sp),y              ; retain the smaller y in the y0 slot
        lda tmp1
        bcs ordered
forward:
        lda (sp),y
        iny
ordered:
        cmp #192
        bcc within
        lda #191
        clc
within:
        adc #1
        sec
        sbc (sp),y
        sta tmp1               ; modular byte height, as in C even offscreen
        lda sp
        sec
        sbc #2
        sta sp
        bcs room
        dec sp+1
room:
        ldy #0
        lda tmp1
        sta (sp),y
        iny
        lda #1
        sta (sp),y
        iny
        lda #0
        sta (sp),y
        txa                     ; y,xlo,xhi are already in slots 3..5
        jmp _dhgr_fill_bits
