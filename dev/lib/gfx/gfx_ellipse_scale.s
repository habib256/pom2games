; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; A = coefficient magnitude (0..64), tmp3 bit 6 = sign, ptr1 = radius (0..32767).
; AX = sign(c)*floor(radius*abs(c)/64). Preserves ptr2 and tmp4.
; Six low-to-high bits implement acc=(acc+bit*radius)>>1.
.export gfx_ellipse_magnitude
.importzp ptr1, tmp1, tmp2, tmp3
.code
gfx_ellipse_magnitude:         ; Z from the coefficient load
        beq zero
        cmp #64
        beq whole
        sta tmp2
        ldy #6
        lda #0
        ldx ptr1+1
        bne wide
        ; For 8-bit radii, ROR folds the ninth sum bit back into A.
        ; When the coefficient bit was zero LSR already cleared carry.
small:
        lsr tmp2
        bcc :+
        clc
        adc ptr1
:       ror
        dey
        bne small
        beq sign
wide:
        sta tmp1
multiply:
        lsr tmp2
        bcc halve
        tax
        lda tmp1
        clc
        adc ptr1
        sta tmp1
        txa
        adc ptr1+1
halve:
        lsr
        ror tmp1
        dey
        bne multiply
        tax
        lda tmp1
        jmp sign
whole:
        lda ptr1
        ldx ptr1+1
sign:
        bit tmp3
        bvc done
        ; Complement AX and add one; carry propagates without saving X.
        eor #$ff
        clc
        adc #1
        tay
        txa
        eor #$ff
        adc #0
        tax
        tya
done:   rts
zero:   tax
        rts
