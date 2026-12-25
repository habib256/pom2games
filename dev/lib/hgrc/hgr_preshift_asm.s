; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_preshift_asm.s — Apple II HGR kernel; linked independently from hgrc.lib.
.include "hgr_sprite_geometry.inc"
.include "hgr_clip_axes.inc"
.export _hgr_xs_run, _hgr_xs_setup
.exportzp _hgr_xs_x, _hgr_xs_y, _hgr_xs_spr
.import _hgr_col7, _hgr_phase7
.import _hgr_build_columns, _hgr_build_phases, _hgr_preshift_xor_run
.importzp _hgr_b_col, _hgr_b_h, _hgr_b_src, _hgr_b_stride, _hgr_b_w, _hgr_b_y
.importzp ptr1, tmp1, tmp2, tmp3

.segment "ZEROPAGE"
_hgr_xs_x:    .res 2        ; pixel x (0..279)
_hgr_xs_y:    .res 1        ; pixel y (0..191)
_hgr_xs_spr:  .res 2        ; pointer to the hgr_sprite_t {bits, stride, h}

.segment "CODE"
; hgr_xs_x/y/spr -> the clipped hgr_b_* block of the selected phase, for the
; dedicated XOR loop or hgr_blit7_run. Rows built by the caller.
; Requires x<280, y<192, nonzero stride/height (the public entries validate).
; Setup clobbers A/X/Y, ptr1, tmp1/tmp2/tmp3 and the blit geometry.
; Both table variants preserve tmp4 and _hgr_b_mode throughout setup.
_hgr_xs_setup:
        hgr_sprite_column_phase _hgr_xs_x, _hgr_b_col, tmp1
        ldy #0
        lda (_hgr_xs_spr),y     ; bits low
        sta _hgr_b_src
        iny
        lda (_hgr_xs_spr),y     ; bits high
        sta _hgr_b_src+1
        iny
        lda (_hgr_xs_spr),y     ; stride
        sta _hgr_b_stride
        sta _hgr_b_w             ; default w = stride
        sta tmp2                  ; tmp2 = stride
        iny
        lda (_hgr_xs_spr),y     ; h
        sta _hgr_b_h             ; default h
        sta tmp3                  ; tmp3 = full h (for the phase offset)
        lda _hgr_xs_y
        sta _hgr_b_y
        hgr_clip_extent 40, _hgr_b_col, tmp2, _hgr_b_w
        hgr_clip_extent 192, _hgr_xs_y, tmp3, _hgr_b_h
        ; src += phase * (h * stride). Phase zero needs no product.
        ldx tmp1
        beq @offdone
        ; Count the smaller factor for narrow/short sprites (below ten).
        ; Otherwise use eight binary steps: no height-proportional loop.
        lda tmp2
        ldy tmp3
        cmp tmp3
        bcs @sorted
        sty tmp2
        tay
@sorted:
        cpy #10
        bcc @small
        ; Eight shift/add steps for larger factors. A:tmp3 is the
        ; running 16-bit product; carry from ROR supplies the next bit.
        sty tmp3
        lda #0
        ldy #8
        lsr tmp3
@multiply:
        bcc @noadd
        clc
        adc tmp2
@noadd:
        ror a
        ror tmp3
        dey
        bne @multiply
        sta ptr1+1
        lda tmp3
        bcc @product_ready       ; initial LSR cleared bit 7: eighth ROR leaves C=0
@small:
        ; Start with one copy, so a factor of one needs no loop at all.
        lda #0
        sta ptr1+1
        lda tmp2
        dey
        beq @product_ready
@hloop:
        clc
        adc tmp2                  ; add the larger factor, keeping the low byte in A
        bcc @h2
        inc ptr1+1
@h2:
        dey
        bne @hloop
@product_ready:
        sta ptr1
@ploop:
        clc
        lda _hgr_b_src
        adc ptr1
        sta _hgr_b_src
        lda _hgr_b_src+1
        adc ptr1+1
        sta _hgr_b_src+1
        dex
        bne @ploop
@offdone:
        rts

_hgr_xs_run:
        jsr _hgr_xs_setup
        jmp _hgr_preshift_xor_run   ; the XOR row loop, in hgr_blit7_xor.s
