; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_plot(x, y). Reject invalid y before touching the tables.
.export _hgr_plot
.import hgr_pixarg, incsp2
.importzp ptr1
.code
_hgr_plot:
        cmp #192
        bcs out
        jsr hgr_pixarg
        bcs out
        ora (ptr1),y
        sta (ptr1),y
out:    jmp incsp2
