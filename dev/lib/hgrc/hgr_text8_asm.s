; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_text8_asm.s — Apple II HGR kernel; linked independently from hgrc.lib.
; _hgr_blit_glyph8: D=0; destroys A/X/Y, ptr1 and tmp1/tmp2.
; Glyph arguments, other scratch, banks and IRQ mask are preserved.
; The string entry also advances its private text/glyph parameter blocks.
.include "hgr_text_run.inc"
.export _hgr_blit_glyph8, _hgr_puts_run8
.import _hgr_rowhi, _hgr_rowlo
.import glyph_addr
.importzp _hgr_g_col, _hgr_g_glyph, _hgr_g_bit, _hgr_g_y, _hgr_t_bit, _hgr_t_col, _hgr_t_font, _hgr_t_n, _hgr_t_s
.importzp ptr1, tmp1, tmp2
curmask = tmp2

.segment "CODE"
_hgr_blit_glyph8:
; X walks physical scanlines and Y walks the eight source rows. Save Y
; only for nonempty rows that borrow it for the pointer and shift count.
        ldx _hgr_g_y
        ldy #0
@rowloop:
        lda (_hgr_g_glyph),y
        beq @next
        sty tmp1
        ; Y builds the destination pointer without disturbing the glyph A.
        ldy _hgr_rowlo,x
        sty ptr1
        ldy _hgr_rowhi,x
        sty ptr1+1
        ; Shift the low byte in A (2 cycles), rather than ZP (5 cycles).
        ; curmask still receives carries for the high byte of the span.
        ldy #0
        sty curmask           ; high byte
        ldy _hgr_g_bit
        ; Shift one extra place so the upper byte starts at pixel 7.
        ; The final LSR restores bits 0..6 and clears the palette bit.
@shift: asl a
        rol curmask
        dey
        bpl @shift
        ldy _hgr_g_col
        lsr a
        beq @right
        ora (ptr1),y
        sta (ptr1),y
@right: lda curmask
        ; An 8-bit row shifted by at most six occupies at most 14 bits:
        ; these upper seven bits cannot contain the palette bit.
        beq @restore          ; also keeps column 40 untouched (bit = 0 there)
        iny
        ora (ptr1),y
        sta (ptr1),y
@restore:
        ldy tmp1
@next:  inx
        iny
        cpy #8
        bne @rowloop
        rts

; --- _hgr_puts_run8 : native 8x8 string render (8px pitch) ------------------
; Same param block as _hgr_puts_run (hgr_t_col/bit/n/s/font); draws each glyph
; with hgr_blit_glyph8 and steps the pen 8px (= 1 byte column + 1 bit).
.macro advance_pen_8
        ; pen += 8px: one column and one bit, with a second column
        ; when bit 6 wraps to 0. No duplicated column arithmetic.
        inc _hgr_t_col
        inc _hgr_t_bit
        lda _hgr_t_bit
        cmp #7
        bcc :+
        lda #0
        sta _hgr_t_bit
        inc _hgr_t_col
:
.endmacro

_hgr_puts_run8:
        hgr_text_run _hgr_blit_glyph8, advance_pen_8
