; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Byte-aligned sprites. Only the general entry needs mode dispatch.
.include "hgr_blit7_loop.inc"
.export _hgr_blit7_run
.import _hgr_preshift_xor_run
.importzp _hgr_b_mode

.code
_hgr_blit7_run:
        lda _hgr_b_mode
        cmp #2
        bne draw                ; unknown modes retain the CLEAR fallback
        jmp _hgr_preshift_xor_run
draw:   hgr_blit7_loop 0
