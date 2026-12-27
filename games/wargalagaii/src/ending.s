; WARGALAGA II -- the ending (lot 15): DOOM beaten at level 100 of a real
; game. The four bosses go down again one by one, the score takes the prize,
; the ship flies home; then RETURN (or the button) flies on into the next
; loop, ESC retires: the title, with the end bonuses and the records.
; Included by shop.s. Kept in aux memory at ENDING_AUX, copied by shop_run
; over Memory Station (segment ENDING, memory ENDM), next to the shop's
; routines. next_level (logic.s) raised `ending` and has already set the
; next loop up. Rules: tools/model.py (next_level, ending_exit).

EN_ROW   = 24                   ; the bosses' top row
EN_TOP   = 66                   ; the ship's way up the right side
EN_LOW   = 180
EN_COL   = 36
EN_END   = 29                   ; the values end left of this column
en_ship  = dr_m                 ; (the draft's scratch: never both)
en_lock  = dr_lock
en_boss  = dr_x

.segment "ENDING"
ending_screen:
        stz ending
        lda #0                   ; drawing on page 1, shown
        jsr select_page
        lda #CUE_WIN
        sta music_request
        lda #$FF                 ; iobuf serves the bosses: the next level's
        sta pack_loaded          ; second species again
        stz DUET_KEYS            ; no key hurries the bosses' fall
        lda #$80
        sta en_lock              ; a key held since the fight: ignored
        lda #EN_LOW
        sta en_ship
        lda mult                 ; the prize, whatever the multiplier
        pha
        lda #1
        sta mult
        lda #>ENDING_PRIZE
        sta pts_hi
        lda #^ENDING_PRIZE
        sta pts_top
        lda #<ENDING_PRIZE
        jsr add_points3
        pla
        sta mult
        lda #<en_static
        sta ptr
        lda #>en_static
        sta ptr+1
        jsr sh_texts
        jsr en_values
        ldx #3                   ; the four bosses
:       stx en_boss
        jsr en_fetch
        jsr en_rect
        jsr rect_sta
        ldx en_boss
        dex
        bpl :-
        lda #20
        jsr en_ticks
        ldx #0
en_down:                         ; each flickers under fire: 6 EORs
        stx en_boss
        jsr en_fetch
        lda #6
:       pha
        jsr en_rect
        jsr eor_rect
        lda #EV_KILL
        tsb snd_ev
        lda #3
        jsr en_ticks
        pla
        dec a
        bne :-
        lda #7*8                 ; its name
        sta sh_row
        lda en_boss
        asl
        asl
        adc #<boss_names
        sta ptr
        lda #>boss_names
        adc #0
        sta ptr+1
        ldx en_boss
        lda en_cols,x
        adc #3
        tay
        ldx #4
        jsr sh_chars
        lda #8
        jsr en_ticks
        ldx en_boss
        inx
        cpx #4
        bne en_down
        lda #$80                 ; now a key cuts the speaker's slices short
        sta DUET_KEYS
        jsr sh_init_stick        ; (a button held: released first)
en_loop:
        lda #1
        jsr en_ticks
        lda en_lock
        beq :+
        bit $C010                ; (acknowledged; bit 7: a key is down)
        bmi en_loop
        stz en_lock
:       jsr sh_input
        cmp #3                   ; RETURN, SPACE, the button
        beq en_done
        cmp #4
        bne en_loop
        inc quit                 ; ESC: retired, to the title
en_done:
        rts

; Boss X -> iobuf (its drawing at shift 0).
en_fetch:
        lda #<iobuf
        sta af_dst
        lda #>iobuf
        sta af_dst+1
        lda #BOSS_SHIFT
        sta af_len
        stz af_len+1
        txa
        clc
        adc #>BOSS_AUX
        tay
        lda #<BOSS_AUX
        jmp aux_fetch
; The rectangle of boss en_boss.
en_rect:
        ldx en_boss
        lda en_cols,x
        sta r_col
        lda #EN_ROW
        sta r_row
        lda #BOSS_W
        sta r_w
        lda #BOSS_H
        sta r_h
        lda #<iobuf
        sta src
        lda #>iobuf
        sta src+1
        rts

; A ticks of ~1/30 s, the ship climbing.
en_ticks:
        pha
        jsr sh_tick
        jsr sound_frame
        lda #EN_COL
        sta r_col
        lda #SHIP_W
        sta r_w
        lda en_ship
        clc                      ; the two rows it leaves
        adc #SHIP_H-2
        sta r_row
        lda #2
        sta r_h
        lda en_ship
        cmp #EN_TOP
        bne :+
        sta r_row                ; at the top: all of it, up again
        lda #SHIP_H
        sta r_h
        lda #EN_LOW+2
        sta en_ship
:       jsr rect_clr
        dec en_ship
        dec en_ship
        lda en_ship
        sta r_row
        lda #SHIP_H
        sta r_h
        lda #<ship_s0
        sta src
        lda #>ship_s0
        sta src+1
        jsr rect_sta
        pla
        dec a
        bne en_ticks
        rts

; The run's numbers.
en_values:
        lda #12*8                ; the ship
        sta sh_row
        lda rec_buf+FR_SET
        and #$60
        lsr                      ; 6 characters a name: * 32 -> * 4 + * 2
        lsr
        lsr
        sta tmp
        lsr
        adc tmp
        adc #<en_names
        sta ptr
        lda #>en_names
        adc #0
        sta ptr+1
        ldx #6
        ldy #EN_END-6
        jsr sh_chars
        ldy #EN_END-8
        jsr en_line
        lda score+3
        jsr sh_bcd
        lda score+2
        jsr sh_bcd
        lda score+1
        jsr sh_bcd
        lda score
        jsr sh_bcd_last
        ldy #EN_END-2
        jsr en_line
        lda rank
        jsr sh_dec2
        ldy #EN_END-4
        jsr en_line
        lda grazes+1
        jsr sh_bcd
        lda grazes
        jsr sh_bcd_last
        ldy #EN_END-3
        jsr en_line
        lda novas
        jsr sh_dec3
        ldy #EN_END-2
        jsr en_line
        lda continues
        jsr sh_dec2
        ldy #EN_END-3
        jsr en_line
        lda loop
        jmp sh_dec3
; The next line, no digit yet. Keeps Y.
en_line:
        lda sh_row
        clc
        adc #8
        sta sh_row
        stz sh_lead
        rts

en_cols:  .byte 0, 10, 20, 30   ; even: the colours
en_static:
        .byte 1, 5, "DOOM FALLS. THE GALAXY IS FREE", 0
        .byte 9, 5, "ALL 100 LEVELS CLEARED", 0
        .byte 10, 5, "VICTORY BONUS     100000", 0
        .byte 12, 5, "SHIP", 0
        .byte 13, 5, "SCORE", 0
        .byte 14, 5, "RANK", 0
        .byte 15, 5, "GRAZES", 0
        .byte 16, 5, "NOVAS", 0
        .byte 17, 5, "CONTINUES", 0
        .byte 18, 5, "LOOPS", 0
        .byte 20, 5, "THE ENEMY REGROUPS, FASTER", 0
        .byte 22, 5, "RETURN  FLY ON", 0
        .byte 23, 5, "ESC     RETIRE A HERO", 0
        .byte $FF
