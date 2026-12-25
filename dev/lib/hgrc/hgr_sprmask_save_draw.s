; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.include "hgr_sprmask_rows.inc"
.export _hgr_msu_run
.code
_hgr_msu_run:
        jsr hgr_ms_setup
        sprite_specialized_rows save_draw_byte, hgr_ms_next_row
