; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.export _gfx_cell_glyph
.import _hgr_puts8
.importzp sp, ptr4
.code
; A=row, C stack=column, character. Use one extra slot for y. The HGR
; text path leaves ptr4 untouched throughout table setup and rendering,
; so the temporary NUL-terminated string fits in this cc65 scratch word.
_gfx_cell_glyph:
        asl a
        asl a
        asl a                   ; byte y = row * 8, including wrap
        tax
        lda sp
        bne :+
        dec sp+1
:       dec sp
        ldy #0
        txa
        sta (sp),y
        sty ptr4+1
        ldy #2
        lda (sp),y
        sta ptr4
        dey
        lda (sp),y
        tax
        asl a
        asl a
        asl a
        sta (sp),y
        txa
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a                   ; full 16-bit x = column * 8
        iny
        sta (sp),y
        lda #<ptr4
        ldx #0
        jmp _hgr_puts8          ; consumes all three argument bytes
