; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.include "hgr_sprmask_rows.inc"
.export _hgr_ms_save_run
.code
_hgr_ms_save_run:
        jsr hgr_ms_setup_under
        sprite_rows save_byte, hgr_ms_next_under
