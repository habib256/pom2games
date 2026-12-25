; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Render up to _hgr_t_n characters from the NUL-terminated string.
; Each renderer supplies its glyph routine and its inline pen advance.
.macro hgr_text_run blit, advance_pen
        lda _hgr_t_n
        beq @done
@loop:
        ldy #0
        lda (_hgr_t_s),y
        beq @done
        sec
        sbc #$20
        cmp #96                 ; unsigned: control or high byte -> space
        bcc @okc
        lda #0
@okc:
        jsr glyph_addr
        lda _hgr_t_col
        sta _hgr_g_col
        lda _hgr_t_bit
        sta _hgr_g_bit
        jsr blit
        advance_pen
        inc _hgr_t_s           ; ++s
        bne @sok
        inc _hgr_t_s+1
@sok:
        dec _hgr_t_n
        bne @loop
@done:  rts
.endmacro
