; VERHILLE Arnaud — GPL-3.0. Opaque white 16x16 HUD cell, width 16/18.
; Init validates the full box; the native controller prepares the row table.
; A = ASCII digit or space. Main RAM/ZP, D=0. IRQ flags/banks unchanged.
; Reuses text parameters, destroys A/X/Y, ptr1..ptr4/tmp1..tmp4.
; Non-reentrant; the controller restores its field pointer after each cell.
.include "hgr_glyph_double.inc"
.export _hgr_hud_cell_run, _hgr_hud_cell_width
.import _hgr_rowlo, _hgr_rowhi, hgr_dbl_lo, hgr_dbl_hi
.importzp _hgr_g_col, _hgr_g_bit, _hgr_g_y, _hgr_g_glyph
.importzp ptr1, ptr2, ptr3, ptr4, tmp1, tmp2, tmp3, tmp4
.ifndef HGRC_HUD16_SHARED_FONT
HGRC_HUD16_SHARED_FONT = 0
.endif
.if HGRC_HUD16_SHARED_FONT
.import _hgr_font
font_base = _hgr_font
.else
; The numeric HUD needs only a space and ten digits. Put a blank glyph
; immediately before '0' so the same ASCII offset works for all digits.
.rodata
.macro bbglyph code, r0,r1,r2,r3,r4,r5,r6,r7
 .if code = $20 .or (code >= $30 .and code <= $39)
  .byte r0,r1,r2,r3,r4,r5,r6,r7
 .endif
.endmacro
digits:
.include "../font/bbfont_glyphs.inc"
.delmacro bbglyph
.assert (*-digits)=11*8, error, "Expected space and ten digits"
font_base = digits - ($2f-$20)*8
.endif
m0 = tmp2
m1 = tmp3
m2 = tmp4
keep0 = ptr3
row = ptr3+1
keep_tail = ptr4                ; columns 2/3; column 1 is always fully owned
.bss
_hgr_hud_cell_width: .res 1
shift: .res 1                   ; pen bit * 16
.code
; Each edge is written once per row: expand in place to avoid JSR/RTS
; overhead and return addresses on the hardware stack.
.macro STORE_EDGE mask
        sta tmp1
        lda (ptr1),y
        and mask
        ora tmp1
        sta (ptr1),y
        lda (ptr2),y
        and mask
        ora tmp1
        sta (ptr2),y
.endmacro
_hgr_hud_cell_run:
.if !HGRC_HUD16_SHARED_FONT
        cmp #$20
        bne :+
        lda #$2f                ; blank precedes digit zero in the small bank
:
.endif
        ; Shifting ASCII by three discards the $20 bias. Bit 5 was
        ; always one, so account for the incoming carry in the base.
        asl a
        asl a
        asl a
        adc #<(font_base-1)
        sta _hgr_g_glyph
        lda #>(font_base-1)
        adc #0
        sta _hgr_g_glyph+1
        lda #0
        sta keep_tail
        sta keep_tail+1
        ldx _hgr_g_bit
        lda lowbits,x
        sta keep0
        txa
        asl
        asl
        asl
        asl
        sta shift
        txa
        clc
        adc _hgr_hud_cell_width
        ldx #0
        ; End at bit 16..24 relative to column 0. Column 2 owns
        ; 1..7 bits unless column 3 is reached, then it owns all 7.
        cmp #22
        bcc :+
        sbc #7
        inx
:       tay
        lda lowbits-14,y
        eor #$7f
        sta keep_tail,x         ; a nonzero fourth mask implies four columns
        ldy #0
@rows:
        sty row
        lda (_hgr_g_glyph),y
        tax
        hgr_glyph_row_pair
        txa
        bne @expand
        ; A blank row still clears the opaque cell, including the gutter.
        sta m0
        sta m1
        sta m2
        beq @paint
@expand:
        hgr_expand_glyph_row shift, m0, m1, m2
@paint:
        ldy _hgr_g_col
        lda m0
        STORE_EDGE keep0
        iny
        lda m1
        and #$7f
        ; The second column lies wholly inside every 16/18-pixel cell.
        sta (ptr1),y
        sta (ptr2),y
        iny
        lda m2
        and #$7f
        STORE_EDGE keep_tail
        lda keep_tail+1
        beq @next
        iny
        asl m2                  ; only doubled bit 21 reaches column 3
        lda #0
        rol
        STORE_EDGE keep_tail+1
@next:
        ldy row
        iny
        cpy #8
        beq @done
        jmp @rows
@done:  rts
lowbits: .byte 0,1,3,7,15,31,63,127
