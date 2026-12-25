; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Keep the cc65 frame adapter out of native line and pen-only clients.
.export _dhgr_plot_color
.import dhgr_color_dot_checked, incsp2
.importzp sp, tmp3
.code
; void dhgr_plot_color(unsigned char x, unsigned char y, unsigned char color)
_dhgr_plot_color:
        and #15
        asl
        asl
        sta tmp3
        ldy #1
        lda (sp),y
        tax
        dey
        lda (sp),y
        tay
        jsr dhgr_color_dot_checked
        jmp incsp2
