; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_blit_x2(x,y,mono,w,h,color,mode): A=mode, C stack=color,h,w,monoLo,
; monoHi,y,xLo,xHi. Reject before reserving anything; source area <= 64 bytes.
; The doubled 256-byte buffer remains private to this optional archive member.
.export _hgr_blit_x2
.import _hgr_inflate_x2, _hgr_blit7, decsp4
.importzp sp, tmp1, tmp2, tmp3, _hgr_b_mode, _hgr_b_w, _hgr_b_h
BUFFER_BYTES = 256
MAX_SOURCE = BUFFER_BYTES / 4
.assert MAX_SOURCE = 64, error, "bounded product requires the 256-byte x2 buffer"
.bss
buffer: .res BUFFER_BYTES
.code
_hgr_blit_x2:
        sta tmp3                ; mode, only needed once validation succeeds
        ldy #1
        lda (sp),y
        beq rejected
        cmp #MAX_SOURCE+1
        bcs rejected
        sta tmp2                ; shifting height
        iny
        lda (sp),y
        beq rejected
        cmp #MAX_SOURCE+1
        bcs rejected
        sta tmp1                ; shifting width
        ldy #5
        lda (sp),y
        cmp #192
        bcs rejected
        ldy #7
        lda (sp),y
        lsr
        bne rejected             ; x high >= 2
        bcc coordinates_ready    ; x high = 0
        dey
        lda (sp),y
        cmp #24
        bcs rejected
coordinates_ready:
        lda #0
product:
        lsr tmp2
        bcc shift
        clc
        adc tmp1
        cmp #MAX_SOURCE+1
        bcs rejected
shift:
        ldx tmp2
        beq accepted
        asl tmp1
        bpl product             ; a future contribution >=128 cannot fit 64
rejected:
        clc
        lda sp
        adc #8
        sta sp
        bcc :+
        inc sp+1
:       rts
accepted:
        ; The first five slots already form the exact inflate frame.
        ; Its kernel uses cc65 scratch but never touches the blit block.
        lda tmp3
        sta _hgr_b_mode
        ldy #1
        lda (sp),y
        asl
        sta _hgr_b_h
        iny
        lda (sp),y
        asl
        sta _hgr_b_w
        lda #<buffer
        ldx #>buffer
        jsr _hgr_inflate_x2

        ; Inflate popped five bytes, leaving y,xLo,xHi. Prepend four
        ; bytes for blit7 without increasing the original stack peak.
        jsr decsp4
        ldy #3
        lda _hgr_b_w
        sta (sp),y
        dey
        lda _hgr_b_h
        sta (sp),y
        dey
        lda #>buffer
        sta (sp),y
        dey
        lda #<buffer
        sta (sp),y
        lda _hgr_b_mode
        jmp _hgr_blit7
