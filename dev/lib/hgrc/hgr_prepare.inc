; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Check the lazy tables as a group. Each builder sets its flag to 1.
; A folded x/7 bank aliases all three x flags. Only import the tables
; needed by this caller so independent builds keep their small footprint.
; Optional save_x names scratch for a live X register. This variant also
; preserves a clear input carry on both the warm and cold paths.
.macro hgr_prepare_tables extra_ready, extra_builder, save_x
        .local ready
        .import hgr_rows_ready, hgr_columns_ready
        lda hgr_rows_ready
        and hgr_columns_ready
.ifnblank extra_ready
        .import extra_ready
        and extra_ready
.endif
        bne ready
.ifnblank save_x
        stx save_x
.endif
        jsr _hgr_build_rows
        jsr _hgr_build_columns
.ifnblank extra_builder
        jsr extra_builder
.endif
.ifnblank save_x
        ldx save_x
        clc
.endif
ready:
.endmacro
