; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; XOR-only clients need neither SET/CLEAR nor the mode dispatcher.
.include "hgr_blit7_loop.inc"
.export _hgr_preshift_xor_run
.code
_hgr_preshift_xor_run:
        hgr_blit7_loop 1
