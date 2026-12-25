; VERHILLE Arnaud — GPL-3.0. Bounded DHGR visible-row clear.
; Inputs: dhgr_addr in main RAM, dhgr_pattern[aux even/main even/aux odd/main odd].
; Main code/ZP/stack, ROM visible, ALTZP/80STORE/RAMRD/RAMWRT off.
; Writes 40 bytes in each bank, preserves holes and display. IRQ I preserved.
; A/X/Y, ptr1 destroyed. Non-reentrant. Patch the five page bytes while
; main writes are selected. Y walks offsets 0..7, each applied to five
; eight-byte blocks. A row starts at or below $D0 and fits on one page.
.include "dhgr_pixel_address.inc"
.include "apple2.inc"
.export _dhgr_clear_row_asm, _dhgr_clear_rows_asm
.import _dhgr_addr, _dhgr_pattern, _dhgr_base, dhgr_rowlo, dhgr_rowhi
.importzp ptr1, tmp3, tmp4
.code
; void __fastcall__ dhgr_clear_rows_asm(unsigned rows_y): rows (>=1, clipped)
; in the high byte, first row in the low byte, on the draw page; the row
; kernel below without dhgr_addr. tmp3/tmp4 destroyed too.
_dhgr_clear_rows_asm:
        sta tmp4
        stx tmp3
@row:   ldy tmp4
        dhgr_scanline_address
        jsr clear_row
        inc tmp4
        dec tmp3
        bne @row
        rts
_dhgr_clear_row_asm:
        lda _dhgr_addr
        sta ptr1
        lda _dhgr_addr+1
; A = row page byte, ptr1 low = row offset.
clear_row:
        sta store+2
        sta store+5
        sta store+8
        sta store+11
        sta store+14
        php
        sei
        sta RAMWRTON
        ldx #0
        jsr fill_bank
        sta RAMWRTOFF
        plp
        ldx #1
fill_bank:
        ; Toggle A between the two patterns for this bank. Zero page
        ; remains accessible even while writes target auxiliary RAM.
        lda _dhgr_pattern+2,x
        eor _dhgr_pattern,x
        sta ptr1+1
        lda _dhgr_pattern,x
        ldy ptr1
        ldx #8
store:  sta $FF00,y
        sta $FF08,y
        sta $FF10,y
        sta $FF18,y
        sta $FF20,y
        iny
        eor ptr1+1
        dex
        bne store
        rts
