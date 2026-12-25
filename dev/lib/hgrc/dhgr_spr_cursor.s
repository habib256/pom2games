; VERHILLE Arnaud — GPL-3.0. DHGR one-pass save-under cursor (dhgr.h
; dhgr_cursor; the outside-the-area part of dhgr_spr_overlay, called by
; dhgr_spr_update through the JMP dhgr_spr_overlay.s installs). A cursor is
; w x h interleaved bytes (bx 0..79, aux even) ORed with bits; the bytes it
; covers are saved in `under` (2 x the largest w * h used), the next
; position's right after them (or at `under` again once those are free).
; One pass over old U new: each byte is read once (the saved copy when the old cursor covered it, else the screen),
; saved if the new cursor covers it, then written once: restored or ORed.
; Bytes in the excluded box (the compositor's area: groups eg0..eg1, rows
; ey0..ey1) are skipped. IRQs masked only around each banked access.
; Saved/source pointers are biased by -bx once, then advanced only after a
; row covered by their box. Rows between the boxes touch neither buffer.
; A/X/Y, ptr1-ptr4, tmp1-tmp4 destroyed; non-reentrant, never from an IRQ.
.include "dhgr_spr_segment.inc"
.include "apple2.inc"
.export _dhgr_cursor, dhgr_spr_pass
.import cur_nbx, cur_ny, cur_nw, cur_nh, cur_bits, cur_under, cur_obx, cur_args, cur_take
.import _dhgr_spr_ag0, _dhgr_spr_ag1, _dhgr_spr_ay0, _dhgr_spr_ay1
.import _dhgr_base, dhgr_rowlo, dhgr_rowhi
.importzp ptr1, ptr2, ptr3, ptr4, tmp1, tmp2, tmp3, tmp4, aux_read
DOUBLE .set 0
.if .defined(DHGR_SPR_DOUBLE)
.if DHGR_SPR_DOUBLE
DOUBLE .set 1
.endif
.endif
.if DOUBLE
.import cur_bank
.endif

.bss
ex0:    .res 1                  ; excluded byte interval [ex0,ex1)
ex1:    .res 1                  ; 0 for standalone cursor calls
obx = cur_obx                   ; on screen: bx, y, w, h (dhgr_spr_update.s,
oy = cur_obx + 1                ; cleared by dhgr_spr_init; ow = 0: nothing)
ow = cur_obx + 2
oh = cur_obx + 3
.if DOUBLE
osave = cur_obx + 4             ; (contiguous: swapped with cur_bank)
.else
osave:  .res 2                  ; the half holding its saved bytes
.endif
nsave:  .res 2
ub1:    .res 1                  ; exclusive end of the current row
row:    .res 1
uy1:    .res 1                  ; exclusive bottom of the union
xrow:   .res 1                  ; first byte after the excluded span, or 0
.if DOUBLE
bank:   .res 1                  ; 0 or 6: this page's cur_bank entry
usave:  .res 2                  ; cur_under during page 2's pass
.endif

dhgr_spr_segment "CODE"

.if DOUBLE
; DHGR_SPR_DOUBLE: each page has its own cursor on screen (obx..oh, osave
; in cur_bank: 6 bytes a page) and its own saved bytes: page 1 from
; `under`, page 2 from under + 254 (under: 254 + 2 x the largest w x h).
dhgr_spr_pass:
        lda cur_under
        sta usave
        lda cur_under+1
        sta usave+1
        ldx #0
        bit _dhgr_base
        bvc :+                  ; page 1 ($20)
        ldx #6
        lda cur_under
        clc
        adc #254
        sta cur_under
        bcc :+
        inc cur_under+1
:       stx bank
        jsr swap
        jsr pass
        ldx bank
        jsr swap
        lda usave
        sta cur_under
        lda usave+1
        sta cur_under+1
        rts
; Exchange the live cursor (cur_obx, osave) with cur_bank + X.
swap:   ldy #0
:       lda cur_bank,x
        pha
        lda cur_obx,y
        sta cur_bank,x
        pla
        sta cur_obx,y
        inx
        iny
        cpy #6
        bne :-
        rts
.endif
; dhgr_spr_update's pass: the compositor's area excluded. Nothing to do
; when the old box (if any) and the new one (if any) lie inside the area.
.if DOUBLE
pass:
.else
dhgr_spr_pass:
.endif
        lda _dhgr_spr_ag0
        asl
        asl
        sta ex0
        lda _dhgr_spr_ag1
        asl
        asl
        clc
        adc #4
        sta ex1
        .assert cur_obx = cur_nbx + 8, lderror, "cursor box layout"
        ldx #8                  ; old box follows the eight wanted fields
        jsr inside
        bcc @pass
        ldx #0
        jsr inside
        bcc @pass
        lda #0                  ; nothing saved outside the area
        sta ow
        rts
@pass:  jmp dhgr_cursor_core

; C set for a hidden box or one entirely inside the compositor area.
inside: lda cur_nw,x
        beq @yes
        lda cur_ny,x
        cmp _dhgr_spr_ay0
        bcc @no
        clc
        adc cur_nh,x
        sbc #0                  ; last row (C = 0)
        cmp _dhgr_spr_ay1
        beq :+
        bcs @no
:       lda cur_nbx,x
        cmp ex0
        bcc @no
        clc
        adc cur_nw,x
        cmp ex1
        beq @yes
        bcs @no
@yes:   sec
        rts
@no:    clc
        rts

; void dhgr_cursor(bx, y, w, h, bits, under): move/show (w > 0) or hide.
; Nothing excluded. under: 2 * w * h bytes; change w * h only while hidden.
_dhgr_cursor:
        jsr cur_args
        jsr cur_take
        lda #0
        sta ex1
        ; fall through

; cur_* in, the excluded box set: one pass, then the new state.
dhgr_cursor_core:
@valid: ; where the new saved bytes go: under, or right after the old
        ; ones if they are there (under: 2 x the largest w x h used)
        lda cur_under
        ldx cur_under+1
        ldy ow
        beq @half
        cmp osave
        bne @half
        cpx osave+1
        bne @half
        ldy oh                  ; under + the old w * h
        lda #0
        clc
:       adc ow
        dey
        bne :-
        clc
        adc cur_under
        bcc @half
        inx
@half:  sta nsave
        stx nsave+1
        ; union of the old and new boxes
        lda #$FF
        sta row
        lda #0
        sta uy1
        lda ow
        beq @new
        lda oy
        sta row
        clc
        adc oh
        sta uy1
        lda osave              ; old saved row, biased by -obx
        sec
        sbc obx
        sta ptr2
        lda osave+1
        sbc #0
        sta ptr2+1
@new:   lda cur_nw
        beq @union
        lda nsave              ; new saved and source rows, biased by -nbx
        sec
        sbc cur_nbx
        sta ptr3
        lda nsave+1
        sbc #0
        sta ptr3+1
        lda cur_bits
        sec
        sbc cur_nbx
        sta ptr4
        lda cur_bits+1
        sbc #0
        sta ptr4+1
        lda cur_ny
        cmp row
        bcs :+
        sta row
:       clc
        adc cur_nh
        cmp uy1
        bcc @union
        sta uy1
@union: lda row
        cmp uy1
        bcc rows
        jmp done

; The two exclusive right edges double as presence flags. An inactive
; box ends at zero. Start at the first covered byte on this row only.
rows:   lda #0
        sta tmp3
        sta tmp4
        ldx #$FF
        lda ow
        beq @newrow
        lda row
        sec
        sbc oy
        cmp oh
        bcs @newrow
        ldx obx
        txa
        clc
        adc ow
        sta tmp3
        sta ub1
@newrow:
        lda cur_nw
        beq @rowok
        lda row
        sec
        sbc cur_ny
        cmp cur_nh
        bcs @rowok
        lda cur_nbx
        cpx cur_nbx
        bcc :+
        tax
:       clc
        adc cur_nw
        sta tmp4
        cmp tmp3
        bcc @rowok
        sta ub1
@rowok: cpx #$FF
        bne @covered
        ; A gap between disjoint boxes. Exactly one starts below us.
        lda oy
        cmp row
        bcs :+
        lda cur_ny
:       sta row
        jmp rows
@covered:
        lda #0
        sta xrow
        lda ex1
        beq @screen_row
        ldy row
        cpy _dhgr_spr_ay0
        bcc @screen_row
        lda _dhgr_spr_ay1
        cmp row
        bcc @screen_row
        lda ex1
        sta xrow
@screen_row:
        ldy row
        lda dhgr_rowlo,y
        sta ptr1
        lda dhgr_rowhi,y
        ora _dhgr_base
        sta ptr1+1

        jmp bytes
gap:
        ; Between disjoint spans, jump straight to the second one.
        cpx obx
        bcc :+
        ldx cur_nbx
        bcs bytes
:       ldx obx
        bcc bytes
bytes:  cpx xrow
        bcs @check
        cpx ex0
        bcs next_byte
@check: lda #0                  ; bit 7: old covers X, bit 6: new does
        cpx tmp3
        bcs @notold
        cpx obx
        bcc @notold
        lda #$80
@notold:
        cpx tmp4
        bcs @notnew
        cpx cur_nbx
        bcc @notnew
        ora #$40
@notnew:
        sta tmp1
        bit tmp1
        beq gap
        bpl @screen
        txa
        tay
        lda (ptr2),y            ; saved by the old box, V still marks new
        bvc @write
        jmp @save
@screen:
        txa
        lsr a
        tay
        bcs @main
        php
        sei
        jsr aux_read
        plp
        jmp @read
@main:  lda (ptr1),y
@read:  and #$7F
        stx tmp1
        ldy tmp1
@save:  sta tmp2
        sta (ptr3),y
        lda (ptr4),y
        and #$7F
        ora tmp2
@write: sta tmp2
        txa
        lsr a
        tay
        lda tmp2
        bcs @wmain
        php
        sei
        sta RAMWRTON
        sta (ptr1),y
        sta RAMWRTOFF
        plp
        jmp next_byte
@wmain: sta (ptr1),y
next_byte:
        inx
        cpx ub1
        bcc bytes
        inc row
        lda row
        cmp uy1
        bcs done
        lda tmp3                ; advance only the active boxes
        beq @new_pointer
        lda ptr2
        clc
        adc ow
        sta ptr2
        bcc @new_pointer
        inc ptr2+1
@new_pointer:
        lda tmp4
        beq @row_ready
        lda ptr3
        clc
        adc cur_nw
        sta ptr3
        bcc :+
        inc ptr3+1
:       lda ptr4
        clc
        adc cur_nw
        sta ptr4
        bcc @row_ready
        inc ptr4+1
@row_ready:
        jmp rows
done:   lda cur_nw              ; the new state
        sta ow
        lda cur_nbx
        sta obx
        lda cur_ny
        sta oy
        lda cur_nh
        sta oh
        lda nsave
        sta osave
        lda nsave+1
        sta osave+1
        rts

