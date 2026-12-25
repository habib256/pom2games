; Neowilderness input: no simulation changes until syntax and units pass.
.segment "INPUT"
module_input_command:
        ; Strip surrounding spaces before retrying exact command matches.
        ldx     #0
        jsr     input_spaces
        txa
        beq     :+
        tay
        ldx     #0
@shift: lda     inbuf,y
        sta     inbuf,x
        beq     @shifted
        iny
        inx
        bne     @shift
@shifted:
        stx     linelen
:
        ldx     linelen
@trailing:
        beq     @trimmed
        lda     inbuf-1,x
        cmp     #' '
        bne     @trimmed
        dex
        jmp     @trailing
@trimmed:
        stx     linelen
        lda     #0
        sta     inbuf,x
        ldx     #0
@quit:  lda     inbuf,x
        cmp     input_quit_word,x
        bne     @number
        inx
        cpx     #4
        bcc     @quit
        lda     inbuf,x
        beq     input_quit
@number:
        ldx     #0
@scan:  lda     inbuf,x
        beq     @ordinary
        cmp     #'0'
        bcc     @next
        cmp     #'9'+1
        bcc     @found
@next:  inx
        bne     @scan
@found: cpx     #0
        beq     input_bad_command
        lda     inbuf-1,x
        cmp     #' '
        bne     input_bad_command
        stx     input_start
        lda     inbuf
        cmp     #'L'
        jeq     input_azimuth
        jsr     input_allowed
        bcs     input_bad_command
        ldx     input_start
        jsr     input_parse
        bcs     input_bad_command
        ldx     input_start
@trim:  dex
        lda     inbuf,x
        cmp     #' '
        beq     @trim
        inx
        stx     linelen
        lda     #0
        sta     inbuf,x
        inc     input_argument
@ordinary:
        jmp     input_rest_command
input_ordinary:
        clc
        rts
input_bad_command:
        jsr     input_bad
        sec
        rts

input_quit:
        lda     #0
        sta     shown
        lda     #<input_quit_message
        ldx     #>input_quit_message
        jsr     message
        jsr     prompt
        jsr     wait_key
        jsr     kbd_upcase
        cmp     #'Y'
        jne     input_cancel
        jmp     quit

; Exact, unqualified rest verbs can dispatch while INPUT is already present.
; Drop module_input_command's return address before entering resident code:
; SLEEP loads SIM/MEDICAL, which replace this overlay before it returns.
input_rest_command:
        ldx     #0
@entry: stx     input_pos
        lda     input_rest_words,x
        beq     input_ordinary
        sta     g2
        ldy     #0
@word:  inx
        lda     input_rest_words,x
        cmp     inbuf,y
        bne     @next
        iny
        cpy     g2
        bcc     @word
        lda     inbuf,y
        bne     @next
        lda     input_rest_words+1,x
        sta     verb
        lda     #0
        sta     qual
        sta     noun
        sta     nounbuf
        sta     parser_badverb
        lda     #1
        sta     found
        pla
        pla
        jmp     do_rest
@next:  lda     input_pos
        clc
        adc     g2
        adc     #2
        tax
        bne     @entry

input_rest_words:
        .byte 4,"REST",V_REST,5,"SLEEP",V_REST,4,"CAMP",V_CAMP
        .byte 8,"EXERCISE",V_EXER,4,"WAIT",V_WAIT,5,"PAUSE",V_WAIT,0

; Only supported numeric verbs may take an inline argument.
input_allowed:
        lda     #<input_verbs
        sta     gp2
        lda     #>input_verbs
        sta     gp2+1
@entry: ldy     #0
        lda     (gp2),y
        beq     @bad
        sta     g2
        ldx     #0
@word:  iny
        lda     (gp2),y
        cmp     inbuf,x
        bne     @next
        inx
        cpx     g2
        bcc     @word
        lda     inbuf,x
        cmp     #' '
        beq     @good
@next:  lda     gp2
        sec
        adc     g2
        sta     gp2
        bcc     @entry
        inc     gp2+1
        bne     @entry
@bad:  sec
        rts
@good: clc
        rts

module_number:
        lda     #0
        sta     shown
        lda     input_mode
        cmp     #2
        bne     :+
        jsr     input_stock
:       lda     input_argument
        bne     input_validate
input_read:
        jsr     prompt
        lda     #0
        sta     linelen
input_number_idle:
        jsr     wait_key
        jsr     kbd_upcase
        cmp     #KC_ESC
        jeq     input_cancel
        cmp     #KC_RET
        beq     @done
        cmp     #KC_LEFT
        beq     @erase
        cmp     #' '
        bcc     input_number_idle
        cmp     #'Z'+1
        bcs     input_number_idle
        ldx     linelen
        cpx     #MAXLINE
        bcs     input_number_idle
        sta     inbuf,x
        inc     linelen
        ora     #$80
        jsr     COUT
        jmp     input_number_idle
@erase: lda     linelen
        beq     input_number_idle
        dec     linelen
        dec     CH
        lda     #' '|$80
        jsr     COUT
        dec     CH
        jmp     input_number_idle
@done:  ldx     linelen
        lda     #0
        sta     inbuf,x
        ldx     #0
        jsr     input_spaces
        lda     inbuf,x
        beq     input_cancel
        jsr     input_parse
        bcc     input_validate
        jsr     input_bad_number
        jmp     input_read

input_validate:
        lda     input_value
        ora     input_value+1
        bne     @unit
        lda     input_mode
        cmp     #1             ; zero duration or quantity cancels the action
        beq     input_cancel
        cmp     #2
        beq     input_cancel
@unit:  lda     input_mode
        cmp     #1
        beq     @duration
        lda     input_unit
        beq     @byte
        cmp     #3
        bne     input_invalid
        lda     input_mode
        cmp     #2
        bne     input_invalid
@byte:  lda     input_mode
        cmp     #3             ; azimuth caller validates the complete 0..359 range
        beq     @accept
        lda     input_value+1
        bne     input_invalid
        beq     @accept
@duration:
        lda     input_unit
        cmp     #3
        beq     input_invalid
        cmp     #2
        beq     @minutes
        lda     #1
        sta     input_unit
        bne     @byte
@minutes:
        lda     input_value
        cmp     #<(15300+1)
        lda     input_value+1
        sbc     #>(15300+1)
        bcs     input_invalid
@accept:
        lda     input_value
        sta     msgnum
        lda     input_value+1
        sta     msgnum+1
        lda     #0
        sta     shown
        clc
        rts
input_invalid:
        jsr     input_bad_number
        lda     input_argument
        jeq     input_read
        sec
        rts
input_cancel:
        lda     #0
        sta     shown
        sta     msgnum
        sta     msgnum+1
        lda     #<input_cancelled
        ldx     #>input_cancelled
        jsr     message
        sec
        rts
input_bad:
        lda     #0
        sta     shown
        lda     #<input_invalid_message
        ldx     #>input_invalid_message
        jmp     message

input_spaces:
        lda     inbuf,x
        cmp     #' '
        bne     @done
        inx
        bne     input_spaces
@done:  rts

; Accessible ounces only: carried stock and the ground pile on this cell.
input_stock:
        ldx     noun
        lda     it_place,x
        cmp     #5
        bne     @packed
        lda     #0
        sta     stock_available
        sta     stock_available+1
        beq     @ground
@packed:
        lda     it_pack_lo,x
        sta     stock_available
        lda     it_pack_hi,x
        sta     stock_available+1
@ground:
        jsr     at_ground
        bcc     @show
        clc
        lda     stock_available
        adc     it_gnd_lo,x
        sta     stock_available
        lda     stock_available+1
        adc     it_gnd_hi,x
        sta     stock_available+1
        bcc     @show
        lda     #$FF
        sta     stock_available
        sta     stock_available+1
@show:  lda     #<input_stock_prompt
        ldx     #>input_stock_prompt
        jmp     message

; Unsigned 16-bit number followed by H, MIN or OZ, with complete consumption.
input_parse:
        lda     #0
        sta     input_value
        sta     input_value+1
        sta     input_unit
        stx     input_pos
        jsr     input_spaces
        stx     input_digits
@digit: lda     inbuf,x
        cmp     #'0'
        bcc     @unit
        cmp     #'9'+1
        bcs     @unit
        and     #15
        sta     input_digit
        lda     input_value
        cmp     #<6553
        lda     input_value+1
        sbc     #>6553
        bcc     @multiply
        jne     @bad
        lda     input_value
        cmp     #<6553
        jne     @bad
        lda     input_digit
        cmp     #6
        jcs     @bad
@multiply:
        asl     input_value
        rol     input_value+1
        lda     input_value
        sta     g1
        lda     input_value+1
        sta     g2
        asl     input_value
        rol     input_value+1
        asl     input_value
        rol     input_value+1
        clc
        lda     input_value
        adc     g1
        sta     input_value
        lda     input_value+1
        adc     g2
        sta     input_value+1
        clc
        lda     input_value
        adc     input_digit
        sta     input_value
        bcc     :+
        inc     input_value+1
:       inx
        bne     @digit
@unit:  cpx     input_digits
        beq     @bad
        jsr     input_spaces
        lda     inbuf,x
        beq     @good
        cmp     #'H'
        bne     @min
        lda     #1
        sta     input_unit
        inx
        bne     @tail
@min:   cmp     #'M'
        bne     @oz
        inx
        lda     inbuf,x
        cmp     #'I'
        bne     @bad
        inx
        lda     inbuf,x
        cmp     #'N'
        bne     @bad
        lda     #2
        bne     @set
@oz:    cmp     #'O'
        bne     @bad
        inx
        lda     inbuf,x
        cmp     #'Z'
        bne     @bad
        lda     #3
@set:   sta     input_unit
        inx
@tail:  jsr     input_spaces
        lda     inbuf,x
        bne     @bad
@good:  clc
        rts
@bad:   sec
        rts

input_quit_word: .byte "QUIT"
input_start: .byte 0
input_pos: .byte 0
input_digits: .byte 0
input_digit: .byte 0
input_verbs:
        .byte 4,"WALK",2,"GO",3,"RUN",4,"MOVE",5,"CRAWL",4,"SWIM"
        .byte 4,"REST",5,"SLEEP",4,"CAMP",8,"EXERCISE",4,"WAIT",5,"PAUSE"
        .byte 3,"EAT",5,"DRINK",6,"NATURE",0
input_cancelled: .byte "ACTION CANCELLED.",0
input_invalid_message: .byte "INVALID VALUE OR UNIT.|HOURS 1-255, MINUTES 1-15300,|OUNCES 1-255. ESC CANCELS.",0
input_quit_message: .byte "QUIT? UNSAVED PROGRESS WILL BE LOST.|Y: QUIT   N/RETURN/ESC: CANCEL",0
input_stock_prompt: .byte "ACCESSIBLE: $ OZ.|HOW MANY OZ? ESC CANCELS.",0
.segment "CODE"

.segment "INPUT"
; LOOK AZ accepts the same degree value either here or at the prompt.
; Match both whole words. A qualifier before the first digit must not be
; discarded, even when the number itself would be a valid course.
input_azimuth:
        ldx     #0
@look:  lda     inbuf,x
        cmp     look_word,x
        jne     input_bad_command
        inx
        cpx     #5
        bcc     @look
        jsr     input_spaces
        cmp     #'A'
        jne     input_bad_command
        inx
        lda     inbuf,x
        cmp     #'Z'
        jne     input_bad_command
        inx
        jsr     input_spaces
        cpx     input_start     ; the digit scanner already required a space
        bne     @retry
        jsr     input_parse
        bcs     @retry
        lda     input_unit
        bne     @retry
        sta     qual
        sta     parser_badverb
        sta     nounbuf
        lda     #V_LOOK
        sta     verb
        lda     #155            ; AZ
        sta     noun
        lda     #1
        sta     input_argument
        sta     found
        ; The compass and redraw can replace INPUT. Return to the resident
        ; caller of general_command, as for inline REST.
        pla
        pla
        jmp     module_look_az
@retry: lda     #<look_az_retry
        ldx     #>look_az_retry
        jsr     message
        sec
        rts
look_word: .byte "LOOK "

module_look_az:
        lda     it_place+N_COMPASS
        cmp     #3
        beq     :+
        lda     #<look_az_compass
        ldx     #>look_az_compass
        jmp     message
:       lda     input_argument
        bne     @validate
        lda     #<look_az_prompt
        ldx     #>look_az_prompt
        jsr     message
@validate:
        lda     #3
        sta     input_mode
        jsr     module_number
        jcs     show_view
        lda     msgnum+1
        cmp     #1
        bcc     @valid
        bne     @invalid
        lda     msgnum
        cmp     #104
        bcc     @valid
@invalid:
        lda     #<look_az_range
        ldx     #>look_az_range
        jmp     message
@valid:
        ; The question would otherwise survive the redraw and look like
        ; a second prompt. The compass can introduce a small bearing error.
        lda     #<look_az_target
        ldx     #>look_az_target
        jsr     message
        lda     MAP+37
        jne     native_azimuth
        ; Preserve the course of existing generated journeys and saves.
        lda     msgnum+1
        ldy     msgnum
        jsr     GIVAYF
        fop     FMULT, f_deg_heading
        fop     FADD, f_half
        jsr     AYINT
        lda     $A1
        sta     heading
        lda     $A0
        sta     heading+1
        jmp     tree_look_aim
look_az_compass: .byte "USE COMPASS FIRST, THEN LOOK AZ.",0
input_bad_number:
        lda     input_mode
        cmp     #3
        jne     input_bad
        lda     #<look_az_retry
        ldx     #>look_az_retry
        jmp     message
look_az_range: .byte "OUT OF RANGE. TYPE LOOK AZ TO RETRY.|USE A NUMBER FROM 0 TO 359.",0
look_az_retry: .byte "ENTER 0 TO 359 WITHOUT UNITS.|ESC CANCELS.",0
look_az_target: .byte "AIMING FOR # DEG MAGNETIC.|CHECK MAP FOR ACTUAL HEADING.",0
look_az_prompt: .byte "DEGREES FROM MAGNETIC NORTH (0-359)?",0
