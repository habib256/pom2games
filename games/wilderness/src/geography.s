; Optional full-resolution geography banks. Seven rows per overlay leave
; space for the lookup at $5EE4. Height/water and woodland remain separate.
; The original Sierra data is used only on local comparison disks.
.segment "GEOGRAPHY"
        .res 7*(224+28)
module_geography_cell:
        lda     geo_rows_lo,x
        sta     gp2
        lda     geo_rows_hi,x
        sta     gp2+1
        lda     (gp2),y
        bpl     :+
        pha
        and     #64
        sta     geo_water_kind
        pla
        and     #$BF
:
        pha
        tya
        lsr
        lsr
        lsr
        clc
        adc     geo_woods_rows,x
        tax
        tya
        and     #7
        tay
        lda     forest_masks,y
        and     $5E20,x
        sta     geo_wooded
        pla
        rts
geo_rows_lo:
        .repeat 7,I
        .byte <($5800+224*I)
        .endrepeat
geo_rows_hi:
        .repeat 7,I
        .byte >($5800+224*I)
        .endrepeat
geo_woods_rows: .byte 0,28,56,84,112,140,168

; The native resource scan distinguishes river, lake and forest. A woodland
; span in TOPO can overlap a channel. Keep the raw tree bit for the view.
geo_habitat:
        lda     #0
        sta     native_channel
        lda     fauna_env+2
        cmp     #40
        bne     @land
        lda     geo_water_kind
        bne     @done           ; lake
        lda     act
        cmp     #1
        bne     @river
        lda     verb
        cmp     #V_SWIM
        beq     @river
        jsr     geo_direction
        lda     geo_bits,x      ; opposite the step that led to the river
        sta     native_entry
@river:
        ldx     #30             ; river
        bne     @save
@land:  lda     geo_wooded
        beq     @done
        ldx     #20
        lda     fauna_env+3
        cmp     #110
        bcc     @save
        ldx     #30
@save:  stx     fauna_env+2
@done:  rts

; The 3x3 slope scan also detects the open strip next to a river.
; Keep A for the height difference. No additional geography reads.
geo_bank_edge:
        ldx     geo_water_kind
        bne     @done
        pha
        lda     fauna_rows      ; counts down from SW to NE
        asl
        adc     fauna_rows
        adc     fauna_cols
        tax
        lda     geo_bits-4,x
        ora     native_channel
        sta     native_channel
        pla
        ldx     fauna_env+2
        cpx     #20
        bne     @done
        ldx     #10
        stx     fauna_env+2
@done:  rts

; Compass bits from N clockwise. X = 0 for a SW step, 8 for NE.
geo_bits: .byte 2,1,128,4,0,64,8,16,32
geo_direction:
        lda     wdy
        asl
        lda     wdy+1
        rol
        clc
        adc     #1
        sta     g0
        asl
        adc     g0
        sta     g0
        lda     wdx
        asl
        lda     wdx+1
        rol
        sec
        adc     g0
        tax
        rts
geo_probe:
        sta     native_probe
        jsr     geo_direction   ; A = X, index in the 3x3 neighbourhood
        eor     #255
        clc
        adc     #9              ; 8 - index, forward instead of reverse
        tax
        lda     geo_bits,x
        sta     native_aim
        lda     #4
        jmp     overlay_load    ; return to resident code with WATER loaded
geo_dry:
        lda     #<m_no_water
        ldx     #>m_no_water
        jmp     message

; The last neighbour lookup leaves a native bank resident. Use the final
; habitat here, including the open strip, before the resource scan.
geo_transition:
        ldx     native_previous
        lda     fauna_env+2
        sta     native_previous
        cmp     #10
        beq     @open
        cmp     #20
        bne     @done
        cpx     #10
        beq     @change
        rts
@open:  cpx     #20
        bne     @done
@change:
        lda     act
        cmp     #1
        bne     @done
        lda     fauna_alert
        bne     @done
        lda     #HABITAT_STOP
        sta     fauna_alert
@done:  rts
HABITAT_STOP = 14
        ; The four-byte DOS header shares the eighth sector. A two-byte
        ; spill would allocate 24 additional sectors on the comparison disk.
        .assert * <= $5FFC, lderror, "native geography exceeds eight sectors"
.segment "GDATA"
native_previous: .byte 0
geo_wooded: .byte 0
geo_water_kind: .byte 0         ; 0 = river, 64 = lake (only defined in water)
.segment "GCODE"
; X = original row, Y = original column. Only resident/SIM callers may use
; this entry: it replaces the $5800 overlay. Legacy maps retain their grid.
cell_native:
        lda     MAP+37
        bne     @native
        tya
        lsr
        tay
        txa
        lsr
        tax
        jmp     cell_at
@native:
        tya
        pha
        txa
        ldy     #FIRST_GEO
@bank:  cmp     #7
        bcc     @load
        sec
        sbc     #7
        iny
        bne     @bank
@load:  pha
        tya
        jsr     overlay_load
        pla
        tax
        pla
        tay
        jmp     module_geography_cell
.segment "ENVIRON"
native_here:
        lda     px
        asl
        lda     px+1
        rol
        tay
        lda     py
        asl
        lda     py+1
        rol
        tax
        jmp     cell_native

.segment "GCODE"
native_next:
        lda     nx
        asl
        lda     nx+1
        rol
        tay
        lda     ny
        asl
        lda     ny+1
        rol
        tax
        jmp     cell_native
