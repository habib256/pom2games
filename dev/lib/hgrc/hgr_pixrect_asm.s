; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_pixrect_asm.s — Apple II HGR kernel; linked independently from hgrc.lib.
; Leaf kernel, destroys A/X/Y, ptr1..ptr4/tmp1..tmp4. Non-reentrant.
.export _hgr_pixrect_asm
.import _hgr_col7, _hgr_mask7, _hgr_rowhi, _hgr_rowlo
.importzp _hgr_r_mode, _hgr_r_rows, _hgr_r_x, _hgr_r_xr, _hgr_r_y0
.importzp ptr1, ptr2, ptr3, ptr4, tmp1, tmp2, tmp3, tmp4
; The arguments stay intact; edge state lives only until this call returns.
gr_colL = tmp3              ; left byte column
gr_colR = tmp4              ; right byte column (== colL for one byte)
gr_keepL = ptr3             ; left byte: AND mask
gr_setL = ptr3+1            ; left byte: OR mask
gr_keepR = ptr4             ; right byte: AND mask
gr_setR = ptr4+1            ; right byte: OR mask

gr_setF = ptr2             ; interior bytes ($7F fill / $00 erase)
gr_start = ptr2+1          ; V/N select the partial group of four bytes
gr_end = tmp1              ; exclusive end row

; Return the one-bit mask in A and save the byte column.
.macro edge position, column
        ldx position
        lda position+1
        bne :+
        ldy _hgr_col7,x
        lda _hgr_mask7,x
        bne :++                 ; all masks are nonzero
:       ldy _hgr_col7+256,x
        lda _hgr_mask7+256,x
:       sty column
.endmacro

.code
_hgr_pixrect_asm:
        edge _hgr_r_x, gr_colL
        sec
        sbc #1
        eor #$7f                ; left edge covers bitL..6
        sta gr_setL
        edge _hgr_r_xr, gr_colR
        asl
        sbc #0                  ; C=0: right edge covers 0..bitR
        sta gr_setR
        tya
        sec
        sbc gr_colL
        bne @multi
        lda gr_setL
        and gr_setR             ; both edges fall in the same HGR byte
        sta gr_setL
        bne @masks              ; ordered endpoints overlap
@multi:
        ; d = right - left. For (d-1) interior bytes, select 0..3
        ; initial stores before the four-store loop. BIT reads d bits
        ; 1 and 0 as N and V, independent of the fill byte in A.
        lsr
        ror
        ror
        sta gr_start
@masks:
        ; Both modes clear the selected bits and palette, then OR the
        ; requested white or black pixels. Other edge pixels survive.
        lda gr_setL
        eor #$7f
        sta gr_keepL
        lda gr_setR
        eor #$7f
        sta gr_keepR
        lda _hgr_r_mode
        bne :+
        sta gr_setL             ; erase keeps the same edges, ORs zero
        sta gr_setR
        beq :++
:       lda #$7f
:       sta gr_setF
        lda _hgr_r_y0
        tax
        clc
        adc _hgr_r_rows
        sta gr_end
        ldy gr_colL             ; one-byte rows keep Y for the whole column
@prow:
        lda _hgr_rowlo,x
        sta ptr1
        lda _hgr_rowhi,x
        sta ptr1+1
        lda (ptr1),y
        and gr_keepL
        ora gr_setL
        sta (ptr1),y
        cpy gr_colR
        beq @prowend
        iny
        lda gr_setF
        bit gr_start
        bmi @one_two
        bvs @test               ; d mod 4 = 1: complete groups only
        bvc @three
@one_two:
        bvs @two
        bvc @one
@four:  sta (ptr1),y
        iny
@three: sta (ptr1),y
        iny
@two:   sta (ptr1),y
        iny
@one:   sta (ptr1),y
        iny
@test:  cpy gr_colR
        bne @four
        lda (ptr1),y
        and gr_keepR
        ora gr_setR
        sta (ptr1),y
        ldy gr_colL
@prowend:
        inx
        cpx gr_end
        bne @prow
        rts
