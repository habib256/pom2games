; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; dhgr_fill_rect(x,y,width,height,color): A=color; stack=height,width,y,x.
; Clip in 140x192 colour pixels before expanding to inclusive bit endpoints.
.export _dhgr_fill_rect
.import _dhgr_prepare_pattern, _dhgr_span_x, _dhgr_span_end, _dhgr_span_asm, addysp
.importzp sp, tmp1
.code
_dhgr_fill_rect:
        tax
        ldy #3
        lda (sp),y
        cmp #140
        bcc valid
reject: ldy #4
        jmp addysp
valid:  txa
        jsr _dhgr_prepare_pattern   ; any valid x updates the pattern
        ldy #2
        lda #192
        sec
        sbc (sp),y
        bcc reject
        ldy #0
        cmp (sp),y
        bcc :+
        lda (sp),y
:       tax                         ; clipped height
        beq reject
        iny
        lda (sp),y
        beq reject
        ldy #3
        clc
        adc (sp),y
        bcs clip
        cmp #140
        bcc end_ready
clip:   lda #139
end_ready:
        sbc #0                      ; subtract one only for an unclipped end
        jsr expand
        sta _dhgr_span_end+1
        lda tmp1
        ora #3                      ; include the whole four-bit pixel
        sta _dhgr_span_end
        lda (sp),y
        jsr expand
        sta _dhgr_span_x+1
        lda tmp1
        sta _dhgr_span_x
        dey
        lda (sp),y                  ; A = first row, X = clipped height
        ldy #4
        jsr addysp
        jmp _dhgr_span_asm

; A = colour pixel. Return bit offset in A:tmp1 without disturbing X or Y.
expand:
        asl
        sta tmp1
        lda #0
        rol
        asl tmp1
        rol
        rts
