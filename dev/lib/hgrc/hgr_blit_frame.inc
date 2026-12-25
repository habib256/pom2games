; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.include "hgr_prepare.inc"

; Both cc65 blitters take src,h,w,y,x at stack offsets 0,2,3,4,5.
; Reject empty or invisible rows before horizontal setup. Leave Y at 4.
.macro hgr_blit_dimensions width, reject
        ldy #3
        lda (sp),y
        beq reject
        sta width
        dey
        lda (sp),y
        beq reject
        sta _hgr_b_h
        ldy #4
        lda (sp),y
        cmp #192
        bcs reject
        sta _hgr_b_y
.endmacro

; Clip the saved height, then fetch the pointer. Preserve X.
.macro hgr_blit_prepare_rows
        lda #192
        sec
        sbc _hgr_b_y
        cmp _hgr_b_h
        bcs :+
        sta _hgr_b_h
:       ldy #1
        lda (sp),y
        sta _hgr_b_src+1
        dey
        lda (sp),y
        sta _hgr_b_src
.endmacro
