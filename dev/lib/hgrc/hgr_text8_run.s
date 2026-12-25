; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Keep string traversal and font lookup out of single-glyph clients.
.include "hgr_text_run.inc"
.export _hgr_puts_run8
.import _hgr_blit_glyph8, hgr_char_addr
.importzp _hgr_g_col, _hgr_g_bit, _hgr_t_bit, _hgr_t_col, _hgr_t_n, _hgr_t_s

.code
; --- _hgr_puts_run8 : native 8x8 string render (8px pitch) ------------------
; Same param block as _hgr_puts_run (hgr_t_col/bit/n/s/font); draws each glyph
; with hgr_blit_glyph8 and steps the pen 8px (= 1 byte column + 1 bit).
.macro advance_pen_8
        ; pen += 8px: one column and one bit, with a second column
        ; when bit 6 wraps to 0. No duplicated column arithmetic.
        inc _hgr_t_col
        ldx _hgr_t_bit
        inx
        cpx #7
        bcc :+
        ldx #0
        inc _hgr_t_col
:       stx _hgr_t_bit
.endmacro

_hgr_puts_run8:
        hgr_text_run _hgr_blit_glyph8, advance_pen_8
