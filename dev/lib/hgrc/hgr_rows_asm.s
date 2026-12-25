; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_rows_asm.s — HGR scanline-table page flip for hgr_set_draw_page.s (its own
; archive member: only HGR programs, which own hgr_rowhi, link it).
; Clobbers A/X/flags; preserves Y and cc65 scratch.
.export _hgr_flip_rows
.import _hgr_rowhi

.segment "CODE"
; void hgr_flip_rows(void): move the 192 scanline high bytes to the other
; HGR page. $20..$3F EOR $60 = $40..$5F and back. Within each
; 64-line third, row X+32 has the high byte of X with bit 1 set.
; This lets X count down through 32 contiguous rows with no gaps.
_hgr_flip_rows:
        ldx     #31
@lp:    lda     _hgr_rowhi,x
        eor     #$60
        .repeat 3, third
        sta     _hgr_rowhi+64*third,x
        .endrepeat
        ora     #2
        .repeat 3, third
        sta     _hgr_rowhi+64*third+32,x
        .endrepeat
        dex
        bpl     @lp
        rts
