; VERHILLE Arnaud — GPL-3.0. DHGR 560x192 readback; off-screen reads 0.
.export _dhgr_getpixel
.import dhgr_locate
.importzp sp, ptr1, tmp2, aux_read
.code
; unsigned char dhgr_getpixel(unsigned x, unsigned char y)
_dhgr_getpixel:
        ldy #1
        jsr dhgr_locate
        beq @done
        bcs @main
        php
        sei
        jsr aux_read
        plp
        jmp @read
@main:  lda (ptr1),y
@read:  and tmp2
        beq @done
        lda #1
@done:  ldx #0
        ; Two increments preserve the byte result in A and its zero high byte.
        inc sp
        bne :+
        inc sp+1
:       inc sp
        bne :+
        inc sp+1
:       rts
