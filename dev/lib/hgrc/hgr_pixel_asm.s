; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_pixel_asm.s — single white pixel set/clear: x 0..279, y 0..191, others
; ignored. col7/mask7 LUTs + the scanline table, NO per-pixel division; the
; three lazy tables are built on first use (their guards return at once).
.include "hgr_prepare.inc"
.export hgr_pixarg, hgr_pixsetup
.exportzp _hgr_p_x
.import _hgr_col7, _hgr_mask7, _hgr_rowhi, _hgr_rowlo
.import _hgr_build_rows, _hgr_build_columns, _hgr_build_masks
.importzp sp, ptr1, tmp2
py = tmp2                      ; never overwritten by the table builders

.segment "ZEROPAGE"
_hgr_p_x:     .res 2        ; pixel x (0..279)

.segment "CODE"
; Enter with A=y<192 and C=0, x on the C stack.
; Return C=1 off-screen, otherwise Y=col, A=mask, ptr1=scanline.
; Keep x low in X. Only a cold call needs to save and reload it.
hgr_pixarg:
        sta py
        ldy #0
        lda (sp),y
        tax
        iny
        lda (sp),y
        sta _hgr_p_x+1
        beq @in                 ; C=0 from the public y check
        cmp #1
        bne pixel_return        ; C=1
        cpx #24
        bcs pixel_return
@in:    hgr_prepare_tables hgr_masks_ready, _hgr_build_masks, _hgr_p_x
        ldy py
; Y=scanline, X=low byte of x. Also used by the native entries.
hgr_pixsetup:
        lda _hgr_rowlo,y
        sta ptr1
        lda _hgr_rowhi,y
        sta ptr1+1
        ; Resolve the row first so Y can hold the final column directly.
        lda _hgr_p_x+1      ; x high byte
        bne @hi
        ldy _hgr_col7,x
        lda _hgr_mask7,x
        rts
@hi:
        ldy _hgr_col7+256,x
        lda _hgr_mask7+256,x
pixel_return:
        rts
