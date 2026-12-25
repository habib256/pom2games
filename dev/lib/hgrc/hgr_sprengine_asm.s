; VERHILLE Arnaud — GPL-3.0. Sprite engine frame path, NMOS 6502 / cc65 ABI.
; Main RAM/ZP, D=0, not reentrant/IRQ-callable. Caller-owned pools per page.
.export _hgr_spr_render, _hgr_spr_present, _hgr_spr_update
.import spr_visible,spr_changed,spr_bits,spr_pgbase
.import _hgr_set_draw_page, _hgr_show_page
.import _spr_shape, _spr_x, _spr_y, _spr_active, _spr_px, _spr_py, _spr_drawn
.import _spr_under, _spr_count, _spr_capacity, _spr_invalid, _spr_dbuf, _spr_drawpage
.import _spr_slots, _spr_block, _spr_dirty, _spr_damage_fn
.import _hgr_ms_restore_run, _hgr_msu_run, _hgr_ms_block
.importzp tmp2, _hgr_ms_x, _hgr_ms_y, _hgr_ms_spr, _hgr_ms_under
.bss
selected: .res 1              ; bit per slot in this restore/draw pass
first: .res 1
; Only live after the optional damage callback. Visibility, both masked
; kernels and the x-table builders preserve tmp2. The kernels walk a
; copy of the under pointer in ptr4, leaving this argument intact.
id = tmp2
under = _hgr_ms_under
.code
_hgr_spr_render:
        lda _spr_count
        bne initialized
        rts
initialized:
        lda _spr_drawpage
        jsr _hgr_set_draw_page
        ldx #0
        stx first
        lda _spr_drawpage       ; initialized to 1 or 2, also the invalidation bit
        cmp #2
        bne :+
        ldx _spr_slots
:       stx spr_pgbase
        and _spr_invalid
        bne dirty
prefix:
        ldx first
        jsr spr_changed
        bne dirty
        inc first
        lda first
        cmp _spr_count
        bcc prefix
        rts
dirty:
        lda _spr_damage_fn
        ora _spr_damage_fn+1
        bne damage
        lda #$ff                ; default engine redraws the entire suffix
        bne ready
damage:
        jsr damage_call
        lda #0
        sta first
        lda _spr_dirty
ready:
        sta selected
        ldy #0
        lda _spr_drawpage
        cmp #2
        bne :+
        ldy #2
:       eor #$ff
        and _spr_invalid
        sta _spr_invalid
        lda _spr_under,y
        sta under
        lda _spr_under+1,y
        sta under+1
        ; Start on the last slot, not one past the end of the pool.
        ldx _spr_count
        dex
        stx id
        beq restored_pointer
        jsr add_under_n
        beq restored_pointer    ; the last DEX left X=0 and Z set
restore:
        dec id                  ; id > first left C=1
        lda under
        sbc _spr_capacity
        sta under
        bcs restored_pointer
        dec under+1
restored_pointer:
        ldx id
        lda selected
        and spr_bits,x
        beq restored
        txa
        clc
        adc spr_pgbase
        tay
        lda _spr_drawn,y
        beq restored
        lda _spr_py,y
        sta _hgr_ms_y
        tya
        asl
        tay
        lda _spr_px,y
        sta _hgr_ms_x
        lda _spr_px+1,y
        sta _hgr_ms_x+1
        jsr parameters
        jsr _hgr_ms_restore_run
        lda id
        clc
        adc spr_pgbase
        tay
        lda #0
        sta _spr_drawn,y
restored:
        lda id
        cmp first
        bne restore
        ; The reverse pass left both id and under at the first slot.
        ; Walk the very same addresses forwards, including skipped slots.
draw:
        ldx id
        lda selected
        and spr_bits,x
        beq drawn
        jsr spr_visible
        beq drawn
        lda _spr_y,x
        sta _hgr_ms_y
        lda _spr_block,x
        sta _hgr_ms_block
        ; spr_visible left 2*id in Y.
        lda _spr_x,y
        sta _hgr_ms_x
        lda _spr_x+1,y
        sta _hgr_ms_x+1
        jsr shape_at_y
        jsr _hgr_msu_run
        lda id
        clc
        adc spr_pgbase
        tay
        lda #1
        sta _spr_drawn,y
        ldx id
        lda _spr_y,x
        sta _spr_py,y
        tya
        asl
        tay
        txa
        asl
        tax
        lda _spr_x,x
        sta _spr_px,y
        lda _spr_x+1,x
        sta _spr_px+1,y
drawn:
        inc id
        lda id
        cmp _spr_count
        bcs added
        jsr add_under
        beq draw                ; same zero-count exit
parameters:
        lda id
        asl
        tay
shape_at_y:
        lda _spr_shape,y
        sta _hgr_ms_spr
        lda _spr_shape+1,y
        sta _hgr_ms_spr+1
        rts
add_under:
        ldx #1
; X positive slots: accumulate the low pointer in A and store it once.
; Both callers discard X. The single-slot setup bypasses this loop.
add_under_n:
        lda under
@slot:  clc
        adc _spr_capacity
        bcc @next
        inc under+1
@next:  dex
        bne @slot
        sta under
added:
        rts
damage_call:
        jmp (_spr_damage_fn)
_hgr_spr_present:
        lda _spr_dbuf
        beq added
        lda _spr_drawpage
        jsr _hgr_set_draw_page
        jsr _hgr_show_page
        lda _spr_drawpage
        eor #3
        sta _spr_drawpage
        jmp _hgr_set_draw_page
_hgr_spr_update:
        jsr _hgr_spr_render
        jmp _hgr_spr_present
