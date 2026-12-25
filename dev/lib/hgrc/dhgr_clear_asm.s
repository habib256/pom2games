; VERHILLE Arnaud — GPL-3.0. Bank-safe optional DHGR primitive.
; Both banks of the draw page (8 KB each, holes included) take
; dhgr_pattern[]: a page of 256 bytes is two passes (even bytes, odd bytes)
; of one pattern byte through eight absolute stores, 5 cycles a byte.
; Patch once per page for both banks, with main writes selected. Only
; the auxiliary half needs to mask interrupts. Both passes run backwards
; within a 32-byte group so DEY also provides the loop termination test.
.include "apple2.inc"
.code
.export _dhgr_clear_asm
.import _dhgr_base, _dhgr_pattern
.importzp ptr1
_dhgr_clear_asm:
        lda _dhgr_base
        sta ptr1                ; current page, $20..$3F or $40..$5F
@page:  lda ptr1
        ldy #9
@patch: sta store+2,y
        sta store+14,y
        dey
        dey
        dey
        bpl @patch
        php
        sei
        sta RAMWRTON
        ldx #0
        jsr fill_bank
        sta RAMWRTOFF
        plp
        inx
        jsr fill_bank
        inc ptr1
        lda ptr1
        and #$1F
        bne @page
        rts
fill_bank:
        lda _dhgr_pattern,x
        ldy #30
        jsr store
        lda _dhgr_pattern+2,x
        ldy #31
store:  sta $FF00,y
        sta $FF20,y
        sta $FF40,y
        sta $FF60,y
        sta $FF80,y
        sta $FFA0,y
        sta $FFC0,y
        sta $FFE0,y
        dey
        dey
        bpl store
        rts
