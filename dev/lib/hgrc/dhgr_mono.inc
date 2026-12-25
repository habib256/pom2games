; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Set the four monochrome bytes before clipping, including rejected calls.
.macro dhgr_mono_pattern
        .import _dhgr_pattern
        tay                     ; Y is dead at all three entries
        beq :+
        lda #$7f
:       sta _dhgr_pattern
        sta _dhgr_pattern+1
        sta _dhgr_pattern+2
        sta _dhgr_pattern+3
.endmacro

; Y points at the high byte of an x coordinate on the C stack.
; Return a visible coordinate in X:A with Y on the low byte.
.macro dhgr_axis_x reject
        .importzp sp
        lda (sp),y
        tax
        dey
        lda (sp),y
        cpx #2
        bcc :+
        bne reject
        cmp #48
        bcs reject
:
.endmacro

; A is dead on rejection. Release the input without saving it on the stack.
.macro dhgr_axis_reject size
        clc
        lda sp
        adc #size
        sta sp
        bcc :+
        inc sp+1
:       rts
.endmacro
