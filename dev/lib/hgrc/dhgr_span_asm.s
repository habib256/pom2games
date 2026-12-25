; VERHILLE Arnaud — GPL-3.0. Bank-safe optional DHGR primitive.
.include "dhgr_pixel_address.inc"
.include "apple2.inc"
.code
.export _dhgr_span_asm, _dhgr_span_x, _dhgr_span_end
.import _dhgr_base, _dhgr_pattern, dhgr_rowlo, dhgr_rowhi
.import dhgr_span_split
.import _dhgr_first, _dhgr_last, _dhgr_first_mask, _dhgr_last_mask
.importzp ptr1, ptr2, ptr3, ptr4, tmp1, tmp2, tmp3, tmp4, aux_read
; Private row geometry survives split/prepare and aux_read in cc65 scratch.
; The public rectangle/axis entries tail-call this kernel after releasing
; their frames; none retain these volatile pointers across it.
row = ptr2
bottom = ptr2+1
start = ptr3                    ; first page column in aux/main when nonempty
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
first = start+1                ; becomes the main column after LSR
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
        sta first
        lda from_bit,y
        sta _dhgr_first_mask
        lda _dhgr_span_end
        ldx _dhgr_span_end+1
        jsr dhgr_span_split
        sta _dhgr_last
        sta last
        lda to_bit,y
        sta _dhgr_last_mask
        ldx #0
        stx length              ; aux count for a partial-only span
        ldy first
        cpy last
        bne @bounds
        and _dhgr_first_mask
        cmp #$7F
        beq @bounds             ; one complete byte also uses the interior
        jsr add_edge
        stx edges
@empty:
        ; from_bit[0] = $7f sets V. The row address, aux_read and
        ; edge merges preserve it. PLP restores it for the next row.
        bit from_bit
        bvs @begin
@bounds:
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
        ldy last
        cpy first
        bcc @empty              ; two adjacent partial edges
        ; Main starts at floor(first/2), aux at ceil(first/2).
        lsr first
        lda first
        adc #0
        sta start
        jsr @prepare_banks
@begin: ldy row
@row:   php
        sei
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
@aux:   lda length
        beq @no_aux
        sta RAMWRTON
        ldy start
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
        lda length+1
        beq @row_done
        ldy start+1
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
@last_main:
        lda pa+1
        sta (ptr1),y
@row_done:
        plp
        inc row
        ldy row
        cpy bottom
        bne @row
        rts

@no_aux:
        bvs @row_done           ; no full bytes in either bank
        ldy start+1
        bvc @last_main          ; the only interior byte is in main
@edge_aux:
        jsr aux_read
        and edge_keep-1,x
        ora edge_bits-1,x
        sta RAMWRTON
        sta (ptr1),y
        sta RAMWRTOFF
        bcc @next               ; the read trampoline and merge preserve C

; Y = last interleaved byte of the interior. Prepare aux first
; because loading the main pattern overwrites last.
@prepare_banks:
        ldx #0
        tya
        lsr
        sec
@prepare:
        ; A = floor(last/2). Include this column in aux, and in
        ; main only if last is odd. ADC clears C, so SBC removes
        ; the extra one as well as the start column.
        adc #1
        sbc start,x             ; 0..40, always clears V
        sta length,x
        beq @prepared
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
@prepared:
        txa
        bne @ready
        inx
        lda last
        lsr
        bpl @prepare            ; C = last & 1, column is 0..39
@ready: rts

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
