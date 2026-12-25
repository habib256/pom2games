; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.include "gfx_put_number.inc"
.export _gfx_puti
.import _hgr_utoa
.importzp _hgr_u_lo, _hgr_u_hi, _hgr_u_ptr
.code
_gfx_puti:
        sta _hgr_u_lo
        stx _hgr_u_hi
        gfx_number_buffer _hgr_u_ptr, 7
        txa
        bpl convert
        lda #'-'
        ldy #0
        sta (_hgr_u_ptr),y
        inc _hgr_u_ptr
        bne :+
        inc _hgr_u_ptr+1
:       lda #0                  ; magnitude, including -32768
        sec
        sbc _hgr_u_lo
        sta _hgr_u_lo
        lda #0
        sbc _hgr_u_hi
        sta _hgr_u_hi
convert:
        gfx_render_number _hgr_utoa, 7
