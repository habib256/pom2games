; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; A=row, C stack=column, character. One transparent 8x8 glyph.
.export _gfx_cell_glyph
.import _hgr_build_rows, _hgr_font, _hgr_blit_glyph8, hgr_char_addr, addysp
.importzp sp, _hgr_g_col, _hgr_g_bit, _hgr_g_y, _hgr_t_font
.code
_gfx_cell_glyph:
        asl a
        asl a
        asl a                   ; byte y = row * 8, including wrap
        cmp #185
        bcs done
        sta _hgr_g_y
        ldy #0
        lda (sp),y
        cmp #35                 ; full-width column * 8 must fit
        bcs done
        ; 8*column = 7*(column + column/7) + column%7.
        ; At most four increments, no pixel lookup tables.
        tax
        dex
        sec
split:  inx
        sbc #7
        bcs split
        adc #7                  ; restore remainder, C=0
        stx _hgr_g_col
        sta _hgr_g_bit
        iny
        lda (sp),y
        beq done                ; empty string
        ldx #<_hgr_font
        stx _hgr_t_font
        ldx #>_hgr_font
        stx _hgr_t_font+1
        jsr hgr_char_addr
        jsr _hgr_build_rows     ; preserves the glyph parameters
        jsr _hgr_blit_glyph8
done:   ldy #2
        jmp addysp
