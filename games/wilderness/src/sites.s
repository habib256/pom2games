; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Found shelter and a first text TOPO. No disk loads while this module runs:
; transitions tail-call show_view, which may replace the shared window.
.segment "SITES"
module_site:
        lda     #1
        sta     ui_dirty
        lda     verb
        cmp     #V_ENTER
        beq     @enter
        cmp     #V_EXIT
        beq     @exit
        lda     #<site_leave
        ldx     #>site_leave
        jmp     message
@enter: lda     noun
        cmp     #9
        jeq     do_camp_task
        cmp     #137             ; SHELTER, not manufactured HUT (95)
        bne     @specific
        lda     tree_in
        beq     :+
        jmp     do_tree          ; tail-call resident loader before replacing SITES
:
        lda     shelter_inside
        bne     @already
        lda     MAP+16
        beq     @absent
        lda     px+1
        cmp     MAP+17
        bne     @absent
        lda     py+1
        cmp     MAP+18
        bne     @absent
        lda     MAP+37
        beq     :+
        lda     px
        cmp     MAP+34
        bne     @absent
        lda     py
        cmp     MAP+35
        bne     @absent
:       lda     #1
        sta     shelter_inside
        lda     #0
        sta     animal_kind
        jmp     show_view
@exit:  lda     noun
        cmp     #9
        bne     :+
        lda     shelter_inside
        cmp     #IN_TENT
        bne     @specific
        beq     @pack
:
        cmp     #137
        bne     @specific
        lda     shelter_inside
        beq     @outside
@pack:
        lda     #0
        sta     shelter_inside
        sta     scene_minutes
        lda     night
        bne     @exit_view       ; dark view supplies its own single message
        lda     #<site_outside
        ldx     #>site_outside
        jsr     message
@exit_view:
        jmp     show_view
@specific:
        lda     #<site_specific
        ldx     #>site_specific
        jmp     message
@absent:
        lda     #<site_absent
        ldx     #>site_absent
        jmp     message
@already:
        lda     #<site_already
        ldx     #>site_already
        jmp     message
@outside:
        lda     #<site_outside
        ldx     #>site_outside
        jmp     message

module_shelter_view:
        lda     #0
        sta     scene_drawn
        sta     scene_minutes        ; indoor time cannot roll outdoor fauna
        sta     tmp
        lda     #40
        sta     tmp2
        jsr     clear_rows
        ; Keep action results (REST, meals...) visible. A fresh VIEW supplies
        ; the indoor description when the command has no message yet.
        lda     shown
        bne     @done
        lda     shelter_inside
        cmp     #IN_TENT
        bne     :+
        lda     #<site_tent
        ldx     #>site_tent
        jmp     message
:
        lda     #<site_inside
        ldx     #>site_inside
        jmp     message
@done:  rts

site_inside: .byte "INSIDE THE CABIN.|EXIT SHELTER TO LEAVE.",0
site_tent: .byte "INSIDE YOUR TENT. EXIT TENT TO PACK.",0
site_outside: .byte "YOU ARE OUTSIDE THE SHELTER.",0
site_already: .byte "YOU ARE ALREADY INSIDE THE SHELTER.",0
site_absent: .byte "THERE IS NO SHELTER HERE.",0
site_specific: .byte "USE ENTER SHELTER OR EXIT SHELTER.",0
site_leave: .byte "EXIT SHELTER BEFORE TRAVELLING.",0

; 32 x 14 cells, one character per cell, centred on the player initially.
; Four arrow keys (or WASD) scroll; Return, Space and Escape restore HGR.
module_topo:
        jsr     install_map
topo_recenter:
        jsr     topo_center
        jmp     topo_redraw

; Both MAP paths use the same code. SITES carries it on disk, but the
; travel loop must keep drawing after another module has taken $5800.
.import __MAPCODE_LOAD__
.segment "LOWCODE"
install_map:
        ldx     #0
@copy:
        .repeat 3, I
        lda     __MAPCODE_LOAD__ + I*$100,x
        sta     map_start + I*$100,x
        .endrepeat
        ; Overlap the last page rather than read past the module.
        lda     __MAPCODE_LOAD__ + (map_end-map_start) - $100,x
        sta     map_end - $100,x
        inx
        bne     @copy
        rts

.segment "MAPCODE"
map_start:
.assert map_start = span_rows, lderror, "text map must replace span rows"
; Refresh only the top twenty text rows during travel. Simulation already
; hides HGR; preserve its code, the progress message and the message cursor.
module_topo_moving:
        lda     px+1
        sta     moving_map_x
        lda     py+1
        sta     moving_map_y
        lda     CH
        pha
        lda     CV
        pha
        lda     #20
        sta     $23             ; WNDBTM, exclusive
        jsr     topo_center
        jsr     topo_draw
        jsr     topo_finish
        lda     #24
        sta     $23
        lda     #20
        sta     WNDTOP
        pla
        jsr     vtab
        pla
        sta     CH
topo_moving_done:
        rts

topo_center:
        lda     px+1
        sec
        sbc     #16
        bcs     :+
        lda     #0
:       cmp     #GW-32+1
        bcc     :+
        lda     #GW-32
:       sta     topo_x
        lda     py+1
        sec
        sbc     #7
        bcs     :+
        lda     #0
:       cmp     #GH-14+1
        bcc     :+
        lda     #GH-14
:       sta     topo_y
        rts
.segment "SITES"
topo_redraw:
        jsr     topo_draw
        jsr     puts
        .byte "|ARROWS/WASD SCROLL  C CENTER",0
        jsr     map_exit_hint
        jsr     topo_finish
        jmp     topo_show
map_exit_hint:
        jsr     puts
        .byte "|ESC/RETURN/SPACE: VIEW",0
        rts
.segment "MAPCODE"
topo_draw:
        ; Capture all COUT users (including decimal printing) with a renderer
        ; that advances normally but stores only bytes differing on screen.
        ; No HOME or ROM newline clearing: those rewrite unchanged cells.
        jsr     text_begin
        lda     #0
        sta     WNDTOP
        jsr     vtab
        jsr     puts
        .byte "MAP P YOU C CRASH H CABIN R RANGERS|CELL ",0
        lda     px+1
        jsr     pdec
        lda     #','|$80
        jsr     COUT
        lda     py+1
        jsr     pdec
        jsr     puts
        .byte "   HEAD ",0
        sec
        lda     heading
        sbc     hud_offset
        sta     ang
        lda     heading+1
        sbc     hud_offset+1
        sta     ang+1
        jsr     wrap_ang
        ; LOOK AZ accepts degrees. Round (ang * 9) / 14 by accumulating
        ; fourteenths, keeping the 560-unit angle intact for the ribbon.
topo_degrees:
        ldx     ang
        ldy     ang+1
        inx
        iny
        lda     #0
        sta     num
        sta     num+1
        lda     #7
        bne     @tick
@add:   clc
        adc     #9
        cmp     #14
        bcc     @tick
        sbc     #14
        inc     num
        bne     @tick
        inc     num+1
@tick:  dex
        bne     @add
        dey
        bne     @add
        jsr     print_u16
        jsr     puts
        .byte " DEG ",0
        clc
        lda     ang
        adc     #35
        sta     ang
        lda     ang+1
        adc     #0
        sta     ang+1
        jsr     wrap_ang
        ldx     #0
@card:  lda     ang+1
        bne     @card_sub
        lda     ang
        cmp     #70
        bcc     @card_done
@card_sub:
        sec
        lda     ang
        sbc     #70
        sta     ang
        lda     ang+1
        sbc     #0
        sta     ang+1
        inx
        bne     @card
@card_done:
        lda     #<topo_cardinals
        sta     gp2
        lda     #>topo_cardinals
        sta     gp2+1
        lda     #2
        jsr     word
        jsr     puts
        .byte " MAG|WINDOW ",0
        lda     topo_x
        jsr     pdec
        lda     #','|$80
        jsr     COUT
        lda     topo_y
        jsr     pdec
        jsr     puts
        .byte "   NORTH IS UP|",0
        jsr     topo_here
        jsr     CROUT
        lda     topo_y
        clc
        adc     #13             ; world Y increases north: highest Y is on top
        sta     topo_row
        lda     #14
        sta     topo_rows
@row:   ldx     topo_row
        lda     grid_lo,x
        sta     gp1
        lda     grid_hi,x
        sta     gp1+1
        lda     topo_x
        sta     topo_col
        lda     #32
        sta     topo_cols
@cell:  jsr     topo_cell
        ora     #$80
        jsr     COUT
        inc     topo_col
        dec     topo_cols
        bne     @cell
        jsr     CROUT
        dec     topo_row
        dec     topo_rows
        bne     @row
        jsr     puts
        .byte "|= WATER T WOODS t SCRUB .,:;+*^# LOW-HI",0
        rts

topo_finish:
        jsr     topo_pad
@row:   lda     CV
        clc
        adc     #1
        cmp     $23             ; moving: stop before progress rows 20..23
        bcs     @restore
        sta     CV
        lda     #0
        sta     CH
        jsr     VTAB
        jsr     topo_pad
        jmp     @row
@restore:
        jmp     text_release
.segment "SITES"
topo_show:
        lda     TXTSET
topo_key:
        jsr     wait_key
        cmp     #KC_RET
        beq     topo_done
        cmp     #KC_ESC
        beq     topo_done
        cmp     #' '
        beq     topo_done
        cmp     #'C'
        beq     topo_recenter
        cmp     #KC_LEFT
        beq     topo_left
        cmp     #'A'
        beq     topo_left
        cmp     #KC_RIGHT
        beq     topo_right
        cmp     #'D'
        beq     topo_right
        cmp     #KC_UP
        beq     topo_up
        cmp     #'W'
        beq     topo_up
        cmp     #KC_DOWN
        beq     topo_down
        cmp     #'S'
        beq     topo_down
        jmp     topo_key
topo_done:
        ; Restore the mixed window without waiting for a second key or
        ; redrawing HGR: the text map has preserved all its pixels.
        jsr     rebuild_spans
        jmp     back_to_view_now
topo_left:
        lda     topo_x
        sec
        sbc     #8
        bcs     :+
        lda     #0
:       sta     topo_x
        jmp     topo_redraw
topo_right:
        lda     topo_x
        clc
        adc     #8
        cmp     #GW-32+1
        bcc     :+
        lda     #GW-32
:       sta     topo_x
        jmp     topo_redraw
topo_down:
        lda     topo_y
        sec
        sbc     #4
        bcs     :+
        lda     #0
:       sta     topo_y
        jmp     topo_redraw
topo_up:
        lda     topo_y
        clc
        adc     #4
        cmp     #GH-14+1
        bcc     :+
        lda     #GH-14
:       sta     topo_y
        jmp     topo_redraw

.segment "MAPCODE"
topo_cell:
        lda     topo_col
        cmp     px+1
        bne     @goal
        lda     topo_row
        cmp     py+1
        bne     @goal
        lda     #'P'
        rts
@goal:  lda     topo_col
        cmp     M_GOALX
        bne     @crash
        lda     topo_row
        cmp     M_GOALY
        bne     @crash
        lda     #'R'
        rts
@crash: lda     topo_col
        cmp     M_STARTX+1
        bne     @cabin
        lda     topo_row
        cmp     M_STARTY+1
        bne     @cabin
        lda     #'C'
        rts
@cabin: lda     MAP+16
        beq     @terrain
        lda     topo_col
        cmp     MAP+17
        bne     @terrain
        lda     topo_row
        cmp     MAP+18
        bne     @terrain
        lda     #'H'
        rts
@terrain:
        ldy     topo_col
        lda     (gp1),y
        bpl     @level
        lda     #'='
        rts
@level: sta     topo_height
        lda     gp1
        pha
        lda     gp1+1
        pha
        ldx     topo_col
        ldy     topo_row
        jsr     forest_contains
        pla
        sta     gp1+1
        pla
        sta     gp1
        bcc     @bare
        lda     topo_height
        clc
        adc     M_BASE
        ldx     MAP+27
        bne     :+
        ldx     #110            ; legacy/default timberline, like the renderer
:       stx     num
        cmp     num
        lda     #'T'
        bcc     @tree
        lda     #'t'
@tree:  rts
@bare:  lda     topo_height
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        tax
        lda     topo_levels,x
        rts
topo_levels: .byte ".,:;+*^#"
topo_height: .byte 0
topo_x: .byte 0
topo_y: .byte 0
topo_row: .byte 0
topo_col: .byte 0
topo_rows: .byte 0
topo_cols: .byte 0
.export topo_key, topo_show, topo_x, topo_y
.export topo_moving_done

; P remains visible on the grid; name its underlying site explicitly.
topo_here:
        lda     px+1
        cmp     M_GOALX
        bne     @cabin
        lda     py+1
        cmp     M_GOALY
        bne     @cabin
        jsr     puts
        .byte "AT RANGERS (P+R)",0
        rts
@cabin: lda     MAP+16
        beq     @crash
        lda     px+1
        cmp     MAP+17
        bne     @crash
        lda     py+1
        cmp     MAP+18
        bne     @crash
        lda     shelter_inside
        cmp     #IN_TENT
        bne     :+
        jsr     puts
        .byte "IN TENT: EXIT TENT",0
        rts
:
        cmp     #0
        bne     @inside
        jsr     puts
        .byte "AT CABIN (P+H): ENTER SHELTER",0
        rts
@inside: jsr    puts
        .byte "IN CABIN (P+H): EXIT SHELTER",0
        rts
@crash: lda     px+1
        cmp     M_STARTX+1
        bne     @none
        lda     py+1
        cmp     M_STARTY+1
        bne     @none
        jsr     puts
        .byte "AT CRASH (P+C)",0
        rts
@none:  jsr     puts
        .byte "",0
        rts
topo_cardinals: .byte "N NEE SES SWW NW"

; Check every accepted half-step, even after TRAVEL or another module
; replaces SITES. This runs from the same temporary window as the map.
at_goal:
        lda     dead
        bne     @no             ; a fatal final step cannot win the journey
        lda     MAP+37
        beq     @legacy
        lda     px
        ora     py
        bne     @no
        lda     px+1
        cmp     M_GOALX
        bne     @no
        lda     py+1
        cmp     M_GOALY
        bne     @no
        beq     @win
@legacy:
        lda     px+1
        sec
        sbc     M_GOALX
        jsr     @near
        bcc     @no
        lda     py+1
        sec
        sbc     M_GOALY
        jsr     @near
        bcc     @no
@win:   lda     #1
        sta     won
@no:    rts
@near:  clc                     ; C set when A in -1..1
        adc     #1
        cmp     #3
        rol     a               ; carry: A+1 >= 3
        eor     #1
        lsr     a
        rts

map_end:
.assert map_end-map_start >= $300, error, "shorten the map copy"
.assert map_end-map_start <= $400, error, "extend the map copy"

.segment "SITES"
module_graphical_topo:
        jsr     view_hide
        jsr     dos_cmd_new
        lda     #<ov_topo
        ldy     #>ov_topo
        jsr     dos_cmd_add
        jsr     dos_cmd_run
        lda     #0
        sta     overlay_current
        sta     sim_loaded
        sta     scene_drawn
        sta     shown
        lda     #1
        sta     ui_dirty
        lda     #20
        sta     WNDTOP
        jsr     HOME
        jsr     puts
        .byte "TOPO NORTH UP 400 FT CONTOURS|C CRASH H CABIN R RANGERS|MAP SHOWS YOUR POSITION (P)",0
        jsr     map_exit_hint
        lda     MIXSET
        lda     TXTCLR
graphical_topo_key:
        jsr     wait_key
        cmp     #KC_ESC
        beq     @done
        cmp     #KC_RET
        beq     @done
        cmp     #' '
        bne     graphical_topo_key
@done:  jsr     view_hide
        jsr     HOME
        jmp     show_view_hidden
ov_topo: .byte "BLOAD WILDTOP,A$2000",0
