; Shared source, separately assembled archive members for each HUD format.
; cc65 fastcall ABI: value in A/X, field on software stack. Main RAM/ZP, D=0.
; No drawing from IRQ. A/X return changed cells or $FF; field layout unchanged.
.import popax, _hgr_get_draw_page, _hgr_utoa
.macpack longbranch
.importzp tmp1
.importzp ptr3, _hgr_u_lo, _hgr_u_hi, _hgr_u_ptr
.importzp _hgr_g_col, _hgr_g_bit, _hgr_g_y
.if HUD_SMALL
MAX_DIGITS = 5
.import _hgr_hud8_cell_run
cell_run = _hgr_hud8_cell_run
.else
MAX_DIGITS = 14
.import _hgr_hud_cell_run, _hgr_hud_cell_width, _hgr_build_rows
cell_run = _hgr_hud_cell_run
.endif
.bss
.if !HUD_SMALL
field: .res 2
.endif
value: .res 2
number: .res 6
width: .res 1
pagebit: .res 1
valid: .res 1
value_offset: .res 1
digits_offset: .res 1
leading: .res 1
index: .res 1
changed: .res 1
character: .res 1
steps = tmp1                    ; dead before any cell or table call
.code
.if !HUD_SMALL
field_ptr:
        lda field
        sta ptr3
        lda field+1
        sta ptr3+1
        rts
.endif
hud_putu:
        sta value
        stx value+1
        jsr popax
        .if HUD_SMALL
        sta tmp1                ; transient pointer low; IRQs preserve scratch
        txa
        ora tmp1
        .else
        sta field
        stx field+1
        ora field+1
        .endif
        bne nonnull
bad:
        lda #$ff
        ldx #0
        rts
nonnull:
.if !HUD_SMALL
        jsr field_ptr
.else
        lda tmp1
        sta ptr3
        stx ptr3+1
.endif
        ldy #3
        lda (ptr3),y
        beq bad
        cmp #MAX_DIGITS+1
        bcs bad
        sta width
        jsr _hgr_get_draw_page
        cmp #2
        beq page2
        lda #1
        sta pagebit
        lda #5
        sta value_offset
        lda #9
        bne offsets
page2:
        lda #2
        sta pagebit
        lda #7
        sta value_offset
        lda #9+MAX_DIGITS
offsets:
        sta digits_offset
        ; The page getter preserves ptr3, which still addresses this field.
        ldy #4
        lda (ptr3),y
        and pagebit
        sta valid
        beq convert
        ldy value_offset
        lda (ptr3),y
        cmp value
        bne changed_value
        iny
        lda (ptr3),y
        cmp value+1
        bne changed_value
        lda #0
        tax
        rts
changed_value:
        ; A page usually sees +1 or +2. Subtract the cached word first
        ; so a wrap, decrement or larger change uses normal conversion.
        ldy value_offset
        sec
        lda value
        sbc (ptr3),y
        sta steps
        iny
        lda value+1
        sbc (ptr3),y
        bcc convert
        bne convert
        lda steps
        cmp #3
        bcs convert

        ; Only the suffix reached by the carry changes. Stage it backwards
        ; in number[0..4] and draw it forwards in normal screen order.
        ; A non-wrapping 16-bit increment cannot need a sixth digit.
        lda width
        sta index
        adc digits_offset        ; C=0 from CMP #3
        tay
        ldx #5
add_digit:
        dey
        dex
        dec index
        lda (ptr3),y
        cmp #' '
        bne numeric
        lda #'0'
numeric:
        clc
        adc steps
        cmp #':'
        bcc highest
        sbc #10
        sta number,x
        lda #1
        sta steps
        cpy digits_offset
        bne add_digit
        jmp bad                 ; overflow leaves the image and history intact
highest:
        sta number,x
        lda #0
        sta valid               ; every staged digit needs painting
        lda width
        sec
        sbc #5                  ; signed base of the right-aligned buffer
        jmp fits
convert:
        lda value
        sta _hgr_u_lo
        lda value+1
        sta _hgr_u_hi
        lda #<number
        sta _hgr_u_ptr
        lda #>number
        sta _hgr_u_ptr+1
        jsr _hgr_utoa
        sty leading
        lda #0
        sta index
        lda width
        sec
        sbc leading
        bcs fits
        jmp bad
fits:
        sta leading
.if !HUD_SMALL
        jsr _hgr_build_rows
.endif
        ; Advance directly to the first changed cell. Validated field
        ; geometry bounds the displacement to 32 or 234 pixels.
        lda index
        asl
.if !HUD_SMALL
        sta tmp1
        asl
.endif
        asl
        asl
.if !HUD_SMALL
        adc tmp1                ; 18*index, C=0
.endif
        ldy #0
        adc (ptr3),y
        tax
        iny
        lda (ptr3),y
        adc #0
        beq low_x
        txa
        adc #4                  ; x = 256+low = 36*7 + 4+low
        ldx #35
        bne divide7
low_x:
        txa
        ldx #$ff
        sec
divide56:
        inx
        sbc #56
        bcs divide56
        adc #56
        tay
        txa
        asl
        asl
        asl
        tax
        dex
        tya
divide7:
        sec
subtract7:
        inx
        sbc #7
        bcs subtract7
        adc #7
        sta _hgr_g_bit
        stx _hgr_g_col
        ldy #2
        lda (ptr3),y
        sta _hgr_g_y
        lda #0
        sta changed
cells:
        lda index
        sec
        sbc leading             ; signed offset in -13..4
        bmi space
        tax
        lda number,x
        bne selected            ; always an ASCII digit
space:
        lda #$20
selected:
        sta character
        lda valid
        beq paint
        lda digits_offset
        clc
        adc index
        tay
        lda (ptr3),y
        cmp character
        beq next
paint:
.if !HUD_SMALL
        lda index
        clc
        adc #1
        cmp width
        beq last_cell
        lda #18
        bne internal
last_cell:
        lda #16
internal:
        sta _hgr_hud_cell_width
.endif
        lda character
        jsr cell_run
.if !HUD_SMALL
        jsr field_ptr           ; the 16x16 cell borrows ptr3 for masks/row
.endif
        lda digits_offset
        clc
        adc index
        tay
        lda character
        sta (ptr3),y
        inc changed
next:
        inc index
        lda index
        cmp width
        beq done
.if HUD_SMALL
        inc _hgr_g_col
        inc _hgr_g_bit
        lda _hgr_g_bit
        cmp #7
        bcc cells
        lda #0
        sta _hgr_g_bit
        inc _hgr_g_col
.else
        lda _hgr_g_bit
        clc
        adc #4
        cmp #7
        bcc phase
        sbc #7
phase:
        sta _hgr_g_bit
        lda _hgr_g_col
        adc #2                  ; C=1 after wrap, C=0 otherwise
        sta _hgr_g_col
.endif
        jmp cells
done:
        ldy value_offset
        lda value
        sta (ptr3),y
        iny
        lda value+1
        sta (ptr3),y
        ldy #4
        lda (ptr3),y
        ora pagebit
        sta (ptr3),y
        lda changed
        ldx #0
        rts
