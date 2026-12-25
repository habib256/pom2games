; Water collection and equipment for camp share this window. Simulation
; and quantities use resident bridges.
.segment "GCODE"
water_quantity:
        jsr     get_quantity
        php
        lda     #4
        jsr     overlay_load
        plp
        rts
.segment "ENVIRON"
water_native_here:
        jsr     native_here
        pha
        lda     #4
        jsr     overlay_load
        pla
        rts
.segment "WATER"
; Optional Sierra disk only. Test a straight departure without committing
; the step. Shore following and river following are separate decisions in
; the reference. This port accepts direct travel only.
module_bank_gate:
        lda     native_afloat
        beq     @edge
        lda     verb
        cmp     #V_SWIM
        bne     @water
        lda     fauna_env+2
        cmp     #30
        bne     @ok
        lda     native_probe
        bpl     @ok
        jmp     @blocked
@edge:  lda     fauna_env+2
        cmp     #30
        bne     @ok
        lda     native_channel
        beq     @ok
        lda     native_probe
        bpl     @bank
        lda     verb
        cmp     #V_SWIM
        bne     @water
        ; A river with two arms needs a downhill current. At the end
        ; of a channel, or across a broad expanse, keep the full raster.
        lda     native_channel
        ldx     #0
@count: lsr
        bcc     :+
        inx
:       cmp     #0
        bne     @count
        cpx     #2
        bcc     @ok
        cpx     #5
        bcs     @ok
        lda     native_probe
        and     #127
        cmp     fauna_height
        bcs     @blocked
@ok:    clc
        rts

        ; A dry direction lies on our bank if the arc back to the
        ; approach is dry in either direction around the eight neighbours.
@bank:  lda     native_entry
        beq     @ok
        and     native_channel
        bne     @ok
        lda     native_aim
        beq     @ok
@cw:    cmp     native_entry
        beq     @land
        asl
        adc     #0
        bit     native_channel
        beq     @cw
        lda     native_aim
@ccw:   cmp     native_entry
        beq     @land
        lsr
        bcc     :+
        ora     #128
:       bit     native_channel
        beq     @ccw
        lda     verb
        cmp     #V_SWIM
        beq     @ok
@water: lda     #<m_water
        ldx     #>m_water
        bne     @refuse
@land:  lda     verb
        cmp     #V_SWIM
        bne     @ok
        lda     #<m_no_water
        ldx     #>m_no_water
        bne     @refuse
@blocked:
        lda     #<@turn
        ldx     #>@turn
@refuse:
        jsr     message
        sec
        rts
@turn:  .byte "RIVER BLOCKED. TURN TOWARD A BANK.",0

module_collect:
        lda     #0
        sta     outdoor_minutes
        sta     outdoor_act
        sta     outdoor_result
        lda     noun
        cmp     #N_WATER
        beq     @water
        cmp     #64
        bne     @ordinary
        lda     inbuf
        cmp     #'R'            ; REFILL CANTEEN
        beq     @fill
        cmp     #'F'
        bne     @ordinary
        lda     inbuf+2
        cmp     #'L'            ; FILL, not FIND
        beq     @fill
@ordinary:
        clc
        rts
@water: ldx     #N_WATER
        lda     MAP+37
        bne     @fill
        jsr     at_ground
        bcc     @fill
        lda     it_gnd_lo+N_WATER
        ora     it_gnd_hi+N_WATER
        bne     @ordinary       ; salvage supplies through the existing item rules
@fill:  lda     #1
        sta     outdoor_result
        lda     MAP+37
        bne     @context
        lda     input_argument
        jne     @done
@context:
        lda     tree_in
        ora     shelter_inside
        jne     @done
        jsr     load_totals
        jsr     outdoor_water_here
        jcc     @done
        lda     #2
        sta     outdoor_result
        lda     it_place+64
        jeq     @done
        cmp     #5
        jeq     @done
        cmp     #255
        jeq     @done
        lda     #3
        sta     outdoor_result
        lda     it_pack_hi+N_WATER
        jne     @done
        lda     it_pack_lo+N_WATER
        cmp     #64
        jcs     @done
        lda     MAP+37
        beq     @snapshot
        lda     #<m_ounces
        ldx     #>m_ounces
        jsr     water_quantity
        jcs     @done
@snapshot:
        lda     it_pack_lo+N_WATER
        sta     out_old_water
        lda     it_place+N_WATER
        sta     out_old_place
        lda     it_oz_lo+N_WATER
        sta     out_old_total
        lda     it_oz_hi+N_WATER
        sta     out_old_total+1
        sec
        lda     #64
        sbc     it_pack_lo+N_WATER
        sta     out_added
        lda     MAP+37
        beq     @apply
        lda     msgnum+1
        bne     @apply
        lda     msgnum
        cmp     out_added
        bcs     @apply
        sta     out_added
@apply:
        clc
        lda     out_old_water
        adc     out_added
        sta     it_pack_lo+N_WATER
        clc
        lda     it_oz_lo+N_WATER
        adc     out_added
        sta     it_oz_lo+N_WATER
        lda     it_oz_hi+N_WATER
        adc     #0
        sta     it_oz_hi+N_WATER
        jcs     @rollback       ; keep the 16-bit total atomic too
        lda     #2
        sta     it_place+N_WATER
        lda     it_gnd_lo+N_WATER
        ora     it_gnd_hi+N_WATER
        beq     :+
        lda     #4
        sta     it_place+N_WATER
:       jsr     load_totals     ; SIM lives at $2000, so this module survives
        lda     load_bad
        bne     @rollback
        ldx     #6
@capacity:
        lda     load_limits+1,x
        cmp     load_used+1,x
        bcc     @rollback
        bne     @next
        lda     load_limits,x
        cmp     load_used,x
        bcc     @rollback
@next:  dex
        dex
        bpl     @capacity
        lda     #1
        sta     water_untreated
        lda     MAP+37
        bne     @native_source
        lda     #10
        sta     outdoor_minutes
        bne     @success
@native_source:
        ; T0F/S00 replenishes the accessible river source to 160 ounces,
        ; then transfers the requested amount without advancing time.
        sec
        lda     #160
        sbc     out_added
        sta     it_gnd_lo+N_WATER
        clc
        lda     #160
        adc     out_old_water
        sta     it_oz_lo+N_WATER
        lda     #0
        sta     it_gnd_hi+N_WATER
        sta     it_oz_hi+N_WATER
        lda     #4
        sta     it_place+N_WATER
        lda     px+1
        sta     it_x+N_WATER
        lda     py+1
        sta     it_y+N_WATER
        lda     #1
        sta     water_ground_untreated
        lda     #18             ; Sierra GET WATER is instant and can be partial
        bne     @report
@success:
        lda     #4
@report:
        sta     outdoor_result
        bne     @done
@rollback:
        lda     out_old_water
        sta     it_pack_lo+N_WATER
        lda     out_old_place
        sta     it_place+N_WATER
        lda     out_old_total
        sta     it_oz_lo+N_WATER
        lda     out_old_total+1
        sta     it_oz_hi+N_WATER
        jsr     load_totals
        lda     #5
        sta     outdoor_result
@done:  sec
        rts

; Current cell or any adjacent bank cell; never reads beyond the map.
outdoor_water_here:
        lda     MAP+37
        beq     @legacy
        jsr     water_native_here
        asl     a
        rts
@legacy:
        lda     py+1
        sec
        sbc     #1
        sta     out_y
        lda     #3
        sta     out_rows
@row:   lda     px+1
        sec
        sbc     #1
        sta     out_x
        lda     #3
        sta     out_cols
@cell:  ldx     out_y
        cpx     #GH
        bcs     @next
        ldy     out_x
        cpy     #GW
        bcs     @next
        jsr     cell_at
        bmi     @yes
@next:  inc     out_x
        dec     out_cols
        bne     @cell
        inc     out_y
        dec     out_rows
        bne     @row
        clc
        rts
@yes:   sec
        rts

out_old_water: .byte 0
out_old_place: .byte 0
out_old_total: .word 0
out_added: .byte 0
out_x: .byte 0
out_y: .byte 0
out_rows: .byte 0
out_cols: .byte 0

; One canteen at a time on the generated map. Do the entire preflight before
; consuming anything. Spend may replace the WATER overlay, so return through
; resident code. Only the canteen is treated, never a separate ground pile.
.segment "GCODE"
do_camp_task:
        lda     #4
        jsr     overlay_load
        jmp     module_camp_task
camp_spend:
        lda     #10
task_minutes:
        ldx     #0
        jsr     spend
        ; Successful tasks occupy at most two lines. Keep their result
        ; readable when the health update also issues a warning.
        lda     fauna_alert
        bmi     @reaction
        bne     @animal
        lda     weak_health
        beq     @done
        lda     #<m_weak
        ldx     #>m_weak
        bne     @append
@animal:
        lda     #<m_fauna_stop
        ldx     #>m_fauna_stop
@append:
        sta     gp2
        stx     gp2+1
        lda     #23
        jsr     vtab
        lda     #2
        sta     CH
        jmp     message_string
@reaction:
        jmp     outdoor_report
@done:  rts

.segment "WATER"
module_camp_task:
        lda     MAP+37
        beq     :+
        lda     #<m_notyet
        ldx     #>m_notyet
        jmp     message
:       lda     verb
        cmp     #V_BOIL
        jne     pitch_tent
        lda     noun
        cmp     #N_WATER
        beq     :+
        lda     #<boil_what
        ldx     #>boil_what
        jmp     message
:       lda     tree_in
        ora     shelter_inside
        bne     @land
        ldx     py+1
        ldy     px+1
        jsr     cell_at
        bmi     @land
        lda     it_place+64
        beq     @empty
        cmp     #5
        bcs     @empty
        lda     it_place+N_WATER
        cmp     #5
        bcs     @empty
        lda     it_pack_lo+N_WATER
        ora     it_pack_hi+N_WATER
        beq     @empty
        lda     water_untreated
        beq     @clean
        ldx     #73             ; cooking utensils
        jsr     have
        bcc     @gear
        ldx     #38             ; matches
        jsr     have
        bcc     @gear
        lda     it_pack_lo+38
        beq     @gear
        ldx     #40             ; one ounce of fuel per use
        jsr     have
        bcc     @gear
        lda     it_pack_lo+40
        beq     @gear
        lda     it_oz_lo+40
        beq     @gear
        dec     it_pack_lo+38
        dec     it_pack_lo+40
        dec     it_oz_lo+40
        lda     #0
        sta     water_untreated
        jsr     load_totals
        lda     #<boil_done
        ldx     #>boil_done
        jsr     message
        jmp     camp_spend
@land:  lda     #<boil_land
        ldx     #>boil_land
        jmp     message
@empty: lda     #<boil_empty
        ldx     #>boil_empty
        jmp     message
@clean: lda     #<boil_clean
        ldx     #>boil_clean
        jmp     message
@gear:  lda     #<boil_gear
        ldx     #>boil_gear
        jmp     message
boil_what:  .byte "TRY BOIL WATER.",0
boil_land:  .byte "BOIL WATER OUTSIDE ON DRY LAND.",0
boil_empty: .byte "CARRY WATER IN THE CANTEEN FIRST.",0
boil_clean: .byte "CANTEEN WATER IS ALREADY CLEAN.",0
boil_gear:  .byte "NEED UTENSILS, MATCHES AND FUEL.",0
boil_done:  .byte "WATER BOILED. 10 MINUTES.|USED 1 MATCH AND 1 OZ OF FUEL.",0

; Keep the tent in its carried slot. It cannot be moved until EXIT TENT
; or EXIT SHELTER, both of which put it away. Never evict an active animal.
pitch_tent:
        lda     shelter_inside
        bne     @inside
        lda     tree_in
        bne     @land
        ldx     py+1
        ldy     px+1
        jsr     cell_at
        bmi     @land
        lda     animal_kind
        bne     @animal
        lda     it_place+9
        beq     @missing
        cmp     #5
        bcs     @missing
        lda     #IN_TENT
        sta     shelter_inside
        lda     #<tent_ready
        ldx     #>tent_ready
        jsr     message
        jmp     camp_spend
@inside:
        lda     #<tent_inside
        ldx     #>tent_inside
        jmp     message
@land:  lda     #<tent_land
        ldx     #>tent_land
        jmp     message
@animal:
        lda     #<tent_animal
        ldx     #>tent_animal
        jmp     message
@missing:
        lda     #<tent_missing
        ldx     #>tent_missing
        jmp     message
tent_ready: .byte "TENT UP. 10 MINUTES.|EXIT TENT TO PACK IT.",0
tent_inside: .byte "ALREADY INSIDE. USE EXIT SHELTER.",0
tent_land: .byte "PITCH YOUR TENT ON DRY GROUND.",0
tent_animal: .byte "DEAL WITH THE ANIMAL FIRST.",0
tent_missing: .byte "CARRY THE TENT FIRST.",0
