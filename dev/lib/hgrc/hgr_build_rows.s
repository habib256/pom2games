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
.if HGRC_ROWLO_FIXED
        ; Only 32 different high bytes. A walks the high bytes within an
        ; octet and Y counts down, leaving X for all six copies of a row.
        ldx ready
        bne done
        lda _hgr_base
        bne base_set
        lda #$20
        sta _hgr_base
base_set:
        clc
octet:
        ldy #8
row:
        .repeat 3, third
        sta _hgr_rowhi+64*third,x
        sta _hgr_rowhi+64*third+8,x
        .endrepeat
        adc #4
        inx
        dey
        bne row
        sbc #30                 ; C=0: undo 8*$04, advance by one page
        tay
        txa
        adc #7                  ; SBC set C, skip the duplicate octet
        tax
        tya
        cpx #64
        bcc octet               ; carry clear for the next ADC
.else
        lda ready
        bne done
        ldy _hgr_base
        bne base_set
        ldy #$20
        sty _hgr_base
base_set:
        ldx #0
octet:
        clc
row:
        tya
        .repeat 3, third
        sta _hgr_rowhi+64*third,x
        .endrepeat
        txa
        and #8
        beq :+
        lda #$80
:       sta _hgr_rowlo,x
        adc #40
        sta _hgr_rowlo+64,x
        adc #40                 ; $80 + 40 leaves C clear
        sta _hgr_rowlo+128,x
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
.endif
        inc ready
done:
        rts
