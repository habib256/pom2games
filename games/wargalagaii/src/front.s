; WARGALAGA II -- the title screen (lot 9): its menu, the high scores, the
; help, a new record's initials, the HIGHSCORES file. Included by shop.s:
; in the overlay with the shop and Memory Station (memory SHOPM, run at
; $4000), copied there by front_run while page 1 shows. The fixed screens'
; routines are the shop's (sh_texts, sh_putc, sh_tick...).
;
; Page 1: the title picture (tools/title.py, LZ4FH-packed) on rows
; 0..PANEL_TOP-1, a panel below: menu, high scores or help, in turn while
; nobody plays (menu, scores, then the demo). Keys: RETURN, SPACE or button
; 0 plays; J (or TAB) keyboard / joystick; M the mode; S
; sound; H help; B pickup guide; ESC quits to ProDOS (elsewhere than the menu: back to the
; menu).
;
; All four modes are available immediately. HIGHSCORES byte 2:
; bit 0 joystick, bits 1-2 legacy flags, bits 3-4 chosen mode, bits 5-6
; the ship (titlex.s: the ships, the medals, the help).
;
; HIGHSCORES stores 8 entries per mode (tools/records.py). Read once,
; written after a new record or a change in controls or mode. A missing
; file is created. A write-protected disk only gets a message.

PANEL_LINE = 11
PANEL_TOP  = PANEL_LINE * 8      ; (tools/title.py: PANEL_TOP)
FR_MENU    = 0                   ; panels
FR_SCORES  = 1
FR_HELP    = 2
FR_ENTRY   = 3
FR_BONUS   = 4                   ; lot 10: GAME BONUSES (after a game)
FR_ITEMS   = 5                   ; three illustrated pages, B cycles them
FR_MEDALS  = 8                   ; titlex.s
REC_N      = 8                   ; tools/records.py
REC_ENTRY  = 8
REC_BOARD  = REC_N * REC_ENTRY
REC_MEDALS = 3 + 4 * REC_BOARD   ; two bytes (lot 14)
REC_SIZE   = REC_MEDALS + 2
REC_VERSION = 4
FR_SET     = 2                   ; settings byte: controls, modes
FR_TABLE_LINE = 13
FR_NAME_COL = 26                 ; initials on the entry panel
KEY_RETURN = $0D
KEY_DELETE = $7F

lz4fh_src = src                  ; (the decoder's scratch: the game's ZP)
lz4fh_dst = dst
lz4fh_read = ptr
lz4fh_write = r_row
lz4fh_match = r_w
lz4fh_token = tmp
lz4fh_length = tmp2
.assert r_col = r_row + 1 && r_h = r_w + 1, error, "lz4fh pointer pairs"

.segment "FRONT"
; A = 0 (boot, after the demo) or 1 (a game ended: a record?).
; -> A = 0 play, 1 the demo, $FF quit.
front_main:
        ldx practice
        beq :+
        ldx retry
        jne fr_play              ; repeat this drill, keep start_level
        stz practice             ; a drill never awards records
        stz start_level
        lda #0
:
        sta fr_why
        lda retry
        bne :+                   ; on R only draw the title for initials
        jsr fr_title
:       jsr rec_load
        lda #FR_MENU
        ldx fr_why
        beq :+
        lda $C061                ; fire held at game over does not skip the bonus panel
        and #$80
        sta fr_btn
        jsr fr_bonuses           ; (the score is final after it)
        jsr rec_new
        ldx retry                ; never bypass a new record or its initials
        jne fr_play
        lda #FR_MENU
        bcc :+
        lda #FR_SCORES           ; a record: the table first
:       pha
        lda $C061                ; fire still held (from the game, the last
        and #$80                 ; initial): no press
        sta fr_btn
        pla
fr_go:  jsr fr_show
fr_loop:
        inc frame_count          ; (new_game's seed)
        bne :+
        inc frame_count+1
:       jsr sh_tick              ; ~1/30 s
        jsr sound_frame
        jsr fr_input
        bne fr_key
        lda fr_t
        bne :+
        dec fr_t+1
:       dec fr_t
        lda fr_t
        ora fr_t+1
        bne fr_loop
        lda fr_panel             ; idle: menu -> scores -> demo, help -> menu
        cmp #FR_SCORES
        beq fr_demo
        cmp #FR_MENU
        bne fr_menu
        lda #FR_SCORES
        bra fr_go
fr_demo:
        jsr rec_sync
        lda #1
        rts
fr_key: ldx fr_panel
        cmp #'B'
        jeq fr_book
        cmp #'T'
        beq fr_medals
        cpx #FR_MENU
        bne fr_other
        cmp #'1'
        bcc :+
        cmp #'5'
        bcs :+
        sec
        sbc #'1'
        tax
        lda practice_levels,x
        sta start_level
        inc practice
        bra fr_play
:
        cmp #KEY_ESC
        beq fr_quit
        cmp #KEY_RETURN
        beq fr_play
        cmp #' '
        beq fr_play
        cmp #'J'
        beq fr_joy
        cmp #KEY_TAB
        beq fr_joy
        cmp #'S'
        beq fr_sound
        cmp #'M'
        jeq fr_mode
        cmp #'V'
        jeq sp_next
        cmp #'H'
        beq fr_help
        cmp #'?'
        bne fr_menu              ; (another key: the idle time again)
fr_help:
        lda #FR_HELP
        jmp fr_go
fr_medals:
        lda #FR_MEDALS
        jmp fr_go
fr_other:                        ; scores, help: play, or back to the menu
        cmp #KEY_RETURN
        beq fr_play
        cmp #' '
        beq fr_play
fr_menu:
        lda #FR_MENU
        jmp fr_go
fr_joy: lda joy_mode
        eor #1
        sta joy_mode
        bra fr_menu
fr_sound:
        jsr sound_toggle
        bra fr_menu
fr_play:
        jsr rec_sync
        lda #0
        rts
fr_quit:
        jsr rec_sync
        lda #$FF
        rts

fr_title:
        lda #0                   ; drawing on page 1, shown
        jsr select_page
        lda #<title_lz4
        sta lz4fh_src
        lda #>title_lz4
        sta lz4fh_src+1
        stz lz4fh_dst
        lda #$20
        sta lz4fh_dst+1
        jsr lz4fh_unpack
        lda #$80
        sta DUET_KEYS
        lda $C010                ; a key still held from the game: locked
        and #$80                 ; until every key is up (fr_input)
        sta fr_lock
        rts

; -> A: a key (upper case), KEY_RETURN for a press of button 0, else 0 (Z).
fr_input:
        lda $C000
        bpl fi_btn
        bit $C010
        bit fr_lock              ; a key held since the game: its repeats
        bmi fi_none              ; don't count (SPACE held for autofire)
        and #$7F
        ; fall through
; A -> upper case (a..z only: DELETE stays $7F).
fr_upper:
        cmp #'a'
        bcc :+
        cmp #'z'+1
        bcs :+
        and #$DF
:       rts
fi_none:
        lda #0
        rts
fi_btn: lda fr_lock              ; every key up: no more lock ($C010 only read
        beq :+                   ; then: it clears the strobe of a key struck
        bit $C010                ; since $C000 was read)
        bmi :+
        stz fr_lock
:       lda $C061                ; button 0 / open apple: a new press
        and #$80
        tay
        eor fr_btn
        sty fr_btn
        and fr_btn
        beq :+
        lda #KEY_RETURN
:       rts

; GAME BONUSES (lot 10, as Warblade's end of game): the credits left x 10,
; the rank x 10 000, the perfect bonus levels x 5 000, their sum added to
; the score (99 999 999 at most); until a key or FR_BONUS's time.
FB_AMOUNT = 30                   ; column of the amounts
fr_bonuses:
        stz fb_sum
        stz fb_sum+1
        stz fb_sum+2
        stz fb_sum+3
        stz fb_val+3
        lda retry                ; pay every bonus even on a silent retry
        bne :+
        lda #FR_BONUS
        jsr fr_show
        lda #13*8                ; cash: credits (BCD) x 10
        sta sh_row
        stz sh_lead
        ldy #17
        lda credits+1
        jsr sh_bcd
        lda credits
        jsr sh_bcd_last
:       lda retry
        cmp #'C'                 ; C takes the credits along: paid once, when
        beq fb_rank              ; the run ends
        lda credits
        sta fb_val
        lda credits+1
        sta fb_val+1
        stz fb_val+2
        ldx #4
:       asl fb_val
        rol fb_val+1
        rol fb_val+2
        dex
        bne :-
        jsr fb_line
fb_rank:
        lda retry
        bne :+
        lda #14*8                ; rank x 10 000
        sta sh_row
        lda rank
        ldy #19
        jsr sh_dec2
:       lda rank
        jsr fb_bcd
        stz fb_val
        stz fb_val+1
        sta fb_val+2
        jsr fb_line
        lda #15*8                ; perfects x 5 000 (99 at most)
        sta sh_row
        lda perfects
        cmp #100
        bcc :+
        lda #99
:       sta fr_k
        ldx retry
        bne :+
        ldy #19
        jsr sh_dec2
:       stz fb_val
        stz fb_val+1
        stz fb_val+2
        ldx fr_k
        sed
:       dex
        bmi :+
        clc
        lda fb_val+1
        adc #$50
        sta fb_val+1
        lda fb_val+2
        adc #0
        sta fb_val+2
        bra :-
:       cld
        jsr fb_line
        lda #17*8                ; their sum
        sta sh_row
        ldx #3
:       lda fb_sum,x
        sta fb_val,x
        dex
        bpl :-
        jsr fb_show
        ldx #3                   ; score += sum
:       lda score,x
        sta fb_sum,x
        dex
        bpl :-
        jsr fb_add
        ldx #3
:       lda fb_sum,x
        sta score,x
        sta fb_val,x
        dex
        bpl :-
        lda #19*8
        sta sh_row
        jsr fb_show
        jsr md_check             ; (titlex.s: the medals, on the final score)
        lda retry
        bne fb_done
        jsr md_tell
fb_wait:
        jsr sh_tick              ; ~1/30 s
        jsr sound_frame
        jsr fr_input
        bne :++
        lda fr_t
        bne :+
        dec fr_t+1
:       dec fr_t
        lda fr_t
        ora fr_t+1
        bne fb_wait
:
fb_done:rts
; fb_val at column FB_AMOUNT (eight digits), then fb_sum += fb_val.
fb_line:
        jsr fb_show
        ; fall through
; fb_sum += fb_val (BCD), 99 999 999 at most.
fb_add: sed
        clc
        ldx #0
:       lda fb_sum,x
        adc fb_val,x
        sta fb_sum,x
        inx
        txa                      ; (keeps the carry)
        eor #4
        bne :-
        cld
        bcc :+
        lda #$99
        sta fb_sum
        sta fb_sum+1
        sta fb_sum+2
        sta fb_sum+3
:       rts
fb_show:
        lda retry
        bne fb_done
        stz sh_lead
        ldy #FB_AMOUNT
        lda fb_val+3
        jsr sh_bcd
        lda fb_val+2
        jsr sh_bcd
        lda fb_val+1
        jsr sh_bcd
        lda fb_val
        jmp sh_bcd_last
; A = 0..99 -> BCD.
fb_bcd: tax
        lda #0
        sed
:       dex
        bmi :+
        clc
        adc #1
        bra :-
:       cld
        rts

; Panel A: cleared, its texts, its idle time.
fr_book:
        inx
        cpx #FR_ITEMS
        bcc :+
        cpx #FR_ITEMS+3
        bcc :++
:       ldx #FR_ITEMS
:       txa
        jmp fr_go
fr_show:
        sta fr_panel
        jsr fr_clear
        ldx fr_panel
        cpx #FR_MEDALS
        jeq md_show
        cpx #FR_ITEMS
        jcs fr_items
        lda fr_txt_lo,x
        sta ptr
        lda fr_txt_hi,x
        sta ptr+1
        jsr sh_texts
        ldx fr_panel
        lda fr_time_lo,x
        sta fr_t
        lda fr_time_hi,x
        sta fr_t+1
        lda fr_panel
        jeq fr_menu_vars
        cmp #FR_SCORES
        jeq fr_table
        rts

; Two groups of six. Use the actual falling icons and pickup messages.
; Both columns start on even bytes so the HGR colour phases match play.
fr_items:
        txa
        sec
        sbc #FR_ITEMS
        tax
        ora #'0'
        inc
        sta fi_number
        lda fi_first,x
        sta fr_k
        lda #<fi_header
        ldy #>fi_header
        sta ptr
        sty ptr+1
        jsr sh_texts
        stz fi_pos
fi_draw:
        ldx fr_k
        lda fi_order,x
        bmi fi_next
        pha
        jsr icon_src
        ldx fi_pos
        lda fi_rows,x
        sta r_row
        lda #2
        sta r_w
        cpx #6
        bcc :+
        lda #22
:       sta r_col
        lda #OBJ_H
        sta r_h
        jsr rect_sta
        pla
        jsr pick_fetch
        lda #<msg_text
        ldy #>msg_text
        sta ptr
        sty ptr+1
        ldx fi_pos
        lda fi_rows,x
        clc
        adc #3
        sta sh_row
        ldy #5
        cpx #6
        bcc :+
        ldy #25
:       ldx #MSG_LEN
        jsr sh_chars
fi_next:
        inc fr_k
        inc fi_pos
        lda fi_pos
        cmp #12
        bne fi_draw
        lda #<900
        sta fr_t
        lda #>900
        sta fr_t+1
        rts
fi_header: .byte 11, 3, "BONUS "
fi_number: .byte "1/3    B  NEXT    ESC  BACK", 0, $FF
fi_pos:    .byte 0
fi_first:  .byte 0, 12, 24
fi_rows:
.repeat 12, I
        .byte 97 + (I .mod 6) * 16
.endrepeat
fi_order:
        .byte K_W1, K_W2, K_W3, K_AUTO, K_S, K_B
        .byte K_T, K_ARMOUR, K_SHIELD, K_FREEZE, K_LIFE, K_SKULL
        .byte K_C10, K_C50, K_C100, K_C200, K_X2, K_X5
        .byte K_P1K, K_P5K, K_P10K, $FF, K_METEOR, K_MEMORY
        .byte K_MARK0, K_MARK1, K_MARK2, K_MARK3, K_MARK4, K_MARK5
        .byte K_MARKDARK, K_E, K_X, K_LT, K_R, K_A
.assert * - fi_order = NKIND + 1, error, "pickup guide"

; The menu's settings and the best score.
fr_menu_vars:
        lda #14*8
        sta sh_row
        lda #<fr_kbd_txt
        ldy #>fr_kbd_txt
        ldx joy_mode
        beq :+
        lda #<fr_joy_txt
        ldy #>fr_joy_txt
:       sta ptr
        sty ptr+1
        ldx #8
        ldy #22
        jsr sh_chars
        lda #15*8
        sta sh_row
        lda #<fr_on_txt
        ldy #>fr_on_txt
        ldx music_on
        bne :+
        lda #<fr_off_txt
        ldy #>fr_off_txt
:       sta ptr
        sty ptr+1
        ldx #3
        ldy #22
        jsr sh_chars
        lda #16*8                ; the mode chosen
        sta sh_row
        ldy #22
        jsr fr_mode_name
        lda #20*8
        sta sh_row
        ldx #0
        jsr fr_entry
        jmp sp_draw

fr_mode_name:
        jsr fr_modes
        asl
        adc fr_tmp               ; (x 6: carry clear)
        asl
        adc #<fr_mode_txt
        sta ptr
        lda #>fr_mode_txt
        adc #0
        sta ptr+1
        ldx #6
        jmp sh_chars

; The table: difficulty, rank, initials, score, level.
fr_table:
        lda #11*8
        sta sh_row
        ldy #23
        jsr fr_mode_name
        ldx #0
:       phx
        txa
        clc
        adc #FR_TABLE_LINE
        asl
        asl
        asl
        sta sh_row
        txa
        clc
        adc #'1'
        ldy #6
        jsr sh_putc
        lda #'.'
        ldy #7
        jsr sh_putc
        plx
        phx
        jsr fr_entry
        plx
        inx
        cpx #REC_N
        bne :-
        rts

; Entry X at line sh_row: initials (column 9), score (14), L level (24).
fr_entry:
        lda fr_off,x
        sta fr_e
        ldy #9
:       ldx fr_e
        lda rec_buf,x
        jsr sh_putc
        inc fr_e
        iny
        cpy #12
        bne :-
        ldy #14                  ; (fr_e: the score)
        ; fall through
; Score at rec_buf + fr_e (4 BCD bytes, low first) at column Y, 8 digits
; with no leading zeros; then L and the level (rec_buf + fr_e + 4).
fr_score:
        stz sh_lead
        ldx fr_e
        lda rec_buf+3,x
        jsr sh_bcd
        ldx fr_e
        lda rec_buf+2,x
        jsr sh_bcd
        ldx fr_e
        lda rec_buf+1,x
        jsr sh_bcd
        ldx fr_e
        lda rec_buf,x
        jsr sh_bcd_last
        iny
        iny
        lda #'L'
        jsr sh_putc
        iny
        ldx fr_e
        lda rec_buf+4,x
        jmp sh_dec3

; Rows PANEL_TOP..191 of page 1: black.
fr_clear:
        ldx #PANEL_TOP
fc_row: lda hgr_lo,x
        sta dst
        lda hgr_hi,x
        sta dst+1
        lda #0
        ldy #39
:       sta (dst),y
        dey
        bpl :-
        inx
        cpx #192
        bne fc_row
        rts

; ---------------------------------------------------------------------------
; The game that ended: a record? Its place in the table, initials typed (or
; picked with the stick), the file written. C = 1: a record.
rec_new:
        lda loop                 ; the level reached: 100 loop + level + 1
        cmp #3                   ; (at most 255)
        bcs rn_255
        tax
        lda level
        sec
        adc fr_hund,x
        bcc :+
rn_255: lda #255
:       sta fr_lv
        ldx #0
rn_find:
        ldy fr_off,x             ; score > entry X? (equal: below it)
        lda score+3
        cmp rec_buf+6,y
        bne :+
        lda score+2
        cmp rec_buf+5,y
        bne :+
        lda score+1
        cmp rec_buf+4,y
        bne :+
        lda score
        cmp rec_buf+3,y
        beq rn_next
:       bcs rn_found
rn_next:
        inx
        cpx #REC_N
        bne rn_find
        clc
        rts
rn_found:
        stx fr_k
        lda fr_off,x             ; the entries below move down one
        clc
        adc #REC_ENTRY
        sta fr_e
        ldy #3+REC_N*REC_ENTRY-1
:       cpy fr_e
        bcc :+
        lda rec_buf-REC_ENTRY,y
        sta rec_buf,y
        dey
        bra :-
:       ldy fr_off,x             ; the new entry: score and level
        lda score
        sta rec_buf+3,y
        lda score+1
        sta rec_buf+4,y
        lda score+2
        sta rec_buf+5,y
        lda score+3
        sta rec_buf+6,y
        lda fr_lv
        sta rec_buf+7,y
        lda retry
        beq :+
        jsr fr_title
:       lda #FR_ENTRY
        jsr fr_show
        lda #14*8                ; the score and the level
        sta sh_row
        ldx fr_k
        lda fr_off,x
        clc
        adc #3
        sta fr_e
        ldy #14
        jsr fr_score
        stz fr_pos               ; initials: _ _ _ (stick: A to pick)
        lda #'_'
        sta fr_name
        sta fr_name+1
        sta fr_name+2
        jsr rn_first
        jsr sh_init_stick
        lda $C010                ; R or C still held is no initial
        and #$80
        sta fr_lock
rn_draw:
        lda #<FR_ENTRY_T         ; (nobody there: counted from the last change)
        sta fr_t
        lda #>FR_ENTRY_T
        sta fr_t+1
        lda #17*8
        sta sh_row
        ldx #0
:       phx
        txa
        asl
        adc #FR_NAME_COL
        tay
        lda fr_name,x
        jsr sh_putc
        plx
        inx
        cpx #3
        bne :-
rn_loop:
        jsr sh_tick
        jsr sound_frame
        lda fr_t                 ; nobody there: what was typed
        bne :+
        dec fr_t+1
:       dec fr_t
        lda fr_t
        ora fr_t+1
        jeq rn_done
        lda $C000
        bmi rn_key
        lda fr_lock
        beq :+
        bit $C010
        bmi :+
        stz fr_lock
:       jsr sh_stick             ; joystick mode: 1 up, 2 down, 3 button
        beq rn_loop
        ldx fr_pos
        cmp #3
        beq rn_next_letter
        ldy fr_name,x            ; up: A -> Z -> Y ..., down: A -> B ...
        cmp #1
        bne :+
        dey
        cpy #'A'
        bcs rn_set
        ldy #'Z'
        bra rn_set
:       iny
        cpy #'Z'+1
        bcc rn_set
        ldy #'A'
rn_set: tya
        sta fr_name,x
        bra rn_draw
rn_next_letter:
        inx                      ; (the letter shown is kept)
        stx fr_pos
        cpx #3
        beq rn_done
        jsr rn_first
        jmp rn_draw
rn_key: bit $C010
        bit fr_lock
        bmi rn_loop
        and #$7F
        jsr fr_upper
        cmp #KEY_RETURN
        beq rn_done
        ldx fr_pos
        cmp #KEY_LEFT
        beq rn_erase
        cmp #KEY_DELETE
        beq rn_erase
        cmp #'.'                 ; letters, digits and . are initials
        beq :+
        cmp #'0'
        jcc rn_loop
        cmp #'9'+1
        bcc :+
        cmp #'A'
        jcc rn_loop
        cmp #'Z'+1
        jcs rn_loop
:       sta fr_name,x
        bra rn_next_letter
rn_erase:
        cpx #0
        jeq rn_loop
        lda #'_'
        cpx #3
        beq :+
        sta fr_name,x
:       dex
        stx fr_pos
        sta fr_name,x
        jsr rn_first
        jmp rn_draw
rn_done:
        ldy fr_k                 ; the initials in, blanks for the rest
        ldx fr_off,y
        ldy #0
:       lda fr_name,y
        cmp #'_'
        bne :+
        lda #' '
:       sta rec_buf,x
        inx
        iny
        cpy #3
        bne :--
        lda #1
        sta rec_dirty
        jsr rec_sync
        sec
        rts
; The letter at fr_pos: A to start from with the stick, else _.
rn_first:
        lda joy_mode
        beq :+
        ldx fr_pos
        lda #'A'
        sta fr_name,x
:       rts

fr_mode:                         ; next mode, wrapping from ACE to EASY
        ; Keep the active board first, both in memory and on disk.
        ; Rotating all four avoids a disk access on M or losing a score
        ; on a read-only disk. The three-byte header stays put.
        ldx #REC_BOARD-1
@rotate:
        lda rec_buf+3,x
        pha
.repeat 3, I
        lda rec_buf+3+(I+1)*REC_BOARD,x
        sta rec_buf+3+I*REC_BOARD,x
.endrepeat
        pla
        sta rec_buf+3+3*REC_BOARD,x
        dex
        bpl @rotate
        jsr fr_modes             ; A = chosen, X = open
        cpx fr_tmp
        beq :+
        inc fr_tmp
        bra :++
:       stz fr_tmp
:       lda rec_buf+FR_SET
        and #%11100111
        sta rec_buf+FR_SET
        lda fr_tmp
        asl
        asl
        asl
        ora rec_buf+FR_SET
        sta rec_buf+FR_SET
        lda #1
        sta rec_dirty
        jsr fr_set_mode
        jmp fr_menu

; A = chosen index, X = highest selectable mode.
fr_modes:
        ldx #3
        lda rec_buf+FR_SET
        lsr
        lsr
        lsr
        and #3
        sta fr_tmp
        rts

; mode (game.s) from the setting: EASY $FF, NORMAL 0, HARD 1, ACE 2.
fr_set_mode:
        jsr fr_modes
        dec a
        sta mode
        rts

; ---------------------------------------------------------------------------
; HIGHSCORES -> rec_buf, once (the defaults if it can't be read).
rec_load:
        lda rec_state
        jne rl_done
        inc rec_state
        jsr rec_file
        jsr prodos_load_free     ; rec_buf now lives in main program pages
        jcs rl_default
        lda rec_buf
        cmp #'W'
        jne rl_default
        lda rec_buf+1
        cmp #REC_VERSION
        beq @current
        cmp #3                   ; version 3: no medals yet
        bne :+
        ldx pf_got+1
        cpx #>REC_MEDALS
        bne rl_default
        ldx pf_got
        cpx #<REC_MEDALS
        bne rl_default
        inc rec_buf+1
        jsr rl_bare
        bra rl_set
:       ldx pf_got+1
        bne rl_default
        ldx pf_got
        cmp #2
        bne :+
        cpx #3+REC_BOARD
        beq @upgrade
        bra rl_default
:       cmp #1
        bne rl_default
        cpx #64
        bne rl_default
        ; Expand in place from last to first. Preserve names, levels,
        ; settings and ordering, including ties on old six-digit disks.
        ldx #3 + 7*REC_N - 1
        ldy #3 + REC_BOARD - 1
@entry: lda rec_buf,x
        sta rec_buf,y
        dex
        dey
        lda #0
        sta rec_buf,y
        dey
        lda #6
        sta fr_k
@copy:  lda rec_buf,x
        sta rec_buf,y
        dex
        dey
        dec fr_k
        bne @copy
        cpx #2
        bne @entry
@upgrade:
        lda #REC_VERSION
        sta rec_buf+1
        bra rl_fill
@current:
        lda pf_got+1
        cmp #>REC_SIZE
        bne rl_default
        lda pf_got
        cmp #<REC_SIZE
        bne rl_default
rl_set: lda rec_buf+FR_SET     ; the controls, the mode
        and #1
        sta joy_mode
        jsr fr_set_mode
        lda front_skip           ; direct game boot already started the clocks
        beq :+
        rts
:       jmp start_clocks
rl_done:
        rts
rl_default:
        ldx #3+REC_BOARD-1
:       lda rec_defaults,x
        sta rec_buf,x
        dex
        bpl :-
rl_fill:                         ; v1/v2 entries stay with the selected mode
        ldx #REC_BOARD-1
:       lda rec_defaults+3,x
.repeat 3, I
        sta rec_buf+3+(I+1)*REC_BOARD,x
.endrepeat
        dex
        bpl :-
        jsr rl_bare
        bra rl_set
rl_bare:
        stz rec_buf+REC_MEDALS
        stz rec_buf+REC_MEDALS+1
        rts

; Written if it changed (a record, the controls). A failure: a message on
; the panel's last line for ~2 s.
rec_sync:
        lda rec_buf+FR_SET       ; (the modes: fr_mode)
        and #$FE
        ora joy_mode
        cmp rec_buf+FR_SET
        beq :+
        sta rec_buf+FR_SET
        lda #1
        sta rec_dirty
:       lda rec_dirty
        beq rs_done
        jsr rec_save
        bcs rs_error
        stz rec_dirty
        rts
rs_error:
        lda #<fr_err_txt
        sta ptr
        lda #>fr_err_txt
        sta ptr+1
        jsr sh_texts
        stz DUET_KEYS            ; (a key would cut the speaker's ticks)
        lda #60
        sta fr_k
:       jsr sh_tick
        dec fr_k
        bne :-
        lda #$80
        sta DUET_KEYS
rs_done:
        rts

; rec_buf -> HIGHSCORES (created if missing). C = 1: an error, its code in
; rec_err (0: none).
rec_save:
        jsr rec_file
        lda music_on
        pha
        jsr rec_tail
        jsr prodos_save
        sta rec_err
        pla
        sta music_on             ; resume from the same PT3 position, keep C
        lda rec_err
        rts

; ProDOS may mask interrupts throughout a Disk II write. Gate PT3 even
; between MLI calls. The AY can release the last note by itself while
; the CPU is busy. mb_put keeps the shadows in sync for the next tick.
rec_tail:
        ldx audio_slot
        beq rt_done
        stz music_on
        lda #1
        sta mb_chip
        ldx #8
        lda #0                   ; no held shot on the effects chip
        jsr mb_put
        stz mb_chip
        ldx #11
        lda #<4800               ; one descending ramp, ~1.2 s to silence
        jsr mb_put
        inx
        lda #>4800
        jsr mb_put
        inx
        lda #0
        jsr mb_write             ; retrigger even when shape unchanged
        ldx #8
rt_voice:
        lda mb_shadow,x          ; never start a voice that was silent
        beq :+
        bmi :+                   ; $FF: forgotten after S
        lda #$10
        jsr mb_put
:       inx
        cpx #11
        bne rt_voice
        inc mb_chip              ; restore chip 2 for effects
rt_done:
        rts

; The parameters of dev/lib/prodos/file.asm (here, in the overlay; the end
; of this file): HIGHSCORES <-> rec_buf.
rec_file:
        lda #<rec_name
        sta pf_name
        lda #>rec_name
        sta pf_name+1
        lda #<iobuf
        sta pf_iobuf
        lda #>iobuf
        sta pf_iobuf+1
        lda #<rec_buf
        sta pf_buf
        lda #>rec_buf
        sta pf_buf+1
        lda #<REC_SIZE
        sta pf_len
        lda #>REC_SIZE
        sta pf_len+1
        rts

rec_name:   .byte 10, "HIGHSCORES"
rec_defaults:
        .incbin "HIGHSCORES", 0, 3+REC_BOARD
.assert * - rec_defaults = 3+REC_BOARD, error, "HIGHSCORES defaults"
fr_off:
.repeat REC_N, K
        .byte 3 + REC_ENTRY * K
.endrepeat
fr_hund:  .byte 0, 100, 200
fr_txt_lo: .lobytes fr_menu_txt, fr_scores_txt, fr_help_txt, fr_entry_txt, fr_bonus_txt
fr_txt_hi: .hibytes fr_menu_txt, fr_scores_txt, fr_help_txt, fr_entry_txt, fr_bonus_txt
FR_ENTRY_T = 900
fr_time_lo: .lobytes 300, 240, 900, FR_ENTRY_T, 240    ; idle ticks (~1/30 s)
fr_time_hi: .hibytes 300, 240, 900, FR_ENTRY_T, 240
fr_kbd_txt: .byte "KEYBOARD"
fr_joy_txt: .byte "JOYSTICK"
fr_on_txt:  .byte "ON "
fr_off_txt: .byte "OFF"
.pushseg
.rodata                          ; also on the in-game HUD
fr_mode_txt: .byte "EASY  NORMALHARD  ACE   "
.popseg
fr_tmp:   .byte 0
practice_levels: .byte 24, 49, 74, 99
fr_menu_txt:
        .byte 12, 6, "RETURN OR FIRE TO PLAY", 0
        .byte 13, 6, "1-4  BOSS PRACTICE  25/50/75/100", 0
        .byte 14, 6, "J    CONTROLS", 0
        .byte 15, 6, "S    MUSIC", 0
        .byte 16, 6, "M    MODE", 0
        .byte 17, 6, "V    SHIP", 0
        .byte 19, 6, "H HELP   B BONUSES   T MEDALS", 0
        .byte 20, 4, "TOP", 0
        .byte 21, 6, "A IN PLAY: AUTO FIRE  ESC QUIT", 0
        .byte 23, 6, "VERHILLE ARNAUD 2026  GPL-3", 0
        .byte $FF
fr_scores_txt:
        .byte 11, 10, "HIGH SCORES", 0
        .byte $FF
fr_entry_txt:
        .byte 12, 14, "NEW RECORD!", 0
        .byte 14, 8, "SCORE", 0
        .byte 17, 8, "YOUR INITIALS:", 0
        .byte 20, 4, "LETTERS, <- ERASES, RETURN", 0
        .byte 21, 4, "STICK UP / DOWN, BUTTON", 0
        .byte $FF
fr_bonus_txt:
        .byte 11, 14, "GAME BONUSES", 0
        .byte 13, 4, "CASH LEFT", 0
        .byte 13, 22, "X 10", 0
        .byte 14, 4, "RANK", 0
        .byte 14, 22, "X 10000", 0
        .byte 15, 4, "PERFECTS", 0
        .byte 15, 22, "X 5000", 0
        .byte 17, 4, "BONUS POINTS", 0
        .byte 19, 4, "SCORE", 0
        .byte $FF
fr_err_txt:
        .byte 23, 2, "  SCORES NOT SAVED: DISK LOCKED?  ", 0
        .byte $FF
title_lz4:
        .incbin "title.lz4"

LZ4FH_HERE = 1                   ; (the decoder in this overlay)
.include "lz4fh.asm"
.include "file.asm"               ; (the records' file calls, here too)

.segment "BSS"
fr_why:   .res 1
fr_panel: .res 1
fr_t:     .res 2                ; idle ticks left
fr_btn:   .res 1
fr_lock:  .res 1                ; $80: a key held since the title opened
fr_e:     .res 1
fr_k:     .res 1
fr_lv:    .res 1
fr_pos:   .res 1
fr_name:  .res 3
fb_val:   .res 4                ; GAME BONUSES: an amount (BCD, low first)
fb_sum:   .res 4                ; their sum
rec_state: .res 1               ; HIGHSCORES read (or the defaults)
rec_dirty: .res 1               ; rec_buf differs from the file
rec_err:  .res 1                ; the last write's error (tests)
rec_buf:  .res REC_SIZE         ; the file (tools/records.py)
.code
