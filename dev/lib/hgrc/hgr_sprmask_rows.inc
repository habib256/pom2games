; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; The four archive members use the same setup and pointer advancement.
; The first row is ready at setup return. Each advance returns Z=0
; with the next row ready, or Z=1 when all rows have been consumed.
.importzp hgr_ms_width, ptr1, ptr2, ptr3, ptr4
.import hgr_ms_setup, hgr_ms_setup_under, hgr_ms_next_row, hgr_ms_next_under

; Byte operations preserve carry from ms_rowbase for the next-row helpers.
.macro blend_pixel_byte
        and (ptr3),y
        ora (ptr2),y
        sta (ptr1),y
.endmacro

.macro draw_byte
        lda (ptr1),y
        blend_pixel_byte
.endmacro

.macro save_byte
        lda (ptr1),y
        sta (ptr4),y
.endmacro

.macro restore_byte
        lda (ptr4),y
        sta (ptr1),y
.endmacro

.macro save_draw_byte
        save_byte
        blend_pixel_byte
.endmacro

; Generic rows walk backward from the clipped width. The two common fixed
; widths walk forward with unrolled copies. Both advance by the source stride.
.macro sprite_rows operation, advance, width
        .local row, column
row:
        .ifblank width
        ldy hgr_ms_width
        dey
column:
        operation
        dey
        bpl column
        .else
        ldy #0
        .repeat width, col
          .if col > 0
            iny
          .endif
          operation
        .endrepeat
        .endif
        jsr advance
        bne row
        rts
.endmacro

; Save+draw and restore use forward loops for widths two and four.
.macro sprite_specialized_rows operation, advance
        .local two, four
        lda hgr_ms_width
        eor #2                  ; preserve clear carry from ms_rowbase
        beq two
        eor #6                  ; original width XOR 4
        beq four
        sprite_rows operation, advance
two:    sprite_rows operation, advance, 2
four:   sprite_rows operation, advance, 4
.endmacro
