; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; void __fastcall__ hgr_set_draw_page(unsigned char page)
; Select page 2 only for argument 2; every other byte selects page 1.
; Build cold rows directly on the selected page. Flip ready rows synchronously.
; LORES rows stay lazy; existing ones toggle between high bytes 4..7 and 8..11.
; No display soft switch, C stack, new ZP or mutable DATA. Clobbers A/X/Y.
.export _hgr_set_draw_page
.import hgr_rows_ready, _hgr_build_rows, _hgr_flip_rows, _hgr_base, _hgr_draw_page2
.import _hgr_lo_base, _hgr_lo_ready, _hgr_lo_rowhi
.code
_hgr_set_draw_page:
        ldx #0
        ldy #4
        cmp #2
        bne normalized
        inx
        ldy #8
normalized:
        stx _hgr_draw_page2
        lda _hgr_lo_ready
        beq store_base
        cpy _hgr_lo_base
        beq hires
        ldx #7                  ; all three LORES thirds share high bytes
lores_row:
        lda _hgr_lo_rowhi,x
        eor #$0c                ; $04..$07 <-> $08..$0b; row offset unchanged
        sta _hgr_lo_rowhi,x
        sta _hgr_lo_rowhi+8,x
        sta _hgr_lo_rowhi+16,x
        dex
        bpl lores_row
store_base:
        sty _hgr_lo_base
hires:
        tya
        asl a
        asl a
        asl a                   ; LORES $04/$08 -> HGR $20/$40
        cmp _hgr_base
        beq build               ; base may be preset with tables still cold
        sta _hgr_base
        ldx hgr_rows_ready
        beq build
        jmp _hgr_flip_rows
build:  jmp _hgr_build_rows
