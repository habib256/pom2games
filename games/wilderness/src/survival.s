; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Clock/event accounting from T09/S05, food T12/S00, REST T15/S0B.
; ENV overlay: scratch t1..t3; t4/t5 belong to spend and are preserved.
.segment "ENVIRON"

module_survival_clock:
        ldx     act
        cpx     #ACT_TRAVEL_TAIL
        beq     @age
        lda     #0
        sta     fauna_alert
        cpx     #1
        beq     @travel
        ; Generated maps credit only time actually spent resting. A wildlife
        ; interruption can end the action at any of these clock boundaries.
        lda     MAP+37
        bne     @age
        lda     verb
        cmp     #V_REST
        beq     @rest
        cmp     #V_CAMP
        beq     @rest
        cmp     #V_EXER
        bne     @age
@rest:  fld     s_step
        jsr     rest_credit
        fld     s_elap
        fst     s_last+10
@age:
        jsr     fauna_age       ; travel ages animals in module_fauna instead
        jmp     @clock
@travel:
        inc     journey_steps
        bne     :+
        inc     journey_steps+1
:       inc     journey_halfcells
        bne     :+
        inc     journey_halfcells+1
:
@clock:
        clc
        lda     health_minutes
        adc     scene_minutes
        sta     health_minutes
        bcc     :+
        inc     health_minutes+1
:       lda     #0
        sta     health_due
        lda     health_minutes+1
        bne     @update
        lda     health_minutes
        cmp     health_period
        bcs     @update
        rts
@update:
        inc     health_due
        lda     health_minutes+1
        ldy     health_minutes
        jsr     GIVAYF
        fop     FMULT, f_inv60
        fst     t1              ; original $FB: accumulated interval, not dt
        lda     #0
        sta     g0
@counter:
        ldx     g0
        lda     sv_last_lo,x
        ldy     sv_last_hi,x
        jsr     MOVFM
        fop     FSUB, s_elap
        fop     FCOMP, f_half
        cmp     #$FF
        bne     :+
        fld     f_half
:       ldx     g0
        lda     sv_since_lo,x
        pha
        lda     sv_since_hi,x
        tay
        pla
        tax
        jsr     MOVMF
        ldx     g0
        lda     cdef_lo,x
        ldy     cdef_hi,x
        jsr     MOVFM
        fop     FADD, t1
        ldx     g0
        lda     cdef_lo,x
        pha
        lda     cdef_hi,x
        tay
        pla
        tax
        jsr     MOVMF
        inc     g0
        lda     g0
        cmp     #3
        bcc     @counter
        rts

module_rest_prepare:
        lda     #1
        sta     resource_retention_due
        lda     #30
        sta     health_period
        lda     MAP+37          ; keep the reference game's advance credit
        beq     @done
        lda     verb
        cmp     #V_WAIT
        beq     @done
        lda     minutes+1
        ldy     minutes
        jsr     GIVAYF
        fst     t1
        jsr     rest_credit
        fld     t1
        fop     FMULT, sv_0_017
        jsr     AYINT
        lda     $A0
        ldy     $A1
        jsr     GIVAYF
        fop     FADD, s_elap
        fst     s_last+10
        fld     f_half
        fst     s_rest
@done:  jmp     module_fauna_cap

.segment "GCODE"
rest_credit:
        fop     FMULT, sv_0_05
        fop     FSUB, s_defr
        fst     s_defr
        rts

.segment "ENVIRON"
.segment "RATIONS"
; Optional Sierra disk only. The builder fills the first 15 words of
; WILDINP from the local first journey. Generated maps never consult them.
RATION_FIRST = 23
ration_life: .res 2*(38-RATION_FIRST), $FF
.assert ration_life = $5800, lderror, "ration data must start WILDINP"
.segment "GDATA"
native_food_age: .word 0
.segment "INPUT"
; Called after removing the stock. Carry set means spend the meal time
; without crediting its energy, water or time since eating.
module_food_check:
        lda     #1
        sta     resource_retention_due
        lda     MAP+37
        beq     @safe
        lda     noun
        asl
        tax
        lda     native_food_age
        cmp     ration_life-2*RATION_FIRST,x
        lda     native_food_age+1
        sbc     ration_life+1-2*RATION_FIRST,x
        bcc     @safe
        jsr     weather_random
        fop     FCOMP, f_half
        cmp     #1
        bne     @safe
        lda     injury_prevented+10
        bne     @safe
        lda     #1
        sta     injury_active+10
        lda     #0
        sta     injury_treated+10
        jsr     meal_timestamp
        fst     injury_since+5*10
        lda     #<m_spoiled
        ldx     #>m_spoiled
        jsr     message
        sec
        rts
@safe:  clc
        rts
m_spoiled: .byte "SPOILED FOOD. YOU FEEL SICK.",0

.segment "ENVIRON"
module_meal_prepare:
        ; t1 = kcal eaten, already included in s_eaten; msgnum = oz.
        fld     t1
        fop     FMULT, sv_0_8
        fst     t1
        lda     body_weight+1
        ldy     body_weight
        jsr     GIVAYF
        fop     FDIV, t1        ; original .8 * kcal / weight
        fop     FSUB, s_deff
        fst     s_deff
        ldx     noun
        lda     sv_food_water-23,x
        sta     g0
        jsr     oz_times
        fop     FMULT, sv_0_007
        fop     FMULT, f_oz_hour
        fop     FSUB, s_defw
        fst     s_defw
        jsr     meal_timestamp
        fst     s_last+5
        fld     f_zero          ; m095 raises this to .5 only when counters refresh
        fst     s_eat
        rts
meal_timestamp:
        ldy     msgnum
        lda     #0
        jsr     GIVAYF
        inc     FAC            ; two minutes per ounce
        fop     FMULT, sv_0_017
        fop     FADD, s_elap
        rts

; T0B/S0D converts each condition to an integer percent before multiplying.
; This includes the truncation to 99% for a small positive deficit.
; Transient detail for the loss screen, overwritten on every health tick.
; A restored game cannot be dead, so these rows never belong in the save.
.segment "BSS"
health_keep: .res 3
.segment "ENVIRON"
module_health:
        jsr     injury_health
        fld     s_injury_factor
        fst     t1
        ldx     #0
@condition:
        stx     g0
        lda     #100
        sta     health_keep,x
        lda     cdef_lo,x
        ldy     cdef_hi,x
        jsr     MOVFM
        jsr     clamp0
        ldx     g0
        ldy     cdef_hi,x
        lda     cdef_lo,x
        tax
        jsr     MOVMF
        lda     FAC
        beq     @next          ; nonpositive: clear deficit, no health loss
        fst     t2
        ldx     g0
        lda     ctol_lo,x
        ldy     ctol_hi,x
        jsr     MOVFM
        fop     FDIV, t2
        fst     t2
        fop     FMULT, t2
        fop     FSUB, f_one
        jsr     clamp0
        jsr     $EA39          ; native multiplies by 10 twice, then INT
        jsr     $EA39
        jsr     AYINT
        ldx     g0
        lda     $A1
        sta     health_keep,x
        tay
        lda     #0
        jsr     GIVAYF
        fst     t2
        fld     f_100
        fop     FDIV, t2
        fop     FMULT, t1
        fst     t1
@next:  ldx     g0
        inx
        cpx     #3
        jcc     @condition
        fld     f_hmax
        fop     FMULT, t1
        fop     FMULT, s_therm_factor
        fst     s_health
        fop     FCOMP, f_dead
        cmp     #$FF
        bne     :+
        lda     #1
        sta     dead
:       lda     #0
        sta     health_minutes
        sta     health_minutes+1
        fld     s_metabolic
        lda     thermal_mode
        cmp     #2
        bne     @period
        fst     t2
        lda     body_weight+1
        ldy     body_weight
        jsr     GIVAYF
        fop     FMULT, f_shiver_k
        fop     FADD, t2
@period:
        fop     FDIV, sv_495    ; 300 * base / effective metabolic rate
        jsr     AYINT
        lda     $A0
        bne     @max
        lda     $A1
        cmp     #240
        bcc     :+
@max:   lda     #240
:       cmp     #29
        bcs     :+
        lda     #29
:       ldx     weather_cap+1
        bne     :+
        cmp     weather_cap
        bcc     :+
        lda     weather_cap
:       jsr     module_medical_cap
        sta     health_period
module_fauna_cap:
        ldx     animal_kind     ; no TREE read or restore on an empty trail
        beq     @done
        lda     overlay_current
        pha
        lda     #20
        jsr     overlay_load
        jsr     module_tree_fauna_cap
        pla
        jmp     overlay_load    ; a TRAVEL caller must regain its running window
@done:  rts

; T0A/S0C: hard activity advances the rest deficit on the health tick.
; Backdate the last rest as well so the next clock update keeps the credit.
.segment "WATER"
module_fatigue:
        ; Every ration ages together. Round each health interval once,
        ; so two half-hour checks age a ration by two hours. The pending
        ; time can exceed 255 minutes, but the result fits in one byte.
        lda     health_minutes+1
        ldy     health_minutes
        jsr     GIVAYF
        fop     FMULT, f_inv60
        fop     FADD, f_half
        jsr     AYINT
        clc
        lda     native_food_age
        adc     $A1
        sta     native_food_age
        bcc     @effort
        inc     native_food_age+1
        bne     @effort
        lda     #$FF            ; expired food must never become fresh again
        sta     native_food_age
        sta     native_food_age+1
@effort:
        lda     body_weight+1
        ldy     body_weight
        jsr     GIVAYF
        fop     FMULT, sv_effort
        fop     FCOMP, s_metabolic
        cmp     #$FF
        bne     @done
        fop     FDIV, s_metabolic
        fop     FMULT, sv_fatigue
        fst     t3
        fop     FSUB, s_last+10
        fst     s_last+10
        fld     t3
        fop     FADD, s_rest
        fst     s_rest
        fld     t3
        fop     FADD, s_defr
        fst     s_defr
@done:  ; Sierra stops travel on the health check at 16 hours since
        ; rest. This clock includes effort and differs from the deficit.
        lda     act
        cmp     #1
        bne     @exit
        lda     fauna_alert
        bne     @exit
        lda     s_rest          ; nonnegative Applesoft float, exponent of 16
        cmp     #$85
        bcc     @exit
        lda     #FATIGUE_STOP
        sta     fauna_alert
@exit:  rts
FATIGUE_STOP = 13
sv_effort:  .byte $7C,$23,$D7,$0A,$3E   ; .04
sv_fatigue: .byte $81,$26,$66,$66,$66   ; 1.3

.segment "TREE"
module_tree_fauna_cap:
        ldx     animal_kind
        lda     fauna_alert
        cmp     #1
        bne     @limit
        jsr     tree_animal_message
@limit:
        lda     #60
        sec
        sbc     animal_age
        cmp     health_period
        bcs     @done
        sta     health_period
@done:  rts
tree_animal_message:
        ldy     @offsets-6,x
        ldx     #0
@copy:  lda     @stops,y
        sta     m_fauna_stop,x
        iny
        inx
        cmp     #0
        bne     @copy
        rts
@offsets: .byte 0, @cougar-@stops, @snake-@stops
@stops: .byte "BEAR. SCARE OR IGNORE.",0
@cougar: .byte "COUGAR. SCARE OR IGNORE.",0
@snake: .byte "RATTLESNAKE. MOVE OR IGNORE.",0
@end:
        .assert @cougar-@stops <= m_fauna_end-m_fauna_stop, error
        .assert @snake-@cougar <= m_fauna_end-m_fauna_stop, error
        .assert @end-@snake <= m_fauna_end-m_fauna_stop, error

.segment "ENVIRON"

sv_last_lo: .byte <s_last, <(s_last+5), <(s_last+10)
sv_last_hi: .byte >s_last, >(s_last+5), >(s_last+10)
sv_since_lo: .byte <s_drink, <s_eat, <s_rest
sv_since_hi: .byte >s_drink, >s_eat, >s_rest
.segment "RODATA"
sv_food_water: .byte 5,0,25,0,0,20,0,60,0,20,50,20,80,60,90
.segment "ENVIRON"
sv_0_05: .byte $7C,$4C,$CC,$CC,$CD ; 0.05
sv_0_017 = th_0_017             ; same float, same SIM image
sv_0_8: .byte $80,$4C,$CC,$CC,$CD ; 0.8
sv_0_007: .byte $79,$65,$60,$41,$89 ; 0.007
sv_495: .byte $89,$77,$80,$00,$00 ; 495.0
