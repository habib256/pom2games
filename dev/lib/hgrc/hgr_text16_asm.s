; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_text16_asm.s — Apple II HGR kernel; linked independently from hgrc.lib.
; Blitter destroys A/X/Y, ptr1..ptr4/tmp1..tmp4. Non-reentrant.
.include "hgr_glyph_double.inc"
.include "hgr_text_run.inc"
.export _hgr_blit_glyph, _hgr_puts_run
.import _hgr_rowhi, _hgr_rowlo, hgr_char_addr, hgr_dbl_lo, hgr_dbl_hi
.importzp _hgr_g_col, _hgr_g_glyph, _hgr_g_bit, _hgr_g_y, _hgr_t_bit, _hgr_t_col, _hgr_t_font, _hgr_t_n, _hgr_t_s, _hgr_z_ce, _hgr_z_co, _hgr_z_hi
.importzp ptr1, ptr2, ptr3, ptr4, tmp2, tmp3, tmp4
; The blitter makes no nested calls: phase and temporary masks can use
; cc65 scratch rather than additional private zero-page allocations.
gbc_bit = tmp2               ; pen bit (shift count 0..6) * 16
gbc_m0 = tmp3                ; shifted doubled mask, bits 0..6
rowcnt = tmp4

gbc_car0 = ptr3              ; carrier byte for cell at g_col + 0
gbc_car1 = ptr3+1            ; carrier byte for cell at g_col + 1
gbc_car2 = gbc_car0          ; the carriers repeat every two byte columns
gbc_car3 = gbc_car1
gbc_m1 = ptr4                ; bits 7..13 and carry
gbc_m2 = ptr4+1              ; bits 14..21

; Apply the colour carrier and overlay the same bits on both scanlines.
.macro overlay_glyph_pair carrier
        and carrier
        ora _hgr_z_hi
        tax
        ora (ptr1),y
        sta (ptr1),y
        txa
        ora (ptr2),y
        sta (ptr2),y
.endmacro

.segment "CODE"
; --- _hgr_blit_glyph : row-at-a-time 16x16 glyph blitter, white or tinted --
; Expand the 8-bit source row to a 16-bit doubled mask, already shifted left
; by `bit` to align with the pen offset, in two nibble lookups, then OR
; each of the 3-4 spanning bytes (one per 7-bit cell) into both scanlines —
; carrier and palette bit applied per BYTE, not per pixel. White text is the
; carrier pair $7F/$7F with hgr_z_hi = 0 (hgr_text.s sets it): the same OR of
; the same doubled bits the old pixel-by-pixel white blitter produced, about
; five times faster and one blitter instead of two. Cell carriers + the shift
; count are precomputed once per glyph (they depend on g_col parity and g_bit,
; both fixed across the 8 source rows).
_hgr_blit_glyph:
        lda _hgr_g_bit         ; pen bit 0..6 = shift count, times 16
        asl a
        asl a
        asl a
        asl a
        sta gbc_bit
        ; Precompute carriers for cells 0..3. Carrier parity alternates from
        ; g_col: even col -> ce/co/ce/co ; odd col -> co/ce/co/ce.
        lda _hgr_g_col
        lsr a
        lda _hgr_z_ce
        ldx _hgr_z_co
        bcc @carriers
        lda _hgr_z_co
        ldx _hgr_z_ce
@carriers:
        sta gbc_car0
        stx gbc_car1
        ldy #0
@crow:
        lda (_hgr_g_glyph),y
        bne @visible
        jmp @next              ; a blank source row touches neither scanline
@visible:
        sty rowcnt
        tax
        hgr_glyph_row_pair
        txa
        hgr_expand_glyph_row gbc_bit, gbc_m0, gbc_m1, gbc_m2
        ldy _hgr_g_col          ; walk the four destination columns once
        lda gbc_m0
        beq @c0sk
        overlay_glyph_pair gbc_car0
@c0sk:
        iny
        lda gbc_m1
        and #$7F
        beq @c1sk
        overlay_glyph_pair gbc_car1
@c1sk:
        iny
        lda gbc_m2
        and #$7F
        beq @c2sk
        overlay_glyph_pair gbc_car2
@c2sk:
        lda gbc_m2
        bpl @c3sk              ; only phase 6 can reach a fourth cell
        iny
        lda #1
        overlay_glyph_pair gbc_car3
@c3sk:
        ldy rowcnt
@next:  iny
        cpy #8
        beq @cdone
        jmp @crow
@cdone: rts

; --- _hgr_puts_run : draw a whole NUL-terminated string in ONE asm loop -------
; Replaces the per-character C loop of hgr_puts / hgr_puts_color. Walks
; hgr_t_s, drawing at most hgr_t_n glyph cells (the C wrapper precomputes how
; many fit from x, so there is NO per-char 16-bit clip here). Per glyph: form the
; font address font+(c-$20)*8, set hgr_g_col/bit, JSR the blitter (the
; carriers decide white or colour), then step the 18px pen (bit+=4, col+=2,
; +1 col on wrap). hgr_g_y set by the caller.
.macro advance_pen_16
        lda _hgr_t_bit         ; pen: bit += 4 (+ carry into col on wrap)
        clc
        adc #4
        cmp #7
        bcc :+
        sbc #7                  ; carry set by cmp (>=7): A = bit+4-7
:
        sta _hgr_t_bit
        lda _hgr_t_col
        ; CMP leaves C=0 without wrap; SBC leaves C=1 after wrap.
        ; STA/LDA preserve it, so this adds either two or three columns.
        adc #2
        sta _hgr_t_col
.endmacro

_hgr_puts_run:
        hgr_text_run _hgr_blit_glyph, advance_pen_16
