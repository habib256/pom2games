; VERHILLE Arnaud — GPL-3.0. Shared DHGR point address, bank and mask.
.include "dhgr_pixel_address.inc"
.export dhgr_locate
.import _dhgr_base, dhgr_rowlo, dhgr_rowhi, _dhgr_cellbyte, _dhgr_cellphase
.importzp sp, ptr1, tmp1, tmp2
.rodata
; Cell phase + (x & 3) = 0..9; bits 7..9 are bits 0..2 of the next byte.
bitmask: .byte 1,2,4,8,16,32,64,1,2,4
.code
; Private entry shared by read and write. A = scanline, Y = stack offset
; of x high (low at Y-1). A=0/Z=1 off-screen. Otherwise A=tmp2=mask,
; C=1 main or C=0 aux, Y=page column, ptr1=draw-page scanline.
dhgr_locate:
        cmp #192
        bcs @out
        sta tmp1
        lda (sp),y
        tax
        dey
        lda (sp),y
        cpx #2
        bcc @in
        bne @out
        cmp #<560
        bcs @out
@in:    dhgr_pixel_cell
        ldy tmp1
        dhgr_scanline_address
        sta ptr1+1
        dhgr_pixel_phase
        lda bitmask,y
        sta tmp2
        cpy #7                  ; C = the bit lies in the next byte
        lda _dhgr_cellbyte,x
        adc #0
        lsr                     ; C = odd byte = main bank
        tay
        lda tmp2                ; a valid mask is always nonzero
        rts
@out:   lda #0
        rts
