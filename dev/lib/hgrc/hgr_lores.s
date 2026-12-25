; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; LORES shares the text-page layout: two vertical colour cells per byte.
; Build its 24 row addresses lazily; hgr_set_draw_page shifts their high
; bytes when changing pages. Independent state lives in hgr_lores_state.s.
; Internal build ABI: clobbers only A, X and flags. Points keep x in Y.
.export _hgr_lores_build, hgr_lores_build_cold
.import _hgr_lo_base, _hgr_lo_ready, _hgr_lo_rowlo, _hgr_lo_rowhi

.code
_hgr_lores_build:
        lda _hgr_lo_ready
        bne done
hgr_lores_build_cold:           ; caller already tested the ready flag
        lda _hgr_lo_base
        bne base_ready
        lda #4
        sta _hgr_lo_base
base_ready:
        ; The three screen thirds share their high bytes. X/2 fits
        ; below either valid base ($04 or $08). Keep X bit 0 in carry
        ; through the three stores and rotate it into the low byte.
        ldx #7
row:    txa
        lsr a
        ora _hgr_lo_base
        sta _hgr_lo_rowhi,x
        sta _hgr_lo_rowhi+8,x
        sta _hgr_lo_rowhi+16,x
        lda #0
        ror a
        sta _hgr_lo_rowlo,x
        adc #40                 ; ROR of zero left C clear
        sta _hgr_lo_rowlo+8,x
        adc #40                 ; $80 + 40 also left C clear
        sta _hgr_lo_rowlo+16,x
        dex
        bpl row
        inc _hgr_lo_ready
done:   rts
