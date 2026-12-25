; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Opaque white/black 8x8 DHGR text: each glyph bit is one color pixel, four
; equal dots. Two glyph bits (eight dots) at bit phase 0..6 always fit in two
; 7-bit bytes, so a glyph row is four table lookups ORed into 5-6 bytes.
; Non-reentrant; destroys A/X/Y, ptr1..ptr4/tmp1..tmp3. aux_read preserves
; the row geometry in ptr4; the string cursor lives separately in ptr3.
.include "dhgr_pixel_address.inc"
.include "apple2.inc"
.export _dhgr_puts
.import _hgr_font, _dhgr_base, dhgr_rowlo, dhgr_rowhi, _dhgr_cellbyte, _dhgr_cellphase
.import incsp3
.importzp sp, ptr1, ptr2, ptr3, ptr4, tmp1, tmp2, tmp3, aux_read
row = tmp2                     ; cc65 scratch; aux_read only clobbers A
gap = tmp3                     ; the one low byte not overlapping a prior high byte
first = ptr4                   ; interleaved byte of the glyph's first dot
count = ptr4+1                 ; bytes per glyph row, 5 or 6
.bss
xpos: .res 1
ypos: .res 1
pair_index: .res 4              ; dot phase*4 for glyph bit pairs 0..3
pair_byte: .res 4               ; their first output byte
keep: .res 6                    ; screen bits kept in each output byte
buf: .res 6                    ; pair_byte <= 4, so its high byte ends at 5
.rodata
; Glyph bit pair v (two pixels, eight dots) shifted by dot phase P:
; pair_low[P*4+v] in the first byte, pair_high[P*4+v] in the next.
pair_low:
.repeat 7,P
.repeat 4,V
.byte ((((V&1)*$0F)|((V>>1)*$F0))<<P)&$7F
.endrepeat
.endrepeat
pair_high:
.repeat 7,P
.repeat 4,V
.byte ((((V&1)*$0F)|((V>>1)*$F0))<<P)>>7
.endrepeat
.endrepeat
; Index these masks by the start phase and the phase just past the
; last dot respectively. Phase zero preserves nothing on either edge.
keep_first:
.repeat 7,P
.byte (1<<P)-1
.endrepeat
keep_last:
.byte 0
.repeat 6,P
.byte $7F-((1<<(P+1))-1)
.endrepeat
.code
; void dhgr_puts(const char *s, unsigned char x, unsigned char y)
; Glyphs 32..127, others print '?'. Stops at the first glyph that would cross
; x=140 or y=192. IRQs are masked one glyph row at a time.
_dhgr_puts:
        sta ypos
        ldy #0
        lda (sp),y
        sta xpos
        iny
        lda (sp),y
        sta ptr3
        iny
        lda (sp),y
        sta ptr3+1
@char:  ldy #0
        lda (ptr3),y
        bne @glyph
@done:  jmp incsp3
@glyph: inc ptr3
        bne @range
        inc ptr3+1
@range: cmp #32
        bcc @unknown
        cmp #128
        bcc @known
@unknown:
        lda #'?'
@known: ldx xpos
        cpx #133
        bcs @done
        ldx ypos
        cpx #185
        bcs @done
        ; ch <= 127, so the first shift never carries. Fold -32*8
        ; into the high byte of the base address.
        ldx #0
        stx ptr2+1
        asl
        asl
        rol ptr2+1
        asl
        rol ptr2+1
        adc #<_hgr_font
        sta ptr2
        lda ptr2+1
        adc #>(_hgr_font-$100)
        sta ptr2+1
        ldx xpos
        lda _dhgr_cellbyte,x
        sta first
        ldy _dhgr_cellphase,x
        lda #0
        ldx #4                  ; keep[0] and the final slot are set below
@clear_keep:
        sta keep,x
        dex
        bne @clear_keep
        lda keep_first,y
        sta keep
        ; X=pair number, Y=phase, A=first byte of this pair.
        txa                     ; X=0 after clearing the inner masks
        sta gap                 ; buf[0] is always overwritten
@pair:  sta pair_byte,x
        tya
        asl
        asl
        sta pair_index,x
        lda pair_byte,x
        iny
        cpy #7
        bcc :+
        ldy #0
        adc #1                  ; C=1, skip the non-overlapping byte
        sta gap                 ; this pair's low byte needs a clean slot
        bcc @next               ; result <= 5
:       adc #1
@next:  inx
        cpx #4
        bne @pair
        ; A is now the byte containing dot 32. Include it only when
        ; the ending phase is nonzero (a partial last byte).
        cpy #1
        adc #0
        sta count
        tax
        lda keep_last,y
        sta keep-1,x
        ldy #0
@row:   sty row
        lda (ptr2),y
        bne @expand
        ; Blank rows still paint opaque black through the same masked
        ; stores, but need no pair lookups or gap handling.
        ldx #5
@blank: sta buf,x
        dex
        bpl @blank
        bmi @emit
@expand:
        sta tmp1
        ldx gap
        lda #0
        sta buf,x
        lda tmp1
.repeat 4,I
.if I<3
        and #3
.endif
        ora pair_index+I
        tax
.if I=0
        ; The first pair starts the buffer. Every subsequent high byte is
        ; also a fresh slot; only its low byte can overlap its predecessor.
        lda pair_low,x
        sta buf
        lda pair_high,x
        sta buf+1
.else
        ldy pair_byte+I
        lda pair_low,x
        ora buf,y
        sta buf,y
        lda pair_high,x
        sta buf+1,y
.endif
.if I<3
        lda tmp1
        lsr
        lsr
.if I<2
        sta tmp1
.endif
.endif
.endrepeat
@emit:  lda row
        clc
        adc ypos
        tay
        dhgr_scanline_address
        sta ptr1+1
        ldx #0
        php
        sei
        lda first
        lsr                     ; C = main
        tay                     ; Y = page column, advanced after main writes
        bcs @main
@aux:   lda keep,x
        beq @aux_store
        jsr aux_read
        and keep,x
@aux_store:
        ora buf,x
        sta RAMWRTON
        sta (ptr1),y
        sta RAMWRTOFF
        inx
        cpx count
        beq @row_done
@main:  lda keep,x
        beq @main_store
        lda (ptr1),y
        and keep,x
@main_store:
        ora buf,x
        sta (ptr1),y
        inx
        iny                     ; next aux byte is in the next page column
        cpx count
        bne @aux
@row_done:
        plp
        ldy row
        iny
        cpy #8
        beq @advance
        jmp @row
@advance:
        lda xpos
        clc
        adc #8
        sta xpos
        jmp @char
