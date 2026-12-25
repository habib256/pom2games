; WARGALAGA II -- drawing on the hidden page. Included by game.s.
;
; Each page keeps what was drawn on it (two frames ago): aliens (pd_*, md_*),
; shots (sd_*), the ship, the stars. Drawing order, then erasing order, the
; exact reverse, so that each erase finds the page as its drawing left it:
;   draw:  seated aliens (STA), message (STA), ship (STA), flying aliens
;          and explosions (EOR), shots, objects and sparks (EOR),
;          bombs (OR, saved background), stars (only on a black byte)
;   erase: stars (only if the byte is still the star), bombs, sparks, shots and objects
;          (EOR), flying aliens (EOR, all of them, every frame), ship
;          (zeros, if it moved or changed), seated aliens that moved or
;          left (zeros)
; The HUD (rows 0-7) is apart: a character is rewritten on a page when it
; differs from what that page shows.
; Flying things are drawn with EOR, so erasing them restores what was under
; them (a seated alien, the ship) without redrawing it: only the formation
; rows that swayed are rewritten, less often during mass attacks.
;
; Row tables: hgr_lo/hgr_hi/hgr_hi2 are page aligned, so the routines read
; hgr_hi+R,X for row R of a sprite whose top row is X, and select_page
; rewrites only the high byte of each such operand (HI_LDA sites).

HI_SITES .set 0
.macro HI_LDA r, reg
        .ident(.sprintf("hi_site%d", HI_SITES)) = *
HI_SITES .set HI_SITES + 1
.if .xmatch({reg}, x)
        lda hgr_hi+r,x
.else
        lda hgr_hi+r,y
.endif
.endmacro

; Unrolled sprite rows. X = top row, col = byte column, src = data (W bytes
; a row, rows in order). MODE 0: STA, 2: zeros (no src), 3: EOR. The carry
; stays clear: hgr_lo + col never passes 255. Clobbers A, Y.
.macro SPRITE_ROWS W, H, MODE
        clc
.repeat H, R
        lda hgr_lo+R,x
        adc col
        sta dst
        HI_LDA R, x
        sta dst+1
.if MODE = 2
        lda #0
        sta (dst)
  .repeat W-1, B
        ldy #B+1
        sta (dst),y
  .endrepeat
.else
  .repeat W, B
        ldy #W*R+B
        lda (src),y
    ; About half the outside bytes of a moving alien are transparent.
    ; Skip both the screen read and the write, on draw and erase alike.
    .if MODE = 3 && W = 3 && B <> 1
        beq :+
    .endif
    .if B = 0
      .if MODE = 3
        eor (dst)
      .endif
        sta (dst)
    .else
      .if R > 0
        ldy #B
      .endif
      .if MODE = 3
        eor (dst),y
      .endif
        sta (dst),y
    .endif
    .if MODE = 3 && W = 3 && B <> 1
:
    .endif
  .endrepeat
.endif
.endrepeat
.endmacro

; A one-byte column of H rows, all the same pattern (pat): EOR.
.macro COLUMN_ROWS H
        ldy col
.repeat H, R
        lda hgr_lo+R,x
        sta dst
        HI_LDA R, x
        sta dst+1
        lda (dst),y
        eor pat
        sta (dst),y
.endrepeat
.endmacro

.zeropage
pat:      .res 1

; The records, in text page 1's windows (game.cfg TXT0-7: never shown in
; play; 2026-10-30, main RAM was full): txt_clear zeroes them all. Only the
; HUD tables and a few blitter caches stay in main RAM.
.segment "TXT0"
pd_x:     .res NALIENS*2        ; alien drawn at, per page
sd_y:     .res MAX_SHOTS*2      ; shot drawn at (top row, 0 = none), per page
sd_col:   .res MAX_SHOTS*2
.segment "TXT1"
pd_y:     .res NALIENS*2        ; 0 = not drawn
sd_pat:   .res MAX_SHOTS*2
boss_drawn: .res 2              ; boss cell drawn on each page, $FF none
ufo_drawn: .res 2               ; saucer cell drawn on each page, $FF none
ship_drawn: .res 2              ; cell drawn on each page
ship_img: .res 2                ; 0 ship, 1-2 explosion, 3 protected, $FF none
ship_want: .res 1
msg_drawn: .res 2               ; message id each page shows
.segment "TXT2"
pd_f:     .res NALIENS*2        ; table entry drawn, + $80 if drawn seated
star_lo:  .res NSTARS*2         ; screen byte written per page, hi 0 = none
wall_drawn: .res 2              ; the quarter whose walls each page shows
.segment "TXT3"
md_f:     .res NALIENS*2        ; compact drawing commands for each page
md_n:     .res 2
star_hi:  .res NSTARS*2
wall_tile: .res 1               ; the quarter whose tile iobuf holds
boss_loaded: .res 1             ; the boss's shifts in iobuf / cur_big
boss_rows: .res 2               ; DOOM's descent invalidates both pages
gun_top:   .res 1
bp_clr:   .res 1                ; boss_put: bit 7 zeros
.segment "TXT4"
hud_key:  .res 2*HUD_KEYS       ; the state each page's HUD shows
hud_now:  .res HUD_KEYS
hud_filled: .res HUD_KEYS       ; the state hud_buf was last filled from
.segment "TXT6"
msg_text: .res 12               ; MSG_LEN
.segment "TXT6"
bd_y:     .res E_SHOTS*2        ; bomb drawn at, per page
bd_col:   .res E_SHOTS*2
lvl_digits: .res 5              ; HUD and LEVEL share the conversion
guns_drawn: .res 2              ; bit 0 left, bit 1 right, per page
spark_y:    .res 2
spark_col:  .res 2
.segment "TXT5"
form_list: .res NALIENS
move_list: .res NALIENS          ; fly_list in logic, then seat frames
seat_f = move_list
rail_seen: .res 2               ; pickup number + 1 on each hidden page
od_y:     .res N_OBJ*2          ; object drawn at, per page
od_k:     .res N_OBJ*2
.segment "TXT6"
od_kind:  .res N_OBJ*2
pr_off:   .res ROWS*2           ; row sway offset / frame each page was drawn with
pr_anim:  .res ROWS*2
g_col:    .res 2                ; Meteor Storm (storm.s): the gauge's column,
g_n:      .res 2                ; its lit bars, the distance bar's filled
b_n:      .res 2                ; rows + 1, each page (0: none)
.bss
render_vars:                    ; zeroed by render_init
hud_seen: .res 2*HUD_N          ; HUD characters each page shows
hud_buf:  .res HUD_N
bd_back: .res 2*E_SHOTS*BOMB_H  ; restore exactly what each bomb covered
md_y:     .res NALIENS*2
md_col:   .res NALIENS*2
rail_back: .res 16*4            ; the right panel under its two-line label
render_vars_end:

.code
render_init:
        lda #<render_vars        ; every record: nothing drawn
        sta dst
        lda #>render_vars
        sta dst+1
        ldx #>(render_vars_end-render_vars)
        ldy #<(render_vars_end-render_vars)
        jsr zero_block
        ldx #$78-1               ; the text page's windows (not its holes)
        lda #0
:       sta $0400,x
        sta $0480,x
        sta $0500,x
        sta $0580,x
        sta $0600,x
        sta $0680,x
        sta $0700,x
        sta $0780,x
        dex
        bpl :-
        ldx #zp_hot_end-zp_render-1
:       stz zp_render,x
        dex
        bpl :-
        lda #$FF
        sta ship_img
        sta ship_img+1
        sta boss_drawn
        sta boss_drawn+1
        sta ufo_drawn
        sta ufo_drawn+1
        ldx #ROWS*2-1
:       sta pr_off,x
        dex
        bpl :-
        sta wall_drawn
        sta wall_drawn+1
        sta wall_tile
        ldx #HUD_N-1
:       lda hud_template,x
        sta hud_buf,x
        dex
        bpl :-
        ; the walls and the whole HUD on both pages now, not in the first
        ; frames: their ~200 000 cycles would cost the game steps (lot 10)
        jsr hud_forget
        lda page
        pha
        lda #0
        jsr select_page
        jsr wall_check
        jsr hud_draw
        lda #1
        jsr select_page
        jsr wall_check
        jsr hud_draw
        pla
        jmp select_page

; Both pages' HUD unknown: every character rewritten (walls redrawn).
.assert 2 * HUD_N = 256, error, "hud_forget: hud_seen is one page"
hud_forget:
        lda #$FF
        ldx #0
:       sta hud_seen,x
        inx
        bne :-
        ldx #2*HUD_KEYS-1
:       sta hud_key,x
        dex
        bpl :-
        ldx #HUD_KEYS-1          ; (and a whole fill first)
:       sta hud_filled,x
        dex
        bpl :-
        rts

; ---------------------------------------------------------------------------
; Walls (lot 10): the quarter's texture (levels 1-25, 26-50...: aux
; WALL_AUX + WALL_TILE * quarter, tools/walls.py), bytes 0-3 and 36-39 of
; rows FIELD_TOP-191 of this page, when this page shows another quarter
; (render_init, the boss beaten), but not the rows of the HUD (hud_cover).
; One page a frame (~35 000 cycles, the tile's fetch ~10 000 more): the
; tile stays in iobuf for the other page (no file is open during a game).
wall_check:
        lda level
        ldx #0
:       cmp #25
        bcc :+
        sbc #25                  ; (carry set)
        inx
        bra :-
:       ldy page
        txa
        cmp wall_drawn,y
        bne :+
        rts
:       sta wall_drawn,y
        cmp wall_tile
        beq wc_draw
        sta wall_tile
        sta tmp                  ; WALL_TILE * quarter = $200 * quarter
        lda #<iobuf
        sta af_dst
        lda #>iobuf
        sta af_dst+1
        lda #<WALL_TILE
        sta af_len
        lda #>WALL_TILE
        sta af_len+1
        lda tmp
        asl                      ; (carry clear: quarter < 4)
        adc #>WALL_AUX
        tay
        lda #<WALL_AUX
        jsr aux_fetch
        ; iobuf also holds the boss shifts later. Keep the 16 covered rows
        ; before it is reused, then restore them without another bank switch.
        ldx #4
        ldy #0
:       lda iobuf+256,x
        sta rail_back,y
        iny
        inx
        txa
        and #7
        bne :-
        txa
        clc
        adc #4
        tax
        cpy #64
        bne :-
wc_draw:
        ldy page
        lda #0
        sta rail_seen,y
        lda #>hgr_hi
        ldy page
        beq :+
        lda #>hgr_hi2
:       jmp wall_page
; A = the page's row table (high byte of hgr_hi or hgr_hi2).
wall_page:
        sta wp_hi+2
        lda #<iobuf
        sta src
        lda #>iobuf
        sta src+1
        ldx #FIELD_TOP
wp_row: lda hgr_lo,x
        sta dst
wp_hi:  lda hgr_hi,x             ; (the operand's high byte: the page)
        sta dst+1
        txa                      ; a HUD row there? (hud_cover: left 1,
        lsr                      ; right 2) then leave it: no HUD to redraw
        lsr
        lsr
        tay
        lda hud_cover,y
        sta tmp
        lsr
        bcs wp_right
        ldy #3                   ; left wall: src 0-3 -> bytes 0-3
:       lda (src),y
        sta (dst),y
        dey
        bpl :-
wp_right:
        lda tmp
        and #2
        bne wp_next
        lda dst                  ; right wall: src 4-7 -> bytes 36-39
        clc
        adc #36-4
        sta dst
        ldy #7
:       lda (src),y
        sta (dst),y
        dey
        cpy #4
        bcs :-
wp_next:
        lda src                  ; next pair of rail scanlines
        clc
        adc #8
        sta src
        bcc :+
        inc src+1
:       inx
        txa
        and #7                   ; first 8 lines repeat between instruments
        bne :+
        jsr _a2_vbl_scan
        cpx #192-WALL_H+1        ; last 64 lines use the whole tile
        bcs :+
        stz src                  ; iobuf is page-aligned
:       cpx #192
        bne wp_row
        rts
.assert <iobuf = 0, lderror, "wall divider needs aligned iobuf"

render:
        lda game_over
        beq :+
        ldy page                ; frozen field, only the retry arrows change
        lda msg_drawn,y
        cmp #1
        bne :+
        jsr over_pulse
        bra render_done
:       jsr wall_check
        jsr stars_erase
        jsr _a2_vbl_scan
        jsr bombs_erase
        jsr spark_erase
        jsr _a2_vbl_scan
        jsr shots_erase
        jsr _a2_vbl_scan
        jsr objects_erase
        jsr movers_erase
        jsr boss_erase
        jsr ufo_erase
        jsr ship_choose
        jsr st_erase             ; ship_erase, the storm's gauge (storm.s)
        jsr aliens_pass
        jsr form_draw
        jsr boss_draw            ; (STA: before the flying things)
        jsr msg_draw
        jsr st_draw              ; ship_draw, the storm's gauge and bar
        jsr movers_draw
        jsr ufo_draw
        jsr shots_draw
        jsr _a2_vbl_scan
        jsr objects_draw
        jsr spark_draw
        jsr _a2_vbl_scan
        jsr bombs_draw
        jsr _a2_vbl_scan
        jsr stars_draw
        jsr hud_draw
        lda game_over
        beq render_done
        jsr over_draw
render_done:
        rts

; ---------------------------------------------------------------------------
; Draw once per page, after every sprite. Left and right brackets pulse
; on the frozen field. The next game always starts with render_init.
.pushseg
.data
over_lines:
        .byte " ================ "
        .byte "    GAME OVER     "
        .byte "                  "
        .byte " SCORE   00000000 "
        .byte " LEVEL            "
        .byte "                  "
        .byte "    R   RETRY     "
        .byte "   ESC  MENU      "
        .byte " ================ "
.assert * - over_lines = 9*18, error, "retry panel"
.popseg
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
        lda #64
        sta r_row
        ldy #0
@row:   lda #11
        sta col
@letter:
        phy
        lda over_lines,y
        ldx r_row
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
        cpy #9*18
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
:       ldx #112
        jsr glyph
        lda #26
        sta col
        lda over_wait
        and #16
        beq :+
        lda #' '
        bra :++
:       lda #'<'
:       ldx #112
        jmp glyph

; Shots: one byte wide, SHOT_H rows of the same pattern, EOR both ways.
shots_erase:
        lda pg10
        clc
        adc #MAX_SHOTS-1
        tax
se_shot:
        lda sd_y,x
        beq se_next
        stz sd_y,x
        phx
        ldy sd_col,x
        sty col
        ldy sd_pat,x
        sty pat
        tax
        jsr shot_eor
        plx
se_next:
        dex
        cpx pg10
        bpl se_shot
        rts

shots_draw:
        ldx #MAX_SHOTS-1
sh_draw:
        lda shot_y,x
        beq sh_next
        phx
        ldy shot_c,x
        lda cell_byte,y
        sta col
        lda cell_shift,y
        tay
        lda shot_pat,y
        sta pat
        txa
        clc
        adc pg10
        tay
        lda col
        sta sd_col,y
        lda pat
        sta sd_pat,y
        lda shot_y,x
        sta sd_y,y
        tax
        jsr shot_eor
        plx
sh_next:
        dex
        bpl sh_draw
        rts

; A five-line glint. Erase it before any of the scenery underneath changes.
spark_erase:
        ldy page
        ldx spark_y,y
        beq spark_done
        lda #0
        sta spark_y,y
        lda spark_col,y
        bra spark_xor
spark_draw:
        lda hit_t
        beq spark_done
        ldy page
        lda hit_y
        sta spark_y,y
        tax
        lda hit_col
        sta spark_col,y
spark_xor:
        sta col
        clc
.repeat 5, R
        lda hgr_lo+R,x
        adc col
        sta dst
        HI_LDA R, x
        sta dst+1
        lda (dst)
  .if R = 2
        eor #$7F
  .elseif R = 1 || R = 3
        eor #$1C
  .else
        eor #$2A
  .endif
        sta (dst)
.endrepeat
spark_done:
        rts

; Draw bombs last with OR. A crossing laser never cancels the warhead.
; Restore in reverse painter order, including when two bombs overlap.
.macro BOMB_COLUMN restore
        clc
.repeat BOMB_H, R
        lda hgr_lo+R,x
        adc col
        sta dst
        HI_LDA R, x
        sta dst+1
.if restore
        lda bd_back+R*2*E_SHOTS,y
.else
        lda (dst)
        sta bd_back+R*2*E_SHOTS,y
  .if R = 0
        ora tmp
  .elseif R = 3
        ora pat
  .else
        ora tmp2
  .endif
.endif
        sta (dst)
.endrepeat
.endmacro

bombs_erase:
        ldy #0
        lda page
        beq :+
        ldy #E_SHOTS
:       lda bomb_count
        sta cnt
be_bomb:
        ldx bd_y,y
        beq be_next
        lda #0
        sta bd_y,y
        lda bd_col,y
        sta col
        BOMB_COLUMN 1
be_next:
        iny
        dec cnt
        bne be_bomb
        rts

; Falling objects: a 2-byte icon on an even byte column, EOR both ways.
objects_erase:
        lda page
        beq :+
        lda #N_OBJ
:       sta tmp                  ; first slot of this page
        clc
        adc #N_OBJ-1
        tax
oe_obj: lda od_y,x
        beq oe_next
        stz od_y,x
        phx
        pha
        lda od_kind,x
        jsr icon_src
        lda od_k,x
        asl
        adc #FIELD_COL
        sta col
        plx                      ; (the row)
        jsr obj_eor
        jsr _a2_vbl_scan          ; (6 objects + 6 bombs: longer than a blank)
        plx
oe_next:
        cpx tmp
        beq :+
        dex
        bra oe_obj
:       rts

objects_draw:
        ldx #N_OBJ-1
ob_draw:
        lda obj_y,x
        beq ob_next
        phx
        txa
        ldy page
        beq :+
        clc
        adc #N_OBJ
:       tay
        lda obj_y,x
        sta od_y,y
        lda obj_k,x
        sta od_k,y
        asl
        adc #FIELD_COL           ; (carry clear: k < 128)
        sta col
        lda obj_kind,x
        sta od_kind,y
        jsr icon_src
        lda obj_y,x
        tax
        jsr obj_eor
        plx
        jsr _a2_vbl_scan
ob_next:
        dex
        bpl ob_draw
        rts

; src = icon A (2 * OBJ_H bytes). Keeps X, Y.
icon_src:
        phy
        tay
        lda icon_lo,y
        sta src
        lda icon_hi,y
        sta src+1
        ply
        rts

bombs_draw:
        ldx bomb_count
        dex
        lda page
        beq :+
        lda #E_SHOTS
:       sta cnt
bo_draw:
        lda e_y,x
        jeq bo_next
        phx
        ldy e_c,x
        lda cell_byte,y
        sta col
        lda e_den,x
        beq @straight
        lda #7                   ; aimed, including a zero horizontal delta
        bra @phase
@straight:
        lda bomb_count
        cmp #E_SHOTS
        bne @plain
        cpx #10                  ; only the salvos, never the escort
        bcs @plain
        lda #21
@phase: pha
        lda step_count
        and #4
        beq :+
        pla
        clc
        adc #7                  ; second pulse frame
        bra @shift
:       pla
        bra @shift
@plain: lda #0
@shift: clc
        adc cell_shift,y
        tay
        lda bomb_row0,y
        sta tmp
        lda bomb_row1,y
        sta tmp2
        lda bomb_row3,y
        sta pat
        txa
        clc
        adc cnt
        tay
        lda col
        sta bd_col,y
        lda e_y,x
        sta bd_y,y
        tax
        BOMB_COLUMN 0
        plx
bo_next:
        dex
        jpl bo_draw
        rts

; Ship: 0 = normal, 1-2 = explosion during the first 24 steps of
; ship_state, 3 = protected, $FF = nothing.
; Redrawn on a page when its cell or image changed since that page.
ship_choose:
        lda game_over
        bne sc_none
        lda ship_state
        beq sc_alive
        cmp #DEATH_T-24+1
        bcc sc_none
        lsr
        lsr
        and #1
        inc a
        bra sc_set
sc_alive:
        lda shield_t+1
        bne sc_guard
        lda shield_t             ; warn only when both protections run low
        cmp invul_t
        bcs :+
        lda invul_t
:       cmp #31
        bcs sc_guard
        and #4
        bne sc_guard             ; pulse the guard, never hide the ship
        lda #0
        bra sc_set
sc_guard:
        lda #3
        bra sc_set
sc_none:
        lda #$FF
sc_set: sta ship_want
        rts

ship_erase:
        ldy page
        lda ship_img,y
        cmp #$FF
        beq :+
        cmp ship_want
        bne se_go
        lda ship_c
        cmp ship_drawn,y
        beq :+
se_go:  ldx ship_drawn,y
        lda cell_byte,x
        sta col
        lda #$FF
        sta ship_img,y
        ldx #SHIP_Y
        jsr ship_clr
:       rts

ship_draw:
        ldy page
        lda ship_want
        cmp #$FF
        beq :+
        lda ship_img,y           ; still there: erase kept it
        cmp #$FF
        bne :+
        lda ship_want
        sta ship_img,y
        lda ship_c
        sta ship_drawn,y
        tax
        lda cell_byte,x
        sta col
        ldy cell_shift,x
        lda ship_want
        beq sd_normal
        cmp #3
        bne sd_boom
        lda guard_lo,y
        sta src
        lda guard_hi,y
        sta src+1
        bra sd_go
sd_normal:
        lda ship_lo,y
        sta src
        lda ship_hi,y
        sta src+1
        bra sd_go
sd_boom:
        dec a                    ; frame
        sta tmp
        tya
        asl
        ora tmp
        tay
        lda shipboom_lo,y
        sta src
        lda shipboom_hi,y
        sta src+1
sd_go:  ldx #SHIP_Y
        jmp ship_sta
:       rts
.assert SHIPBOOM_W = SHIP_W && SHIPBOOM_H = SHIP_H, error, "the ship explosion uses the ship routines"
.assert GUARD_W = SHIP_W && GUARD_H = SHIP_H, error, "the guard uses the ship routines"

; Pickup messages never cover the action. The 4 x 2 readout
; temporarily replaces the centre of the helmet, outside the playfield.
rail_draw:
        lda pick_t
        beq :+
        lda pick_msg
        inc a
:       ldy page
        cmp rail_seen,y
        beq rail_done
        sta rail_seen,y
        cmp #0
        bne rail_put
        lda #<rail_back
        sta src
        lda #>rail_back
        sta src+1
        lda #160
        sta r_row
        lda #36
        sta r_col
        lda #4
        sta r_w
        lda #16
        sta r_h
        jmp rect_sta
rail_put:
        dec a
        stz ptr+1
        asl
        asl
        asl
        rol ptr+1
        clc
        adc #<rail_text
        sta ptr
        lda ptr+1
        adc #>rail_text
        sta ptr+1
        ldy #0
:       phy
        tya
        and #3
        ora #36
        sta col
        ldx #160
        cpy #4
        bcc :+
        ldx #168
:       lda (ptr),y
        jsr glyph
        ply
        iny
        cpy #8
        bne :--
rail_done:
        rts

; Central announcements only: end, teleport, Meteor Storm, demo and pause.
msg_draw:
        jsr rail_draw
        jsr _a2_vbl_scan
        lda #$FF
        ldx paused
        bne md_id
        lda #1
        ldx game_over
        bne md_id
        lda #2
        ldx phase
        bne md_id
        lda storm                ; 3 while m_wait counts, in a storm
        beq md_demo
        lda m_wait
        beq md_demo
        lda #3
        bra md_id
md_demo:
        lda demo
        beq md_id
        lda #4
md_id:  ldy page
        cmp msg_drawn,y
        jeq md_none
        sta msg_drawn,y
        tay
        ldx #MSG_LEN-1           ; the text in msg_text
md_char:
        lda #' '
        cpy #1
        bne :+
        lda msg_over,x
:       cpy #3
        bne :+
        lda msg_storm,x
:       cpy #4
        bne :+
        lda msg_demo,x
:       cpy #$FF
        bne :+
        lda msg_paused,x
:       sta msg_text,x
        dex
        bpl md_char
        cpy #2
        jne md_put
        lda practice
        beq md_level
        ldx #MSG_LEN-1
:       lda msg_victory,x
        sta msg_text,x
        dex
        bpl :-
        jmp md_put
md_level:
        ldx #MSG_LEN-1           ; LEVEL n: (level + 2) + 100 * loop
:       lda msg_level,x
        sta msg_text,x
        dex
        bpl :-
        lda level
        inc a
        ldx demo
        beq :+
        jsr demo_next             ; show the actual showcase destination
:       cmp #LEVELS              ; next_level wraps even at the loop ceiling
        bne :+
        ldx loop
        inx
        bne :+
        lda #0
:       jsr level_digits
:       lda lvl_digits,x
        sta msg_text+6,x
        dex
        bpl :-
        jmp md_put

; A = zero-based level. X returns the last digit index.
level_digits:
        pha
        lda loop                 ; n = displayed destination (16 bits: up
        sta mn_t                 ; to 25 600; the hundreds were loop mod 10,
        stz mn_t+1               ; wrong past level 1 000, bug hunt 6)
        stz mn
        stz mn+1
        lda #100
        sta mn_k
md_mul: lsr mn_k                 ; n += loop << bit, for each bit of 100
        bcc :+
        clc
        lda mn
        adc mn_t
        sta mn
        lda mn+1
        adc mn_t+1
        sta mn+1
:       asl mn_t
        rol mn_t+1
        lda mn_k
        bne md_mul
        pla
        clc                      ; index -> displayed level number
        adc #1
        clc
        adc mn
        sta mn
        bcc :+
        inc mn+1
:       ldx #0                   ; no leading 0
        ldy #0
        stz mn_lead
md_pow: lda #'0'
        sta mn_d
:       lda mn                   ; subtract 10 000, 1 000, 100, 10
        sec
        sbc p10_lo,y
        pha
        lda mn+1
        sbc p10_hi,y
        bcc :+
        sta mn+1
        pla
        sta mn
        inc mn_d
        bra :-
:       pla
        lda mn_d
        cmp #'0'
        bne :+
        bit mn_lead
        bpl md_next
:       sta lvl_digits,x
        inx
        lda #$80
        sta mn_lead
md_next:
        iny
        cpy #4
        bne md_pow
        lda mn
        ora #'0'
        sta lvl_digits,x
        rts
md_put: ldx #0
:       phx
        lda msg_text,x
        pha
        txa
        clc
        adc #MSG_COL
        sta col
        pla
        ldx #MSG_ROW
        jsr glyph
        jsr _a2_vbl_scan
        plx
        inx
        cpx #MSG_LEN
        bne :-
md_none:
        rts
; A mod 10 (A < 256). Z set if 0.
p10_lo: .lobytes 10000, 1000, 100, 10
p10_hi: .hibytes 10000, 1000, 100, 10
msg_level: .byte "LEVEL       "
msg_victory: .byte " BOSS DOWN  "
msg_storm: .byte "METEOR STORM"
msg_demo:  .byte "    DEMO    "
msg_paused: .byte "   PAUSED   "
MSG_ROW = 96
MSG_LEN = 12                     ; LEVEL nnnnn, METEOR STORM (GAME OVER: as
                                 ; it was in 11)
MSG_COL = (40 - MSG_LEN) / 2

; ---------------------------------------------------------------------------
; HUD (lot 10: row 0 and the walls, tools/hud.py). hud_key gathers what
; it shows; when it differs from what this page shows, hud_buf is filled
; from the state and every character that differs from this page's is
; rewritten at its place (hud_col, hud_row). The four timers have their
; own short update so a countdown tick doesn't refresh the whole HUD.
HK_TIMERS = 15
HK_STORM_PCT = 22
HK_COMBAT = HK_STORM_PCT        ; outside the storm: charge, seconds, volley warning
.assert HUD_ABAR = HUD_MBAR+8 && HUD_SHBAR = HUD_MBAR+16 && HUD_FBAR = HUD_MBAR+24, error, "timer rows"
hud_draw:
        jsr hud_keys
        ldx page
        beq hk_cmp
        ldx #HUD_KEYS
hk_cmp:                          ; unchanged frame: 11 cycles per key
.repeat HUD_KEYS, I
        lda hud_now+HUD_KEYS-1-I
        cmp hud_key+HUD_KEYS-1-I,x
        beq :+
.if HUD_KEYS-1-I = HK_COMBAT
        ldy storm
        bne hk_full
        ldy hud_key+21,x         ; rebuild on entry to or exit from the storm
        bne hk_full
        sta hud_key+HK_COMBAT,x
        sta hud_filled+HK_COMBAT
        phx
        jsr hd_combat
        plx
        bra :+
hk_full:
        ldy #HK_COMBAT
        jmp hk_diff
.elseif HUD_KEYS-1-I >= HK_TIMERS && HUD_KEYS-1-I < HK_TIMERS+4
        sta hud_key+HUD_KEYS-1-I,x
        sta hud_filled+HUD_KEYS-1-I
        phx
        ldx #HUD_MBAR + 8*(HUD_KEYS-1-I-HK_TIMERS)
        jsr hd_timer
        plx                      ; continue checking the lower keys
.else
        ldy #HUD_KEYS-1-I
        jmp hk_diff
.endif
:
.endrepeat
        rts
hk_diff:
        pha                      ; only score / boss (keys 0-5) differs from
        stx tmp
        tya
        clc
        adc tmp
        tax
        lda #HUD_N-1             ; what this page shows: only row 0 can
        cpy #6                   ; (lot 11: ~1 900 cycles a kill)
        bcs hk_range
        lda lkind
        cmp #LK_BOSS
        bne :+
        lda #29                  ; end of the right gun meter
        bra hk_range
:       lda #HUD_HI+7            ; last HI digit in a normal level
hk_range:
        sta hud_last
        pla
hk_new: sta hud_key,x            ; this key and the ones below it
        dex
        dey
        bmi :+
        lda hud_now,y
        bra hk_new
:       jsr hud_fill
        ldx hud_last
        txa
        ldy page
        beq :+
        clc
        adc #HUD_N
:       tay
hd_char:
        lda hud_buf,x
        cmp hud_seen,y
        beq hd_next
        jsr hd_put
hd_next:
        txa                      ; 128 compares are ~3 200 cycles: a scan
        and #31                  ; every 32 (lot 11: the bench missed an
        bne :+                   ; edge, the HUD's loop across the blank)
        jsr _a2_vbl_scan
:       dey
        dex
        bpl hd_char
        rts

; A kill or incoming spread can change the name, charge and gun readout.
; Restore the underlying text before applying the current overlay. Each
; page can skip a different tick, so compare against its own hud_seen.
hd_combat:
        ldx #7
:       lda hud_template+HUD_TIME-1,x
        sta hud_buf+HUD_TIME-1,x
        dex
        bpl :-
        lda #' '
        sta hud_buf+31
        sta hud_buf+32
        jsr hf_heading
        jsr hf_power
        lda lkind
        cmp #LK_BOSS
        bne :+
        lda #6
        ldx #17
        jsr hd_span
:       lda #7
        ldx #26
        jsr hd_span
        lda #8
        ldx #HUD_TIME-1
        bra hd_span

; Update exactly four cells, even when other bonuses change on this tick.
hd_timer:
        phx
        jsr hud_timer
        plx
        lda #4
hd_span:
        sta tmp
        txa
        ldy page
        beq :+
        ora #HUD_N               ; second half of hud_seen
:       tay
hd_tick:
        lda hud_buf,x
        cmp hud_seen,y
        beq :+
        jsr hd_put
:       inx
        iny
        dec tmp
        bne hd_tick
        rts

hd_put:
        sta hud_seen,y
        phx
        phy
        pha
        lda hud_col,x
        sta col
        lda hud_row,x
        tax
        pla
        jsr glyph
        jsr _a2_vbl_scan
        ply
        plx
        rts

; Keys 0..5 change only row 0. Keys 6..14 are lives, armour, shot limit,
; credits, speed, time, EXTRA and multiplier. Then four timers, rank,
; marks, storm and its percentage, level, loop, difficulty and weapon.
hud_keys:
        lda score
        sta hud_now
        lda score+1
        sta hud_now+1
        lda score+2
        sta hud_now+2
        lda boss_hp
        sta hud_now+3
        lda boss_gun
        sta hud_now+4
        lda boss_gun+1
        sta hud_now+5
        lda lives
        sta hud_now+6
        lda armour
        sta hud_now+7
        lda shot_limit
        sta hud_now+8
        lda credits
        sta hud_now+9
        lda credits+1
        sta hud_now+10
        lda s_level
        sta hud_now+11
        lda t_level
        sta hud_now+12
        lda extra_bits
        sta hud_now+13
        lda mult
        sta hud_now+14
        ldy #HK_TIMERS
hk_time:
        ldx hk_timer-HK_TIMERS,y
        lda autofire_t+1,x
        bne hk_long
        lda autofire_t,x
        beq hk_store             ; inactive
        cmp #91
        bcs hk_tick
        ; Final three seconds (NTSC). Store the digit with bit 7 set.
        ; The HUD changes once per second and stays put while paused.
        cmp #31
        bcc hk_final
        cmp #61
        bcc hk_two
        lda #'3' | $80
        bra hk_store
hk_two: lda #'2' | $80
        bra hk_store
hk_final:
        lda #'1' | $80
        bra hk_store
hk_tick:
        lda #1
        bra hk_store
hk_long:
        sta tmp                  ; one tick per 256 steps started, 8 at most
        lda autofire_t,x
        beq :+
        inc tmp
:       lda tmp
        cmp #9
        bcc hk_store
        lda #8
hk_store:
        sta hud_now,y
        iny
        cpy #HK_TIMERS+4
        bne hk_time
        lda rank
        sta hud_now+19
        lda marks
        sta hud_now+20
        lda level
        sta hud_now+23
        lda loop
        sta hud_now+24
        lda mode
        ldx demo
        beq :+
        lda #0                   ; showcase always runs in NORMAL
:       sta hud_now+25
        lda trigger
        asl
        asl
        ora weapon
        sta hud_now+26
        lda score+3
        sta hud_now+27
        lda storm
        sta hud_now+21
        beq hk_combat
        jsr storm_keys           ; Meteor Storm: its percentage (storm.s)
        bra hk_hi
hk_combat:
        lda chain                ; 0..3 kills, 4..6 for 1..3 s of NOVA
        cmp #NOVA_KILLS
        bne hk_warn
        ldx nova_t
        cpx #31
        bcc hk_warn
        inc a
        cpx #61
        bcc hk_warn
        inc a
hk_warn:
        ldx boss_hp
        beq :+
        ldx boss_t
        cpx #10                  ; nine steps before a full spread
        bcs :+
        ora #$80
:       sta hud_now+HK_COMBAT
hk_hi:  lda score                ; HI = the score, once it is above
        cmp hi_score
        lda score+1
        sbc hi_score+1
        lda score+2
        sbc hi_score+2
        lda score+3
        sbc hi_score+3
        bcc :+
        ldx #3
hk_copy:
        lda score,x
        sta hi_score,x
        dex
        bpl hk_copy
:       rts
; the timers from autofire_t: multiplier, autofire, shield, freeze
hk_timer: .byte mult_t-autofire_t, 0, shield_t-autofire_t, freeze_t-autofire_t

; Score and boss damage need only the top line.
hud_fill:
        ldx #HUD_KEYS-1
:       lda hud_now,x
        cmp hud_filled,x
        bne :+
        dex
        bpl :-
        rts                      ; second page can reuse the same buffer
:       cpx #6
        bcs hf_full
        lda storm
        bne hf_full
        ldx #5
:       lda hud_now,x
        sta hud_filled,x
        dex
        bpl :-
        ; fall through
; Score and HI on row 0.
hf_score_hi:
        ldx #HUD_SCORE
        jsr hud_score
        lda lkind
        cmp #LK_BOSS
        jeq hf_boss
        ldx #HUD_HI
        lda hi_score+3
        jsr hud_bcd
        lda hi_score+2
        jsr hud_bcd
        lda hi_score+1
        jsr hud_bcd
        lda hi_score
        jmp hud_bcd
hf_full:
        ldx #HUD_KEYS-1
:       lda hud_now,x
        sta hud_filled,x
        dex
        bpl :-
        jsr _a2_vbl_scan          ; (~4 000 cycles to fill: scans on the way)
        ldx #HUD_N-1             ; the fixed characters
:       lda hud_template,x
        sta hud_buf,x
        dex
        bpl :-
        jsr _a2_vbl_scan
        lda storm
        beq :+
        jsr hf_storm
        jmp hf_side
:       lda level
        jsr level_digits
        txa                      ; separate the score and level when space permits
        clc
        adc #9
        tay
        cpx #4                   ; five digits need all six columns
        beq :+
        iny
:       lda lvl_digits,x
        sta hud_buf,y
        dey
        dex
        bpl :-
        lda #'L'
        sta hud_buf,y
        jsr hf_heading
        bra hf_top
hf_heading:
        lda lkind
        cmp #LK_BOSS
        beq hf_name
        lda hud_now+25
        inc a                    ; $FF..2 -> 0..3, six letters per mode
        asl
        sta tmp
        asl
        adc tmp
        tax
        ldy #0
:       lda fr_mode_txt,x
        sta hud_buf+26,y
        inx
        iny
        cpy #6
        bne :-
        rts
hf_name:
        lda level                ; 24/49/74/99 -> 0/4/8/12
        lsr
        lsr
        lsr
        and #$0C
        tax
        ldy #0
:       lda boss_names,x
        sta hud_buf+18,y
        inx
        iny
        cpy #4
        bne :-
        lda #' '
        tay
        bit hud_now+HK_COMBAT
        bpl :+
        lda #GLYPH_WARN_L
        ldy #GLYPH_WARN_R
:       sta hud_buf+17
        sty hud_buf+22
        rts
hf_top:
        jsr _a2_vbl_scan
        jsr hf_score_hi
        ldx #HUD_CREDITS
        jsr hf_credits
hf_side:
        lda trigger
        beq :+
        lda storm
        bne :+
        lda #'A'
        sta hud_buf+34
:       ldx #HUD_LIVES           ; lives: ships (4 at most)
        lda lives
        ldy #GLYPH_SHIP
        jsr hud_icons
        ldx #HUD_ARMOUR
        lda armour
        ldy #GLYPH_SHIELD
        jsr hud_icons
        ldx #HUD_SBAR            ; S: speed level 1..5
        lda s_level
        jsr hud_upgrade
        ldx #HUD_BBAR            ; B: shots on screen beyond 5 (0..5)
        lda shot_limit
        sec
        sbc #B_MIN
        jsr hud_upgrade
        jsr hf_power
        jsr _a2_vbl_scan
        ldx #0                   ; E X T R A: light the collected letters
        lda extra_bits
        sta tmp2
hf_extra:
        lda #GLYPH_SLOT
        lsr tmp2
        bcc :+
        lda #GLYPH_LIT
:       ldy hud_extra_i,x
        sta hud_buf,y
        inx
        cpx #5
        bne hf_extra
        jsr _a2_vbl_scan
        lda mult                 ; x1, x2, x5
        ora #'0'
        sta a:hud_buf+HUD_MULT
        ldx #HUD_MBAR
        lda hud_now+HK_TIMERS
        jsr hud_timer
        ldx #HUD_ABAR
        lda hud_now+HK_TIMERS+1
        jsr hud_timer
        ldx #HUD_SHBAR
        lda hud_now+HK_TIMERS+2
        jsr hud_timer
        ldx #HUD_FBAR
        lda hud_now+HK_TIMERS+3
        jsr hud_timer
        lda rank                 ; rank 0..99: two digits
        ldx #'0'
:       cmp #10
        bcc :+
        sbc #10                  ; (carry set)
        inx
        bra :-
:       ora #'0'
        sta a:hud_buf+HUD_RANK+1
        stx a:hud_buf+HUD_RANK
        ldx #0                   ; the marks: 1..6, or an empty slot
        lda marks
        sta tmp2
hf_mark:
        lda #GLYPH_SLOT
        lsr tmp2
        bcc :+
        txa
        clc
        adc #'1'
:       ldy hud_mark_i,x
        sta hud_buf,y
        inx
        cpx #6
        bne hf_mark
        rts

; During a chain replace the mode label with NOVA and a four-tick meter.
; At full charge move NOVA to the gun readout with its own countdown.
.assert NOVA_KILLS = 4 && NOVA_TIME = 90, error, "NOVA meter"
nova_text: .byte "NOVA"
hf_power:
        lda t_level              ; T: tens of seconds
        ora #'0'
        sta a:hud_buf+HUD_TIME
        lda weapon
        inc a
        ora #'0'
        sta a:hud_buf+HUD_GUN
        lda storm
        bne hn_done
        lda chain
        beq hn_done
        cmp #NOVA_KILLS
        beq hn_active
        ldx lkind
        cpx #LK_BOSS
        beq hn_meter
        ldx #3
:       lda nova_text,x
        sta hud_buf+26,x
        dex
        bpl :-
        lda #' '
        sta hud_buf+30
        lda chain
hn_meter:
        ldx #31
        ldy #2
        jmp hud_halves
hn_active:
        ldx #3
:       lda nova_text,x
        sta hud_buf+HUD_GUN-3,x
        dex
        bpl :-
        lda hud_now+HK_COMBAT
        and #$7F
        clc
        adc #('0' | $80)-3
        ldx #HUD_TIME-1
        jmp hud_timer
hn_done:
        rts

; Two independent six-tick gun bars flank the remaining core HP.
boss_names: .byte "RAY ","CLAW","MOTH","DOOM"
hf_boss:
        lda boss_gun
        ldx #14
        ldy #3
        jsr hud_halves
        lda boss_gun+1
        ldx #27
        ldy #3
        jsr hud_halves
        lda boss_hp
        ldx #'0'
:       cmp #100
        bcc :+
        sbc #100
        inx
        bra :-
:       stx hud_buf+23
        ldx #'0'
:       cmp #10
        bcc :+
        sbc #10
        inx
        bra :-
:       stx hud_buf+24
        ora #'0'
        sta hud_buf+25
        rts

; Score (BCD, 4 bytes) -> hud_buf,X..X+7.
hud_score:
        lda score+3
        jsr hud_bcd
        lda score+2
        jsr hud_bcd
        lda score+1
        jsr hud_bcd
        lda score
        jmp hud_bcd
hf_credits:
        lda credits+1
        jsr hud_bcd
        lda credits
        ; fall through
; A = two BCD digits -> hud_buf,X and X+1; X += 2.
hud_bcd:
        pha
        lsr
        lsr
        lsr
        lsr
        ora #'0'
        sta hud_buf,x
        inx
        pla
        and #$0F
        ora #'0'
        sta hud_buf,x
        inx
        rts
; A icons Y (4 at most) from hud_buf,X (the template has the spaces).
hud_icons:
        cmp #5
        bcc :+
        lda #4
:       sta tmp
        tya
:       dec tmp
        bmi :+
        sta hud_buf,x
        inx
        bra :-
:       rts
; Right panel: show a draining meter, then a digit between amber lamps.
hud_timer:
        cmp #$80                 ; the partial update loaded X after A
        bcs ht_warning
        ldy #4
        bra hud_halves
ht_warning:
        and #$7F
        sta hud_buf+1,x
        lda #'S'
        sta hud_buf+2,x
        lda #GLYPH_WARN_L
        sta hud_buf,x
        lda #GLYPH_WARN_R
        sta hud_buf+3,x
        rts

; S and B each stop at five. The last character has only one tick.
.assert S_MAX = 5 && B_MAX-B_MIN = 5, error, "HUD upgrade scale"
hud_upgrade:
        ldy #2
        jsr hud_halves
        lda #GLYPH_TIP_OFF
        ldy tmp                  ; zero or one half segment left
        beq :+
        lda #GLYPH_TIP_ON
:       sta hud_buf,x
        rts
; A half segments -> Y characters at hud_buf,X (two halves, one, none).
hud_halves:
        sta tmp
hh_char:
        lda tmp
        cmp #2
        bcc :+
        sbc #2                   ; (carry set)
        sta tmp
        lda #GLYPH_BAR2
        bra hh_put
:       lsr                      ; 1: C = 1; 0: C = 0
        stz tmp
        lda #GLYPH_BAR0
        bcc hh_put
        lda #GLYPH_BAR1
hh_put: sta hud_buf,x
        inx
        dey
        bne hh_char
        rts

; A = character, X = top row, col: its 8 rows (STA). Clobbers A, X, Y, src.
glyph:  sec
        sbc #$20
        stz src+1
        asl
        rol src+1
        asl
        rol src+1
        asl
        rol src+1
        clc
        adc #<bbfont
        sta src
        lda src+1
        adc #>bbfont
        sta src+1
        jmp glyph_sta

; ---------------------------------------------------------------------------
; Each page keeps ready-to-blit (frame, column, y) commands for its
; movers. The same loop runs them twice, once to draw and once to erase.
; pd_x/pd_y/pd_f now belong exclusively to seated aliens.
movers_draw:
        ldy page
        lda nmove
        sec
        sbc pg40
        sta md_n,y
        bra movers
movers_erase:
        ldy page
        lda md_n,y
movers:
        beq me_done
        sta cnt
        ldx pg40
me_alien:
        lda md_col,x
        sta col
        lda md_f,x
        bit #$40
        bne me_big
        tay
        lda fly_lo,y
        sta src
        lda fly_hi,y
        sta src+1
        lda md_y,x
        phx
        jsr alien_eor_clip
        bra me_next
me_big: jsr pose_src
        lda md_y,x
        phx
        jsr any_eor_clip
me_next:
        jsr _a2_vbl_scan
        plx
        inx
        dec cnt
        bne me_alien
me_done:
        rts

; A = anchor row, src/col/cur_f set: EOR the alien (big: 16 rows from
; 8 above), clipped at the bottom edge.
any_eor_clip:
        bit cur_f
        bvc alien_eor_clip
        sec
        sbc #8                   ; big: its top
        cmp #192-BIG_H+1
        bcs :+
        tax
        jmp big_eor
:       sta r_row
        eor #$FF                 ; 192 - top rows, at most 16
        sec
        adc #192
        cmp #BIG_H
        bcc :+
        lda #BIG_H
:       sta r_h
        lda col
        sta r_col
        lda #BIG_W
        sta r_w
        jmp eor_rect

; A = cur_f-like entry (bit 6: big): src, cur_f. Keeps X, Y.
pose_src:
        sta cur_f
        phy
        and #$3F
        tay
        bit cur_f
        bvs :+
        lda fly_lo,y
        sta src
        lda fly_hi,y
        sta src+1
        ply
        rts
:       lda big_lo,y
        sta src
        lda big_hi,y
        sta src+1
        ply
        rts

; A = anchor cell, cur_f set: col (big: from 2 cells left). Keeps X, Y.
pose_col:
        bit cur_f
        bvc :+
        dec a
        dec a
:       phx
        tax
        lda cell_byte,x
        sta col
        plx
        rts

; A = top row, src/col set: EOR the alien, clipped at the bottom edge.
alien_eor_clip:
        cmp #192-ALIEN_H+1
        bcs :+
        tax
        jmp alien_eor
:       sta r_row
        eor #$FF                 ; 192 - y rows
        sec
        adc #192                 ; ~y + 1 + 192
        sta r_h
        lda col
        sta r_col
        lda #ALIEN_W
        sta r_w
        jmp eor_rect

; ---------------------------------------------------------------------------
; A pass over the 40 aliens: erase seated drawings that moved or left
; (zeros), queue seated aliens to draw in form_list, flying ones in
; the page commands. A formation row whose sway offset and frame are those this
; page was last drawn with is clean: its seated aliens drawn seated are
; passed over at the cost of a few tests.
; Bit i corresponds to formation row i. X and Y walk in lockstep for
; the whole pass, including erases. No slot arithmetic per alien.
ae_row_bit:
.repeat NALIENS, I
        .byte 1 << (I / COLS)
.endrepeat
aliens_pass:
        lda pg40
        sta nmove
        stz tmp
        ldx #ROWS-1
        ldy #ROWS-1
        lda page
        beq ar_row
        ldy #ROWS*2-1
ar_row: lda row_off,x
        cmp pr_off,y
        bne :+
        lda row_anim,x
        cmp pr_anim,y
        beq :++
:       lda bit_of,x
        tsb tmp
        lda row_off,x
        sta pr_off,y
        lda row_anim,x
        sta pr_anim,y
:       dey
        dex
        bpl ar_row
        ldx #NALIENS-1
        txa
        clc
        adc pg40
        tay
        bra ae_alien
ae_gone:
        lda pd_y,y
        beq ae_next
        jsr erase_seat
ae_next:
        dey
        dex
        bpl :+
        rts
:       txa
        and #7
        bne ae_alien
        jsr _a2_vbl_scan
ae_alien:
        lda a_state,x
        beq ae_gone
        cmp #ST_FORM
        bne ae_full
        lda pd_f,y
        bpl ae_full
        lda ae_row_bit,x
        and tmp
        beq ae_next              ; seated, drawn seated, row clean
ae_full:
        lda a_big,x              ; on screen as drawn? (small: inline)
        bne :+
        lda a_y,x
        cmp #FIELD_TOP
        bcc ae_gone
        cmp #192
        bcs ae_gone
        bra :++
:       jsr drawn_x
        bcc ae_gone
:       lda a_state,x
        cmp #ST_FORM
        jne ae_mover
        jsr want_f               ; seated: reuse on draw, even across erase_seat
        sta seat_f,x
        sta cur_f
        lda pd_y,y
        beq ae_queue             ; not drawn here
        cmp a_y,x
        bne ae_erase
        lda pd_x,y
        cmp a_x,x
        bne ae_span              ; swayed along its row
        lda pd_f,y
        cmp cur_f
        jeq ae_next              ; unchanged
        bra ae_queue             ; new frame only: STA covers the old one
ae_span:                         ; swayed one cell: STA covers the old
        phy                      ; drawing but for a column it left
        bit cur_f                ; (A = old anchor cell)
        bvc :+
        dec a                    ; big: its box starts 2 cells left
        dec a
:       tay
        lda cell_byte,y
        sta col                  ; old start byte
        ldy a_x,x
        bit cur_f
        bvc :+
        dey
        dey
:       sec
        sbc cell_byte,y          ; old - new
        beq sp_same
        cmp #$FF
        beq sp_right
        cmp #1
        bne sp_far
        lda col                  ; moved left: the old last byte
        clc
        adc #ALIEN_W-1
        bit cur_f
        bvc :+
        inc a                    ; (big: one byte wider)
:       sta col
sp_right:
        ply
        phx
        phy
        lda pd_y,y
        bit cur_f
        bvs :+
        tax
        jsr column_clr
        bra :++
:       sec
        sbc #8
        tax
        jsr column_clr16
:       jsr _a2_vbl_scan          ; a whole row may slide: keep counting VBL
        ply
        plx
        bra ae_queue
sp_far: ply
        bra ae_erase
sp_same:
        ply
        bra ae_queue
ae_erase:
        jsr erase_seat
ae_queue:
        txa
        phx
        ldx nform
        sta form_list,x
        inc nform
        plx
        jmp ae_next
ae_mover:
        lda pd_y,y               ; drawn seated (a dive starts): erase
        beq :+
        jsr erase_seat
:       phy
        jsr want_f
        ldy nmove
        sta md_f,y
        bit #$40
        beq :+
        lda a_x,x                ; big: top-left two cells before its anchor
        dec a
        dec a
        bra :++
:       lda a_x,x
:       phx
        tax
        lda cell_byte,x
        sta md_col,y
        plx
        lda a_y,x
        sta md_y,y
        inc nmove
        ply
        jmp ae_next

; X = alien: C = 1 if it is on screen as it is drawn (big: from row 16;
; an explosion is drawn small). Keeps X, Y.
drawn_x:
        lda a_y,x
        cmp #192
        bcs :++
        pha
        lda a_big,x
        beq :+
        lda a_state,x
        cmp #ST_BOOM
        beq :+
        pla
        cmp #16
        rts
:       pla
        cmp #FIELD_TOP
        rts
:       clc
        rts

; Zero the seated drawing of slot Y (X = alien). Keeps X, Y.
erase_seat:
        phx
        phy
        lda pd_f,y
        sta cur_f
        lda pd_x,y
        jsr pose_col
        ldx pd_y,y
        lda #0
        sta pd_y,y
        sta pd_f,y
        bit cur_f
        bvs :+
        jsr alien_clr
        bra :++
:       txa                      ; big: 16 rows from 8 above
        sec
        sbc #8
        tax
        jsr big_clr
:       jsr _a2_vbl_scan
        ply
        plx
        rts

; A = the table entry alien X needs (shift*2 + frame), + $80 if seated.
; Keeps X, Y.
want_f: phy
        lda a_state,x
        cmp #ST_FORM
        beq wf_seat
        cmp #ST_BOOM
        beq wf_boom
        lda step_count           ; flying: flaps every 4 steps
        lsr
        lsr
        and #1
        ldy alien_row,x          ; (lot 10b: the row's species)
        ora row_base,y
        bra wf_add
wf_boom:
        lda a_timer,x
        tay
        lda boom_phase,y
        bra wf_add
boom_phase: .byte 42,42,42,42,15,15,15,14,14
.assert BOOM_T = 8, error, "explosion phases"
wf_seat:
        ldy alien_row,x          ; seated: the row's frame (and species)
        lda row_anim,y
        ora row_base,y
        ora #$80
wf_add: ldy a_big,x              ; drawn big: not as an explosion
        bne wf_big
wf_small:
        ldy a_x,x
        sta tmp2
        lda cell_shift,y
        asl
        adc tmp2
        ply
        rts
wf_big: ldy a_state,x
        cpy #ST_BOOM
        beq wf_small
        ldy a_x,x                ; big: the shift of its box (2 cells left)
        dey
        dey
        sta tmp2
        lda cell_shift,y
        asl
        adc tmp2
        ora #$40
        ply
        rts

; Alien X about to be drawn: work out its table entry and byte column,
; record them as drawn in its slot. -> Y = slot. Keeps X.
alien_pose:
        lda seat_f,x
        bit #$40
        bne ap_big
        sta cur_f                ; small: inline
        and #$3F
        tay
        lda fly_lo,y
        sta src
        lda fly_hi,y
        sta src+1
        ldy a_x,x
        lda cell_byte,y
        sta col
        bra ap_rec
ap_big: jsr pose_src
        lda a_x,x
        jsr pose_col
ap_rec: txa
        clc
        adc pg40
        tay
        lda cur_f
        sta pd_f,y
        lda a_x,x
        sta pd_x,y
        lda a_y,x
        sta pd_y,y
        rts

; Seated aliens: STA at their seat.
form_draw:
        lda nform
        beq fd_done
fd_alien:
        dec nform
        ldx nform
        lda form_list,x
        tax
        jsr alien_pose
        lda a_y,x
        bit cur_f
        bvs :+
        tax
        jsr alien_sta
        bra :++
:       sec                      ; big: 16 rows from 8 above
        sbc #8
        tax
        jsr big_sta
:       jsr _a2_vbl_scan
        lda nform
        bne fd_alien
fd_done:
        rts

; ---------------------------------------------------------------------------
; Redraw the boss only when it moves, loses a gun or blinks during its
; explosion. The two pages may see these changes at different times.
boss_want:                       ; A = cell to show, $FF none
        lda boss_hp
        bne :+
        lda boss_boom            ; (blinking every 8 steps: lot 10c, its
        and #8                   ; redraws are ~5 000 cycles)
        beq :++
:       lda boss_x
        rts
:       lda #$FF
        rts

boss_erase:                      ; gone from this page: zeros
        jsr boss_want
        ldy page
        cmp #$FF
        beq :+
        lda boss_y
        cmp boss_rows,y
        beq be_done
:       lda boss_drawn,y
        cmp #$FF
        beq be_done
        pha
        lda #$FF
        sta boss_drawn,y
        lda boss_rows,y
        sta r_row
        pla
        sec
        bra boss_put
be_done:
        rts

boss_draw:                       ; (before the flying things: they EOR on it)
        jsr boss_want
        cmp #$FF
        beq be_done
        ldy page
        ldx boss_gun
        beq :+
        ldx #1
:       pha
        lda boss_gun+1
        beq :+
        inx
        inx
:       lda ray_clock
        cmp #32
        bcc :+
        txa
        ora #4                   ; invalidate both pages at the edges of a hold
        bra :++
:       txa
:       cmp guns_drawn,y
        sta guns_drawn,y
        bne bp_changed
        pla
        cmp boss_drawn,y
        beq be_done
        bra bp_draw
bp_changed:
        pla
bp_draw:sta boss_drawn,y
        pha
        lda boss_y
        sta boss_rows,y
        sta r_row
        clc
        adc #BOSS_H-GUN_ROWS
        sta gun_top
        pla
        clc
        ; fall through
; A = boss cell; C = 1: zeros, 0: its picture (lot 10c: STA with an empty
; cell each side, at cell x - 1: a cell's move wipes where it was, and a
; page sees it move a cell at most). BOSS_H/4 rows between VBL scans.
boss_put:
        ror bp_clr
        tax
        dex
        lda cell_byte,x
        sta r_col
        ldy cell_shift,x
        lda boss_lo,y
        sta src
        lda boss_hi,y
        sta src+1
        lda #BOSS_W
        sta r_w
        lda #4
        sta cnt
bp_band:
        lda #BOSS_H/4
        sta r_h
        bit bp_clr
        bmi :+
        jsr boss_band            ; (leaves src on the next row)
        bra :++
:       jsr rect_clr
:       jsr _a2_vbl_scan
        lda r_row
        clc
        adc #BOSS_H/4
        sta r_row
        dec cnt
        bne bp_band
        bit bp_clr
        bmi ray_done
        lda ray_clock
        cmp #32
        bcc ray_done
        ; Replace the amber centre with a white diamond during the hold.
        lda boss_x
        clc
        adc #10
        tax
        lda cell_byte,x
        sta col
        lda cell_shift,x
        asl
        asl
        asl
        sta tmp
        ldx #7
ray_shine: txa
        cmp #4
        bcc :+
        eor #7
:       asl
        ora tmp
        tay
        lda hgr_lo+BOSS_Y+7,x
        adc col
        sta dst
        HI_LDA BOSS_Y+7, x
        sta dst+1
        lda ray_flare,y
        ora (dst)
        sta (dst)
        lda ray_flare+1,y
        ldy #1
        ora (dst),y
        sta (dst),y
        dex
        bpl ray_shine
ray_done:  rts
.assert BOSS_H .mod 4 = 0, error, "boss_put: four bands"
.assert BOSS_STEP >= 1, error, "boss_put: a cell at most between two frames of a page"

; The bottom rows are two guns flanking the core. Even at the extremes
; of the seven shifts they occupy disjoint bytes (tools/sprites.py).
; Unroll the nine-byte copy to pay for the extra work on the last band.
.assert BOSS_W = 9, error, "boss gun columns"
boss_band:
        ldx r_row
bb_row: lda hgr_lo,x
        clc
        adc r_col
        sta dst
        HI_LDA 0, x
        sta dst+1
        ldy #BOSS_W-1
        cpx gun_top
        bcc bb_right
        lda boss_gun+1
        bne bb_right
.repeat 4
        sta (dst),y
        dey
.endrepeat
        bra bb_core
bb_right:
.repeat 4
        lda (src),y
        sta (dst),y
        dey
.endrepeat
bb_core:
.repeat 2
        lda (src),y
        sta (dst),y
        dey
.endrepeat
        cpx gun_top
        bcc bb_left
        lda boss_gun
        bne bb_left
.repeat 3
        sta (dst),y
        dey
.endrepeat
        bra bb_next
bb_left:
.repeat 3
        lda (src),y
        sta (dst),y
        dey
.endrepeat
bb_next:
        clc
        lda src
        adc #BOSS_W
        sta src
        bcc :+
        inc src+1
:       inx
        dec r_h
        bne bb_row
        rts

; The hurry-up saucer: it moves every step, so EOR off and on each frame.
ufo_erase:
        ldy page
        lda ufo_drawn,y
        cmp #$FF
        beq uf_done
        tax
        lda #$FF
        sta ufo_drawn,y
        bra ufo_eor
ufo_draw:
        lda hurry
        beq uf_done
        ldy page
        ldx h_x
        txa
        sta ufo_drawn,y
ufo_eor:                         ; X = cell
        lda cell_byte,x
        sta r_col
        ldy cell_shift,x
        lda ufo_lo,y
        sta src
        lda ufo_hi,y
        sta src+1
        lda #UFO_W
        sta r_w
        lda #HURRY_Y
        sta r_row
        lda #UFO_H
        sta r_h
        jmp eor_rect
uf_done:
        rts

; ---------------------------------------------------------------------------
; Unrolled sprite routines (X = top row, col, src / pat).
alien_sta:
        SPRITE_ROWS ALIEN_W, ALIEN_H, 0
alien_sta_done:
        rts
alien_eor:
        SPRITE_ROWS ALIEN_W, ALIEN_H, 3
alien_eor_done:
        rts
alien_clr:
        SPRITE_ROWS ALIEN_W, ALIEN_H, 2
alien_clr_done:
        rts
; The ship shares the alien's eight-row blitter; finish its two jets here.
.assert SHIP_W = ALIEN_W && SHIP_H = ALIEN_H+2, error, "ship tail"
ship_sta:
        jsr alien_sta
        txa
        adc #ALIEN_H
        tax
        lda src
        adc #ALIEN_H*ALIEN_W
        sta src
        bcc :+
        inc src+1
:       SPRITE_ROWS SHIP_W, 2, 0
        rts
ship_clr:
        jsr alien_clr
        txa
        adc #ALIEN_H
        tax
        SPRITE_ROWS SHIP_W, 2, 2
        rts
shot_eor:
        COLUMN_ROWS SHOT_H
        rts
; Four rows per pass. The small sprites still have a fully unrolled
; path. Big ones share the same four rows across all four bands.
.macro BIG_BANDS mode
        .local band
        lda #4
        sta r_h
band:   SPRITE_ROWS BIG_W, 4, mode
        txa
        adc #4                 ; SPRITE_ROWS leaves carry clear
        tax
.if mode <> 2
        lda src
        adc #BIG_W*4
        sta src
        bcc :+
        inc src+1
:
.endif
        dec r_h
        beq :+
        jmp band
:       rts
.endmacro
big_sta:
        BIG_BANDS 0
big_eor:
        BIG_BANDS 3
big_clr:
        BIG_BANDS 2
column_clr16:
        jsr column_clr
        txa
        adc #ALIEN_H
        tax
        jmp column_clr
obj_eor:
        ; One row and two six-row bands share the same source pointer.
        SPRITE_ROWS 2, 1, 3
        inx
        lda src
        adc #2
        sta src
        bcc :+
        inc src+1
:       jsr @band
        txa
        adc #6
        tax
        lda src
        adc #12
        sta src
        bcc @band
        inc src+1
@band:  SPRITE_ROWS 2, 6, 3
        rts
.assert OBJ_H = 13 && BIG_H = 2*ALIEN_H, error, "band lengths"
column_clr:                      ; one byte column of an alien: zeros
        clc
.repeat ALIEN_H, R
        lda hgr_lo+R,x
        adc col
        sta dst
        HI_LDA R, x
        sta dst+1
        lda #0
        sta (dst)
.endrepeat
        rts
glyph_sta:
        SPRITE_ROWS 1, 8, 0
        rts

; Generic: STA / zeros, r_h rows of r_w bytes (from src) at (r_row, byte
; r_col): big aliens. Clobbers A, X, Y, r_h, src.
rect_sta:
        ldx r_row
rs_row: lda hgr_lo,x
        clc
        adc r_col
        sta dst
        HI_LDA 0, x
        sta dst+1
        ldy r_w
        dey
:       lda (src),y
        sta (dst),y
        dey
        bpl :-
        lda src
        clc
        adc r_w
        sta src
        bcc :+
        inc src+1
:       inx
        dec r_h
        bne rs_row
        rts
rect_clr:
        ldx r_row
rc_row: lda hgr_lo,x
        clc
        adc r_col
        sta dst
        HI_LDA 0, x
        sta dst+1
        ldy r_w
        dey
        lda #0
:       sta (dst),y
        dey
        bpl :-
        inx
        dec r_h
        bne rc_row
        rts

; Generic, for clipped sprites: EOR r_h rows of r_w bytes from src at
; (r_row, byte r_col). Clobbers A, X, Y, r_h, src.
eor_rect:
        ldx r_row
er_row: lda hgr_lo,x
        clc
        adc r_col
        sta dst
        HI_LDA 0, x
        sta dst+1
        ldy r_w
        dey
er_byte:
        lda (src),y
        eor (dst),y
        sta (dst),y
        dey
        bpl er_byte
        lda src
        clc
        adc r_w
        sta src
        bcc :+
        inc src+1
:       inx
        dec r_h
        bne er_row
        rts

; ---------------------------------------------------------------------------
; Remove this page's stars: a byte still holding exactly its star is
; zeroed; one a sprite was drawn over (or erased) is left alone.
stars_erase:
        ldx #NSTARS-1            ; X = star, Y = its slot for this page
        ldy #NSTARS-1
        lda page
        beq se_star
        ldy #NSTARS*2-1
se_star:
        lda star_hi,y
        beq st_next
        sta dst+1
        lda star_lo,y
        sta dst
        lda (dst)
        cmp star_val,x
        bne st_next
        lda #0
        sta (dst)
st_next:
        dey
        dex
        bpl se_star
        rts

; Put each star on this page where the byte is black; record where.
stars_draw:
        ldx #NSTARS-1
        lda page
        beq :+
        lda #NSTARS
:       sta tmp                  ; first slot of this page
sd_star:
        ldy star_y,x
        lda hgr_lo,y
        clc
        adc star_col,x
        adc #FIELD_COL           ; (no carry: hgr_lo + 39 < 256)
        sta dst
        HI_LDA 0, y
        sta dst+1
        txa
        clc
        adc tmp
        tay
        lda (dst)
        beq sd_free
        lda #0                   ; occupied: not drawn
        sta star_hi,y
        bra sd_next
sd_free:
        lda star_val,x
        sta (dst)
        lda dst
        sta star_lo,y
        lda dst+1
        sta star_hi,y
sd_next:
        dex
        bpl sd_star
        rts

; ---------------------------------------------------------------------------
; Last: it patches every HI_LDA site above. A = page to draw (0/1).
select_page:
        sta page
        tax
        lda pg40_of,x
        sta pg40
        lda pg10_of,x
        sta pg10
        ldy #>hgr_hi
        cpx #0
        beq :+
        ldy #>hgr_hi2
:
.repeat HI_SITES, I
        sty .ident(.sprintf("hi_site%d", I)) + 2
.endrepeat
        rts
pg40_of: .byte 0, NALIENS
pg10_of: .byte 0, MAX_SHOTS
