; WARGALAGA II -- one logic step (1/30 s NTSC). Pure state, no drawing:
; tools/model.py is its bit-exact reference (tests/test_game.py compares the
; two step by step). Order: ship, shots, new shots (weapon, autofire),
; bombs, falling objects, stars, entry waves, formation sway, dive launcher,
; aliens (freeze holds the action while there is a target), flying list,
; shots against aliens (and drops), the ship against bombs then aliens,
; pickups, enemy fire, ship and bonus timers. Included by game.s. Meteor
; Storm has its own step (storm.s, lot 8).

logic_step:
        lda shop                 ; the game waits for the shop (lot 7) or
        ora station              ; Memory Station (lot 8)
        ora draft                ; or a module to choose (lot 14)
        beq :+
        rts
:       lda game_over            ; hold the final score and both backgrounds
        jne logic_done
        lda demo                 ; the attract mode: its script's input
        beq :+
        jsr demo_input
:       inc step_count
        bne :+
        inc step_count+1
:       lda hit_t
        beq :+
        dec hit_t
:       lda storm
        beq :+
        jsr storm_step
        jmp logic_done
:       lda ship_state           ; exploding or game over: no move, no shot
        ora game_over
        sta tmp2
        bne ship_done
        ldx #SHIP_MAX
        jsr move_ship
ship_done:
        ldx #MAX_SHOTS-1         ; shots climb (and drift: dx); off = free
shots:  lda shot_y,x
        beq shot_next
        lda shot_c,x
        clc
        adc shot_dx,x
        sta shot_c,x
        cmp #FIELD_CELLS
        bcs shot_free
        lda shot_y,x
        sec
        sbc #SHOT_DY
        cmp #FIELD_TOP
        bcc shot_free
        sta shot_y,x
        bra shot_next
shot_free:
        stz shot_y,x
shot_next:
        dex
        bpl shots
        jsr fire_weapon
bombs:  ldx bomb_count
        dex                      ; bombs fall; off the bottom = free
bomb_fall:
        lda e_y,x
        beq bomb_next
        lda e_den,x
        beq fixed_dx
        lda e_err,x
        clc
        adc e_run,x
@advance:
        cmp e_den,x
        bcc @save
        sbc e_den,x
        pha
        lda e_c,x
        clc
        adc e_dx,x
        sta e_c,x
        pla
        bra @advance
@save:  sta e_err,x
        lda e_c,x
        bra check_dx
fixed_dx:
        lda e_c,x
        clc
        adc e_dx,x
        sta e_c,x
check_dx:
        cmp #FIELD_CELLS
        bcs bomb_free
        lda e_y,x
        clc
        adc bomb_dy
        cmp #192-BOMB_H+1
        bcc :+
bomb_free:
        lda #0
:       sta e_y,x
bomb_next:
        dex
        bpl bomb_fall
        ldx #N_OBJ-1             ; objects fall; off the bottom = free
obj_fall:
        lda obj_y,x
        beq obj_next
        clc
        adc #OBJ_DY
        cmp #192-OBJ_H+1
        bcc :+
        lda #0
:       sta obj_y,x
obj_next:
        dex
        bpl obj_fall
        inc mag_t                ; MAGNET (combat.s), every fourth step
        lda mag_t
        and #MAGNET_STEP-1
        bne stars
        lda mods
        and #MOD_MAGNET
        beq stars
        lda ship_state
        ora game_over
        bne stars
        lda ovl_in               ; (not in the teleport after a storm)
        cmp #>COMBAT_AUX
        bne stars
        jsr magnet
stars:  ldx #NSTARS-1            ; three speeds; a star leaving the bottom
:       lda star_y,x             ; comes back at the top, 17 bytes further
        clc
        adc star_speed,x
        cmp #192
        bcc :++
        sbc #192-FIELD_TOP
        pha
        lda star_col,x
        adc #17-1                ; carry is set
        cmp #STAR_COLS
        bcc :+
        sbc #STAR_COLS
:       sta star_col,x
        pla
:       sta star_y,x
        dex
        bpl :---
        stz fly_bottom
        stz nfly                 ; the alien moves list the flying ones
        lda phase                ; the field is safe, collect the last drops
        beq :+
        lda ship_state
        ora game_over
        jne end_step
        jsr pickups
        jmp end_step
:       lda freeze_t
        ora freeze_t+1
        beq thawed
        jsr freeze_target
        bcs :+
        jsr launch               ; advance the entrance until there is a target
        bra move_aliens
:       ldx #NALIENS-1           ; frozen: explosions go on, nothing moves
frozen: lda a_state,x
        cmp #ST_BOOM
        bne :+
        jsr alien
        bra fz_next
:       cmp #ST_FORM             ; seated big ones are shot through the
        bne :+                   ; list, frozen too (bug hunt 6: shots went
        lda a_big,x              ; through them, the model hit them)
        beq fz_next
        bra fz_add
:       tay
        lda is_flying,y
        beq fz_next
fz_add: jsr fly_add
fz_next:
        dex
        bpl frozen
        bra moved_all
thawed: jsr launch
        jsr sway
        jsr dive
move_aliens:
        jsr _a2_vbl_scan         ; keep counting during a two-step catch-up
        ldx #NALIENS-1
th_alien:
        lda a_state,x            ; a small seated alien: nothing to do
        beq :++                  ; empty slots are common on boss levels
        cmp #ST_FORM             ; (inline: most of them)
        bne :+
        lda a_big,x
        beq :++
:       jsr alien
:       dex
        bpl th_alien
        lda freeze_t
        ora freeze_t+1
        bne moved_all
        jsr boss_move
        jsr hurry_move
moved_all:
        lda boss_boom
        beq :+
        dec boss_boom
        beq :+
        lda boss_boom
        and #BOOM_T-1
        bne :+
        jsr boss_burst
:
        jsr _a2_vbl_scan
        lda nohit                ; test bench only: shots pass through
        bne :+++
        ldx #MAX_SHOTS-1
:       lda shot_y,x
        beq :+
        jsr shoot
:       dex
        bpl :--
:       lda ship_state           ; the ship: hits, then pickups (not
        ora game_over            ; while teleporting)
        ora phase
        bne fired
        lda invul_t
        ora shield_t
        ora shield_t+1
        bne :+
        jsr ship_hits
:       lda ship_state
        ora game_over
        bne fired
        jsr pickups
fired:  lda freeze_t
        ora freeze_t+1
        bne :+
        lda lkind                ; a bonus level's aliens never fire
        cmp #LK_BONUS
        beq :+
        jsr enemy_fire
:
end_step:
        jsr ship_timers
        jsr level_step
logic_done:
        rts

; A shot stopped by armour leaves a short spark at its leading end.
; Bound the work on a triple volley to one flash, even with NOVA active.
impact:
        lda shot_y,x
        sta hit_y
        stz shot_y,x
        phy
        ldy shot_c,x
        lda cell_byte,y
        sta hit_col
        ply
        lda #3
        sta hit_t
        rts

; X = last ship cell (the storm needs room for its gauge). Preserve tmp2,
; which tells both fire_weapon and ss_held whether the ship is alive.
move_ship:
        ldy move_dir
        beq ms_done
        bmi ms_left
        stx tmp
        lda #0
        cpy #2
        beq :+
        lda s_level
:       sec                      ; one cell, plus the gauge at full speed
        adc ship_c
        cmp tmp
        bcc ms_store
        txa
        bra ms_store
ms_left:
        stz tmp
        cpy #$FE
        beq :+
        lda s_level
        sta tmp
:       lda ship_c
        clc                      ; subtract one more than tmp
        sbc tmp
        bcs ms_store
        lda #0
ms_store:
        sta ship_c
ms_done:
        rts

; C set if the player can shoot something. Do not spend the entire FREEZE
; staring at an empty field, an off-screen entrance or a diver below the gun.
freeze_target:
        lda boss_hp
        bne ft_yes
        ldx #NALIENS-1
ft_scan:
        lda a_state,x
        beq ft_next
        cmp #ST_BOOM
        beq ft_next
        jsr shown_x
        bcc ft_next
        lda a_y,x
        cmp #SHIP_Y
        bcc ft_yes
        lda a_big,x              ; top of a big alien is 8 rows above a_y
        beq ft_next
        lda a_y,x
        cmp #SHIP_Y+8
        bcc ft_yes
ft_next:
        dex
        bpl ft_scan
        clc
        rts
ft_yes: sec
        rts

; The ship's explosion (then a respawn or GAME OVER), its invulnerability,
; the timed bonuses.
ship_timers:
        lda ship_state
        beq invul
        dec ship_state
        bne timers
        lda lives
        beq over
        lda #SHIP_MAX/2
        sta ship_c
        lda #RESPAWN_INVUL
        sta invul_t
        bra timers
over:   lda #1
        sta game_over
        lda #EV_OVER
        tsb snd_ev
        bra timers
invul:  lda phase
        bne timers
        lda invul_t
        beq timers
        dec invul_t
timers: lda pick_t                ; the pickup's name
        beq :+
        dec pick_t
:       lda phase                ; save timed bonuses for the next fight
        beq :+
        rts
:       lda nova_t
        beq :+
        dec nova_t
        bne :+
        stz chain
:       ldx #autofire_t-autofire_t  ; the timed bonuses (consecutive words)
        jsr tick16
        ldx #mult_t-autofire_t
        jsr tick16
        bne :+
        bcc :+
        lda #1                   ; multiplier over
        sta mult
:       ldx #shield_t-autofire_t
        jsr tick16
        ldx #freeze_t-autofire_t
        jmp tick16

; The level: playing until every wave is in and every alien gone, then
; TELEPORT_T steps of teleport, extended until the last pickup falls and
; any ship explosion finishes (no shop or level unlock on the final death).
level_step:
        lda game_over            ; (levels went on behind GAME OVER)
        jne ls_done
        lda phase
        jeq ls_play
        dec clear_t
        jne ls_done
        lda practice             ; keep the victory banner up until the title
        beq :+
        sta quit
tp_hold:
        inc clear_t
        rts
:
        lda ship_state
        bne tp_hold
        ldx #N_OBJ-1
:       lda obj_y,x
        bne tp_hold
        dex
        bpl :-
        stz phase
; The teleport is over: a sub-game whose icon was caught (lot 8), then the
; shop, then the next level (each one comes back here when it ends).
teleported:
        lda subgame
        beq tp_shop
        cmp #1
        bne :+
        lda #>STORM_OVL          ; the storm's code in place of combat.s
        jsr ovl_low
        jmp storm_start
:       stz subgame              ; Memory Station: the game waits
        lda noshop               ; (tests: closed at once, nothing turned)
        jne station_exit
        lda #1
        sta station
        rts
tp_shop:                         ; lot 14: a module, after the opening packs
        lda drafted              ; and after a boss, while one is missing
        bne tp_store
        lda mods
        cmp #<MODS_ALL
        bne :+
        lda mods+1
        cmp #>MODS_ALL
        beq tp_store
:       lda lkind
        cmp #LK_BOSS
        beq :+
        lda level
        cmp #4*DRAFT_PACKS
        bcs tp_store
        and #3
        cmp #3
        bne tp_store
:       lda noshop               ; (tests, demo: closed at once)
        bne draft_exit
        lda #DRAFT_LEVEL
        sta draft
        rts
; A module taken (or not): on with the teleport. At launch, the level again:
; the module may change it.
draft_exit:
        lda draft
        stz draft
        cmp #DRAFT_LAUNCH
        jeq setup_level
        lda #1
        sta drafted
        bra teleported
tp_store:
        lda level                ; the 4th level of a pack, credits enough:
        and #3                   ; the shop, the next level once it closes
        cmp #3
        bne next_level
        lda credits
        cmp #<SHOP_MIN
        lda credits+1
        sbc #>SHOP_MIN
        bcc next_level
        lda noshop               ; (tests: closed at once, nothing bought)
        jne shop_exit
        lda #1
        sta shop
        rts
next_level:
        stz drafted
        lda level
        inc a
        ldx demo
        beq :+
        jsr demo_next
:       sta level
        cmp #LEVELS
        bne nl_setup
        stz level
        lda loop                 ; saturates (255 + 1 was loop 0: easy again)
        inc a
        beq :+
        sta loop
:       lda remix                ; a real game (lot 15): the ending, then on
        beq nl_setup
        lda noshop               ; (tests: not shown)
        bne nl_setup
        inc ending
nl_setup:
        jsr setup_level
        lda #1                   ; the LEVEL banner already gave warning
        sta entry_t
        rts
ls_play:
        inc level_t              ; (saturates at $FFFF)
        bne :+
        inc level_t+1
        bne :+
        dec level_t
        dec level_t+1
:       lda hurry                ; a level that drags: the saucer
        bne ls_clear             ; (normal and big levels only)
        lda lkind
        cmp #LK_BONUS
        bcs ls_clear
        lda level_t
        cmp #<HURRY_T
        lda level_t+1
        sbc #>HURRY_T
        bcc ls_clear
        lda #1
        sta hurry
        sta h_dir
        stz h_x
        lda #HURRY_FIRE
        sta h_t
ls_clear:
        lda entry_w
        cmp #ROWS
        jne ls_done
        lda boss_hp              ; (the boss, down and burnt out)
        ora boss_boom
        jne ls_done
        ldx #NALIENS-1
:       lda a_state,x
        jne ls_done
        dex
        bpl :-
        lda lkind                ; a bonus level all shot: the prize
        cmp #LK_BONUS
        bne :+
        lda bonus_kills
        cmp #NALIENS
        bne :+
        stz pts_hi               ; BCD 10 000
        lda #1
        sta pts_top
        lda #0
        jsr add_points3
        inc perfects             ; (lot 10: paid again at the end, front.s)
        bne :+
        dec perfects             ; (255 at most)
:
        lda lost_ship
        bne ls_over
        lda #$10                 ; +1,000 for a clear without losing a ship,
        ldx #PM_CLEAN            ; +5,000 on an event level
        ldy event
        beq :+
        lda #$50
        inx
:       sta pts_hi
        stx pick_msg
        lda #0
        jsr add_points
        lda mods
        and #MOD_REPAIR
        beq :+
        lda armour
        cmp #2
        bcs :+
        inc armour
:
        lda #PICK_T
        sta pick_t
        bra ls_over              ; the boss's life and coin can still fall
meteor_over:                     ; the Meteor Storm icon ends the level now
        ldx #N_OBJ-1
:       stz obj_y,x
        dex
        bpl :-
ls_over:
        lda #1
        sta phase
        stz hurry
        stz fire_buf
        lda #TELEPORT_T
        ldx practice
        beq :+
        lda #60                  ; two seconds of BOSS DOWN at 30 Hz
:       sta clear_t
        ldx #MAX_SHOTS-1
:       stz shot_y,x
        dex
        bpl :-
clear_bombs:
        ldx #E_SHOTS-1
:       stz e_y,x
        dex
        bpl :-
ls_done:
        rts

; ---------------------------------------------------------------------------
; The shop (lot 7; its screen: shop.s). Items and prices: tools/bonus.py
; (model.ITEMS).
; X = item: C = 1 if it can be bought (credits enough, not at its limit).
; Keeps X.
shop_can:
        lda credits
        cmp item_lo,x
        lda credits+1
        sbc item_hi,x
        bcc sc_done
        ; fall through
; X = item: C = 1 if it is not at its limit. Keeps X.
shop_room:
        txa
        asl
        tay
        lda sc_test+1,y
        pha
        lda sc_test,y
        pha
sc_done:
        rts                      ; (to the test: C = 1 if it can be bought)
sc_test:
        .word c_speed-1, c_bullet-1, c_double-1, c_less-1, c_triple-1
        .word c_auto-1, c_armour-1, c_life-1, c_marker-1, c_time-1
c_speed:
        lda #S_MAX-1
        cmp s_level
        rts
c_bullet:
        lda #B_MAX-1
        cmp shot_limit
        rts
c_double:
        lda #0
        cmp weapon
        rts
c_less: lda s_level
        cmp #2
        rts
c_triple:
        lda #1
        cmp weapon
        rts
c_auto: lda #<(AUTO_T-1)
        cmp autofire_t
        lda #>(AUTO_T-1)
        sbc autofire_t+1
        rts
c_armour:
        lda #1
        cmp armour
        rts
c_life: lda #3
        cmp lives
        rts
c_marker:
        lda marks
        eor #63
        cmp #1
        rts
c_time: lda #T_MAX-1
        cmp t_level
        rts

; X = item: bought if it can be (C = 1), the price taken. Keeps X.
shop_buy:
        jsr shop_can
        bcc sb_done
        sed
        lda credits
        sbc item_lo,x            ; (C = 1)
        sta credits
        lda credits+1
        sbc item_hi,x
        sta credits+1
        cld
        txa
        asl
        tay
        lda sb_do+1,y
        pha
        lda sb_do,y
        pha
sb_done:
        rts
sb_do:  .word d_speed-1, d_bullet-1, d_double-1, d_less-1, d_triple-1
        .word d_auto-1, d_armour-1, d_life-1, d_marker-1, d_time-1
d_speed:
        inc s_level
        sec
        rts
d_bullet:
        inc shot_limit
        sec
        rts
d_double:
        lda #1
        bra :+
d_triple:
        lda #2
:       sta weapon
        sec
        rts
d_less: dec s_level
        sec
        rts
d_auto: lda #<AUTO_T
        sta autofire_t
        lda #>AUTO_T
        sta autofire_t+1
        sec
        rts
d_armour:
        inc armour
        sec
        rts
d_life: inc lives
        sec
        rts
d_marker:                        ; the first mark missing
        lda marks
        eor #$FF
        sta tmp
        lda marks
        inc a
        and tmp
        ora marks
        sta marks
        sec
        rts
d_time: inc t_level
        sec
        rts

; Leaving Memory Station (lot 8): on to the shop or the next level.
station_exit:
        stz station
        stz m_round
        jmp teleported

; Leaving the shop: the 6 marks -> rank + 1, the dark one -> rank - 1;
; then the next level.
shop_exit:
        lda marks
        cmp #63
        bne :+
        stz marks
        lda rank
        cmp #RANK_MAX
        bcs :+
        inc rank
:       lda mark_dark
        beq :+
        stz mark_dark
        lda rank
        beq :+
        dec rank
:       stz shop
        jmp next_level

; The level's kind and parameters: loop-0 tables (tools/bonus.py), made
; harder once a loop (saturating; twenty loops reach every bound).
; EASY: dive_gap+X += half of it (255 at most).
sl_half:
        lda dive_gap,x
        lsr
        clc
        adc dive_gap,x
        bcc :+
        lda #255
:       sta dive_gap,x
        rts

; A = level, X = field: the record's bytes from that field on -> lv_rec
; (aux lv_recs + LV_REC * level).
lv_get: sta tmp
        stz af_dst+1             ; (the high byte of the product)
        txa
        pha
        ldx #LV_REC
:       clc
        adc tmp
        bcc :+
        inc af_dst+1
:       dex
        bne :--
        clc
        adc #<lv_recs
        plx
        pha
        lda af_dst+1
        adc #>lv_recs
        tay
        txa
        clc
        adc #<lv_rec
        sta af_dst
        lda #>lv_rec
        adc #0
        sta af_dst+1
        stx tmp
        lda #LV_REC
        sec
        sbc tmp
        sta af_len
        stz af_len+1
        pla
        jmp aux_fetch
; Lot 16: the level's three dives beside the common one, from the library in
; aux memory: b, c and (b + c) mod NLIBRARY, LV_FLIGHT = b << 4 | c.
flight_load:
        lda a:lv_rec+LV_FLIGHT
        and #15
        pha
        ldx #2
        jsr fl_slot
        lda a:lv_rec+LV_FLIGHT
        lsr
        lsr
        lsr
        lsr
        pha
        ldx #1
        jsr fl_slot
        pla
        sta tmp
        pla
        clc
        adc tmp
        cmp #NLIBRARY
        bcc :+
        sbc #NLIBRARY            ; carry is set
:       ldx #3
fl_slot:                         ; library dive A -> slot X
        tay
        lda dive_lo,x
        sta af_dst
        lda dive_hi,x
        sta af_dst+1
        lda #FLY_SLOT
        sta af_len
        stz af_len+1
        lda flib_lo,y
        ldx flib_hi,y
        phx
        ply
        jmp aux_fetch
; Each row's stagger and species, from the record.
lv_shape:
        ldx #ROWS-1
:       lda a:lv_rec+LV_STAGGER
        and col_bit,x
        beq :+
        lda #ROW_SHIFT
:       sta row_sh,x
        lda a:lv_rec+LV_DESIGN
        and col_bit,x
        beq :+
        lda #DESIGN2             ; the second species' table entries
:       sta row_base,x
        dex
        bpl :---
        rts

setup_level:
        jsr combat_load          ; (after a storm: combat.s again)
        lda level
        ldx #0
        jsr lv_get
        jsr flight_load
        lda a:lv_rec+LV_KIND
        sta lkind
        lda a:lv_rec+LV_DIVE
        sta dive_gap
        lda a:lv_rec+LV_DIVERS
        sta max_divers
        lda a:lv_rec+LV_FIRE
        sta fire_gap
        lda a:lv_rec+LV_BOMB
        sta bomb_dy
        lda a:lv_rec+LV_KAMI
        sta kami_dy
        jsr lv_shape
        lda loop                 ; the loop's steps (20 at most), + 1 HARD,
        cmp #20                  ; + 2 ACE (model.level_params; the demo
        bcc :+                   ; plays NORMAL)
        lda #20
:       ldy remix                ; (a real game: 4 steps a loop, one more than
        beq :+                   ; its last boss had left)
        asl
        asl
        cmp #20
        bcc :+
        lda #20
:       ldy demo
        bne :+
        ldy mode
        bmi :+
        clc
        adc mode
        cmp #21
        bcc :+
        lda #20
:       ldy remix                ; a real game (lot 14: modules): a step more
        beq :+                   ; after each boss
        ldy level
.repeat 3, I
        cpy #25*(I+1)
        adc #0
.endrepeat
:       tax
        beq sl_easy
sl_loop:
        lda dive_gap             ; max(8, dive_gap - 4)
        sec
        sbc #4
        cmp #8
        bcs :+
        lda #8
:       sta dive_gap
        lda max_divers           ; min(7, max_divers + 2): more is past the
        clc                      ; frame budget
        adc #2
        cmp #8
        bcc :+
        lda #7
:       sta max_divers
        lda fire_gap             ; max(5, fire_gap - 3)
        sec
        sbc #3
        cmp #5
        bcs :+
        lda #5
:       sta fire_gap
        lda bomb_dy              ; min(7, bomb_dy + 1)
        cmp #7
        bcs :+
        inc bomb_dy
:       lda kami_dy
        cmp #7
        bcs :+
        inc kami_dy
:       dex
        bne sl_loop
sl_easy:
        lda demo                 ; EASY: dives and bombs half as far apart
        bne sl_set               ; again, two divers fewer (1 at least),
        lda mode                 ; bombs and kamikazes a row slower (2 at
        bpl sl_set               ; least)
        ldx #fire_gap-dive_gap
        jsr sl_half
        ldx #0
        jsr sl_half
        lda max_divers
        sec
        sbc #2
        beq :+
        bpl :++
:       lda #1
:       sta max_divers
        lda bomb_dy
        cmp #3
        bcc :+
        dec bomb_dy
:       lda kami_dy
        cmp #3
        bcc sl_set
        dec kami_dy
sl_set: jsr remix_level          ; events, CRYO (combat.s)
        lda #0                   ; boss levels: only waves 3 and 4 (escorts)
        ldx lkind
        cpx #LK_BOSS
        bne :+
        lda #3
:       sta entry_w
        stz entry_k
        lda #ENTRY_FIRST
        sta entry_t
        lda dive_gap
        sta dive_t
        lda fire_gap
        sta fire_t
        stz level_t
        stz level_t+1
        stz bonus_kills
        stz lost_ship
        stz ray_clock
        stz hurry
        ldx #ROWS-1
:       stz w_kills,x
        dex
        bpl :-
        ldx #6
        lda lkind
        cmp #LK_BOSS
        bne :+
        ldx #E_SHOTS
        stx bomb_count
        jmp boss_setup
:       stx bomb_count
        rts

; ---------------------------------------------------------------------------
; A cell every BOSS_STEP steps (lot 10c), bouncing at the walls; a
; spread every boss_gap steps, an aimed bomb half-way.
boss_move:
        lda boss_hp
        jeq bm_done
        jsr boss_phase
        cpx #0
        bne @move
        inc ray_clock           ; the hold never interrupts the firing clock
        lda ray_clock
        and #63
        sta ray_clock
        cmp #32
        bcs bm_fire
@move:  dec boss_mv
        bne bm_fire
        lda #BOSS_STEP
        ldx boss_action
        bpl :+
        ldx level
        cpx #99
        bne @speed
        asl                      ; DOOM cruises until it dives
        bra @speed
:       bne @speed
        lsr                      ; RAY sweeps twice as fast
@speed: sta boss_mv
        jsr bm_leap
        tay                      ; 1 <= x <= BOSS_MAX_X?
        dey
        cpy #BOSS_MAX_X
        bcc :+
        lda boss_dir
        eor #$FE                 ; 1 <-> $FF
        sta boss_dir
        jsr bm_leap
:       sta boss_x
bm_fire:
        lda boss_x
        clc
        adc #BOSS_CELLS/2
        sta b_c                  ; its middle
        lda boss_y
        clc
        adc #BOSS_H
        sta b_y
        dec boss_t
        bne bm_aim
        lda boss_gap
        sta boss_t
        stz b_dx                 ; core first, even with one slot left
        jsr spread_bomb
        lda level                ; 24, 49, 74, 99 -> 0, 8, 16, 24
        lsr
        lsr
        and #$18
        sta tmp
        lda boss_wave
        asl
        asl
        ora tmp
        sta tmp
        lda boss_wave
        eor #1
        sta boss_wave
        jsr phase_spread
        ldx #0                   ; distinct muzzles so bombs never start stacked
bm_gun: txa
        and #1
        tay
        lda boss_gun,y
        beq :+
        lda gun_cell,x
        clc
        adc boss_x
        sta b_c
        txa
        ora tmp
        tay
        lda gun_dx,y
        sta b_dx
        jsr spread_bomb          ; keeps X
:       inx
        cpx #4
        bne bm_gun
bm_done:
        rts
gun_cell: .byte 4, 19, 1, 22
bm_aim: lda boss_gap
        lsr
        cmp boss_t
        bne bm_done
        ; fall through
; Snapshot the target once. Distribute the horizontal distance over
; ceil((SHIP_Y - b_y) / bomb_dy) steps using an integer error accumulator.
aim_bomb:
        lda ship_c
        clc
        adc #3
        ldy #1
        sec
        sbc b_c                 ; preserve Z for a straight shot
        bcs :+
        ldy #$FF
        eor #$FF
        inc a
:       sta tmp
        bne :+
        ldy #0
:       sty b_dx
        ldy #12
        lda boss_hp
        beq @normal
        dey
        lda e_y,y
        beq @ready
        dey
        lda e_y,y
        bne @full
        bra @ready
@normal:
        jsr bomb_slot
        bmi @full
@ready: jsr bomb_store
        lda tmp
        sta e_run,y
        lda #SHIP_Y-1
        sec
        sbc b_y
        ldx #0
:       inx
        sbc bomb_dy
        bcs :-
        txa
        sta e_den,y
        lsr
        sta e_err,y
@full:  rts

; The hurry-up saucer: 2 cells a step along the top, bouncing, out of
; reach; an aimed bomb every HURRY_FIRE steps.
hurry_move:
        lda hurry
        beq hm_done
        jsr hm_next
        cmp #ALIEN_MAX+1         ; (also negative)
        bcc :+
        lda h_dir
        eor #$FE                 ; 1 <-> $FF
        sta h_dir
        jsr hm_next
:       sta h_x
        dec h_t
        bne hm_done
        lda #HURRY_FIRE
        sta h_t
        lda h_x
        clc
        adc #3
        sta b_c
        lda #HURRY_Y+ALIEN_H
        sta b_y
        jmp aim_bomb
hm_next:                         ; A = h_x + 2 * h_dir
        lda h_dir
        asl
        clc
        adc h_x
hm_done:
        rts

; A = boss_x + boss_dir (lot 10c: a cell at a time).
bm_leap:
        lda boss_x
        clc
        adc boss_dir
        rts

; A 16-bit timer at game_vars+X: one step less if not 0. C = 1 and Z = 1 if
; it has just reached 0.
tick16: lda autofire_t,x
        ora autofire_t+1,x
        beq :++
        lda autofire_t,x
        bne :+
        dec autofire_t+1,x
:       dec autofire_t,x
        lda autofire_t,x
        ora autofire_t+1,x
        sec
        rts
:       clc                      ; already 0 (Z = 1, C = 0)
        rts

; A tap overrides the hold cadence. If all slots are busy, retry for
; FIRE_BUFFER more steps. Holding the button never queues a delayed tap.
fire_weapon:
        lda tmp2                 ; exploding or game over
        ora phase
        beq :+
        stz fire_req
        stz fire_buf
        stz auto_cnt
        rts
:       lda auto_cnt
        cmp #EASY_GAP
        bcs :+
        inc auto_cnt
:       lda fire_req
        beq :+
        stz fire_req
        lda #FIRE_BUFFER+1
        sta fire_buf
:       lda fire_buf
        beq fw_held
        dec fire_buf
        bra volley
fw_held:
        lda fire_held
        ora trigger
        beq fw_done
        lda chain
        cmp #NOVA_KILLS
        beq fw_auto
        lda autofire_t
        ora autofire_t+1
        beq :+
fw_auto:
        ldy #AUTO_GAP
        bra fw_gap
:       lda trigger
        bne fw_slow
        lda demo
        bne fw_slow
        lda mode                 ; EASY held fire ($FF)
        bpl fw_done
fw_slow:
        ldy #EASY_GAP
fw_gap: lda mods                 ; OVERCLOCK: 3 and 4 steps, not 4 and 6
        and #MOD_OVERCLOCK
        beq :+
        dey
        cpy #AUTO_GAP
        bcc :+
        dey
:       cpy auto_cnt
        bcc volley
        beq volley
fw_done:
        rts

; Reserve up to three slots in one descending pass. Fire the pattern
; that fits: centre, parallel pair or fan. The first projectile still
; gets the highest free slot (collision order).
volley:
        lda chain
        cmp #NOVA_KILLS
        bne :+
        lda #2                   ; temporary fan, no change to the bought gun
        ldx #MAX_SHOTS
        bra vl_start
:       lda weapon
        ldx shot_limit
vl_start:
        sta tmp
        ldy #0
vl_find:
        dex
        bmi vl_ready
        lda shot_y,x
        bne vl_find
        phx
        iny
        cpy tmp                  ; weapon 0..2 requests 1..3 projectiles
        bcc vl_find
        beq vl_find
vl_ready:
        tya
        beq vl_done              ; no room: keep any buffered tap
        sty cnt
        lda wpn_last-1,y
        tay
vl_shot:
        plx
        lda #SHOT_Y0
        sta shot_y,x
        lda ship_c
        clc
        adc wpn_cell,y
        sta shot_c,x
        lda wpn_dx,y
        sta shot_dx,x
        dey
        dec cnt
        bne vl_shot
        stz fire_buf             ; even a partial volley counts as fired
        stz auto_cnt
        lda #EV_SHOT             ; sound.s (not logic state)
        tsb snd_ev
vl_done:
        rts

; ---------------------------------------------------------------------------
; Shot X against the aliens. Seated ones: the one formation row its rows can
; touch (shot_frow), then the column under its cell (col_of). Then the
; flying list. A hit frees the shot, explodes the alien, scores.
shoot:  lda boss_hp                ; the boss first
        beq sh_grid
        lda shot_c,x             ; boss_x <= c <= boss_x + BOSS_CELLS - 1
        cmp boss_x
        bcc sh_grid
        lda boss_x
        clc
        adc #BOSS_CELLS-1
        cmp shot_c,x
        bcc sh_grid
        lda shot_y,x
        clc
        adc #SHOT_H-1
        sec
        sbc boss_y
        cmp #BOSS_H+SHOT_H-1
        bcs sh_grid
        lda shot_c,x
        sec
        sbc boss_x
        ldy #0
        cmp #GUN_WIDTH
        bcc sh_gun
        iny
        cmp #BOSS_CELLS-GUN_WIDTH
        bcs sh_gun
        cmp #BOSS_CORE0
        bcc sh_armour
        cmp #BOSS_CORE1+1
        bcs sh_armour
        jsr impact
        dec boss_hp
        lda #$10                 ; BCD 10
        stz pts_hi
        jsr add_points
        lda #EV_ARMOUR
        tsb snd_ev
        lda boss_hp
        bne :+
        jmp boss_down
:       rts
sh_armour:
        stz shot_y,x             ; inert armour absorbs without a damage flash
        rts
sh_gun: lda boss_gun,y
        beq :+                   ; the opening under a broken gun is clear
        jsr impact
        lda boss_gun,y
        dec a
        sta boss_gun,y
        beq sh_break
        lda #EV_ARMOUR
        tsb snd_ev
:       rts
sh_break:
        lda #EV_KILL
        tsb snd_ev
        lda #$05                 ; BCD 500, with the usual multiplier
        sta pts_hi
        lda #0
        jmp add_points
sh_grid:
        ldy shot_y,x
        lda shot_frow,y
        bmi sh_fly
        sta tmp2                 ; row
        tay
        lda shot_c,x
        sec
        sbc #FORM_X0
        bcc sh_fly
        sec
        sbc row_off,y
        bcc sh_fly
        sec
        sbc row_sh,y
        bcc sh_fly
        cmp #COLS*FORM_DX
        bcs sh_fly
        tay
        lda col_of,y
        bmi sh_fly
        sta tmp
        lda tmp2
        asl
        asl
        asl
        ora tmp
        tay                      ; alien
        lda a_state,y
        cmp #ST_FORM
        bne sh_fly
        lda a_big,y              ; (a big one: through the list)
        bne sh_fly
        jsr kill_shot
        lda #$50                 ; BCD 50
        stz pts_hi
        jsr add_points
        jmp drop
sh_fly: lda fly_bottom           ; 0 also rejects an empty list
        cmp shot_y,x
        bcc sh_done
        ldy #0
        lda shot_c,x             ; fl_x0 <= c <= fl_x1 (Y = list position)
fly_shot:
        cmp fl_x0,y
        bcc fly_miss
        cmp fl_x1,y
        beq :+
        bcs fly_miss
:       lda fl_y1,y              ; y <= fl_y1, y + 5 >= fl_y0
        cmp shot_y,x
        bcc fly_reload
        lda shot_y,x
        clc
        adc #SHOT_H-1
        cmp fl_y0,y
        bcc fly_reload
        phy                      ; only save the list index on overlap
        lda fly_list,y
        tay
        jsr is_target            ; still a target (not shot this step)?
        bcs fly_hit
        ply
fly_reload:
        lda shot_c,x             ; horizontal misses still have C in A
fly_miss:
        iny
        cpy nfly
        bne fly_shot
sh_done:
        rts
fly_hit:
        pla                      ; finished with the list
        lda a_big,y
        beq fs_small
        lda a_hp,y               ; a big one: two hits
        dec a
        sta a_hp,y
        beq :+
        jsr impact
        lda #EV_ARMOUR
        tsb snd_ev
        rts
:       jsr kill_shot
        lda #$02                 ; BCD 200
        sta pts_hi
        lda #$00
        jsr add_points
        jmp drop_mark
fs_small:
        jsr kill_shot
        lda a_y,y
        asl                      ; +200 for a point-blank interception
        lda #$01
        bcc :+
        lda #$03
:       sta pts_hi
        lda #$00
        jsr add_points
        lda lkind                ; bonus level: count; kamikaze: a wave
        cmp #LK_BONUS            ; shot down pays 2000 << wave
        bne :+
        inc bonus_kills
        bra :++
:       cmp #LK_KAMI
        bne :+
        phx
        tya
        lsr
        lsr
        lsr
        tax
        inc w_kills,x
        lda w_kills,x
        cmp #COLS
        bne fs_paid
        lda kami_hi,x
        sta pts_hi
        lda kami_top,x
        sta pts_top
        lda #0
        jsr add_points3
fs_paid:
        plx
:       jmp drop

; Y = alien: C = 1 if it is a list target: flying (enter, dive, home,
; pass, kamikaze) or a seated big one. Keeps X, Y.
is_target:
        lda a_state,y
        beq :++
        cmp #ST_BOOM
        beq :++
        cmp #ST_FORM
        bne :+
        lda a_big,y
        beq :++
:       sec
        rts
:       clc
        rts

; X = alien: C = 1 if on screen (rows FIELD_TOP..191; big: from 16, its top
; not in the HUD). Keeps X, Y.
shown_x:
        lda a_y,x
        cmp #192
        bcs :++
        pha
        lda a_big,x
        beq :+
        pla
        cmp #16
        rts
:       pla
        cmp #FIELD_TOP
        rts
:       clc
        rts

; A big alien Y leaves the pack's rank mark (always, a slot free). Keeps X, Y.
drop_mark:
        lda a_y,y
        cmp #192-OBJ_H+1
        bcs dm_done
        phx
        ldx #N_OBJ
:       dex
        bmi dm_full
        lda obj_y,x
        bne :-
        lda a_y,y
        sta obj_y,x
        lda a_x,y
        clc
        adc #3
        phy
        tay
        lda div7,y
        sta obj_k,x
        ply
        lda level                ; mark0 + pack mod 6
        lsr
        lsr
:       cmp #6
        bcc :+
        sbc #6
        bra :-
:       clc
        adc #K_MARK0
        sta obj_kind,x
dm_full:
        plx
dm_done:
        rts

; Only a kill by a shot counts. No charging off a ram, the boss's
; escorts when its core breaks, or the NOVA burst itself.
shot_kill:
        lda ship_state
        ora game_over
        bne explode
        lda chain
        cmp #NOVA_KILLS
        beq explode
        lda chain
        beq :+
        sta pts_hi               ; links 2, 3 and 4: +100, +200, +300
        lda #0
        jsr add_points
:       jsr chain_link
; Alien Y explodes. Keeps X, Y.
explode:
        lda #EV_KILL
        tsb snd_ev
        lda #ST_BOOM
        sta a_state,y
        lda #BOOM_T
        sta a_timer,y
        rts

; One more link: PRIMER doubles the first, a NOVA RUSH every one. The last
; one: NOVA. Keeps X, Y.
chain_link:
        lda chain
        bne :+
        lda mods+1
        and #>MOD_PRIMER
        beq :+
        inc chain
:       lda event
        cmp #EV_RUSH
        bne :+
        inc chain
:       inc chain
        lda chain
        cmp #NOVA_KILLS
        bcc chain_window
        lda #NOVA_KILLS
        sta chain
        inc novas
        bne :+
        dec novas
:       lda mods+1
        and #>MOD_AFTERBURN
        beq :+
        lda #AFTERBURN_TIME-NOVA_TIME
:       clc
        adc #NOVA_TIME+1
        sta nova_t
        phx
        jsr clear_bombs
        plx
        lda #EV_NOVA
        tsb snd_ev
        rts
chain_window:
        lda mods+1
        and #>MOD_TEMPO
        beq :+
        lda #TEMPO_WINDOW-NOVA_WINDOW
:       clc
        adc #NOVA_WINDOW+1       ; ship_timers runs later on this step
        sta nova_t
        rts

; score += BCD (pts_hi A) * mult, eight digits, saturating; add_points3: plus
; pts_top in the third byte (prizes of 10 000 and more). Keeps X, Y.
add_points:
        stz pts_top
add_points3:
        sta pts_lo
        phx
        ldx mult
ap_add: sed
        clc
        lda score
        adc pts_lo
        sta score
        lda score+1
        adc pts_hi
        sta score+1
        lda score+2
        adc pts_top
        sta score+2
        lda score+3
        adc #0
        sta score+3
        bcc :+
        lda #$99
        sta score
        sta score+1
        sta score+2
        sta score+3
:       cld
        dex
        bne ap_add
        plx
        rts

; A kill by alien Y may drop an object (DROP_RATE / 256), of a kind drawn
; from drop_table, in the last free slot, on the 14-dot column under the
; alien's middle. Keeps X, Y.
drop:   lda level                ; first pack: predictable gold carriers
        cmp #4
        bcs dr_random
        tya
        and #COLS-1
        cmp #3                   ; central-left alien of each wave
        bne dr_random
        lda #K_C50               ; must still shoot it and catch the coin
        bra dr_guard
dr_random:
        jsr rand8
        sta tmp
        lda event                ; GOLD RUSH: every other kill, a coin
        cmp #EV_GOLD
        beq dr_gold
        lda mods
        and #MOD_LUCKY
        beq :+
        lda #LUCKY_RATE-DROP_RATE
:       clc
        adc #DROP_RATE-1
        cmp tmp
        bcc dr_done
        jsr rand8                ; the kind from the high byte: the low one
        lda prng_hi              ; is the first draw shifted (bug hunt:
        and #63                  ; only coins and S ever dropped)
        phy
        tay
        lda drop_table,y
        ply
        bra dr_guard
dr_gold:
        lda tmp
        bmi dr_done
        jsr rand8
        lda prng_hi
        and #1                   ; K_C10 or K_C50
.assert K_C10 = 0 && K_C50 = 1, error, "GOLD RUSH coins"
dr_guard:
        pha                      ; guard: an object from an alien below
        lda a_y,y                ; row 184 would be drawn past row 191 (into
        cmp #192-OBJ_H+1         ; the zero page); shots hit nothing so low
        pla
        bcs dr_done
        phx
        ldx #N_OBJ
:       dex
        bmi dr_full
        pha
        lda obj_y,x
        bne dr_busy
        pla
        sta obj_kind,x
        lda a_y,y
        sta obj_y,x
        lda a_x,y
        clc
        adc #3
        phy
        tay
        lda div7,y
        sta obj_k,x
        ply
        bra dr_full
dr_busy:
        pla
        bra :-
dr_full:
        plx
dr_done:
        rts

; The ship takes every object it touches (the order: slots down).
pickups:
        ldx #N_OBJ-1
pk_obj: lda obj_y,x
        beq pk_next
        cmp #SHIP_HIT_Y0-OBJ_H+1 ; rows y..y+OBJ_H-1 meet the ship's
        bcc pk_next
        cmp #SHIP_HIT_Y1+1
        bcs pk_next
        ldy obj_k,x              ; cells 7k..7k+6 meet ship_c+1..ship_c+5
        lda k7,y
        clc
        adc #6-SHIP_HIT_X0
        cmp ship_c
        bcc pk_next
        lda ship_c
        clc
        adc #SHIP_HIT_X1
        cmp k7,y
        bcc pk_next
        stz obj_y,x
        lda obj_kind,x
        phx
        jsr take
        plx
        lda #PICK_T              ; named, and heard: a malus has its sound
        sta pick_t
        ldy #EV_BONUS
        lda pick_msg
        cmp #PM_LESS_SPEED
        bcs :+
        cmp #K_W1
        beq :+
        cmp #K_MARKDARK
        bne :++
:       ldy #EV_MALUS
:       tya
        tsb snd_ev
pk_next:
        dex
        bpl pk_obj
        rts

; The effect of object kind A; pick_msg = what it did.
take:   sta pick_msg
        asl
        tax
        jmp (take_tab,x)
take_tab:
        .addr tk_c10, tk_c50, tk_c100, tk_c200, tk_s, tk_b, tk_t, tk_w1, tk_w2, tk_w3
        .addr tk_auto, tk_armour, tk_life, tk_skull, tk_e, tk_x, tk_lt, tk_r, tk_a
        .addr tk_x2, tk_x5, tk_shield, tk_freeze, tk_mark, tk_mark, tk_mark, tk_mark
        .addr tk_mark, tk_mark, tk_dark, tk_meteor, tk_memory, tk_p1k, tk_p5k, tk_p10k
.assert (* - take_tab) / 2 = NKIND, error, "one effect per kind"
tk_c10: lda #$10
        ldy #$00
        bra coin
tk_c50: lda #$50
        ldy #$00
        bra coin
tk_c100:
        lda #$00
        ldy #$01
        bra coin
tk_c200:
        lda #$00
        ldy #$02
coin:   sta tmp                  ; MIDAS: paid twice
        lda mods
        and #MOD_MIDAS
        beq :+
        lda tmp
        phy
        jsr credit
        ply
:       lda tmp
credit: sed                      ; credits += BCD (Y A), at most 9999
        clc
        adc credits
        sta credits
        tya
        adc credits+1
        sta credits+1
        cld
        bcc :+
        lda #$99
        sta credits
        sta credits+1
:       rts
tk_s:   lda s_level
        cmp #S_MAX
        bcs gauge_full
        inc s_level
        rts
tk_b:   lda shot_limit
        cmp #B_MAX
        bcs gauge_full
        inc shot_limit
        rts
tk_t:   lda t_level
        cmp #T_MAX
        bcs gauge_full
        inc t_level
        rts
gauge_full:                      ; a gauge (or armour, lives) at its maximum
        lda #PM_POINTS
        sta pick_msg
        lda #$05                 ; BCD 500
        sta pts_hi
        lda #$00
        jmp add_points
tk_w1:  lda #0
        bra :+
tk_w2:  lda #1
        bra :+
tk_w3:  lda #2
:       sta weapon
        rts
tk_auto:
        ldx #autofire_t-autofire_t
        bra timed
tk_x2:  lda #2
        bra :+
tk_x5:  lda #5
:       cmp mult                 ; the larger multiplier, timed anew
        bcc :+
        sta mult
:       ldx #mult_t-autofire_t
        bra timed
tk_shield:
        ldx #shield_t-autofire_t
        bra timed
tk_freeze:
        ldx #freeze_t-autofire_t
timed:  ldy t_level              ; a timed bonus: 10 * t_level seconds
        lda dur_lo,y
        sta autofire_t,x
        lda dur_hi,y
        sta autofire_t+1,x
        rts
tk_armour:
        lda armour
        cmp #2
        bcs gauge_full
        inc armour
        rts
tk_life:
        lda lives
        cmp #4
        bcs gauge_full
        inc lives
        rts
tk_skull:                        ; a malus, by chance
        jsr rand8
        and #3
        tax
        lda skull_msg,x
        sta pick_msg
        txa
        beq tk_w1
        cmp #2
        bcc sk_speed
        beq sk_shots
        ldx #7                   ; 3: every timed bonus ends
:       stz autofire_t,x
        dex
        bpl :-
        lda #1
        sta mult
        rts
sk_speed:
        lda s_level
        cmp #2
        bcc :+
        dec s_level
:       rts
sk_shots:
        lda shot_limit
        cmp #B_MIN+1
        bcc :+
        dec shot_limit
:       rts
skull_msg: .byte K_W1, PM_LESS_SPEED, PM_LESS_BULLET, PM_LOST
tk_e:   lda #1
        bra letter
tk_x:   lda #2
        bra letter
tk_lt:  lda #4
        bra letter
tk_r:   lda #8
        bra letter
tk_a:   lda #16
letter: tsb extra_bits
        lda extra_bits
        cmp #EXTRA_ALL
        bne :+
        stz extra_bits           ; E X T R A: a life
        lda #K_LIFE
        sta pick_msg
        bra tk_life
:       rts
tk_mark:                         ; rank marks 0..5 (lot 7): kind - K_MARK0
        txa
        lsr
        sec
        sbc #K_MARK0
        tax
        lda bit_of,x
        tsb marks
        rts
bit_of: .byte 1, 2, 4, 8, 16, 32
tk_dark:
        lda #1
        sta mark_dark
        rts
; Lot 11, Warblade: the Meteor Storm icon ends the level at once (not a
; boss level: the storm waits for its end there).
tk_meteor:
        lda #1
        sta subgame
        lda lkind
        cmp #LK_BOSS
        beq :++
        ldx #NALIENS-1
:       stz a_state,x
        dex
        bpl :-
        lda #ROWS
        sta entry_w
        jmp meteor_over
:       rts
tk_p1k: lda #$10                 ; Meteor Storm's point tabs
        bra :+
tk_p5k: lda #$50
        bra :+
tk_p10k:
        lda #$00
        ldx #$01
        stx pts_top
        bra :++
:       stz pts_top
:       sta pts_hi
        lda #0
        jmp add_points3
tk_memory:                       ; sub-games (lot 8; the storm: storm.s)
        lda #2
        sta subgame
        rts

; Bomb top rows that touch the hull, by column from ship_c + 1. The
; shoulders above the wings are empty (tools/sprites.py, model.BOMB_HULL).
bomb_first: .byte SHIP_Y+6-BOMB_H+1, SHIP_Y+2-BOMB_H+1, SHIP_Y+2-BOMB_H+1
            .byte SHIP_Y+2-BOMB_H+1, SHIP_Y+6-BOMB_H+1
bomb_past:  .byte SHIP_Y+8, SHIP_Y+10, SHIP_Y+8, SHIP_Y+10, SHIP_Y+8

; The ship against the bombs, then against the flying aliens (first hit
; only). Armour takes a bomb and gives a shield; an alien kills anyway.
ship_hits:
        ldx bomb_count
        dex
hit_bomb:
        lda e_y,x
        beq hb_next
        lda e_c,x                ; ship_c+1 <= c <= ship_c+5
        sec
        sbc ship_c
        sec
        sbc #SHIP_HIT_X0
        cmp #SHIP_HIT_X1-SHIP_HIT_X0+1
        bcs hb_beside
        tay
        lda e_y,x
        cmp bomb_first,y
        bcc hb_next
        cmp bomb_past,y
        bcs hb_next
        stz e_y,x
        lda armour
        beq kill
        dec armour
        lda #SHIELD_T
        sta invul_t
        lda #EV_ARMOUR
        tsb snd_ev
        rts
hb_beside:                       ; lot 14: crossing the ship's top row within
        adc #SHIP_HIT_X0-GRAZE_X0-1 ; three cells (carry set): grazed
        cmp #GRAZE_X1-GRAZE_X0+1
        bcs hb_next
        lda e_y,x
        sec
        sbc #SHIP_Y
        cmp bomb_dy
        bcs hb_next
        jsr graze
hb_next:
        dex
        bpl hit_bomb
        ldx #0
hit_alien:
        cpx nfly
        beq ha_done
        lda fl_y1,x              ; fl_y1 >= first row, fl_y0 <= last row
        cmp #SHIP_HIT_Y0
        bcc ha_next
        lda fl_y0,x
        cmp #SHIP_HIT_Y1+1
        bcs ha_next
        lda fl_x1,x              ; fl_x1 >= ship_c + 1
        clc
        adc #<-SHIP_HIT_X0
        cmp ship_c
        bcc ha_next
        lda ship_c               ; fl_x0 <= ship_c + 5
        clc
        adc #SHIP_HIT_X1
        cmp fl_x0,x
        bcc ha_next
        ldy fly_list,x
        jsr is_target
        bcc ha_next
        jsr explode
kill:   lda #1
        sta lost_ship
        stz chain
        stz nova_t
        lda #DEATH_T
        sta ship_state
        dec lives
        lda #EV_DEATH
        tsb snd_ev
ha_done:
        rts
ha_next:
        inx
        bra hit_alien

; Every FIRE_GAP steps a random alien, seated or diving, visible and high
; enough, drops a bomb if a slot is free.
enemy_fire:
        dec fire_t
        bne ef_done
        lda fire_gap
        sta fire_t
        jsr rand8
        and #63
        cmp #NALIENS
        bcc :+
        sbc #NALIENS             ; carry is set
:       tax
        ldy #NALIENS
ef_seek:
        lda a_state,x
        cmp #ST_FORM
        beq :+
        cmp #ST_DIVE
        bne ef_next
:       jsr shown_x
        bcc ef_next
        lda a_y,x
        cmp #FIRE_MAX_Y
        bcc ef_found
ef_next:
        inx
        cpx #NALIENS
        bne :+
        ldx #0
:       dey
        bne ef_seek
ef_done:
        rts
ef_found:
        lda a_y,x
        clc
        adc #ALIEN_H
        sta b_y
        lda a_x,x
        clc
        adc #3
        sta b_c
        stz b_dx
        lda boss_hp
        beq :+
        ldy #12                  ; escorts never steal a gun slot
        lda e_y,y
        bne bomb_full
        bra bomb_store
:       lda level_t+1
        beq bomb
        lda level_t
        and #64
        beq bomb
        lda lkind
        cmp #LK_BONUS
        bcs bomb
        lda a_y,x
        cmp #96
        jcc aim_bomb
bomb:   jsr bomb_slot
        bmi bomb_full
        bra bomb_store
spread_bomb:
        ldy #10                  ; reserve two complete spreads, even in EASY
        jsr find_bomb
        bmi bomb_full
bomb_store:
        lda #0
        sta e_den,y
        lda b_y
        sta e_y,y
        lda b_c
        sta e_c,y
        lda b_dx
        sta e_dx,y
bomb_full:
        rts
bomb_slot:
        ldy #6
find_bomb:
:       dey
        bmi :+
        lda e_y,y
        bne :-
:       rts

; Entry waves: wave w fills formation row w, a pair every LAUNCH_GAP steps
; from the middle out, the left alien on the entry path, the right one on
; its mirror.
launch:
        lda entry_w
        cmp #ROWS
        beq launched
        lda entry_k              ; between waves, nobody left on the field:
        bne lw_count             ; the next wave soon (2026-10-30: up to 3 s
        lda entry_t              ; of empty sky)
        cmp #ENTRY_FIRST+1
        bcc lw_count
        ldx #NALIENS-1
lw_scan:
        lda a_state,x
        bne lw_count
        dex
        bpl lw_scan
        lda #ENTRY_FIRST
        sta entry_t
lw_count:
        dec entry_t
        bne launched
        lda entry_w
        asl
        asl
        asl
        sta tmp2                 ; w * 8
        clc
        adc #3
        sec
        sbc entry_k
        tax
        ldy #0
        jsr enter
        lda tmp2
        clc
        adc #4
        adc entry_k
        tax
        ldy #1
        jsr enter
        inc entry_k
        lda entry_k
        cmp #4
        bne launch_pair_gap
        stz entry_k
        inc entry_w
        lda entry_w
        cmp a:lv_rec+LV_ROWS
        bne launch_wave_gap
        lda #ROWS                ; fewer opening rows, same done sentinel
        sta entry_w
launch_wave_gap:
        lda #WAVE_GAP
        ldy #90
        bra launch_gap
launch_pair_gap:
        lda #LAUNCH_GAP
        ldy #10
launch_gap:
        ldx level
        cpx #12
        bcs :+
        ldx lkind
        cpx #LK_BONUS            ; special stages keep their original rhythm
        bcs :+
        tya
:       sta entry_t
launched:
        rts
; X = alien, Y = mirror flag (the right one of the pair), flipped after
; level 100. The way in and the state depend on the level kind: a bonus
; level's aliens fly past, a kamikaze level's dive at the ship.
enter:  phy                      ; lot 10b: not in the shape (this row's mask)
        txa
        and #COLS-1
        tay
        lda col_bit,y
        ldy entry_w
        and a:lv_rec+LV_MASK,y
        ply
        cmp #0
        bne :+
        rts
:       lda lkind                ; a big level's row 0: big aliens on the
        cmp #LK_BIG              ; even slots, none on the odd ones
        bne en_small
        lda entry_w
        bne en_small
        txa
        lsr
        bcc :+
        rts                      ; odd slot: not launched (left as it is)
:       lda #1
        sta a_big,x
        lda #BIG_HP
        sta a_hp,x
        bra en_flip
en_small:
        stz a_big,x
        lda #1
        sta a_hp,x
en_flip:
        lda loop
        and #1
        sta tmp
        tya
        eor tmp
        sta a_mirror,x
        beq :+
        lda #ALIEN_MAX-ENTRY_X0
        bra :++
:       lda #ENTRY_X0
:       sta a_x,x
        lda #ENTRY_Y0
        sta a_y,x
        lda level
        and #7
        tay
        lda stage_routes,y
        clc
        adc entry_w
        adc route                ; (a remixed run's)
        and #3
        tay
        lda entry_lo,y
        sta a_plo,x
        lda entry_hi,y
        sta a_phi,x
        lda lkind
        cmp #LK_BONUS
        bne :+
        lda #<flypast
        sta a_plo,x
        lda #>flypast
        sta a_phi,x
        lda #ST_PASS
        bra :+++
:       cmp #LK_KAMI
        bne :+
        lda #ST_KAMI
        bra :++
:       lda #ST_ENTER
:       sta a_state,x
        rts

; Keep a tighter formation while a wave is in flight. Moving a row
; dirties up to eight seats on each page. During a mass attack leave
; more of that time for projectiles, then resume the normal rhythm.
; Uses only game state: no dependency on CPU speed or sound hardware.
sway:   lda boss_hp
        beq :+
        lda ray_clock
        cmp #32
        jcs swayed
        lda boss_mv              ; place the next escort move between boss blits
        cmp #3
        jne swayed
        bra sway_move
:       inc sway_t
        lda sway_t
        ldx max_divers
        cpx #7                   ; sustained raids: a fixed beat, no roster scan
        bcc :+
        cmp #18
        bcs sway_move
        rts
:       cmp #SWAY_EVERY
        bcc swayed
        cmp #SWAY_BUSY
        bcs sway_move
        ldy #SWAY_FLY
        ldx #NALIENS-1
:       lda a_state,x
        beq :+
        cmp #ST_FORM
        beq :+
        dey
        beq swayed
:       dex
        bpl :--
sway_move:
        stz sway_t
        ldx sway_row
        lda form_off
        sta row_off,x
        lda row_anim,x
        eor #1
        sta row_anim,x
        txa
        asl
        asl
        asl
        tax
        lda #COLS
        sta cnt
:       lda a_state,x
        cmp #ST_FORM
        bne :+
        jsr slot_x
        sta a_x,x
:       inx
        dec cnt
        bne :--
        inc sway_row
        lda sway_row
        cmp #ROWS
        bne swayed
        stz sway_row
        lda form_off
        clc
        adc form_dir
        sta form_off
        beq :+
        cmp #SWAY_MAX
        bne swayed
:       lda form_dir
        eor #$FE                 ; 1 <-> $FF
        sta form_dir
swayed: rts

; Every dive_gap steps once all waves are in, a random seated alien dives,
; unless max_divers are already off their seats (the level's parameters).
dive:   lda entry_w
        cmp #ROWS
        bne dived
        lda lkind
        cmp #LK_BONUS
        bcc :+
        cmp #LK_BOSS
        bcc dived
:       dec dive_t
        bne dived
        lda dive_gap
        ldx lkind
        cpx #LK_BOSS
        beq @set
        cmp #21
        bcc @set
        lsr
        lsr
        sta tmp
        lda dive_gap
        sec
        sbc tmp
        sta dive_gap
@set:   sta dive_t
        stz cnt
        ldy #0
        ldx #NALIENS-1
:       lda a_state,x
        beq @next
        cmp #ST_FORM
        bne @air
        inc cnt
        bra @next
@air:   bcs @next
        iny
@next:  dex
        bpl :-
        cpy #0
        bne :+
        lda lkind
        cmp #LK_BOSS
        beq :+
        lda cnt
        beq :+
        cmp #4
        bcc rush
:
        cpy max_divers
        bcs dived
        jsr rand8
        and #63
        cmp #NALIENS
        bcc :+
        sbc #NALIENS             ; carry is set
:       tax
        ldy #NALIENS
seek:   lda a_state,x
        cmp #ST_FORM
        beq found
        inx
        cpx #NALIENS
        bne :+
        ldx #0
:       dey
        bne seek
dived:  rts
found:  lda #ST_DIVE
        sta a_state,x
        jsr rand8
        and #NDIVES-1
        tay
        lda dive_lo,y
        sta a_plo,x
        lda dive_hi,y
        sta a_phi,x
        txa                      ; right half of the formation: mirrored
        and #COLS-1              ; (and all of it after level 100)
        cmp #COLS/2
        lda #0
        rol
        sta tmp
        lda loop
        and #1
        eor tmp
        sta a_mirror,x
        rts
.assert NDIVES = 4, error, "dive choice masks with NDIVES-1"

; The last three survivors regroup into adjacent lanes. Their destinations
; are fixed when they launch, so a late sidestep always works. A zero high
; path byte selects this dive instead of a canned curve.
rush:
        ldx #NALIENS-1
        ldy #0
@seek:  lda a_state,x
        cmp #ST_FORM
        bne @next
        lda #ST_DIVE
        sta a_state,x
        stz a_phi,x
        lda ship_c
        clc
        adc rush_lane,y
        bmi @left
        cmp #2
        bcs :+
@left:  lda #2
:       cmp #BIG_HI+1
        bcc :+
        lda #BIG_HI
:       sta a_plo,x
        iny
@next:  dex
        bpl @seek
        rts
rush_lane: .byte 0, -10 & $FF, 10

; Slot of alien X: A = cell (FORM_X0 + row offset + 14 * column).
; Keeps X, Y. Uses tmp.
slot_x: phy
        ldy alien_row,x
        lda row_off,y
        clc
        adc row_sh,y             ; (lot 10b: a staggered row)
        sta tmp
        txa
        and #COLS-1
        tay
        lda slot_dx,y
        clc
        adc tmp
        ply
        rts

; Move alien X. Keeps X.
alien:  lda a_state,x
        cmp #ST_FORM
        bne :+
        lda a_big,x              ; seated big ones are tested through the
        jne fly_add              ; list too
        rts
:
        cmp #ST_HOME
        jeq home
        cmp #ST_DEAD
        jeq moved
        cmp #ST_BOOM
        bne :+
        dec a_timer,x            ; exploding
        bne moved_near
        stz a_state,x
moved_near:
        rts
:       cmp #ST_KAMI
        bne a_path
        lda a_x,x                ; kamikaze: one cell a step towards the
        cmp ship_c               ; ship, kami_dy rows down; escaped below
        beq ka_y
        bcs :+
        inc a_x,x
        bra ka_y
:       dec a_x,x
ka_y:   lda a_y,x
        clc
        adc kami_dy
        sta a_y,x
        cmp #192                 ; escaped: rows 192..ESCAPE_Y-1 (it starts
        jcc fly_add              ; at 236, above: not there)
        cmp #ESCAPE_Y
        jcs fly_add
        stz a_state,x
        rts
a_path: lda a_phi,x
        bne @curve
        ldy #2
@close: lda a_x,x
        cmp a_plo,x
        beq @down
        bcs :+
        inc a_x,x
        bra :++
:       dec a_x,x
:       dey
        bne @close
@down:  lda a_y,x
        clc
        adc #3
        sta a_y,x
        cmp #192
        jcc fly_add
        jmp dive_return
@curve: lda a_plo,x              ; flying a path
        sta ptr
        lda a_phi,x
        sta ptr+1
        lda (ptr)
        cmp #PATH_END
        bne :+
        lda a_state,x            ; a path ends: home, or gone (flew past)
        cmp #ST_PASS
        beq pass_gone
        lda #ST_HOME
        sta a_state,x
        jmp fly_add
:       inc a_plo,x
        bne :+
        inc a_phi,x
:       sta tmp2                 ; the step byte
        lsr                      ; dx: high nibble, signed
        lsr
        lsr
        lsr
        cmp #8
        bcc :+
        ora #$F0
:       ldy a_mirror,x
        beq :+
        eor #$FF
        inc a
:       sta tmp
        clc
        adc a_x,x
        bit tmp
        bpl :+
        bcs xok                  ; negative step, no borrow
        lda #0
        bra xok
:       cmp #ALIEN_MAX+1
        bcc xok
        lda #ALIEN_MAX
xok:    ldy a_big,x              ; big: cells 2..BIG_HI (its box: x-2..x+7)
        beq :++
        cmp #2
        bcs :+
        lda #2
:       cmp #BIG_HI+1
        bcc :+
        lda #BIG_HI
:       sta a_x,x
        lda tmp2                 ; dy: low nibble, signed
        and #$0F
        cmp #8
        bcc :+
        ora #$F0
:       clc
        adc a_y,x
        sta a_y,x
        ldy a_state,x            ; a diver leaving the bottom goes home
        cpy #ST_PASS             ; from above its seat; one flying past is
        bne :+                   ; gone
        cmp #192
        bcc fly_add
        cmp #ESCAPE_Y
        bcs fly_add
pass_gone:
        stz a_state,x
        rts
:       cpy #ST_DIVE
        bne fly_add
        cmp #192
        bcc fly_add
        cmp #OFF_TOP
        bcs fly_add
dive_return:
        lda #ST_HOME
        sta a_state,x
        lda #OFF_TOP
        sta a_y,x
        jsr slot_x
        sta a_x,x
; A visible flying alien joins fly_list (built in the descending alien loop:
; the model's order).
fly_add:
        jsr shown_x
        bcc moved
        ldy nfly                 ; listed with its box (shots and the ship
        txa                      ; test against it: the aliens have moved)
        sta fly_list,y
        inc nfly
        lda a_big,x
        bne :+
        lda a_x,x
        sta fl_x0,y
        clc
        adc #ALIEN_CELLS-1
        sta fl_x1,y
        lda a_y,x
        sta fl_y0,y
        clc
        adc #ALIEN_H-1
        bra fly_end
:       lda a_x,x
        sec
        sbc #2
        sta fl_x0,y
        clc
        adc #BIG_CELLS-1
        sta fl_x1,y
        lda a_y,x
        sec
        sbc #8
        sta fl_y0,y
        clc
        adc #BIG_H-1
fly_end:sta fl_y1,y
        cmp fly_bottom
        bcc moved
        sta fly_bottom
moved:  rts

; Homing: at most HOME_DX cells and HOME_DY rows a step towards the seat.
home:   jsr slot_x
        sta tmp                  ; seat cell
        sec
        sbc a_x,x
        bcc hx_neg
        cmp #HOME_DX+1
        bcc hx_add
        lda #HOME_DX
        bra hx_add
hx_neg: cmp #256-HOME_DX
        bcs hx_add
        lda #256-HOME_DX
hx_add: clc
        adc a_x,x
        sta a_x,x
        ldy alien_row,x          ; seat row; the row step wraps (signed)
        lda form_y,y
        sta tmp2
        sec
        sbc a_y,x
        bmi hy_neg
        cmp #HOME_DY+1
        bcc hy_add
        lda #HOME_DY
        bra hy_add
hy_neg: cmp #256-HOME_DY
        bcs hy_add
        lda #256-HOME_DY
hy_add: clc
        adc a_y,x
        sta a_y,x
        cmp tmp2
        bne :+
        lda a_x,x
        cmp tmp
        bne :+
        lda #ST_FORM
        sta a_state,x
        lda a_big,x              ; a big one seated this step is still a
        jne fly_add              ; target (bug hunt 6)
        rts
:       jmp fly_add
