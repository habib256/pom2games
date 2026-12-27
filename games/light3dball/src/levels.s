; GPL-3.0. Packed 128-unit obstacle grid, independent of drawing/ball state.
.export _load_level, _opening
.import _level_maps, _level_counts, _level_length, _level_slots, _door_phase
.export _aperture_l, _aperture_t, _aperture_r, _aperture_b
.export _bonus_x, _bonus_y, _panel_hit, _bonus_hit, _clearance
.import _aperture_moving, _plane, _bonus_taken, _ball_x, _paddle_x
.zeropage
level_ptr: .res 2
level_code: .res 1
axis_lo: .res 1
axis_hi: .res 1
axis_margin: .res 1
.bss
; Order matters: index 0 = X limits, 1 = Y limits, from _aperture_l and _r.
_aperture_l: .res 1
_aperture_t: .res 1
_aperture_r: .res 1
_aperture_b: .res 1
_bonus_x: .res 1                ; 0 = no bonus in this cell
_bonus_y: .res 1
.code
_load_level:
    tax
    lda _level_counts,x
    sta _level_slots
    lsr a
    sta _level_length+1
    lda #0
    sta _level_length
    lda level_offsets,x
    clc
    adc #<_level_maps
    sta level_ptr
    lda #>_level_maps
    adc #0
    sta level_ptr+1
    rts
level_offsets: .byte 0,24,48,72,96
opening_widths: .byte 48,40,44,36

; fastcall A=slot (0..23). plane=(slot+1)*128. Empty cells open the whole
; section. Codes: bit 7 moving; bit 6 far side (fixed) / vertical (moving);
; bits 5-4 width index; low nibble = phase (moving), 1 = side panel,
; 3 = floor/ceiling panel, 4 = bonus with bits 4/5 choosing its corner.
_opening:
    tay
    lda (level_ptr),y
    sta level_code
    iny
    tya
    lsr a
    sta _plane+1
    lda #0
    tay                         ; Y = axis of the opening, X by default
    ror a
    sta _plane
    lda #0
    sta _aperture_l
    sta _aperture_t
    sta _aperture_moving
    sta _bonus_x
    lda #127
    sta _aperture_r
    sta _aperture_b
    lda level_code
    beq @done
    lsr a
    lsr a
    lsr a
    lsr a
    and #3
    tax
    lda level_code
    bmi @moving
    and #4
    bne @bonus
    lda level_code
    and #2
    beq @fixed
    iny
@fixed:
    lda level_code
    and #64
    bne @far
    lda opening_widths,x
    sta _aperture_r,y
    rts
@far:
    lda #128
    sec
    sbc opening_widths,x
    sta _aperture_l,y
@done:
    rts
@bonus:
    lda _bonus_taken
    bne @done
    lda bonus_xs,x
    sta _bonus_x
    lda bonus_ys,x
    sta _bonus_y
    rts
@moving:
    and #64
    beq @phase
    iny
@phase:
    lda #1
    sta _aperture_moving
    lda level_code
    and #15
    asl a
    clc
    adc _door_phase
    and #31
    cmp #16
    bcc @position
    eor #31
@position:
    asl a
    asl a
    clc
    adc #8
    sta _aperture_l,y
    clc
    adc opening_widths,x
    sta _aperture_r,y
    rts
bonus_xs: .byte 40,88,40,88
bonus_ys: .byte 40,40,88,88

; Ball coordinate on axis Y (0 = X, 1 = Y): A = axis_hi = integer part,
; axis_lo = fraction * 16. The game declares ball_x and ball_y in a row.
ball_axis:
    tya
    asl a
    tax
    lda _ball_x,x
    sta axis_lo
    lda _ball_x+1,x
    .repeat 4
    asl axis_lo
    rol a
    .endrepeat
    sta axis_hi
    rts

; A = 1 when the ball (radius 2) touches the panel around the opening:
; exactly ball < (low+2)*16 or ball > (high-2)*16 on either axis.
_panel_hit:
    ldy #1
@axis:
    jsr ball_axis
    sec
    sbc _aperture_l,y
    bcc axis_yes
    cmp #2
    bcc axis_yes
    lda axis_lo
    cmp #1                      ; carry = there is a fraction
    lda axis_hi
    adc #2
    cmp _aperture_r,y
    beq @inside
    bcs axis_yes
@inside:
    dey
    bpl @axis
axis_no:
    lda #0
    tax
    rts
axis_yes:
    lda #1
    ldx #0
    rts

; A = 1 when the ball crosses the bonus square, 11 units around its centre.
_bonus_hit:
    ldy #1
@axis:
    jsr ball_axis
    clc
    adc #11
    sec
    sbc _bonus_x,y
    cmp #23
    bcs axis_no
    dey
    bpl @axis
    bmi axis_yes

; fastcall A = margin. 0 = the paddle centre clears the opening by margin,
; else the way out: 1 left, 2 right, 3 up, 4 down. Open sides never block.
_clearance:
    sta axis_margin
    ldy #0
@axis:
    lda _aperture_l,y
    beq @high
    clc
    adc axis_margin
    sta axis_lo
    lda _paddle_x,y
    cmp axis_lo
    bcs @high
    lda #2
    bne @blocked
@high:
    lda _aperture_r,y
    cmp #127
    beq @next
    sec
    sbc axis_margin
    cmp _paddle_x,y
    bcs @next
    lda #1
@blocked:
    cpy #0
    beq @report
    adc #1                      ; Y >= 1 leaves the carry set: +2
@report:
    ldx #0
    rts
@next:
    iny
    cpy #2
    bne @axis
    beq axis_no
