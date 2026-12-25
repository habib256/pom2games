; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_blit7(unsigned x, byte y, byte width, byte height, source, byte mode).
; cc65 fastcall: mode in A; source/height/width/y/x at C-stack offsets 0/2/3/4/5.
; Keep the full source stride, clip against remaining screen space and
; load the existing kernel block directly. No extra RAM or zero page.
.export _hgr_blit7
.import _hgr_build_rows, _hgr_build_columns, _hgr_col7, _hgr_blit7_run, incsp7
.importzp sp
.importzp _hgr_b_col, _hgr_b_w, _hgr_b_h, _hgr_b_stride, _hgr_b_y, _hgr_b_mode, _hgr_b_src
.include "hgr_blit_frame.inc"
.code
_hgr_blit7:
        sta _hgr_b_mode
        hgr_prepare_tables
        hgr_blit_dimensions _hgr_b_stride, done
        iny
        lda (sp),y
        tax
        iny
        lda (sp),y
        beq low_x
        cmp #1
        bne done
        cpx #24
        bcs done                ; x >= 280
        lda _hgr_col7+256,x
        bcc column              ; CPX #24 left C=0
low_x:
        lda _hgr_col7,x
column:
        sta _hgr_b_col
        ; C=0 from the row bound (low x) or CPX #24 (high x).
        lda #41
        sbc _hgr_b_col          ; 40 - column
        cmp _hgr_b_stride       ; min(width, 40-column), no 8-bit sum overflow
        bcc width_ready
        lda _hgr_b_stride
width_ready:
        sta _hgr_b_w
        hgr_blit_prepare_rows
        jsr _hgr_blit7_run
done:
        jmp incsp7
