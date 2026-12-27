; WARGALAGA II -- more of the title (lot 14): the help, the ships, the
; medals. Included by shop.s. Kept in aux memory at TITLEX_AUX and copied by
; front_run over Memory Station (segment TITLEX, memory TITLEXM), which the
; title never needs. Rules: tools/model.py (SHIPS, MEDALS, medal_values).
;
; HIGHSCORES: the ship in bits 5-6 of the settings, the medals in the two
; bytes after the boards (REC_MEDALS, medal 0 in bit 0 of the first).

.segment "FRONT"                 ; (what the texts leave no room for)
; V: the next ship.
sp_next:
        lda rec_buf+FR_SET
        and #$60
        clc
        adc #$20
        and #$60
        sta fr_tmp
        lda rec_buf+FR_SET
        and #$9F
        ora fr_tmp
        sta rec_buf+FR_SET
        lda #1
        sta rec_dirty
        jmp fr_menu

; The ship on the menu: its name, what it has.
sp_draw:
        lda #17*8
        sta sh_row
        jsr sp_index
        asl                      ; 6 characters a name
        adc fr_tmp
        asl
        adc #<sp_names
        sta ptr
        lda #>sp_names
        adc #0
        sta ptr+1
        ldx #6
        ldy #22
        jsr sh_chars
        lda #18*8
        sta sh_row
        lda #<sp_texts
        sta ptr
        lda #>sp_texts
        sta ptr+1
        jsr sp_index
        tax
:       dex
        bmi :+
        lda ptr
        clc
        adc #SP_TEXT
        sta ptr
        bcc :-
        inc ptr+1
        bra :-
:       ldx #SP_TEXT
        ldy #11
        jsr sh_chars
        jsr combat_load          ; its drawing (lot 15), on an even column
        lda rec_buf+FR_SET
        and #$60
        jsr ship_load
        lda #17*8-2
        sta r_row
        lda #30
        sta r_col
        lda #<ship_s0
        sta src
        lda #>ship_s0
        sta src+1
        lda #SHIP_W
        sta r_w
        lda #SHIP_H
        sta r_h
        jmp rect_sta
; A and fr_tmp = the ship, 0..3; C = 0.
sp_index:
        lda rec_buf+FR_SET
        and #$60
        asl
        rol
        rol
        rol
        and #3
        sta fr_tmp
        clc
        rts

; The game that ended (its state is still there): the medals it wins.
; md_new = how many are new.
md_check:
        lda level                ; levels cleared, 200 at most
        ldx loop
        beq :+
        clc
        adc #100
        dex
        beq :+
        lda #200
:       sta mv
        ldx #MV_BARE-MV_SHIP
:       stz mv+MV_SHIP,x
        dex
        bpl :-
        lda rec_buf+FR_SET       ; the same, on conditions
        and #$60
        beq :+
        lda mv
        sta mv+MV_SHIP
:       lda mode
        cmp #2
        bne :+
        lda mv
        sta mv+MV_ACE
:       lda continues
        bne :+
        lda mv
        sta mv+MV_ONE
:       lda mods
        ora mods+1
        bne :+
        lda mv
        sta mv+MV_BARE
:       lda grazes               ; (99 at most)
        ldx grazes+1
        beq :+
        lda #$99
:       sta mv+MV_GRAZE
        lda novas
        sta mv+MV_NOVA
        lda score+3
        sta mv+MV_SCORE
        lda credits+1
        sta mv+MV_CASH
        ldy #0
        lda mods
        jsr md_count
        lda mods+1
        jsr md_count
        sty mv+MV_MODS
        stz md_new
        ldx #NMEDALS-1
md_try: ldy md_value,x
        lda mv,y
        cmp md_least,x
        bcc :+
        jsr md_bit
        sta fr_tmp
        and rec_buf+REC_MEDALS,y
        bne :+                   ; (won already)
        lda fr_tmp
        ora rec_buf+REC_MEDALS,y
        sta rec_buf+REC_MEDALS,y
        inc md_new
        lda #1
        sta rec_dirty
:       dex
        bpl md_try
        rts
; Y += the bits set in A.
md_count:
        lsr
        bcc :+
        iny
:       cmp #0
        bne md_count
        rts
; Medal X: A = its bit, Y = its byte. Keeps X.
md_bit: phx
        txa
        lsr
        lsr
        lsr
        tay
        txa
        and #7
        tax
        lda col_bit,x
        plx
        rts
.assert MV_LEVEL = 0 && MV_BARE = MV_SHIP + 3, error, "md_check's values"

.segment "TITLEX"
; On GAME BONUSES: new medals.
md_tell:
        lda md_new
        beq :+
        lda #<md_new_txt
        ldy #>md_new_txt
        sta ptr
        sty ptr+1
        jsr sh_texts
        lda #21*8
        sta sh_row
        lda md_new
        ldy #4
        jmp sh_dec2
:       rts
md_new_txt:
        .byte 21, 7, "NEW ON THE MEDALS PAGE (T)", 0, $FF

; T: the page of medals, > before those won, and their number.
md_show:
        lda #<md_txt
        ldy #>md_txt
        sta ptr
        sty ptr+1
        jsr sh_texts
        stz fr_k
        ldx #0
md_line:
        jsr md_bit
        and rec_buf+REC_MEDALS,y
        beq :+
        inc fr_k
        txa
        clc
        adc #12
        asl
        asl
        asl
        sta sh_row
        phx
        lda #'>'
        ldy #3
        jsr sh_putc
        plx
:       inx
        cpx #NMEDALS
        bne md_line
        lda #11*8
        sta sh_row
        lda fr_k
        ldy #14
        jsr sh_dec2
        lda #<900
        sta fr_t
        lda #>900
        sta fr_t+1
        rts

fr_help_txt:
        .byte 11, 2, "<- -> OR J L MOVE, Z X FINE AIM", 0
        .byte 12, 2, "SPACE, APPLE, BUTTON     FIRE", 0
        .byte 13, 2, "HOLD TO FIRE IN EASY OR WITH AUTO", 0
        .byte 14, 2, "4 FAST KILLS FOR NOVA, HOLD FIRE", 0
        .byte 15, 2, "GRAZE A BOMB: +100, THE CHAIN HOLDS", 0
        .byte 16, 2, "S SPEED, B BULLETS, EXTRA: A LIFE", 0
        .byte 17, 2, "ROCK, ? CARD: A SUB-GAME NEXT", 0
        .byte 18, 2, "MODULE AND SHOP EVERY 4 LEVELS", 0
        .byte 19, 2, "BREAK ITS SIDE GUNS OR HIT THE CORE", 0
        .byte 20, 2, "GAME OVER: R RESTART, C CONTINUE", 0
        .byte 21, 2, "P OR BUTTON 1    PAUSE / RESUME", 0
        .byte 22, 2, "S MUSIC, TAB CONTROLS, ESC TITLE", 0
        .byte 23, 2, "STICK HALF WAY FOR FINE AIM", 0
        .byte $FF

.segment "BSS"
mv:       .res 10               ; md_check: MV_*
md_new:   .res 1
.segment "FRONT"
