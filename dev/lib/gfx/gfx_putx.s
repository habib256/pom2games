; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.include "gfx_put_number.inc"
.export _gfx_putx
.import gfx_hex_to_ptr1
.importzp tmp1, tmp2, ptr1
.code
_gfx_putx:
        sta tmp1
        stx tmp2
        gfx_number_buffer ptr1, 5
        gfx_render_number gfx_hex_to_ptr1, 5
