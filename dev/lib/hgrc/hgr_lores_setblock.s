; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; LORES point: x,y on the C stack, colour in A. Preserve the other nibble.
.include "hgr_lores_point.inc"
.export _hgr_lores_setblock
.import _hgr_lo_ready, hgr_lores_build_cold, _hgr_lo_rowlo, _hgr_lo_rowhi, incsp2
.importzp sp, ptr1, tmp2, tmp3
.code
_hgr_lores_setblock:
        sta tmp2
        ldy #0
        lda (sp),y
        cmp #48
        bcs done
        sta tmp3                ; y survives the lazy table builder
        iny
        lda (sp),y
        lores_point_address tmp3, done
        bcs odd
        lda (ptr1),y
        eor tmp2                ; replace only the low four bits
        and #$f0
        bcc merge               ; still the even block
odd:    lda tmp2
        asl a
        asl a
        asl a
        asl a
        sta tmp2
        lda (ptr1),y
        and #$0f
merge:  eor tmp2                ; odd path has disjoint nibbles
        sta (ptr1),y
done:   jmp incsp2
