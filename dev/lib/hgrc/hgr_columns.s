; VERHILLE Arnaud — GPL-3.0. Optional HGR table, main RAM/ZP.
; HGRC_X7_FOLDED=1 builds all three tables together (841 B of BSS).
; Independent builders let clients omit any unused tables.
.include "hgr_x7_table.inc"
.if HGRC_X7_FOLDED
; Both halves share the same phases and masks. Their columns differ by 20.
; No inputs. Clobbers A/X/Y and tmp1 only.
.export _hgr_build_masks, _hgr_build_phases
.export _hgr_mask7, _hgr_phase7
.importzp tmp1
_hgr_build_masks  := _hgr_build_columns
_hgr_build_phases := _hgr_build_columns
        hgr_x7_begin _hgr_build_columns, _hgr_col7
        lda #19
        sta tmp1
        ldy #140
        clc
@group:
        ldx #6
@pixel:
        dey
        lda tmp1
        sta _hgr_col7,y
        adc #20                 ; 0..19 + 20 leaves C clear for the next pixel
        sta _hgr_col7+140,y
        lda bits,x
        sta _hgr_mask7,y
        sta _hgr_mask7+140,y
        txa
        sta _hgr_phase7,y
        sta _hgr_phase7+140,y
        dex
        bpl @pixel
        dec tmp1
        bpl @group
        inc ready
        rts
bits:   .byte 1,2,4,8,16,32,64
.bss
_hgr_mask7:  .res 280
_hgr_phase7: .res 280
.export hgr_masks_ready := ready
.export hgr_phases_ready := ready
.else
; No inputs. Clobbers A/X/Y only.
        hgr_x7_begin _hgr_build_columns, _hgr_col7
        lda #19
        ldy #140
        sec
@group:
        ldx #7
@pixel:
        dey
        sta _hgr_col7,y
        adc #19                 ; C=1 on entry and after both subtractions
        sta _hgr_col7+140,y
        sbc #19                 ; C=0: subtract 20, restore column with C=1
        dex
        bne @pixel
        sbc #1
        bcs @group
        inc ready
        rts
.endif
.export hgr_columns_ready := ready
