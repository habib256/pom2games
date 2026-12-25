; VERHILLE Arnaud — GPL-3.0. Explicit-page, immutable HGR addresses.
; fastcall (page on C stack, y in A); pointer in A/X, NULL for invalid input.
; No video/state changes, no BSS/ZP allocation. Main RAM/ZP, D=0.
; Destroys A/X/Y and tmp1. The native entry uses registers only.
.export _hgr_row_on_page, hgr_rowptr_on_page
.import hgr_fixed_rowlo, hgr_fixed_rowhi
.importzp sp, tmp1
.code
_hgr_row_on_page:
        sta tmp1
        ldy #0
        lda (sp),y
        inc sp
        bne :+
        inc sp+1
:
        ldy tmp1
; Native ABI: A=page, Y=row, pointer A/X (NULL if invalid).
hgr_rowptr_on_page:
        cmp #2
        beq page2
        cmp #1
        bne invalid
        lda #$20
        bne select
page2:  lda #$40
select: cpy #192
        bcs invalid
        ora hgr_fixed_rowhi,y
        tax
        lda hgr_fixed_rowlo,y
        rts
invalid:
        lda #0
        tax
        rts
