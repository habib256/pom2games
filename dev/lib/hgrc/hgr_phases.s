; VERHILLE Arnaud — GPL-3.0. Optional HGR table, main RAM/ZP.
; Empty with HGRC_X7_FOLDED: hgr_columns.s then builds this table too.
.include "hgr_x7_table.inc"
.if !HGRC_X7_FOLDED
; No inputs. Clobbers A/Y only; not reentrant.
        hgr_x7_begin _hgr_build_phases, _hgr_phase7
        ldy #70
        sec
@group:
        lda #6
@pixel:
        hgr_x7_store_quarters _hgr_phase7
        sbc #1
        bpl @pixel
        cpy #0
        bne @group
        inc ready
        rts
.export hgr_phases_ready := ready
.endif
