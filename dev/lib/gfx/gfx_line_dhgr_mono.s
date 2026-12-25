; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Fixed 560x192 backend. Locate x0 once, then walk a single bit through
; the 80 alternating aux/main bytes. Keep all state in cc65 scratch and
; the consumed argument slots. No extra software stack or register saves.
.export _gfx_line
.import _dhgr_hline, _dhgr_vline, _gfx_dhgr_mono_pen, incsp5
.import dhgr_span_split, dhgr_rowlo, dhgr_rowhi, _dhgr_base
.importzp sp, ptr1, ptr2, ptr3, ptr4, tmp1, tmp2, tmp3, tmp4, aux_read
.include "gfx_line_axes.inc"
.include "dhgr_pixel_address.inc"
.include "apple2.inc"
py      = tmp1
mask    = tmp2
dy      = tmp3
dir     = tmp4                  ; right/left = 0/1, minus two for steep
err     = ptr2
remain  = ptr3
column  = ptr4
sy      = ptr4+1
dx      = 3                     ; replace x0 in caller's argument frame

.rodata
; Cell phase + x % 4 includes three positions in the following byte.
bitmask: .byte 1,2,4,8,16,32,64,1,2,4

.code
rejected:
        jmp incsp5
horizontal:
        ; y,x1,x0: replace the duplicate y in slot 2 with x1 high.
        ldy #1
        lda (sp),y
        iny
        sta (sp),y
        ldy #0
        lda (sp),y
        iny
        sta (sp),y
        dey
        txa
        sta (sp),y
        lda _gfx_dhgr_mono_pen
        jmp _dhgr_hline
vertical:
        ; y1,y0,x0: drop one byte of x1 and replace the other with y1.
        ldy #1
        txa
        sta (sp),y
        inc sp
        bne :+
        inc sp+1
:       lda _gfx_dhgr_mono_pen
        jmp _dhgr_vline
_gfx_line:
        gfx_line_classify horizontal, vertical, diagonal
diagonal:
        cpx #192
        bcs rejected
        ldy #2
        lda (sp),y
        cmp #192
        bcs rejected
        sta py
        ldy #4
check_x:
        lda (sp),y
        cmp #>560
        bcc within
        bne rejected
        dey
        lda (sp),y
        cmp #<560
        bcs rejected
within: cpy #2
        ldy #1
        bcs check_x
        stx dy
        ldy #4
        lda (sp),y
        tax
        dey
        lda (sp),y
        jsr dhgr_span_split
        sta column
        lda bitmask,y
        sta mask
        ldy py
        dhgr_scanline_address
        sta ptr1+1
        ldy #0
        sec
        lda (sp),y
        ldy #dx
        sbc (sp),y
        sta remain
        ldy #1
        lda (sp),y
        ldy #dx+1
        sbc (sp),y
        sta remain+1
        ldx #0
        bcs positive
        inx
        sec
        lda #0
        sbc remain
        sta remain
        lda #0
        sbc remain+1
        sta remain+1
positive:
        sta (sp),y
        dey
        lda remain
        sta (sp),y
        sec
        lda dy
        sbc py
        ldy #1
        bcs :+
        ldy #$ff
        eor #$ff
        adc #1
:       sty sy
        sta dy
        lda remain+1
        bne wide                ; high byte still in A
        lda remain
        cmp dy
        bcs shallow
        dex
        dex
        lda dy
        sta remain
        bcc low                 ; steep: error fits in one byte
shallow:
        lda remain+1
wide:   lsr
        eor #$ff
        sta err+1
        lda remain
low:    ror
        eor #$ff
        sta err                 ; -floor(major/2)-1 for strict ties
        stx dir
        ; Two nested counters emit major+1 pixels including both ends.
        ; A zero low count means a complete 256-pixel run.
        inc remain
        inc remain+1
        bne plot                ; high count is always 1..3

left:   lsr mask
        bne plot
        lda #$40
        sta mask
        dec column
        jmp plot

step_y: lda py                  ; negative remainder leaves C clear
        adc sy
        sta py
        tay
        dhgr_scanline_address
        sta ptr1+1
step_x: txa
        bmi plot
        bne left
        asl mask
        bpl plot
        lda #1
        sta mask
        inc column

plot:
        lda column
        lsr                     ; C = main, preserved through the merge
        tay
        bcs main
        php
        sei
        jsr aux_read
        bcc merge               ; aux_read preserves C
main:   lda (ptr1),y
merge:  ldx _gfx_dhgr_mono_pen
        bne set_bit
        eor #$ff
        ora mask
        eor #$ff
        jmp store
set_bit:
        ora mask
store:  bcs main_store
        sta RAMWRTON
        sta (ptr1),y
        sta RAMWRTOFF
        plp
        bcc next                ; PLP restores C=0
main_store:
        sta (ptr1),y
next:   dec remain
        bne advance
        dec remain+1
        bne advance
        jmp incsp5
advance:
        ldx dir
        lda err
        cpx #$80
        bcs steep
        adc dy                  ; CPX left C clear
        sta err
        bcc step_x
        inc err+1
        bne step_x
        ldy #dx
        sbc (sp),y
        sta err
        lda #0
        iny
        sbc (sp),y
        sta err+1
        bcc step_y              ; crossing remainder < dy <= dx
steep:  ldy #dx
        clc
        adc (sp),y
        bcc save
        sbc dy
        inx
        inx
save:   sta err
        jmp step_y
