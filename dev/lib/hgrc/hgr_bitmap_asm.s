; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_bitmap_asm.s — MSB-first bitmaps, clipped by hgr_sprites.s.
; Direct calls require visible, nonempty geometry and initialized rows.
.include "hgr_sprite_row.inc"
.export hgr_blit_with_sentinel
.import _hgr_rowhi, _hgr_rowlo
.importzp _hgr_b_col, _hgr_b_h, _hgr_b_mode, _hgr_b_src, _hgr_b_stride, _hgr_b_w, _hgr_b_y
.importzp ptr1, ptr2, tmp2, tmp3
first = tmp2
curbits = tmp3
partial = ptr2
srcidx = ptr2+1

.code
hgr_blit_with_sentinel:         ; C wrapper supplies the sentinel in A
        sta first
@row:
        ldy _hgr_b_y
        ; The clipped row fits on one page ($d0 + 39 <= $f7).
        ; Advance its low address directly and store at offset zero.
        lda _hgr_rowlo,y
        clc
        adc _hgr_b_col
        sta ptr1
        lda _hgr_rowhi,y
        sta ptr1+1
        ldy #0
        sty srcidx
        ldx _hgr_b_w
        lda first
@load:
        sta partial
        lda (_hgr_b_src),y
        sec
        rol a                   ; C = first pixel, bit 0 = source sentinel
        sta curbits
        lda partial
@pixel:
        ror a                   ; source MSB first -> HGR low bit first
        bcs @emit
        dex
        beq @last
@next:
        asl curbits
        bne @pixel              ; zero only when the source sentinel leaves
        inc srcidx
        ldy srcidx
        bne @load               ; 1..31, no refill after the final pixel
@last:
        inx                     ; count final pixel in the shared emit path
@pad:   lsr a                   ; finish a partial byte with transparent bits
        bcc @pad
@emit:
        lsr a                   ; bits 1..7 -> 0..6, preserve palette bit
        beq @skip
        ldy _hgr_b_mode
        beq @set
        cpy #2
        beq @xor
        eor #$ff
        ldy #0
        and (ptr1),y
        jmp @store
@set:   ora (ptr1),y            ; SET mode already left Y = 0
        bne @store              ; nonzero mask
@xor:   ldy #0
        eor (ptr1),y
@store: sta (ptr1),y
@skip:  dex
        beq @rowdone
        inc ptr1
        lda #$40                ; next byte starts at pixel zero
        bne @next
@rowdone:
        hgr_blit_next_row @row
