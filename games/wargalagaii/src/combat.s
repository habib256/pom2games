; WARGALAGA II -- combat overlay (lot 14). Run at $0A00 (segment COMBAT,
; memory COMBM), where Meteor Storm's code runs during a storm: only one of
; the two is ever needed. setup_level brings this one back (combat_load),
; teleported loads the storm's (ovl_low), both from WG2.AUX. So nothing here
; may be called while a storm plays or during the teleport after it.
; tools/model.py is the reference of every rule. Included by game.s.

.segment "COMBAT"
; The rest of setup_level: a remixed run draws the squadron's shape, its way
; in and the level's event; CRYO slows the enemy's fire.
remix_level:
        stz event
        stz route
        lda remix
        jeq rx_cryo
        lda lkind
        cmp #LK_BONUS
        jcs rx_cryo
        jsr rand8
        lda prng_lo
        and #3
        sta route
        lda level
        cmp #REMIX_LEVEL
        bcc rx_event
        lda prng_lo              ; the shape of the same stage in packs 2..17
        and #$3C
        adc #8-1                 ; (carry set)
        sta tmp
        lda lkind                ; big aliens: the third stage, else one of
        lsr                      ; the first two
        lda #2
        bcs :+
        lda prng_hi
        lsr
        lsr
        lsr
        lsr
        and #1
:       ora tmp
        cmp #24                  ; (a boss: this level's own shape)
        beq rx_event
        cmp #49
        beq rx_event
        ldx #LV_ROWS
        jsr lv_get
        jsr lv_shape
rx_event:
        lda level
        cmp #EVENT_LEVEL
        bcc rx_cryo
        lda prng_hi
        and #3
        cmp #3
        bne rx_cryo
        lda prng_hi
        lsr
        lsr
        and #3
        inc a
        sta event
        cmp #EV_BLITZ
        bne rx_cross
        lda dive_gap             ; twice the dives, two more divers
        lsr
        cmp #8
        bcs :+
        lda #8
:       sta dive_gap
        lda max_divers
        clc
        adc #2
        cmp #8
        bcc :+
        lda #7
:       sta max_divers
        bra rx_cryo
rx_cross:
        cmp #EV_CROSS            ; twice the bombs
        bne rx_cryo
        lda fire_gap
        lsr
        cmp #5
        bcs :+
        lda #5
:       sta fire_gap
rx_cryo:
        lda mods
        bpl :+                   ; (MOD_CRYO = $80)
        lda bomb_dy
        cmp #3
        bcc :+
        dec bomb_dy
:       rts
.assert DRAFT_CARDS = 3, error, "d_card"
.assert MOD_CRYO = $80 && MOD_PIERCE = 1, error, "remix_level, kill_shot: sign and carry tests"

; Shot X brings alien Y down. PIERCE: a small one doesn't stop it. SHRAPNEL:
; two more shots leave the wreck, in the last free slots. Keeps X, Y.
kill_shot:
        lda mods
        lsr
        bcc ks_stop
        lda a_big,y
        beq ks_kill
ks_stop:
        stz shot_y,x
ks_kill:
        jsr shot_kill
        lda mods
        and #MOD_SHRAPNEL
        beq ks_done
        lda a_y,y
        cmp #SHOT_Y0
        bcs ks_done
        sta tmp2
        lda a_x,y
        adc #3                   ; (carry clear)
        sta tmp
        phx
        lda #1
        sta cnt
        ldx #MAX_SHOTS
ks_slot:
        dex
        bmi ks_full
        lda shot_y,x
        bne ks_slot
        lda tmp2
        sta shot_y,x
        lda tmp
        sta shot_c,x
        lda cnt                  ; right, then left
        sta shot_dx,x
        eor #$FE
        sta cnt
        bmi ks_slot
ks_full:
        plx
ks_done:
        rts

; MAGNET: every object shifts a column towards the ship's middle.
magnet: ldx ship_c
        lda div7+3,x
        sta tmp
        ldx #N_OBJ-1
mg_obj: lda obj_y,x
        beq mg_next
        lda obj_k,x
        cmp tmp
        beq mg_next
        bcs :+
        inc a
        bra :++
:       dec a
:       sta obj_k,x
mg_next:
        dex
        bpl mg_obj
        rts

; Bomb X crosses the ship's top row beside the hull: points, a spark, and
; the chain holds (GRAZER: one more link). Nothing under the hurry-up saucer:
; its endless aimed bombs were a mine of points. Keeps X.
graze:  lda hurry
        bne gr_none
        sed
        lda grazes
        clc
        adc #1
        sta grazes
        lda grazes+1
        adc #0
        sta grazes+1
        cld
        bcc :+
        lda #$99
        sta grazes
        sta grazes+1
:       lda e_y,x
        sta hit_y
        ldy e_c,x
        lda cell_byte,y
        sta hit_col
        lda #3
        sta hit_t
        lda #EV_ARMOUR
        tsb snd_ev
        lda #>POINTS_GRAZE_BCD
        sta pts_hi
        lda #<POINTS_GRAZE_BCD
        jsr add_points
        lda chain
        cmp #NOVA_KILLS
        beq :+
        lda mods+1
        and #>MOD_GRAZER
        jne chain_link
        lda chain
        jne chain_window
:
gr_none:
        rts

; msg_text = the event's name (msg_draw, the level's first steps).
event_msg:
        lda event
        asl
        asl
        sta tmp
        asl
        adc tmp                  ; 12 * event
        tay
        ldx #0
:       lda event_text-12,y
        sta msg_text,x
        iny
        inx
        cpx #MSG_LEN
        bne :-
        rts

; The boss. n = level / 25 + 4 * loop (saturated at 22: every bound
; reached): hp = 60 + 20 n (at most 250), gap = max(16, 40 - 5 n).
boss_setup:
        stz boss_wave
        lda #BOSS_Y
        sta boss_y
        lda #GUN_HP
        sta boss_gun
        sta boss_gun+1
        lda loop
        cmp #6
        bcc :+
        lda #6
:       asl
        asl
        sta tmp
        lda level                ; + level / 25 (0..3)
        ldx #0
:       cmp #25
        bcc :+
        sbc #25
        inx
        bra :-
:       txa
        clc
        adc tmp
        cmp #22
        bcc :+
        lda #22
:       sta tmp                  ; n
        asl                      ; 10 n
        asl
        adc tmp
        asl
        adc #30
        cmp #125                 ; x 2 (lot 10c: a slower boss), 250 at most
        bcc :+
        lda #125
:       asl
        sta boss_hp
        lsr
        sta boss_half
        lda tmp                  ; 5 n
        asl
        asl
        adc tmp
        sta tmp
        lda #40
        sec
        sbc tmp
        bcc :+
        cmp #16
        bcs :++
:       lda #16
:       sta boss_gap
        sta boss_t
        lda #BOSS_X0
        sta boss_x
        lda #1
        sta boss_dir
        stz boss_boom
        lda #BOSS_STEP
        sta boss_mv
        rts

; Phase two starts at half the original core HP, including later loops.
boss_phase:
        ldx #$FF
        lda boss_half
        cmp boss_hp
        bcc @save
        lda level
        lsr
        lsr
        lsr
        lsr
        lsr
        tax                      ; levels 24, 49, 74, 99 -> 0..3
        cpx #3
        bne @save
        lda #BOSS_Y+8
        sta boss_y
@save:  stx boss_action
        rts

phase_spread:
        ldx boss_action
        bmi @done
        beq @done
        dex
        beq @claw
        dex
        beq @moth
        lda #36                  ; DOOM: low wall
        bra @angles
@claw:  lda #32                  ; CLAW: both pairs close inward
@angles:sta tmp
@done:  rts
@moth:  lda boss_wave
        beq @done
        lda tmp
        pha
        ldx #19                  ; two non-seating escorts on alternate waves
:       lda a_state,x
        bne :+
        txa
        and #1
        tay
        jsr en_small
        lda #<flypast
        sta a_plo,x
        lda #>flypast
        sta a_phi,x
        lda #ST_PASS
        sta a_state,x
:       dex
        cpx #18
        bcs :--
        pla
        sta tmp
        rts


; A larger bounty for each boss, plus the life and 200 credit drop.
boss_down:
        lda #ROWS                ; cancel escorts still waiting to enter
        sta entry_w
        stz ray_clock
        lda level                ; 24, 49, 74, 99 -> 2, 3, 4, 5 ten-thousands
        lsr
        lsr
        lsr
        lsr
        lsr
        clc
        adc #2
        sta pts_top
        stz pts_hi
        lda #0
        jsr add_points3
        lda #BOSS_BOOM_T
        sta boss_boom
        phx
        stz boss_gun
        stz boss_gun+1
        jsr clear_bombs          ; the killing hit also protects the ship
        ldy #NALIENS-1
:       lda a_state,y
        beq :+
        cmp #ST_BOOM
        beq :+
        jsr explode
:       dey
        bpl :--
        jsr boss_burst
        lda boss_y               ; the drops follow DOOM down
        clc
        adc #8
        sta obj_y
        sta obj_y+1
        lda #K_LIFE
        sta obj_kind
        lda #K_C200
        sta obj_kind+1
        lda boss_x
        clc
        adc #BOSS_CELLS/2
        tay
        lda div7,y
        sta obj_k
        dec a
        sta obj_k+1
        plx
        rts

; Four spare alien slots, re-used every eight steps until the flash ends.
.assert BOOM_T = 8, error, "burst cadence"
boss_burst:
        lda boss_boom
        lsr
        tax
        ldy #3
:       dex
        lda burst_x,x
        clc
        adc boss_x
        sta a_x,y
        lda boss_y
        sec
        sbc #BOSS_Y
        clc
        adc burst_y,x
        sta a_y,y
        jsr explode
        dey
        bpl :-
        rts


; Draw once per page, after every sprite. Left and right brackets pulse
; on the frozen field. The next game always starts with render_init.
OV_LINES = 11
OV_TOP   = 56                   ; its first row
OV_KEYS  = 7                    ; line of C, then R and ESC
over_lines:
        .byte " ================ "
        .byte "    GAME OVER     "
        .byte "                  "
        .byte " SCORE   00000000 "
        .byte " LEVEL            "
        .byte " GRAZES      0000 "
        .byte "                  "
        .byte "    C   CONTINUE  "
        .byte "    R   RESTART   "
        .byte "   ESC  MENU      "
        .byte " ================ "
.assert * - over_lines = OV_LINES*18, error, "retry panel"
over_draw:
        ldx #7
:       lda hud_buf,x
        sta over_lines+3*18+9,x
        dex
        bpl :-
        lda level
        jsr level_digits
        ldy #4
:       lda #' '
        cpx #$FF
        beq :+
        lda lvl_digits,x
        dex
:       sta over_lines+4*18+12,y
        dey
        bpl :--
        ldx #1                   ; bombs grazed
        ldy #0
:       lda grazes,x
        lsr
        lsr
        lsr
        lsr
        ora #'0'
        sta over_lines+5*18+13,y
        lda grazes,x
        and #$0F
        ora #'0'
        sta over_lines+5*18+14,y
        iny
        iny
        dex
        bpl :-
        lda #OV_TOP
        sta r_row
        ldy #0
@row:   lda #11
        sta col
@letter:
        phy
        lda over_lines,y
        ldx practice             ; a drill is only tried again
        beq :+
        cpy #OV_KEYS*18
        bcc :+
        cpy #(OV_KEYS+1)*18
        bcs :+
        lda #' '
:       ldx r_row
        jsr glyph
        jsr _a2_vbl_scan
        ply
        iny
        inc col
        lda col
        cmp #29
        bcc @letter
        lda r_row
        clc
        adc #8
        sta r_row
        cpy #OV_LINES*18
        bcc @row
over_pulse:
        lda #13
        sta col
        lda over_wait
        and #16
        beq :+
        lda #' '
        bra :++
:       lda #'>'
:       jsr ov_row
        jsr glyph
        lda #27
        sta col
        lda over_wait
        and #16
        beq :+
        lda #' '
        bra :++
:       lda #'<'
:       jsr ov_row
        jmp glyph
; X = the row of the first choice (C; a drill: R). Keeps A.
ov_row: ldx #OV_TOP+OV_KEYS*8
        ldy practice
        beq :+
        ldx #OV_TOP+OV_KEYS*8+8
:       rts


.code

; new_game (game.s), a real one, X = the key that ended the last (retry):
; the ship chosen; then C: what carry_save kept, the pack again; else the
; first module. model.py: SHIPS, CARRY, launch, continue_run.
.segment "COMBAT"
run_open:                        ; every new game: X as run_start's
        lda demo
        ora practice
        bne ship_load0           ; the demo and the drills fly the plain ship
        jsr run_start
        lda rec_buf+FR_SET
        and #$60
        bra ship_load
ship_load0:
        lda #0
; The drawing of ship A / 32: shift 0 of the ship and of its guard from aux,
; the six others built here (as boss_check's: one dot more is 4 cells
; further, 0 4 1 5 2 6 3). The first byte's bit 7 is the palette of all.
ship_load:
        lsr                      ; * 60 = * 64 - * 4
        lsr
        lsr
        sta tmp
        asl
        asl
        asl
        asl
        sec
        sbc tmp
        pha
        ldx #<ship_s0
        ldy #>ship_s0
        jsr sl_table
        pla
        clc
        adc #SHIP_LEN
        ldx #<guard_s0
        ldy #>guard_s0
sl_table:
        stx af_dst
        sty af_dst+1
        stx src
        sty src+1
        ldx #SHIP_LEN
        stx af_len
        stz af_len+1
        ldy #>SHIPS_AUX
        jsr aux_fetch
        lda (src)
        and #$80
        sta tmp
        ldx #6
sl_next:
        phx
        txa
        lsr
        bcs :+
        lda src                  ; X even: 4 shifts further
        adc #4*SHIP_LEN          ; (carry clear)
        sta dst
        lda src+1
        adc #0
        bra :++
:       lda src                  ; odd: 3 back (carry set)
        sbc #3*SHIP_LEN
        sta dst
        lda src+1
        sbc #0
:       sta dst+1
        ldy #0
        ldx #SHIP_LEN
        clc                      ; (the last dot of a row is black)
sl_byte:
        lda (src),y
        rol
        cmp #$80                 ; next carry = old bit 6
        and #$7F
        ora tmp
        sta (dst),y
        iny
        dex
        bne sl_byte
        lda dst
        sta src
        lda dst+1
        sta src+1
        plx
        dex
        bne sl_next
        rts
SHIP_LEN = SHIP_W * SHIP_H
.assert <SHIPS_AUX = 0 && SHIP_LEN = 30, error, "ship_load"
.assert ship_s4 = ship_s0 + 4*SHIP_LEN && guard_s4 = guard_s0 + 4*SHIP_LEN, error, "ship_load: tables in a row"
run_start:
        phx
        inc remix
        lda rec_buf+FR_SET       ; ship * 6: bits 5-6 = ship * 32
        and #$60
        lsr
        lsr
        lsr
        sta tmp                  ; * 4
        lsr
        adc tmp                  ; + * 2
        tax
        lda ship_init,x
        sta lives
        lda ship_init+1,x
        sta s_level
        lda ship_init+2,x
        sta weapon
        lda ship_init+3,x
        sta armour
        lda ship_init+4,x
        sta mods
        lda ship_init+5,x
        sta mods+1
        pla
        cmp #'C'
        beq :+
        lda #DRAFT_LAUNCH
        sta draft
        rts
:       ldx #CARRY_N-1
:       jsr carry_ptr
        lda carry_buf,x
        sta (ptr)
        dex
        bpl :-
        lda level
        and #$FC
        sta level
        lda continues
        cmp #CONTINUES_MAX
        bcs :+
        inc continues
:       lda continues
        sta score
        jmp setup_level
carry_save:
        ldx #CARRY_N-1
:       jsr carry_ptr
        lda (ptr)
        sta carry_buf,x
        dex
        bpl :-
        rts
carry_ptr:
        lda carry_lo,x
        sta ptr
        lda carry_hi,x
        sta ptr+1
        rts
.assert CARRY_N = 14, error, "carry_buf"
.code
