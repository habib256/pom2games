; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_unplot(x, y). Reject invalid y before touching the tables.
.export _hgr_unplot
.import hgr_pixarg, incsp2
.importzp ptr1
.code
_hgr_unplot:
        cmp #192
        bcs out
        jsr hgr_pixarg
        bcs out
        eor #$ff
        and (ptr1),y
        sta (ptr1),y
out:    jmp incsp2
