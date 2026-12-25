; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; ============================================================================
; catapult.s -- CATAPULT: knock six balls off their boxes, three shots
; ============================================================================
; The dev/lib/physics circle-contact demo (Apple II+ 48 KB, DOS 3.3, HGR).
; The physics is tools/catapult.py transcribed in phys.inc (tests/
; test_catapult.py: bit for bit); this file is the game around it: input,
; drawing, the text lines.
;
; Screen: rows 0-7 the counters, 8-15 the message, 16-191 the view (the
; world is the screen). The hill, the boxes and the catapult's post are
; drawn once on both pages; each tick draws the hidden page and shows it in
; the vertical blank (vapor.asm: the beam found through the floating bus, a
; marker on row 191 of both pages; nothing is drawn below row 190), a tick
; every TICK_FRAMES video frames (30 a second: vapor_pace, given an
; estimate of the tick's cycles: a base per phase, a term per ball awake
; and per contact); without a floating bus (//c, IIgs) it runs unpaced.
; The arm, the seven balls (a preshifted ring sprite) and the aim mark are
; objects drawn with hgr_plot_hist.asm, which records the bits each one lit:
; a page keeps them in a stack (last moved on top) with what each shows,
; and a frame gives back (EOR) the stack from the lowest object that
; changed up, then draws again those above it that did not change and
; then those that did: the scenery under them comes back as it was, and
; motionless balls cost nothing.
; Keys: J / <- and L / -> power, I and K the angle, space fires (and starts
; a new round when it is over), R a new round, ESC quits. A joystick (found
; at start): X the power, button 0 fires.
; ============================================================================

.include "apple2.inc"
MUL_TABLES = $1000                      ; LOWBSS: 2 KB, page aligned
PL_HIST    = $1800                      ; hgr_plot_hist.asm's histories: 1.5 KB
HGR_PLOT_HIST_FAST = 1                  ; lines stepped by byte, pl_sprite
PL_SPRITE_YMIN = 16                     ; the view's first row
SQRT_SEED  = $1E00                      ; isqrt16's seeds (256 B)
MUL_ACC    = 1
mul_y = mul_s1l                 ; operand is also the first table pointer low byte
.include "math.inc"
.include "catconst.inc"
.include "physdefs.inc"
.include "hgr_pages.inc"
HGR_LINE_DIV7 = hgr_div7                ; (hgr_div7_ram.asm)
HGR_LINE_MOD7 = hgr_mod7
HGR_TEXT8_HGR_ORDER = 1

MSG_HELP  = 0
MSG_OVER  = 1
MSG_ALL   = 2

NOBJ      = VL_CIRC + 2                 ; the objects: balls 0..6, the arm,
OBJ_ARM   = VL_CIRC                     ; the aim mark
OBJ_AIM   = VL_CIRC + 1
RING_H    = 2 * RADPX + 1               ; the ring sprite: 3 bytes x RING_H
RING_SZ   = 3 * RING_H                  ; rows a shift
VIEW_LAST = 190                         ; the last row drawn (191: the vapor marker)

.segment "ZEROPAGE"
pidx:   .res 1                          ; page drawn this frame: 0 = 1, 1 = 2
t0:     .res 1
t1:     .res 1
gk:     .res 1
cx:     .res 1                          ; a circle's centre
cy:     .res 1
sigp:   .res 2                          ; the page's signatures, order, marks
ordp:   .res 2
markp:  .res 2
kslot:  .res 1
dslot:  .res 1

.segment "BSS"
frames:   .res 2                        ; frames drawn (tests)
hud_pg:   .res 8                        ; per page: power, angle, shots, score shown
msg_pg:   .res 2                        ; message shown on each page
msg:      .res 1
joy_ok:   .res 1
joy_cx:   .res 1
btn_was:  .res 1
pace_ok:  .res 1                        ; a floating bus: vapor_pace
ndraw:    .res 1                        ; objects drawn again this tick (render)
numbuf:   .res 4
cur_sig:  .res 4 * NOBJ                 ; each object now (4 bytes)
pg_sig:   .res 2 * 4 * NOBJ             ; per page: what each object shows
pg_ord:   .res 2 * NOBJ                 ; per page: the stack, bottom first
pg_mark:  .res 2 * NOBJ                 ; per page: history at each slot
chg:      .res NOBJ                     ; the object changed on this page
new_ord:  .res NOBJ
ring_spr: .res 7 * RING_SZ              ; the ring, 7 shifts (ring_init)

.segment "CODE"
        JMP     start
.include "hgr_text8.asm"                ; (its zero page before the callers)
.include "hgr_line.asm"
.include "hgr_plot_hist.asm"            ; lib/hgr: its zero page (routines at the end)
.include "phys.inc"

start:  APPLE2_PREAMBLE
        JSR     apple2_zp_save
        JSR     mul_init
        JSR     sqrt_init
        JSR     hgr_div7_init
        JSR     hgr_pages_init
        JSR     ring_init
        LDA     #0
        STA     ht_page
        STA     ht_cbit
        STA     ht_left
        STA     pidx
        STA     joy_ok
        STA     btn_was
        STA     pace_ok
        STA     ndraw
        LDA     #$7F                    ; white text
        STA     ht_cm_ev
        STA     ht_cm_od
        LDA     #<bbfont
        STA     ht_font_lo
        LDA     #>bbfont
        STA     ht_font_hi
        LDA     #40
        STA     ht_wrap
        JSR     read_stick_fast         ; a joystick: both timers run out
        BCS     :+
        JSR     read_stick_x            ; its X at rest (PREAD scale)
        LDA     joy_x
        STA     joy_cx
        INC     joy_ok
:       JSR     clear_pages             ; (and the vapor marker)
        JSR     hgr_init
        JSR     vapor_pace_init         ; a floating bus?
        BCS     restart
        INC     pace_ok

restart:
        JSR     phys_reset
        LDA     #0
        STA     in_fire
        STA     in_power
        STA     pl_n
        STA     pl_n+1
        LDX     #2 * NOBJ - 1           ; both stacks: empty, marks 0, the
:       STA     pg_mark,X               ; objects in order, nothing shown
        DEX
        BPL     :-
        LDX     #NOBJ - 1
:       TXA
        STA     pg_ord,X
        STA     pg_ord+NOBJ,X
        DEX
        BPL     :-
        LDA     #$FF
        LDX     #2 * 4 * NOBJ - 1
:       STA     pg_sig,X
        DEX
        BPL     :-
        LDA     #2
        STA     in_stop
        LDA     #MSG_HELP
        STA     msg
        JSR     clear_pages
        LDA     #1
        STA     t0
:       LDA     t0                      ; both pages: the scenery, the labels
        JSR     set_page
        JSR     scenery
        LDA     #0
        STA     ht_col
        STA     ht_sl
        LDA     #<m_label
        STA     ht_src_lo
        LDA     #>m_label
        STA     ht_src_hi
        JSR     hgr_puts8
        LDA     t0
        ASL     A
        ASL     A
        TAX
        LDA     #$FF
        STA     hud_pg,X
        STA     hud_pg+1,X
        STA     hud_pg+2,X
        STA     hud_pg+3,X
        LDX     t0
        STA     msg_pg,X
        DEC     t0
        BPL     :-

main:   JSR     input                   ; (R: back to restart, ESC: quit)
        JSR     phys_tick
        LDA     #0
        STA     in_fire
        JSR     events
        LDA     pidx                    ; draw the hidden page, show it
        EOR     #1
        STA     pidx
        JSR     render
        JSR     pace                    ; the tick's last video frame
flip:   LDA     pidx
        BNE     :+
        BIT     LOWSCR
        JMP     :++
:       BIT     HISCR
:       INC     frames
        BNE     :+
        INC     frames+1
:       JMP     main

quit:   JMP     apple2_exit


; ---------------------------------------------------------------------------
; input -- keys and joystick -> in_power, in_stop, in_fire (a new round
; when it is over)
; ---------------------------------------------------------------------------
input:  JSR     poll_key
        BEQ     @joy
        CMP     #'J'
        BEQ     @less
        CMP     #KC_LEFT
        BEQ     @less
        CMP     #'L'
        BEQ     @more
        CMP     #KC_RIGHT
        BEQ     @more
        CMP     #'I'
        BEQ     @up
        CMP     #KC_UP
        BEQ     @up
        CMP     #'K'
        BEQ     @down
        CMP     #KC_DOWN
        BEQ     @down
        CMP     #' '
        BEQ     @fire
        CMP     #'R'
        BEQ     @again
        CMP     #KC_ESC
        BEQ     quit
        BNE     @joy
@less:  LDA     in_power
        BEQ     @joy
        DEC     in_power
        BPL     @joy
@more:  LDA     in_power
        CMP     #PMAX
        BCS     @joy
        INC     in_power
        BNE     @joy
@up:    LDA     in_stop
        CMP     #NSTOP - 1
        BCS     @joy
        INC     in_stop
        BNE     @joy
@down:  LDA     in_stop
        BEQ     @joy
        DEC     in_stop
        JMP     @joy
@fire:  LDA     cp_phase
        CMP     #OVER
        BEQ     @again
        LDA     #1
        STA     in_fire
        BNE     @joy
@again: PLA                             ; (called from main)
        PLA
        JMP     restart
@joy:   LDA     joy_ok
        BEQ     @rts
        JSR     read_stick_x            ; X deflected: power = d / 8 + d / 32 + 8,
        SEC                             ; d = x - rest (PREAD scale: 3.2 times
        LDA     joy_x                   ; the former read_stick_fast counts,
        SBC     joy_cx                  ; which gave d / 2 + 8)
        BVS     @btn
        CMP     #$80
        ROR     A
        CMP     #$80
        ROR     A
        CMP     #$80
        ROR     A
        STA     t1                      ; d / 8
        CMP     #$80
        ROR     A
        CMP     #$80
        ROR     A
        CLC
        ADC     t1
        CLC
        ADC     #8
        BPL     :+
        LDA     #0
:       CMP     #PMAX + 1
        BCC     :+
        LDA     #PMAX
:       STA     t0
        SEC
        LDA     joy_x
        SBC     joy_cx
        BPL     :+
        EOR     #$FF
        ADC     #1                      ; (C = 0)
:       CMP     #16                     ; (5 on the former scale)
        BCC     @btn
        LDA     t0
        STA     in_power
@btn:   LDA     BUTN0                   ; button 0: a press fires
        AND     #$80
        CMP     btn_was
        BEQ     @rts
        STA     btn_was
        TAX
        BEQ     @rts
        LDA     cp_phase
        CMP     #OVER
        BEQ     @again
        LDA     #1
        STA     in_fire
@rts:   RTS

; ---------------------------------------------------------------------------
; events -- a click a contact tick, the message at the end of a round
; ---------------------------------------------------------------------------
events: LDA     cp_phase
        CMP     #FLY
        BNE     :+
        LDA     vl_chits
        BEQ     :+
        BIT     SPKR
:       LDX     #MSG_HELP
        LDA     cp_phase
        CMP     #OVER
        BNE     :+
        LDX     #MSG_OVER
        LDA     cp_score
        CMP     #6
        BNE     :+
        LDX     #MSG_ALL
:       STX     msg
        RTS


; ---------------------------------------------------------------------------
; pace -- wait for line 191 of the tick's last video frame: vapor_pace with
; TICK_FRAMES and the tick's estimate: a base by cp_phase, + EST_DRAW an
; object render drew again (ndraw), in flight + EST_BALL a ball awake
; (vl_pin 0); unpaced without a floating bus
; ---------------------------------------------------------------------------
pace:   LDA     pace_ok
        BEQ     @rts
        LDX     cp_phase
        LDA     est_lo,X
        STA     t0
        LDA     est_hi,X
        STA     t1
        CPX     #FLY
        BNE     @go
        LDX     #VL_CIRC - 1            ; the balls awake
@b:     LDA     vl_pin,X
        BNE     @nb
        CLC
        LDA     t0
        ADC     #<(EST_BALL / 13)
        STA     t0
        LDA     t1
        ADC     #>(EST_BALL / 13)
        STA     t1
@nb:    DEX
        BPL     @b
@go:    LDX     ndraw                   ; the objects drawn again
        BEQ     @est
@d:     CLC
        LDA     t0
        ADC     #<(EST_DRAW / 13)
        STA     t0
        BCC     :+
        INC     t1
:       DEX
        BNE     @d
@est:   LDX     t0
        LDY     t1
        LDA     #TICK_FRAMES
        JMP     vapor_pace
@rts:   RTS

; a tick's cycles (main to pace): by phase, + per object drawn again, + in
; flight per ball awake (a least-squares fit of 3,800 ticks in a2run: 99.6 %
; within 8,000 cycles; a term per contact fitted to ~0, the objects drawn
; again carry it)
EST_AIM   = 3700
EST_SWING = 5050
EST_FLY   = 5350
EST_OVER  = 3700
EST_BALL  = 3600
EST_DRAW  = 2650
.assert EST_DRAW / 13 < 256, error, "pace: EST_DRAW < 3,328"
est_lo:   .byte <(EST_AIM / 13), <(EST_SWING / 13), <(EST_FLY / 13), <(EST_OVER / 13)
est_hi:   .byte >(EST_AIM / 13), >(EST_SWING / 13), >(EST_FLY / 13), >(EST_OVER / 13)
.assert AIM = 0 .and SWING = 1 .and FLY = 2 .and OVER = 3, error, "pace: est_lo by cp_phase"

; A = 0 / 1: the page for hgr_line8 (sites), hgr_text8 (ht_page), pl_page
set_page:
        PHA
        JSR     pl_page
        PLA
        PHA
        JSR     hgr_select_page
        PLA
        BEQ     :+
        LDA     #$60
:       STA     ht_page
        RTS

; the hill (segments of 4 px), the boxes (outlines), the catapult's post
scenery:
        LDA     #0
        STA     gk
@seg:   LDX     gk
        LDA     heights,X
        STA     hl_ln_y0
        STX     hl_ln_x0
        TXA
        CLC
        ADC     #4
        BCC     :+
        LDA     #255
:       STA     hl_ln_x1
        TAX
        LDA     heights,X
        STA     hl_ln_y1
        JSR     hgr_line8
        LDA     gk
        CLC
        ADC     #4
        BCS     @box
        STA     gk
        BCC     @seg
@box:   LDX     #NBOX - 1
@b:     STX     gk
        LDA     vl_box_x0,X             ; top, bottom
        STA     hl_ln_x0
        LDA     vl_box_x1,X
        STA     hl_ln_x1
        LDA     vl_box_y0,X
        STA     hl_ln_y0
        STA     hl_ln_y1
        JSR     hgr_line8
        LDX     gk
        LDA     vl_box_x0,X
        STA     hl_ln_x0
        LDA     vl_box_x1,X
        STA     hl_ln_x1
        LDA     vl_box_y1,X
        STA     hl_ln_y0
        STA     hl_ln_y1
        JSR     hgr_line8
        LDX     gk                      ; left, right
        LDA     vl_box_x0,X
        STA     hl_ln_x0
        STA     hl_ln_x1
        LDA     vl_box_y0,X
        STA     hl_ln_y0
        LDA     vl_box_y1,X
        STA     hl_ln_y1
        JSR     hgr_line8
        LDX     gk
        LDA     vl_box_x1,X
        STA     hl_ln_x0
        STA     hl_ln_x1
        LDA     vl_box_y0,X
        STA     hl_ln_y0
        LDA     vl_box_y1,X
        STA     hl_ln_y1
        JSR     hgr_line8
        LDX     gk
        DEX
        BPL     @b
        LDA     #BASE_X                 ; the post: base to the ground
        STA     hl_ln_x0
        STA     hl_ln_x1
        LDA     #BASE_Y + 2
        STA     hl_ln_y0
        LDX     #BASE_X
        LDA     heights,X
        STA     hl_ln_y1
        JMP     hgr_line8

; ---------------------------------------------------------------------------
; render -- the hidden page: the objects that changed since it was shown
; (and those above them in its stack) given back and drawn again, the
; counters and the message when they changed
; ---------------------------------------------------------------------------
render: LDA     pidx
        JSR     set_page
        LDX     #VL_CIRC - 1            ; the objects now: balls (x, y),
:       TXA                             ; the arm (both ends), the mark
        ASL     A                       ; (the ball, the angle; or none)
        ASL     A
        TAY
        LDA     vl_xl,X
        STA     cur_sig,Y
        LDA     vl_yh,X
        STA     cur_sig+1,Y
        LDA     #0
        STA     cur_sig+2,Y
        STA     cur_sig+3,Y
        DEX
        BPL     :-
        LDA     vl_xl+BASE
        STA     cur_sig+4*OBJ_ARM
        LDA     vl_yh+BASE
        STA     cur_sig+4*OBJ_ARM+1
        LDA     vl_xl+TIP
        STA     cur_sig+4*OBJ_ARM+2
        LDA     vl_yh+TIP
        STA     cur_sig+4*OBJ_ARM+3
        LDX     #0
        LDA     #$FF
        LDY     cp_phase
        BNE     :+
        LDX     vl_xl+PROJ
        LDY     vl_yh+PROJ
        LDA     cp_stop
:       STX     cur_sig+4*OBJ_AIM
        STY     cur_sig+4*OBJ_AIM+1
        STA     cur_sig+4*OBJ_AIM+2
        LDA     #0
        STA     cur_sig+4*OBJ_AIM+3
        LDA     pidx                    ; this page's tables
        BEQ     :+
        LDA     #4 * NOBJ
:       CLC
        ADC     #<pg_sig
        STA     sigp
        LDA     #>pg_sig
        ADC     #0
        STA     sigp+1
        LDX     pidx
        LDA     ord_lo,X
        STA     ordp
        LDA     ord_hi,X
        STA     ordp+1
        LDA     mark_lo,X
        STA     markp
        LDA     mark_hi,X
        STA     markp+1
        LDX     #NOBJ - 1               ; changed since the page showed it?
@co:    TXA
        ASL     A
        ASL     A
        TAY
        LDA     cur_sig,Y
        CMP     (sigp),Y
        BNE     @ch
        INY
        LDA     cur_sig,Y
        CMP     (sigp),Y
        BNE     @ch
        INY
        LDA     cur_sig,Y
        CMP     (sigp),Y
        BNE     @ch
        INY
        LDA     cur_sig,Y
        CMP     (sigp),Y
        BNE     @ch
        LDA     #0
        BEQ     :+
@ch:    LDA     #1
:       STA     chg,X
        DEX
        BPL     @co
        LDY     #0                      ; the lowest slot that changed
@fk:    LDA     (ordp),Y
        TAX
        LDA     chg,X
        BNE     @found
        INY
        CPY     #NOBJ
        BNE     @fk
        LDA     #0                      ; nothing moved
        STA     ndraw
        JMP     @hud
@found: STY     kslot
        SEC                             ; (pace: the objects drawn again)
        LDA     #NOBJ
        SBC     kslot
        STA     ndraw
        LDA     (markp),Y               ; give back from there up
        JSR     pl_erase_to
        LDX     #0                      ; the slots from there: the still
        LDY     kslot                   ; objects first, then those that moved
@r1:    LDA     (ordp),Y
        STY     t0
        TAY
        LDA     chg,Y
        BNE     :+
        TYA
        STA     new_ord,X
        INX
:       LDY     t0
        INY
        CPY     #NOBJ
        BNE     @r1
        LDY     kslot
@r2:    LDA     (ordp),Y
        STY     t0
        TAY
        LDA     chg,Y
        BEQ     :+
        TYA
        STA     new_ord,X
        INX
:       LDY     t0
        INY
        CPY     #NOBJ
        BNE     @r2
        LDX     #0
        LDY     kslot
:       LDA     new_ord,X
        STA     (ordp),Y
        INX
        INY
        CPY     #NOBJ
        BNE     :-
        LDY     kslot                   ; draw them, each from its mark
@dr:    STY     dslot
        LDX     pidx
        LDA     pl_n,X
        STA     (markp),Y
        LDA     (ordp),Y
        PHA
        JSR     draw_obj
        PLA                             ; the page shows it now
        ASL     A
        ASL     A
        TAY
        LDA     cur_sig,Y
        STA     (sigp),Y
        INY
        LDA     cur_sig,Y
        STA     (sigp),Y
        INY
        LDA     cur_sig,Y
        STA     (sigp),Y
        INY
        LDA     cur_sig,Y
        STA     (sigp),Y
        LDY     dslot
        INY
        CPY     #NOBJ
        BNE     @dr
@hud:   JSR     draw_hud
        LDX     pidx
        LDA     msg
        CMP     msg_pg,X
        BEQ     :+
        STA     msg_pg,X
        JSR     draw_msg
:       RTS

; A = object: a ball (the ring, its box's top left clipped at x 0), the
; arm, the aim mark (aiming only)
draw_obj:
        CMP     #OBJ_ARM
        BEQ     @arm
        BCS     @aim
        TAX
        LDA     vl_xl,X
        SEC
        SBC     #RADPX
        BCS     :+
        LDA     #0
:       STA     pl_x
        LDA     vl_yh,X
        SEC
        SBC     #RADPX
        CMP     #VIEW_LAST - RING_H + 2 ; (its rows above row 191; the hill
        BCC     :+                      ; keeps it higher anyway)
        CMP     #$100 - RADPX           ; (above row 0: rows skipped)
        BCS     :+
        LDA     #VIEW_LAST - RING_H + 1
:       STA     pl_y
        LDA     #<ring_desc
        STA     pl_sp
        LDA     #>ring_desc
        STA     pl_sp+1
        JMP     pl_sprite
@arm:   LDA     vl_xl+BASE
        STA     pl_x0
        LDA     vl_yh+BASE
        STA     pl_y0
        LDA     vl_xl+TIP
        STA     pl_x1
        LDA     vl_yh+TIP
        STA     pl_y1
        JMP     pl_line
@aim:   LDA     cp_phase
        BNE     @rts
        LDX     cp_stop
        CLC
        LDA     vl_xl+PROJ
        STA     pl_x0
        ADC     aim_dx,X
        STA     pl_x1
        CLC
        LDA     vl_yh+PROJ
        STA     pl_y0
        ADC     aim_dy,X
        STA     pl_y1
        JMP     pl_line
@rts:   RTS

; the ring sprite from ring_dx / ring_dy: point (dx, dy) lit at column
; RADPX + dx + shift, row RADPX + dy, for the 7 shifts
ring_init:
        LDA     #0
        LDX     #7 * RING_SZ - 1
:       STA     ring_spr,X
        DEX
        BNE     :-
        STA     ring_spr
        LDY     #NRING - 1
@p:     STY     t1
        CLC
        LDA     ring_dy,Y
        ADC     #RADPX
        STA     t0
        ASL     A
        ADC     t0
        STA     t0                      ; row * 3
        CLC
        LDA     ring_dx,Y
        ADC     #RADPX
        STA     cx                      ; the pixel at shift 0
        LDA     #0
        STA     cy                      ; the shift's rows
@s:     LDX     cx
        LDY     hgr_mod7,X
        LDA     hgr_div7,X
        CLC
        ADC     t0
        ADC     cy
        TAX
        LDA     pl_bits,Y
        ORA     ring_spr,X
        STA     ring_spr,X
        INC     cx
        CLC
        LDA     cy
        ADC     #RING_SZ
        STA     cy
        CMP     #7 * RING_SZ
        BNE     @s
        LDY     t1
        DEY
        BPL     @p
        RTS
.assert 7 * RING_SZ <= 256, error, "the ring sprite: more than 256 bytes"

; the counters that changed on this page: power, angle, shots, down
draw_hud:
        LDA     #0
        STA     ht_sl
        LDA     pidx
        ASL     A
        ASL     A
        STA     t1
        LDX     t1                      ; power 0..15
        LDA     cp_power
        CMP     hud_pg,X
        BEQ     :+
        STA     hud_pg,X
        LDY     #6
        JSR     put2
:       LDX     t1                      ; angle (degrees)
        LDY     cp_stop
        LDA     stop_deg,Y
        CMP     hud_pg+1,X
        BEQ     :+
        STA     hud_pg+1,X
        LDY     #16
        JSR     put2
:       LDX     t1                      ; shots left
        LDA     cp_shots
        CMP     hud_pg+2,X
        BEQ     :+
        STA     hud_pg+2,X
        LDY     #26
        JSR     put2
:       LDX     t1                      ; down
        LDA     cp_score
        CMP     hud_pg+3,X
        BEQ     :+
        STA     hud_pg+3,X
        LDY     #35
        JSR     put2
:       RTS

; A (0..99) as two digits at column Y, row 0
put2:   STY     ht_col
        JSR     byte_to_dec             ; Y tens, A units
        PHA
        TYA
        ORA     #'0'
        JSR     hgr_putc8
        PLA
        ORA     #'0'
        JMP     hgr_putc8

; the message line (row 8) on the selected page
draw_msg:
        LDA     #0
        STA     ht_col
        LDA     #8
        STA     ht_sl
        LDX     msg
        LDA     msg_lo,X
        STA     ht_src_lo
        LDA     msg_hi,X
        STA     ht_src_hi
        JMP     hgr_puts8

.segment "RODATA"
m_label:    .byte "POWER     ANGLE     SHOTS     DOWN   /6", 0
m_help:     .byte "J L:POWER  I K:ANGLE  SPACE:FIRE  R:NEW ", 0
m_over:     .byte "ROUND OVER         SPACE:AGAIN          ", 0
m_all:      .byte "ALL SIX DOWN!      SPACE:AGAIN          ", 0
msg_lo:     .byte <m_help, <m_over, <m_all
msg_hi:     .byte >m_help, >m_over, >m_all
ord_lo:     .byte <pg_ord, <(pg_ord + NOBJ)     ; per page: its stack,
ord_hi:     .byte >pg_ord, >(pg_ord + NOBJ)     ; its marks
mark_lo:    .byte <pg_mark, <(pg_mark + NOBJ)
mark_hi:    .byte >pg_mark, >(pg_mark + NOBJ)
ring_desc:  .byte 3, RING_H             ; pl_sprite: 3 bytes x RING_H rows
            .repeat 7, I
            .addr ring_spr + I * RING_SZ
            .endrepeat
.segment "CODE"

.include "hgr_plot_hist.asm"            ; the routines referenced above
.include "hgr_pages.asm"                ; after the last HGR_HI_SITE
.include "verlet_circ.asm"              ; lib/physics (physdefs.inc: verlet.inc)
.include "verlet_hmap.asm"
.include "verlet_con.asm"
.include "verlet_rot.asm"
.include "verlet.asm"
.include "sqrt.asm"
.include "dec.asm"
.include "kbd.asm"
.include "joy.asm"
.include "hgr.asm"

; both HGR pages black ($2000-$5FFF): the HGR_CLEAR_LOOP macro over 8 groups,
; ~92,000 cycles, 79 bytes (after the include that defines the macro)
clear_pages:
        LDA     #0
        LDX     #>HGR1
        HGR_CLEAR_LOOP 8
        JMP     vapor_mark_both         ; the marker on row 191 of both
.include "vapor.asm"
.include "mul.asm"                      ; leave the 13-cycle video poll within one page
.include "exit.asm"
.include "hgr_div7_ram.asm"
.segment "RODATA"
.include "bbfont.inc"
.include "hgr_scanline.inc"
