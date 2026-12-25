; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Unchecked parameter-block entries. C point callers use the same lookup
; without linking these wrappers. The caller has already built the tables.
.export _hgr_plot_asm, _hgr_unplot_asm
.import hgr_pixsetup
.importzp ptr1, _hgr_p_x
.exportzp _hgr_p_y
.zeropage
_hgr_p_y: .res 1
.code
; --- _hgr_plot_asm : set (OR in) one white pixel ----------------------------
_hgr_plot_asm:
        ldx _hgr_p_x
        ldy _hgr_p_y
        jsr hgr_pixsetup    ; Y=col, A=mask, ptr1=scanline base
        ora (ptr1),y
        sta (ptr1),y
        rts

; --- _hgr_unplot_asm : clear (AND off) one pixel ----------------------------
_hgr_unplot_asm:
        ldx _hgr_p_x
        ldy _hgr_p_y
        jsr hgr_pixsetup
        eor #$ff             ; ~mask
        and (ptr1),y
        sta (ptr1),y
        rts
