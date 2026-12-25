; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.include "hgr_sprmask_rows.inc"
.export _hgr_ms_run
.code
_hgr_ms_run:
        jsr hgr_ms_setup
        sprite_rows draw_byte, hgr_ms_next_row
