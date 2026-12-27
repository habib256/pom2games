; GPL-3.0. Shared wireframe contours, projection, sprite clipping and ray repairs.
.include "apple2.inc"
HGR_PAGES_ORA = 1                ; no RAM left for a second row table
.include "hgr_pages.inc"         ; before the first HGR_HI_SITE
.export _game_sound, _select_page, _hud_rows, _pace_wait
.export _depth_gauge, _reset_gauge
.import _camera_z, _ball_z, _lives, _level_slots
.export _fast_line, _line_x0, _line_y0, _line_x1, _line_y1
.export _frame_mark
.export _erase_scene, _refresh_rays, _scene_rectangle, _rect_cursor
.export _scene_line_count, _scene_clip_left, _scene_clip_right
.export _scene_line, _scene_clip_top, _scene_clip_bottom
.export _ball_clip_top, _ball_clip_bottom
.export _ray_left_top, _ray_left_bottom, _ray_right_top, _ray_right_bottom
.export _ray_row0, _ray_row1
.import _ray_upper_y
.import _bg_offset_lo, _bg_offset_hi, _bg_bytes
.import _hgr_rowlo, _hgr_rowhi, _hgr_base, _hgr_col7, _hgr_mask7
.import hgr_fixed_rowhi, _hgr_draw_page2
.export _project_x, _project_y, _perspective, _clip_ball
.export _ball_clip_left, _ball_clip_right
.import _sx, _sy, _left, _top, _depth, _scale_x, _scale_y
.importzp _hgr_ms_x, _hgr_ms_y, _hgr_ms_spr, _hgr_ms_under
.export _draw_paddle, _restore_paddle, _shadow_draw, _shadow_restore
.import _hgr_phase7, _paddle_rows_data, _paddle_rows_mask
.importzp ptr1, ptr2, ptr3
PAGE2_EOR = $60
hgr_lo = _hgr_rowlo
; Every high-byte read is HGR_LDA_HI_X: the page-free offsets (already linked
; by the masked sprites) ORed with the draw page that select_page patches in.
hgr_hi = hgr_fixed_rowhi
.zeropage
_ray_left_top: .res 1
_ray_left_bottom: .res 1
_ray_right_top: .res 1
_ray_right_bottom: .res 1
_ray_row0: .res 1
_ray_row1: .res 1
ray_clear: .res 1
ray_neighbor: .res 1
ray_count: .res 1
ray_distance: .res 1
repair_ptr: .res 2
repair_src: .res 2
repair_offset: .res 1
ray_value: .res 1
mul_bits: .res 1
_ball_clip_left: .res 1
_ball_clip_right: .res 1
_ball_clip_top: .res 1
_ball_clip_bottom: .res 1
clip_keep: .res 2
clip_col: .res 1
clip_row: .res 1
clip_rows: .res 1
clip_hidden: .res 1
paddle_col: .res 1
paddle_phase: .res 1
paddle_row: .res 1
paddle_rows: .res 1
paddle_index: .res 1
WF_COL_TABLE = _hgr_col7
WF_MASK_TABLE = _hgr_mask7
wf_ptr = repair_ptr
HGR_WIRE_AFTER_HLINE = wire_restore_hline
HGR_WIRE_AFTER_VLINE = restore_vertical_rays
HGR_WIRE_CLIP_Y = 1
.include "hgr_wireframe.asm"
_line_x0 = wf_x0
_line_y0 = wf_y0
_line_x1 = wf_x1
_line_y1 = wf_y1
_scene_clip_left = wf_clip_left
_scene_clip_right = wf_clip_right
_scene_clip_top = wf_clip_top
_scene_clip_bottom = wf_clip_bottom
_scene_line = hgr_wire_line
_scene_line_count = wf_count
_rect_cursor = wf_history
_fast_line = hgr_wire_span
_scene_rectangle = hgr_wire_rect
_erase_scene = hgr_wire_erase
.code
; 49x28 transparent paddle with a black halo. Three row patterns per phase
; replace seven full banks. The 22 middle rows only change byte columns 0, 1,
; 6 and 7, so only those are saved, drawn and restored: 136 bytes under the
; paddle instead of 224, and less than half the time of a masked rectangle.
; Rows 0..2 and 25..27 are full. HGR rows never cross a page: no carry to add.
_draw_paddle:
    lda _hgr_ms_under
    sta paddle_save_full+1
    .repeat 4, I
    sta .ident(.sprintf("paddle_save%d", I))+1
    .endrepeat
    lda _hgr_ms_under+1
    sta paddle_save_full+2
    .repeat 4, I
    sta .ident(.sprintf("paddle_save%d", I))+2
    .endrepeat
    ldx _hgr_ms_x
    ldy _hgr_phase7,x
    lda paddle_phase_offset,y
    sta paddle_phase
    jsr paddle_start
    jsr paddle_full3
    lda #16
    jsr paddle_pattern
    lda #22
    sta paddle_rows
paddle_mid_row:             ; not @ labels: the page site ends their scope
    ldx paddle_row
    lda hgr_lo,x
    clc
    adc paddle_col
    sta ptr1
    HGR_LDA_HI_X
    sta ptr1+1
    ldx paddle_index
    .repeat 4, I
    ldy #.lobyte(I+(I/2)*4)
    lda (ptr1),y
.ident(.sprintf("paddle_save%d", I)):
    sta $FFFF,x
    inx
    and (ptr3),y
    ora (ptr2),y
    sta (ptr1),y
    .endrepeat
    stx paddle_index
    inc paddle_row
    dec paddle_rows
    bne paddle_mid_row
paddle_full3:
    lda #0
    jsr paddle_full
    lda #8
    jsr paddle_full
    lda #0
paddle_full:
    jsr paddle_pattern
    ldx paddle_row
    lda hgr_lo,x
    clc
    adc paddle_col
    sta ptr1
    HGR_LDA_HI_X
    sta ptr1+1
    ldx paddle_index
    ldy #7
paddle_full_byte:
    lda (ptr1),y
paddle_save_full:
    sta $FFFF,x
    inx
    and (ptr3),y
    ora (ptr2),y
    sta (ptr1),y
    dey
    bpl paddle_full_byte
    stx paddle_index
    inc paddle_row
    rts
; ptr2/ptr3 = the data and mask of pattern A = 0 halo, 8 white, 16 sides.
paddle_pattern:
    clc
    adc paddle_phase
    pha
    adc #<_paddle_rows_data
    sta ptr2
    lda #>_paddle_rows_data
    adc #0
    sta ptr2+1
    pla
    clc
    adc #<_paddle_rows_mask
    sta ptr3
    lda #>_paddle_rows_mask
    adc #0
    sta ptr3+1
    rts
paddle_start:
    ldx _hgr_ms_x
    lda _hgr_col7,x
    sta paddle_col
    lda _hgr_ms_y
    sta paddle_row
    lda #0
    sta paddle_index
    rts

; Put back what _draw_paddle saved, in the same order (hgr_ms_x/y/under).
_restore_paddle:
    lda _hgr_ms_under
    sta paddle_load_full+1
    .repeat 4, I
    sta .ident(.sprintf("paddle_load%d", I))+1
    .endrepeat
    lda _hgr_ms_under+1
    sta paddle_load_full+2
    .repeat 4, I
    sta .ident(.sprintf("paddle_load%d", I))+2
    .endrepeat
    jsr paddle_start
    jsr paddle_back3
    lda #22
    sta paddle_rows
paddle_back_row:
    ldx paddle_row
    lda hgr_lo,x
    clc
    adc paddle_col
    sta ptr1
    HGR_LDA_HI_X
    sta ptr1+1
    ldx paddle_index
    .repeat 4, I
    ldy #.lobyte(I+(I/2)*4)
.ident(.sprintf("paddle_load%d", I)):
    lda $FFFF,x
    sta (ptr1),y
    inx
    .endrepeat
    stx paddle_index
    inc paddle_row
    dec paddle_rows
    bne paddle_back_row
paddle_back3:
    lda #3
    sta paddle_rows
paddle_back_full:
    ldx paddle_row
    lda hgr_lo,x
    clc
    adc paddle_col
    sta ptr1
    HGR_LDA_HI_X
    sta ptr1+1
    ldx paddle_index
    ldy #7
paddle_load_full:
    lda $FFFF,x
    sta (ptr1),y
    inx
    dey
    bpl paddle_load_full
    stx paddle_index
    inc paddle_row
    dec paddle_rows
    bne paddle_back_full
    rts

; Ball shadow: one white stroke of at most 8 pixels, so 2 bytes, on the
; corridor floor. A = page 0/1; the stroke is in wf_x0/y0/x1/y1.
_shadow_draw:
    tay
    lda wf_y0
    sta shadow_row,y
    ldx wf_x0
    lda _hgr_col7,x
    sta shadow_col,y
    jsr shadow_address
    lda (ptr1),y
    sta shadow_under,x
    iny
    lda (ptr1),y
    sta shadow_under+2,x
    jmp hgr_wire_span
_shadow_restore:
    tay
    lda shadow_row,y
    beq shadow_none
    jsr shadow_address
    lda #0
    sta shadow_row,x
    lda shadow_under,x
    sta (ptr1),y
    iny
    lda shadow_under+2,x
    sta (ptr1),y
shadow_none:
    rts
; Y = page -> ptr1 = the row, Y = the byte column, X = page.
shadow_address:
    ldx shadow_row,y
    lda hgr_lo,x
    sta ptr1
    HGR_LDA_HI_X
    sta ptr1+1
    tya
    tax
    ldy shadow_col,x
    rts
.segment "RODATA"
paddle_phase_offset: .byte 0,24,48,72,96,120,144
.segment "BSS"
shadow_row: .res 2              ; 0 = no shadow on this page
shadow_col: .res 2
shadow_under: .res 4
.code
; Depth rail: player tick and round ball both sit above the level line.
; Redraw the pair together when either moves, preserving overlapping pixels.
_depth_gauge:
    sta gauge_page
    tax
    lda gauge_player,x
    bne @player
    lda #184
    sta wf_x0
    lda #248
    sta wf_x1
    lda #165
    sta wf_y0
    sta wf_y1
    jsr hgr_wire_span
@player:
    lda _camera_z+1
    ldy _camera_z
    jsr gauge_position
    sta gauge_player_new
@ball:
    lda _lives
    beq @new_ball
    lda _ball_z+1
    ldy _ball_z
    jsr gauge_position
@new_ball:
    sta gauge_new
    ldx gauge_page
    cmp gauge_ball,x
    bne @update
    lda gauge_player_new
    cmp gauge_player,x
    beq @done
@update:
    lda #160
    sta wf_y0
    lda #162
    sta wf_y1
    lda gauge_player,x
    jsr gauge_erase
    ldx gauge_page
    lda gauge_ball,x
    beq @draw_player
    jsr gauge_ball_erase
@draw_player:
    lda #160
    sta wf_y0
    lda #162
    sta wf_y1
    lda gauge_player_new
    ldx gauge_page
    sta gauge_player,x
    jsr gauge_draw
@draw_ball:
    lda gauge_new
    ldx gauge_page
    sta gauge_ball,x
    cmp #0
    beq @done
    jmp gauge_ball_draw
@done:
    rts
_reset_gauge:
    tax
    lda #0
    sta gauge_player,x
    sta gauge_ball,x
    rts
gauge_erase:
    beq @done
    sta wf_x0
    sta wf_x1
    jmp hgr_wire_clear_span
@done:
    rts
gauge_draw:
    sta wf_x0
    sta wf_x1
    jmp hgr_wire_span

; Rounded white sphere: .##. / #### / #### / .##., above the rail.
; The same spans clear exactly its old pixels, leaving the rail intact.
.macro BALL_MARK name, span
name:
    sta gauge_icon_x
    sta wf_x0
    clc
    adc #1
    sta wf_x1
    lda #160
    sta wf_y0
    sta wf_y1
    jsr span
    lda #163
    sta wf_y0
    sta wf_y1
    jsr span
    lda gauge_icon_x
    sec
    sbc #1
    sta wf_x0
    clc
    adc #3
    sta wf_x1
    lda #161
    sta wf_y0
    sta wf_y1
    jsr span
    lda #162
    sta wf_y0
    sta wf_y1
    jmp span
.endmacro
BALL_MARK gauge_ball_draw, hgr_wire_span
BALL_MARK gauge_ball_erase, hgr_wire_clear_span
gauge_position:
    ; Exact floor(64*z/level_length) = floor(z/(2*level_slots)).
    ; Eight binary division steps, independent of the length of the course.
    sty gauge_bits
    pha
    lda _level_slots
    asl a
    sta gauge_divisor
    pla
    ldx #8
@bit:
    asl gauge_bits
    rol a
    cmp gauge_divisor
    bcc @next
    sbc gauge_divisor
    inc gauge_bits
@next:
    dex
    bne @bit
    lda gauge_bits
    clc
    adc #184
    rts
.bss
gauge_page: .res 1
gauge_new: .res 1
gauge_player_new: .res 1
gauge_player: .res 2
gauge_ball: .res 2
gauge_bits: .res 1
gauge_divisor: .res 1
gauge_icon_x: .res 1
.code

; Draw page A = 1 or 2: patch every HGR_HI_SITE's ORA, and set hgr_base
; (masked sprites) and hgr_draw_page2 (hgr_show_page). About 60 cycles,
; where hgr_set_draw_page rewrote all 192 high bytes (~2 500); the reads
; pay 2 cycles each (~35 a light frame, ~230 a scene redraw).
_select_page:
    lsr a                   ; page 1 -> 0, page 2 -> 1
    sta _hgr_draw_page2
    jsr hgr_select_page     ; X = $20 or $40
    stx _hgr_base
    rts

; Pad a still image to about 33 500 cycles, half of what a corridor redraw
; and its six ball substeps take on average per four (WAIT A=68 is ~12 500).
; Only without VBL sync: a //e waits for its second blanking anyway.
PACE_WAIT = 68
_pace_wait:
    lda #PACE_WAIT
    jmp WAIT

; The hgrc HUD kernels (hgr_fill_rect, hgr_puts8) read _hgr_rowhi, which
; main leaves on page 2 for good: move its HUD rows 160-191 to the other page, and back,
; around a page-1 HUD redraw.
_hud_rows:
    ldx #31
@flip:
    lda _hgr_rowhi+160,x
    eor #PAGE2_EOR
    sta _hgr_rowhi+160,x
    dex
    bpl @flip
    rts

; Twelve speaker toggles: short contact cues, bounded to 12 ms at 1 MHz.
_game_sound:
    tax
    lda #12
    jmp tone
.include "sound.asm"

; Bind the shared corridor kernel to the game's resident state/tables.
; Keep the historical exported entry names for fixtures and native clients.
PC_CENTER_X = 128
PC_CENTER_Y = 80
PC_DEPTH_SHIFT = 1
PC_BITS = mul_bits
PC_SX = _sx
PC_SY = _sy
PC_LEFT = _left
PC_TOP = _top
PC_DEPTH = _depth
PC_TABLE_X = _scale_x
PC_TABLE_Y = _scale_y
.include "corridor.asm"
_project_x = _a2_corridor_x
_project_y = _a2_corridor_y
_perspective = _a2_corridor_select

; Restore covered pixels from the ball's original save-under rectangle.
; Current ball banks all have stride 2. The saved background is untouched,
; so the regular reverse-order sprite restore remains byte-exact.
_clip_ball:
    ldx _hgr_ms_x
    lda _hgr_col7,x
    sta clip_col
    ldx #0
@mask:
    lda #$7F
    sta clip_keep,x
    ldy _ball_clip_left
    lda clip_col
    cmp _hgr_col7,y
    bcc @hidden
    bne @right
    lda _hgr_mask7,y
    sec
    sbc #1
    eor #$7F
    sta clip_keep,x
@right:
    ldy _ball_clip_right
    lda clip_col
    cmp _hgr_col7,y
    bcc @advance
    bne @hidden
    lda _hgr_mask7,y
    asl a
    sec
    sbc #1
    and clip_keep,x
    sta clip_keep,x
    jmp @advance
@hidden:
    lda #0
    sta clip_keep,x
@advance:
    inc clip_col
    inx
    cpx #2
    bne @mask
    ldx _hgr_ms_x
    lda _hgr_col7,x
    sta clip_col
    lda _hgr_ms_y
    sta clip_row
    ldy #5
    lda (_hgr_ms_spr),y
    sta clip_rows
    lda _hgr_ms_under
    sta repair_src
    lda _hgr_ms_under+1
    sta repair_src+1
    lda clip_keep           ; nothing hidden on either axis: done
    and clip_keep+1
    cmp #$7F
    bne clip_ball_row
    lda clip_row
    cmp _ball_clip_top
    bcc clip_ball_row
    clc
    adc clip_rows
    sbc #0                  ; last row (carry clear: row + rows - 1)
    cmp _ball_clip_bottom
    bcc clip_ball_done
    beq clip_ball_done
clip_ball_row:              ; not @ labels: the page site ends their scope
    ldx clip_row
    lda #0                  ; whole row hidden above or below the opening
    sta clip_hidden
    cpx _ball_clip_top
    bcc @row_hidden
    cpx _ball_clip_bottom
    bcc @row_ready
    beq @row_ready
@row_hidden:
    dec clip_hidden
@row_ready:
    lda _hgr_rowlo,x
    clc
    adc clip_col
    sta repair_ptr
    HGR_LDA_HI_X
    adc #0
    sta repair_ptr+1
    ldy #0
    ldx #0
@byte:
    lda clip_keep,x
    bit clip_hidden
    bpl @keep
    lda #0
@keep:
    sta ray_value
    eor #255
    and (repair_src),y
    sta repair_offset
    lda (repair_ptr),y
    and ray_value
    ora repair_offset
    sta (repair_ptr),y
    iny
    inx
    cpx #2
    bne @byte
    clc
    lda repair_src
    adc #2
    sta repair_src
    bcc @next
    inc repair_src+1
@next:
    inc clip_row
    dec clip_rows
    bne clip_ball_row
clip_ball_done:
    rts

_frame_mark:
    rts
wire_restore_hline:
    ldx _line_y0
    cpx #160
    bcs @done
    jmp restore_ray_row
@done:
    rts
; Remove previous sparse rays, then reveal only their visible portions. Old
; contours have already been erased; new contours are drawn afterwards.
_refresh_rays:
    lda #1
    sta ray_clear
    ldx _ray_row0
    jmp update_rays
restore_ray_row:
    stx _ray_row0
    stx _ray_row1
    lda #0
    sta ray_clear
update_rays:
    lda _hgr_rowlo,x
    sta repair_ptr
    HGR_LDA_HI_X
    sta repair_ptr+1
    clc
    txa
    cmp #81
    bcc @table
    eor #255
    clc
    adc #161
@table:
    tay
    clc
    lda _bg_offset_lo,y
    adc #<_bg_bytes
    sta repair_src
    lda _bg_offset_hi,y
    adc #>_bg_bytes
    sta repair_src+1
    ldy #0
@byte:
    lda (repair_src),y
    cmp #255
    beq @next
    sta clip_col
    iny
    lda (repair_src),y
    sta ray_value
    iny
    sty repair_offset
    ldy clip_col
    lda ray_clear
    beq @visibility
    lda #0
    sta (repair_ptr),y
@visibility:
    cpy #18
    bcs @right
    txa
    cmp _ray_left_top
    bcc @visible
    cmp _ray_left_bottom
    bcc @skip
    beq @skip
    bcs @visible
@right:
    txa
    cmp _ray_right_top
    bcc @visible
    cmp _ray_right_bottom
    bcc @skip
    beq @skip
@visible:
    lda ray_value
    ora (repair_ptr),y
    sta (repair_ptr),y
@skip:
    ldy repair_offset
    jmp @byte
@next:
    cpx _ray_row1
    beq @done
    inx
    jmp update_rays
@done:
    rts

.segment "ASSETS"
.export _hgr_font
BBFONT_FIRST = $20
BBFONT_LAST = $5A
_hgr_font:
.include "bbfont.inc"
.code

; A vertical contour can cross each fixed diagonal only once. Repair just the
; neighboring scanlines of those intersections, not its whole height.
restore_vertical_rays:
    lda _line_x0
    cmp #2
    bcc @done
    cmp #255
    bcs @done
    cmp #129
    bcs @right
    sec
    sbc #2
    jmp @distance
@right:
    lda #254
    sec
    sbc _line_x0
@distance:
    sta ray_distance
    tax
    lda _ray_upper_y,x
    jsr restore_neighbors
    ldx ray_distance
    lda _ray_upper_y,x
    cmp #255
    beq @done
    eor #255
    clc
    adc #161              ; lower ray is exactly 160 - upper ray
    jmp restore_neighbors
@done:
    rts
restore_neighbors:
    cmp #255
    beq @done
    sec
    sbc #1
    sta ray_neighbor
    lda #3
    sta ray_count
@row:
    ldx ray_neighbor
    cpx _line_y0
    bcc @next
    cpx _line_y1
    bcc @restore
    bne @next
@restore:
    jsr restore_ray_row
@next:
    inc ray_neighbor
    dec ray_count
    bne @row
@done:
    rts

.include "hgr_pages.asm"         ; after the last HGR_HI_SITE
