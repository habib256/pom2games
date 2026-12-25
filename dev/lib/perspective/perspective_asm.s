; VERHILLE Arnaud — GPL-3.0. Fixed-camera projection, NMOS6502/cc65.
; Fastcall AX=out; C stack y,x lo/hi,camera lo/hi. Consume five bytes.
; Main RAM/ZP, D=0, not reentrant/IRQ-callable. ptr1..ptr4,tmp1..tmp4
; clobbered; no private state, self modification, bank or IRQ changes.
.export _a2_perspective_project
.import incsp5
.importzp sp,ptr1,ptr2,ptr3,ptr4,tmp1,tmp2,tmp3,tmp4
.code
_a2_perspective_project:
        sta ptr4
        stx ptr4+1
        ora ptr4+1
        beq @reject
@camera:
        ldy #3
        lda (sp),y
        sta ptr1
        iny
        lda (sp),y
        sta ptr1+1
        ora ptr1
        beq @reject
        ldy #0
        lda (ptr1),y
        sta ptr2
        iny
        lda (ptr1),y
        sta ptr2+1
        ora ptr2
        beq @reject
        iny
        lda (ptr1),y
        sta ptr3
        iny
        lda (ptr1),y
        sta ptr3+1
        ora ptr3
        beq @reject
        ; Use tmp1..2 as a pointer only until screen_y has been read.
        .assert tmp2 = tmp1 + 1, lderror, "cc65 tmp1/tmp2 must be consecutive"
        iny
        lda (ptr1),y
        sta tmp1
        iny
        lda (ptr1),y
        sta tmp2
        ora tmp1
        beq @reject
        iny
        lda (ptr1),y
        beq @reject
        cmp #193
        bcs @reject
        ; Carry is clear. rows-depth-1 borrows iff the depth is outside.
        ldy #0
        sbc (sp),y
        bcc @reject
        ldy #2
        lda (sp),y
        tax
        beq @xvalid
        cmp #2
        bcs @reject
        dey
        lda (sp),y
        cmp #24
        bcs @reject
@xvalid:
        ldy #0
        lda (sp),y
        tay
        lda (tmp1),y
        cmp #192
        bcc @screen_ok
; Central return keeps every validation branch within the relative range.
@reject:
        lda #0
        tax
        jmp incsp5
@screen_ok:
        sta tmp4
        lda (ptr2),y
        sta tmp2
        tya
        asl
        tay
        bcc @shift
        inc ptr3+1
@shift:
        lda (ptr3),y
        sta ptr1
        iny
        lda (ptr3),y
        sta ptr1+1
        beq @input
        cmp #2
        bcs @reject
        lda ptr1
        cmp #24
        bcs @reject
@input:
        ; X still holds x.high. Zero scale encodes the identity.
        ldy #1
        lda (sp),y
        ldy tmp2
        beq @sum
        sta tmp3
        lda #0
        ldy #8
@multiply:
        lsr tmp3
        bcc @halve
        clc
        adc tmp2
@halve:
        ror a
        dey
        bne @multiply
        ; A = high(x.low * scale). Add scale once for x >= 256.
        dex
        bmi @restore_high
        clc
        adc tmp2
        bcc @sum
@restore_high:
        ; $ff -> 0 for x < 256, or 0 -> 1 on carry out.
        inx
@sum:
        clc
        adc ptr1
        tay
        txa
        adc ptr1+1
        tax
        beq @store
        cmp #2
        bcs @reject
        cpy #24
        bcs @reject
@store:
        tya
        ldy #0
        sta (ptr4),y
        iny
        txa
        sta (ptr4),y
        iny
        lda tmp4
        sta (ptr4),y
        lda #1
        ldx #0
        jmp incsp5
