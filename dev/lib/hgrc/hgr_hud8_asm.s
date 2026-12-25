; VERHILLE Arnaud — GPL-3.0. Opaque white 8x8 numeric HUD cell.
; Init validates geometry. A=ASCII digit/space, main RAM/ZP, D=0.
; Shared text arguments, no extra ZP. Destroys A/X/Y, ptr1/tmp1..tmp4.
; Non-reentrant; preserves ptr3, the controller's live field pointer.
.export _hgr_hud8_cell_run
.import hgr_hud8_digitlo, hgr_hud8_digithi, hgr_fixed_rowlo, hgr_fixed_rowhi, _hgr_base
.importzp _hgr_g_col, _hgr_g_bit, _hgr_g_y, _hgr_g_glyph
.importzp ptr1, tmp1, tmp2, tmp3, tmp4
keep0 = tmp2
keep1 = tmp3
base = tmp4
.code
_hgr_hud8_cell_run:
        ; Space maps to index 0, '0'..'9' to indices 1..10.
        ; CMP supplies the extra one for digits. Bias the table by -'0'.
        cmp #'0'
        bcs digit
        lda #'0'
digit:  ldx _hgr_g_bit
        adc phase_start,x
        tay
        lda hgr_hud8_digitlo,y
        sta _hgr_g_glyph
        lda hgr_hud8_digithi,y
        sta _hgr_g_glyph+1
        lda lowbits,x
        sta keep0
        lda lowbits+1,x
        eor #$7f
        sta keep1
        lda _hgr_base
        bne selected_base
        lda #$20
selected_base:
        sta base
        ldx _hgr_g_y            ; physical scanline
        ldy #0                  ; byte offset in the pre-shifted glyph
@rows:
        sty tmp1
        lda hgr_fixed_rowlo,x
        sec                     ; (rowlo+col+1) - (source_offset+1)
        adc _hgr_g_col           ; clipped rowlo+col <= $F7: C=0
        sbc tmp1
        sta ptr1
        lda hgr_fixed_rowhi,x
        ora base
        sbc #0
        sta ptr1+1
        lda (ptr1),y
        and keep0
        ora (_hgr_g_glyph),y
        sta (ptr1),y
        iny
        lda (ptr1),y
        and keep1
        ora (_hgr_g_glyph),y
        sta (ptr1),y
        iny
        inx
        cpy #16
        bne @rows
        rts
lowbits: .byte 0,1,3,7,15,31,63,127
phase_start:
.repeat 7, phase
        .byte <(11*phase-'0')
.endrepeat
