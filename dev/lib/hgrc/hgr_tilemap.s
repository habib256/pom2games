; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_tilemap_init(ctx,map,tiles,count): A/X=count; stack=tiles,map,ctx.
; Validate the borrowed 960-byte map before committing its six-byte context.
.export _hgr_tilemap_init
.import addysp
.importzp sp, ptr1, ptr2, tmp1, tmp2
; Walk the six-byte argument frame backwards. On exit Y points to
; the next high byte. Carry from the count check stays set.
.macro previous_pointer dest
        lda (sp),y
        sta dest+1
        dey
        lda (sp),y
        sta dest
        ora dest+1
        beq reject
        dey
.endmacro
.code
reject:
        lda #0
finish:
        ldx #0
        ldy #6
        jmp addysp
_hgr_tilemap_init:
        cpx #2
        bcs reject
        sta tmp1
        stx tmp2
        cmp #1
        txa
        sbc #0                 ; high byte of count - 1 must be zero
        bne reject             ; valid range 1..256 leaves C set
        ldy #5
        previous_pointer ptr2
        previous_pointer ptr1
        lda (sp),y
        dey
        ora (sp),y
        beq reject
        lda tmp1
        beq commit             ; only 256 has a valid zero low byte
        sbc #1                 ; pointer checks kept C, A = maximum valid ID
        ldx #3
page:
        .repeat 4
        cmp (ptr1),y
        bcc reject
        iny
        .endrepeat
        bne page
        inc ptr1+1             ; keep the original low byte across each 256 IDs
        dex
        bne page
tail:
        .repeat 2
        cmp (ptr1),y
        bcc reject
        iny
        .endrepeat
        cpy #192               ; three 256-byte blocks plus 192 = 960
        bne tail
commit:
        ; Only the map high byte needs reloading after the scan.
        ldy #0
        lda ptr1
        sta (ptr2),y
        ldy #3
        lda (sp),y
        ldy #1
        sta (ptr2),y
        dey
        lda (sp),y
        ldy #2
        sta (ptr2),y
        dey
        lda (sp),y
        ldy #3
        sta (ptr2),y
        iny
        lda tmp1
        sta (ptr2),y
        iny
        lda tmp2
        sta (ptr2),y
        lda #1
        jmp finish
