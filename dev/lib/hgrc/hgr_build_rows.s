; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Mutable scanline addresses for the current HGR draw page.
; BSS defaults survive DOS CALL re-entry correctly. No C software stack.
; Clobbers A/X/Y only. Upper bytes repeat every 64 lines, with the
; corresponding low offsets increased by 40 and 80. HGRC_ROWLO_FIXED
; uses the existing 192-byte fixed table and skips the low stores.
.ifndef HGRC_ROWLO_FIXED
HGRC_ROWLO_FIXED = 0
.endif
.export _hgr_build_rows, _hgr_rowlo, _hgr_rowhi
.import _hgr_base

.bss
.if HGRC_ROWLO_FIXED
.import hgr_fixed_rowlo
_hgr_rowlo = hgr_fixed_rowlo
.else
_hgr_rowlo: .res 192
.endif
_hgr_rowhi: .res 192
ready:     .res 1
.export hgr_rows_ready := ready

.code
_hgr_build_rows:
        lda ready
        bne done
        ldy _hgr_base
        bne base_set
        ldy #$20
        sty _hgr_base
base_set:
        ldx #0
octet:
        clc                     ; also clear the carry from SBC at a wrap
row:
        tya
        sta _hgr_rowhi,x
        sta _hgr_rowhi+64,x
        sta _hgr_rowhi+128,x
.if !HGRC_ROWLO_FIXED
        txa
        and #8
        beq :+
        lda #$80
:       sta _hgr_rowlo,x
        adc #40
        sta _hgr_rowlo+64,x
        adc #40                 ; $80 + 40 leaves C clear
        sta _hgr_rowlo+128,x
.endif
        tya
        adc #4                  ; $20/$40 base plus a multiple of $0400
        tay
        inx
        and #$1c                ; fine row wraps every eight scanlines
        bne row
        ; Each group of eight starts 128 bytes after the previous group.
        tya
        sbc #31                 ; C=0 from ADC #4, subtract 32
        tay
        txa
        and #8
        bne octet
        iny
        cpx #64
        bne row                 ; comparison already cleared C
        inc ready
done:
        rts
