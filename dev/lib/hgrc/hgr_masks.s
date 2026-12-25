; VERHILLE Arnaud — GPL-3.0. Optional HGR table, main RAM/ZP.
; Empty with HGRC_X7_FOLDED: hgr_columns.s then builds this table too.
.include "hgr_x7_table.inc"
.if !HGRC_X7_FOLDED
; No inputs. Clobbers A/Y only; not reentrant.
        hgr_x7_begin _hgr_build_masks, _hgr_mask7
        ldy #70
@group:
        lda #$40
@pixel:
        hgr_x7_store_quarters _hgr_mask7
        lsr a
        bne @pixel
        cpy #0
        bne @group
        inc ready
        rts
.export hgr_masks_ready := ready
.endif
