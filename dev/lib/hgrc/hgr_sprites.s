; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_blit(unsigned x, byte y, byte width, byte height, bitmap, byte mode).
; cc65 fastcall: mode in A; source/height/width/y/x at C-stack offsets 0/2/3/4/5.
; MSB-first source rows retain ceil(original width/8) bytes after clipping.
.export _hgr_blit
.import _hgr_build_rows, _hgr_build_columns, _hgr_build_masks, _hgr_col7, _hgr_mask7
.import hgr_blit_with_sentinel, incsp7
.importzp sp
.importzp _hgr_b_col, _hgr_b_w, _hgr_b_h, _hgr_b_stride
.importzp _hgr_b_y, _hgr_b_mode, _hgr_b_src
.include "hgr_blit_frame.inc"
.code
_hgr_blit:
        sta _hgr_b_mode
        hgr_prepare_tables hgr_masks_ready, _hgr_build_masks
        hgr_blit_dimensions _hgr_b_w, done

        ; Measure from the last pixel. For d = 279-x, d/7 is the column
        ; from the right and d%7 = 6-x%7 gives the sentinel bit directly.
        iny
        lda #<279
        sec
        sbc (sp),y
        tax
        iny
        lda #>279
        sbc (sp),y
        bcc done                ; x >= 280
        beq low_distance
        lda #39                 ; d >= 256: every byte width fits
        sbc _hgr_col7+256,x     ; carry still set
        ldy _hgr_mask7+256,x
        bcs column
low_distance:
        txa
        cmp _hgr_b_w
        bcs fits
        adc #1                  ; d < width: clip to d+1, carry clear
        sta _hgr_b_w
fits:
        lda #39
        sec
        sbc _hgr_col7,x
        ldy _hgr_mask7,x
column:
        sta _hgr_b_col
        tya
        tax
        ldy #3
        lda (sp),y
        sbc #1                  ; C=1, ceil(original width/8) = ((w-1)>>3)+1
        lsr a
        lsr a
        lsr a
        tay
        iny
        sty _hgr_b_stride
        hgr_blit_prepare_rows
        txa
        jsr hgr_blit_with_sentinel
done:
        jmp incsp7
