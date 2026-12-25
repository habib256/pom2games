; VERHILLE Arnaud — GPL-3.0. Bank-safe optional DHGR primitive.
.include "dhgr_pixel_address.inc"
.include "apple2.inc"
.code
.export dhgr_span_split, _dhgr_span_asm, _dhgr_span_x, _dhgr_span_end
.import _dhgr_base, _dhgr_pattern, dhgr_rowlo, dhgr_rowhi
.import _dhgr_cellbyte, _dhgr_cellphase
.import _dhgr_first, _dhgr_last, _dhgr_first_mask, _dhgr_last_mask
.importzp ptr1, ptr2, ptr3, ptr4, tmp1, tmp2, tmp3, tmp4, aux_read
; Private row geometry survives split/prepare and aux_read in cc65 scratch.
; The public rectangle/axis entries tail-call this kernel after releasing
; their frames; none retain these volatile pointers across it.
row = ptr2
bottom = ptr2+1
start = ptr3                    ; first page column in aux/main, or $FF
length = ptr4                   ; interior byte count in aux/main
.bss
_dhgr_span_x: .res 2            ; first bit, 0..559
_dhgr_span_end: .res 2          ; last bit, x..559
edges: .res 1                   ; partial edge bytes, 0..2
edge_byte: .res 2               ; low bit selects the bank, upper bits the column
edge_keep: .res 2
edge_bits: .res 2

; Each nonempty bank uses two alternating pattern bytes. The column
; after the last pair is already in Y, so C alone can mark an odd tail.
; Edge setup uses tmp3. Once the interior bounds are known, prepare
; can overwrite tmp1 for aux, then tmp2 for main after consuming last.
; The auxiliary read trampoline preserves all four pattern bytes.
first = ptr1
last = tmp2
pa = tmp3
pb = tmp1
.assert tmp2 = tmp1 + 1, lderror, "cc65 tmp1/tmp2 must be consecutive"
.assert tmp4 = tmp3 + 1, lderror, "cc65 tmp3/tmp4 must be consecutive"
.rodata
; Bit 0..9 (cell phase + x&3; 7..9 lie in the next byte) -> the bits from
; there to the end of its byte, and from its byte start up to there.
from_bit:
.repeat 10,T
.byte ($7F<<(T .mod 7))&$7F
.endrepeat
to_bit:
.repeat 10,T
.byte (2<<(T .mod 7))-1
.endrepeat
.code
; void __fastcall__ dhgr_span_asm(unsigned rows_y): Y = low byte, row count
; (>=1, clipped) = high byte; bits dhgr_span_x..dhgr_span_end in dhgr_pattern.
; Edge bytes are read/modified/written, interior bytes stored bank by bank.
; IRQs are masked one scanline at a time. A/X/Y, ptr1-ptr4, tmp1-tmp4 destroyed.
_dhgr_span_asm:
        sta row
        txa
        clc
        adc row
        sta bottom              ; exclusive last row
        lda _dhgr_span_x
        ldx _dhgr_span_x+1
        jsr dhgr_span_split
        sta _dhgr_first
        lda from_bit,y
        sta _dhgr_first_mask
        lda _dhgr_span_end
        ldx _dhgr_span_end+1
        jsr dhgr_span_split
        sta _dhgr_last
        lda to_bit,y
        sta _dhgr_last_mask
        ldx #0
        ldy _dhgr_first
        cpy _dhgr_last
        bne @bounds
        and _dhgr_first_mask
        cmp #$7F
        beq @bounds             ; one complete byte also uses the interior
        jsr add_edge
        bne @edges_only        ; add_edge returns X=1 and Z clear
@bounds:
        sty first               ; only interior preparation needs cursors
        lda _dhgr_last
        sta last
        lda _dhgr_first_mask
        cmp #$7F
        beq @right_edge
        jsr add_edge
        inc first
@right_edge:
        lda _dhgr_last_mask
        cmp #$7F
        beq @interior
        ldy last
        jsr add_edge
        dec last
@interior:
        stx edges
        lda last
        cmp first
        bcc @empty
        ; Even bytes in aux. Save floor(first/2) for main and add
        ; the discarded low bit to obtain ceil(first/2) for aux.
        lsr
        tay
        lsr first
        lda first
        adc #0
        ldx #0
        jsr prepare
        ; Odd bytes in main, up to floor((last-1)/2).
        ldy last
        dey
        bmi @main_empty         ; last = 0, Y = $FF
        tya
        lsr
        tay
        lda first
        ldx #1
        jsr prepare
        jmp @begin
@edges_only:
        stx edges
@empty: ldy #$FF
        sty start
@main_empty:
        sty start+1
@begin: ldy row
@row:   php
        sei
        sty row
        dhgr_scanline_address
        sta ptr1+1
        ldx edges
        beq @aux
; X is a one-based countdown. DEX also tests whether a second edge remains.
@edge:  lda edge_byte-1,x
        lsr
        tay
        bcc @edge_aux
        lda (ptr1),y
        and edge_keep-1,x
        ora edge_bits-1,x
        sta (ptr1),y
@next:  dex
        bne @edge
@aux:   ldy start
        bmi @main_bank
        sta RAMWRTON
        lda length
        lsr                     ; C = one final byte, kept through the pairs
        tax
        beq @aux_tail
@aux_pair:
        lda pa
        sta (ptr1),y
        iny
        lda pb
        sta (ptr1),y
        iny
        dex
        bne @aux_pair
@aux_tail:
        bcc @aux_done
        lda pa
        sta (ptr1),y
@aux_done:
        sta RAMWRTOFF
@main_bank:
        ldy start+1
        bmi @row_done
        lda length+1
        lsr                     ; C = one final byte, kept through the pairs
        tax
        beq @main_tail
@main_pair:
        lda pa+1
        sta (ptr1),y
        iny
        lda pb+1
        sta (ptr1),y
        iny
        dex
        bne @main_pair
@main_tail:
        bcc @row_done
        lda pa+1
        sta (ptr1),y
@row_done:
        plp
        ldy row
        iny
        cpy bottom
        bne @row
        rts

@edge_aux:
        jsr aux_read
        and edge_keep-1,x
        ora edge_bits-1,x
        sta RAMWRTON
        sta (ptr1),y
        sta RAMWRTOFF
        jmp @next

; Interior of bank X (0 aux, 1 main): columns A..Y of the page, in the
; patterns of that bank (even column: bank, odd: bank+2); Y < A is empty.
prepare:
        sta start,x
        tya
        sec
        sbc start,x             ; columns - 1
        bcc @empty
        adc #0                  ; C=1, convert columns - 1 to count
        sta length,x
        lda start,x
        lsr
        txa
        bcc :+
        ora #2                  ; odd first column
:       tay
        lda _dhgr_pattern,y
        sta pa,x
        tya
        eor #2
        tay
        lda _dhgr_pattern,y
        sta pb,x
        rts
@empty: lda #$FF
        sta start,x
        rts

; Byte Y with mask A: edge X, merged pattern bits; X advances.
add_edge:
        sta tmp3
        eor #$FF
        sta edge_keep,x
        tya
        sta edge_byte,x
        and #3
        tay
        lda _dhgr_pattern,y
        and tmp3
        sta edge_bits,x
        inx
        rts

; Bit x in A/X -> interleaved byte in A, Y = bit 0..9 (see from_bit).
; Private entry shared with mono lines. Clobbers X, tmp2 and flags.
dhgr_span_split:
        dhgr_pixel_cell
        dhgr_pixel_phase
        cpy #7
        lda _dhgr_cellbyte,x
        adc #0
        rts
