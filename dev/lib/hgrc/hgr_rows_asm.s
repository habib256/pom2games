; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_rows_asm.s — HGR scanline-table page flip for hgr_set_draw_page.s (its own
; archive member: only HGR programs, which own hgr_rowhi, link it).
; Clobbers A/X/flags; preserves Y and cc65 scratch (used by the page manager).
.export _hgr_flip_rows
.import _hgr_rowhi

.segment "CODE"
; void hgr_flip_rows(void): move the 192 scanline high bytes to the other
; HGR page. $20..$3F EOR $60 = $40..$5F and back. The two groups
; of eight in each block of 16 have identical high bytes. So do the
; three screen thirds. Flip each of the 32 distinct bytes just once.
_hgr_flip_rows:
        ldx     #55             ; 48..55, 32..39, 16..23, 0..7
@lp:    lda     _hgr_rowhi,x
        eor     #$60
        .repeat 3, third
        sta     _hgr_rowhi+64*third,x
        sta     _hgr_rowhi+64*third+8,x
        .endrepeat
        dex
        txa
        and     #8
        beq     @lp
        txa
        sec
        sbc     #8              ; skip the duplicate group
        tax
        bpl     @lp
        rts
