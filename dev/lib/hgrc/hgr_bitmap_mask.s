; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Convert a direct caller's starting mask to the packed kernel's sentinel.
; Direct calls require visible, nonempty geometry and initialized rows.
.export _hgr_blit_run
.exportzp _hgr_b_mask
.import hgr_blit_with_sentinel
.importzp tmp3
curbits = tmp3

.zeropage
_hgr_b_mask:  .res 1        ; start bit mask (1 << (x % 7))

.code
_hgr_blit_run:
        ; Direct callers supply 1 << phase. Mirror it to 1 << (6-phase)
        ; so the sentinel leaves via carry after 7-phase pixels.
        lda _hgr_b_mask
        sta curbits
        lda #0
        sec
:       rol a
        asl curbits
        beq :+                  ; no starting pixel in bits 0..6
        bpl :-
        jmp hgr_blit_with_sentinel
:       rts
