; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; For a visible x, fetch the byte column and the bit phase (x / 7, x % 7).
.macro hgr_sprite_column_phase pixel_x, column, phase
        .import hgr_columns_ready, hgr_phases_ready
        .local ready, high, store
        lda hgr_columns_ready
        and hgr_phases_ready
        bne ready
        jsr _hgr_build_columns
        jsr _hgr_build_phases
ready:
        ldx pixel_x
        lda pixel_x+1
        bne high
        lda _hgr_col7,x
        ldy _hgr_phase7,x
        bpl store               ; phase is 0..6
high:
        lda _hgr_col7+256,x
        ldy _hgr_phase7+256,x
store:
        sta column
        sty phase
.endmacro
