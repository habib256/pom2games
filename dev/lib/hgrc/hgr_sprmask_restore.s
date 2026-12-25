; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.include "hgr_sprmask_rows.inc"
.export _hgr_ms_restore_run
.code
_hgr_ms_restore_run:
        jsr hgr_ms_setup_under
        sprite_specialized_rows restore_byte, hgr_ms_next_under
