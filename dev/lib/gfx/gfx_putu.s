; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.include "gfx_put_number.inc"
.export _gfx_putu
.import _hgr_utoa
.importzp _hgr_u_lo, _hgr_u_hi, _hgr_u_ptr
.code
_gfx_putu:
        sta _hgr_u_lo
        stx _hgr_u_hi
        gfx_number_buffer _hgr_u_ptr, 6
        gfx_render_number _hgr_utoa, 6
