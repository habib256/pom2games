; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_puts8(unsigned x, byte y, string*), cc65 fastcall.
; A/X = string pointer, C stack = y, x low, x high.
; The GFX glyph adapter passes a two-byte string in ptr4. Keep that
; word intact through builders, glyph_addr and the entire string loop.
; Native white 8x8 text; retain lazy table builds even on rejected calls.
.include "hgr_text_origin.inc"
.export _hgr_puts8
.import _hgr_build_rows, _hgr_build_columns, _hgr_build_phases
.import _hgr_col7, _hgr_phase7, _hgr_font, _hgr_puts_run8, incsp3
.importzp sp, _hgr_g_y, _hgr_t_col, _hgr_t_bit, _hgr_t_n, _hgr_t_s, _hgr_t_font
.code
_hgr_puts8:
        hgr_text_origin 8, 273, low_x, done
        tax
        lda _hgr_col7+256,x
        ldy _hgr_phase7+256,x
        bcc pen                 ; CMP #18 left C=0
low_x:
        dey
        lda (sp),y
        tax
        lda _hgr_col7,x
        ldy _hgr_phase7,x
pen:
        sta _hgr_t_col
        sty _hgr_t_bit
        ; floor((273-x)/8)+1 = floor((281-x)/8), for every valid x.
        ; The difference is <=281, so the high byte has just one bit.
        ldy #1
        lda #<281
        sec
        sbc (sp),y
        tax
        iny
        lda #>281
        sbc (sp),y
        lsr a
        txa
        ror a
        lsr a
        lsr a
        sta _hgr_t_n
        lda #<_hgr_font
        sta _hgr_t_font
        lda #>_hgr_font
        sta _hgr_t_font+1
        jsr _hgr_puts_run8
done:
        jmp incsp3
