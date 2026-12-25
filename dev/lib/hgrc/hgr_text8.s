; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_puts8(unsigned x, byte y, string*), cc65 fastcall.
; A/X = string pointer, C stack = y, x low, x high.
; Native white 8x8 text; retain lazy table builds even on rejected calls.
.include "hgr_text_origin.inc"
.export _hgr_puts8
.import _hgr_build_rows, _hgr_build_columns, _hgr_build_phases
.import _hgr_col7, _hgr_phase7, _hgr_font, _hgr_puts_run8, addysp
.importzp sp, _hgr_g_y, _hgr_t_col, _hgr_t_bit, _hgr_t_n, _hgr_t_s, _hgr_t_font
.code
_hgr_puts8:
        hgr_text_start 8, done
        ; Fit = (281-x) >> 3. Reject an invalid high byte first.
        ldy #2
        lda (sp),y
        cmp #2
        bcs done
        tax
        dey
        lda #<282               ; CMP left C clear, subtract from 25
        sbc (sp),y
        dex                     ; $ff for low x, 0 for x >= 256
        bmi count               ; low x: C is the high bit of 281-x
        bcc done                ; x > 281
        clc                     ; high x: remaining width fits in A
count:  ror a
        lsr a
        lsr a
        beq done                ; x=274..281
        sta _hgr_t_n
        lda (sp),y
        inx                     ; recover the high byte for the two tables
        beq low_x
        tax
        lda _hgr_col7+256,x
        ldy _hgr_phase7+256,x
        bpl pen                 ; phase 0..6
low_x:
        tax
        lda _hgr_col7,x
        ldy _hgr_phase7,x
pen:
        sta _hgr_t_col
        sty _hgr_t_bit
        lda #<_hgr_font
        sta _hgr_t_font
        lda #>_hgr_font
        sta _hgr_t_font+1
        jsr _hgr_puts_run8
done:
        ldy #3
        jmp addysp
