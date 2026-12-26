; WARGALAGA II -- choosing a module (lot 14): three cards, their effects, the
; build so far. Included by shop.s. Kept in aux memory at DRAFT_AUX and
; copied by shop_run over Memory Station (segment DRAFT, memory DRAFTM), next
; to the shop's routines it uses. Rules: tools/model.py (draft_deal,
; draft_take, draft_reroll, draft_scrap); draft_exit is in logic.s.
;
; Keys: 1 2 3 take a card, arrows and RETURN or SPACE too; R deals three
; others for REROLL credits, ESC takes SCRAP credits instead. Stick: paddle 1
; and button 0.

DR_LINE  = 4                    ; first card's line, 3 lines a card
DR_BUILD = 15

.segment "DRAFT"
draft_screen:
        lda #0                   ; drawing on page 1, shown
        jsr select_page
        lda #<dr_static
        sta ptr
        lda #>dr_static
        sta ptr+1
        jsr sh_texts
        jsr sh_init_stick
        lda #1                   ; a key held since the fight: ignored until
        sta dr_lock              ; every key is up
        lda #$80
        sta DUET_KEYS
        ldy #11                  ; the build: 3 columns of 4 names
dr_own: jsr dr_bit
        and mods,x
        beq :+
        sty dr_m
        tya
        and #3
        clc
        adc #DR_BUILD+1
        asl
        asl
        asl
        sta sh_row
        tya
        lsr
        lsr
        tax
        lda dr_col,x
        jsr dr_name
        ldy dr_m
:       dey
        bpl dr_own
dr_hand:
        jsr draft_deal
dr_cards:
        ldx #0
dr_card:
        phx
        jsr dr_place
        lda d_card,x
        bmi :+                   ; (fewer than three left)
        sta dr_m
        txa
        clc
        adc #'1'
        ldy #4
        jsr sh_putc
        ldx dr_m                 ; its icon (an even column: the colours)
        lda dr_icons,x
        jsr icon_src
        lda sh_row
        sta r_row
        lda #6
        sta r_col
        lda #2
        sta r_w
        lda #OBJ_H
        sta r_h
        jsr rect_sta
        lda #9
        jsr dr_name
        lda sh_row
        clc
        adc #8
        sta sh_row
        ldx dr_m
        lda dr_text_lo,x
        ldy dr_text_hi,x
        ldx #MOD_TEXT
        jsr dr_put
:       plx
        inx
        cpx #DRAFT_CARDS
        bne dr_card
        stz sh_cur
dr_redraw:
        lda #21*8                ; CREDITS dddd
        sta sh_row
        stz sh_lead
        lda credits+1
        ldy #33
        jsr sh_bcd
        lda credits
        jsr sh_bcd_last
        lda #'>'
        jsr dr_cursor
dr_loop:
        jsr sh_tick              ; ~1/30 s
        jsr sound_frame
        jsr dr_input             ; A: 0, 1 up, 2 down, 3 take, 4 scrap,
        beq dr_loop              ; '1'..'3', 'R'
        cmp #4
        beq dr_scrap
        cmp #'R'
        beq dr_reroll
        cmp #'1'
        bcc :+
        sbc #'1'                 ; (carry set)
        tax
        bra dr_take
:       cmp #3
        bne dr_move
        ldx sh_cur
dr_take:
        ldy d_card,x
        bmi dr_loop
        jsr dr_bit
        ora mods,x
        sta mods,x
        lda #EV_NOVA             ; aboard
        tsb snd_ev
        rts
dr_scrap:
        lda #<SCRAP
        ldy #>SCRAP
        jmp credit
dr_move:
        pha
        lda #' '
        jsr dr_cursor
        plx
        lda sh_cur
        dex
        beq :+                   ; up
        inc a
        cmp #DRAFT_CARDS
        bcc :++
        lda #0
        bra :++
:       dec a
        bpl :+
        lda #DRAFT_CARDS-1
:       sta sh_cur
        bra dr_redraw
dr_reroll:
        lda credits
        cmp #<REROLL
        lda credits+1
        sbc #>REROLL
        bcs :+
        lda #EV_SHOT             ; too poor
        tsb snd_ev
        bra dr_loop
:       sed                      ; (REROLL: whole hundreds)
        lda credits+1
        sbc #>REROLL
        sta credits+1
        cld
        lda #DR_LINE*8           ; the old cards off
        sta r_row
        lda #2
        sta r_col
        lda #36
        sta r_w
        lda #9*8
        sta r_h
        jsr rect_clr
        jmp dr_hand
.assert <REROLL = 0, error, "dr_reroll: the high byte only"

; The rules: three modules still missing, distinct, $FF once none is left.
draft_deal:
        lda mods
        sta dr_seen
        lda mods+1
        sta dr_seen+1
        ldx #0
dd_card:
        lda #$FF
        sta d_card,x
        lda dr_seen
        cmp #<MODS_ALL
        bne :+
        lda dr_seen+1
        cmp #>MODS_ALL
        beq dd_next
:       stx dr_x
dd_try: ldy #8                   ; rand8 shifts one bit a call: eight make a
:       jsr rand8                ; new byte (one: 41 hands out of 220 came up).
        dey                      ; Not in the pool: drawn again, every module
        bne :-                   ; has the same chance
        and #15
        cmp #NMODS
        bcs dd_try
        tay
        jsr dr_bit
        and dr_seen,x
        bne dd_try
        lda tmp
        ora dr_seen,x
        sta dr_seen,x
        ldx dr_x
        tya
        sta d_card,x
dd_next:
        inx
        cpx #DRAFT_CARDS
        bne dd_card
        rts

; Module Y: A (and tmp) = its bit, X = its byte. Keeps Y.
dr_bit: tya
        and #7
        tax
        lda col_bit,x
        sta tmp
        ldx #0
        cpy #8
        bcc :+
        inx
:       lda tmp
        rts

; Card X -> sh_row. Keeps X.
dr_place:
        txa
        asl
        sta tmp
        txa
        adc tmp
        adc #DR_LINE
        asl
        asl
        asl
        sta sh_row
        rts

; Character A left of the current card.
dr_cursor:
        pha
        ldx sh_cur
        jsr dr_place
        pla
        ldy #2
        jmp sh_putc

; Module dr_m's name at column A, line sh_row.
dr_name:
        pha
        lda dr_m                 ; names of 9: 8 m + m
        asl
        asl
        asl
        adc dr_m
        adc #<dr_names
        sta ptr
        lda #>dr_names
        adc #0
        sta ptr+1
        ply
        ldx #MOD_NAME
        jmp sh_chars

; X characters from Y A (high, low) under a card's name.
dr_put: sta ptr
        sty ptr+1
        ldy #9
        jmp sh_chars

dr_input:
        lda dr_lock
        beq :+
        bit $C010                ; (acknowledged; bit 7: a key is down)
        bmi dr_none
        stz dr_lock
:       lda $C000
        bmi :+
        jmp sh_stick
:       bit $C010
        and #$7F
        cmp #'a'
        bcc :+
        and #$DF
:       cmp #'R'
        beq dr_key
        cmp #'1'
        bcc :+
        cmp #'1'+DRAFT_CARDS
        bcc dr_key
:       ldx #sh_keys_end-sh_keys-1
:       cmp sh_keys,x
        beq :+
        dex
        bpl :-
dr_none:
        lda #0
        rts
:       lda sh_acts,x
dr_key: tax                      ; (Z = 0: a code is never 0)
        rts

dr_col:   .byte 3, 15, 27
dr_static:
        .byte 1, 12, "CHOOSE A MODULE", 0
        .byte DR_BUILD, 3, "YOUR BUILD", 0
        .byte 21, 3, "R    3 OTHERS, 100 CREDITS", 0
        .byte 22, 3, "ESC  NONE, +150 CREDITS", 0
        .byte 23, 3, "1 2 3 OR ARROWS AND RETURN", 0
        .byte $FF

.segment "BSS"
dr_lock:  .res 1
dr_m:     .res 1
dr_x:     .res 1
dr_seen:  .res 2
.segment "SHOP"
