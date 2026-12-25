; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Native tile-background restoration. cc65 fastcall height=A, other args
; on software stack. Main RAM/ZP, D=0; non-reentrant, never call from IRQ.
; Code must be writable main RAM: all eight screen operands are patched
; afresh for each valid row. The map and tile operands are refreshed from
; each supplied context before drawing. No patched operand is cached.
; A/X/Y, flags, ptr1-ptr4 and tmp1-tmp4 destroyed.
.export _hgr_tile_restore
.import incsp6
.importzp sp,ptr1,ptr2,ptr3,ptr4,tmp1,tmp2,tmp3,tmp4
.include "hgr_clip_axes.inc"
base = ptr4
col = ptr4+1
width = tmp1
height = tmp2
count = tmp3                 ; zero for 256 tiles
row = tmp4                   ; tile row, 0..23
map = ptr3                   ; borrowed map origin
rows = height
.rodata
; A row pair shares its low offset except for bit 7. Store twice
; that offset so ROR can splice the tile-row parity into the top bit.
pair_lo:
.repeat 12, P
 .byte (P >> 2)*80
.endrepeat
.code
_hgr_tile_restore:
 cmp #0
 beq bad
 sta height
 ; Read the arguments in place. Both exits tail-call the frame cleanup.
 ldy #0
 lda (sp),y
 beq bad
 sta width
 iny
 lda (sp),y
 cmp #24
 bcs bad
 sta row
 iny
 lda (sp),y
 cmp #40
 bcs bad
 sta col
 iny
 lda (sp),y
 beq bad
 cmp #3
 bcs bad
 ; C=0, page 1 or 2. Rotate through carry to get $20 or $40.
 ror
 ror
 ror
 ror
 sta base
 iny
 lda (sp),y
 sta ptr1
 iny
 lda (sp),y
 sta ptr1+1
 ora ptr1
 beq bad
 hgr_clip_extent 40, col, width, width
 hgr_clip_extent 24, row, height, height
 ldy #0
 lda (ptr1),y
 sta map
 iny
 lda (ptr1),y
 sta map+1
 ora map
 bne map_ready
bad:
 lda #0
 tax
 jmp incsp6
map_ready:
 iny
 lda (ptr1),y
 sta ptr2
 iny
 lda (ptr1),y
 sta source_high+1
 ora ptr2
 beq bad
 iny
 lda (ptr1),y
 sta count
 cmp #1
 iny
 lda (ptr1),y
 sbc #0                     ; high byte of count - 1 must be zero
 bne bad                    ; null and >256 both fail
 ; 40*row = (5*row)<<3. The first shift cannot carry (row <= 23).
 ; Compute the map origin once, retaining it for the drawing pass.
 sta ptr1+1                  ; count check left A at zero
 lda row
 asl
 asl
 adc row
 asl
 asl
 rol ptr1+1
 asl
 rol ptr1+1                  ; C=0
 adc col
 bcc :+
 inc ptr1+1
 clc
: adc map
 sta map_fetch+1
 sta ptr1
 lda ptr1+1
 adc map+1
 sta map_fetch+2
 sta ptr1+1
 lda count
 beq draw_row                ; all 256 IDs are legal
 ; Compare each ID to the largest allowed ID without reloading it.
 dec count
 ldx rows
check_row:
 lda count
 ldy #0
check_id:
 cmp (ptr1),y
 bcc bad
 iny
 cpy width
 bcc check_id
 dex
 beq draw_row
 lda ptr1
 adc #39                       ; CPY width left C=1
 sta ptr1
 bcc check_row
 inc ptr1+1
 bcs check_row
draw_row:
 lda row
 lsr
 tax
 lda pair_lo,x
 ror                           ; C = 0, pair_lo entries are even
 adc col                       ; <=208+39
 .repeat 8,P
 sta draw_store0+1+6*P
 .endrepeat
 txa
 and #3
 ora base                      ; C still clear from the column addition
 .repeat 8,P
 sta draw_store0+2+6*P
 .if P<7
 adc #4
 .endif
 .endrepeat
 ldx #0
draw_tile:
 ; X indexes both the map and the destination, Y indexes the tile.
map_fetch:
 lda $FFFF,x
 ; Shift ID bits 76543210 into 43210_76 with bit 5 in carry.
 ; The same three shifts supply both halves of ID*8.
 asl
 rol
 rol
 tay
 and #3
 rol                           ; A = ID >> 5 and C = 0
source_high:
 adc #$FF
 sta ptr2+1
 tya
 and #$F8                     ; Y = low byte of ID*8, at most 248
 tay
.repeat 8,P
 .if P>0
 iny
 .endif
 lda (ptr2),y
 .if P=0
draw_store0:
 .endif
 .assert * = draw_store0 + 6*P, error, "tile store stride"
 sta $FFFF,x
.endrepeat
map_advanced:
 inx                           ; X is the clipped column count (width 1..40)
 cpx width                     ; C=1 at the end of the row
 bne draw_tile
 dec rows
 beq draw_done
 lda map_fetch+1
 adc #39                       ; CPX width left C=1
 sta map_fetch+1
 bcc :+
 inc map_fetch+2
: inc row
 jmp draw_row
draw_done:
 lda #1
 ldx #0
 jmp incsp6
