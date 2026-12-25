; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Internal validation shared by the two public preshifted-sprite entries.
; Inputs: hgr_xs_spr = descriptor, X = C-stack offset of y then x; rows already built.
; Outputs: hgr_xs_x/y when valid; C=0 valid, C=1 rejected.
; Clobbers A/Y and flags; preserves _hgr_b_mode.
; Does not initialize columns/phases or call a worker on rejected input.
.export _hgr_xs_validate
.importzp sp, _hgr_xs_spr, _hgr_xs_x, _hgr_xs_y
.code
_hgr_xs_validate:
        ldy #2
        lda (_hgr_xs_spr),y     ; stride (descriptor ABI: bits pointer, stride, h)
        beq outside
        iny
        lda (_hgr_xs_spr),y
        beq outside
        txa                     ; reject empty descriptors before copying x/y
        tay
        lda (sp),y
        cmp #192
        bcs outside
        sta _hgr_xs_y
        iny
        lda (sp),y
        sta _hgr_xs_x
        iny
        lda (sp),y
        sta _hgr_xs_x+1
        beq inside              ; CMP #192 left C=0
        cmp #1
        bne outside
        lda _hgr_xs_x
        cmp #24                 ; valid iff x < 280
inside:
        rts
outside:
        sec
        rts
