; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; hgr_sprmask.s -- masked pre-shifted sprite kernels for Apple II HGR (cc65).
;
; The SPRMASK family: the save-under complement to the XOR pre-shift engine
; (hgr_preshift_asm.s _hgr_xs_run). XOR is self-erasing but TRASHES a non-uniform
; background while the sprite overlaps it (decor shows through the sprite as
; toggled garbage). These kernels instead do a MASKED blit
;
;     dst[j] = (dst[j] & mask[j]) | data[j]
;
; over a 7-phase pre-shifted bank (hgr_mspr_t in hgr.h: `data` = sprite
; pixels, bit 7 clear; `mask` = ~coverage with bit 7 ALWAYS 1, so the
; background byte's HIRES palette-group bit survives every draw), paired with
; a save-under/restore of the covered byte rectangle. Draw over anything,
; restore, and the background is byte-identical -- what the sprite ENGINE
; (hgr_sprengine.c) is built on.
;
; All four entries share one setup (ms_setup): column x/7 and phase x%7 come
; from the hgr_col7[]/hgr_phase7[] LUTs (no runtime divide -- same trick as
; _hgr_xs_run, including the +256 split for x >= 256), the hgr_mspr_t is
; dereferenced, the phase offset phase*(h*stride) is applied to BOTH the data
; and mask banks by loop-add (no software multiply), and the sprite is
; right-clipped (col+stride > 40) and bottom-clipped (y+h > 192) exactly like
; _hgr_xs_run. Immutable scanline offsets are ORed with the current draw base.
; The legacy mutable row tables retain their public layout for other kernels.
;
; The under-buffer is a plain linear stride*h byte block: row r of the sprite
; rectangle occupies under[r*stride .. r*stride+w) (w = clipped width; the
; clipped tail bytes of a row are simply never touched). Save and restore walk
; it with the same clipped geometry; restore skips unused drawing arithmetic.
;
; Interface -- the C wrapper (hgr_sprengine.c) stores these, then JSRs:
;     _hgr_ms_x     : pixel x (0..279, 16-bit)
;     _hgr_ms_y     : pixel y (0..191)
;     _hgr_ms_spr   : pointer to the hgr_mspr_t {data, mask, stride, h}
;     _hgr_ms_under : pointer to the caller's stride*h save-under buffer
; The caller guarantees x <= 279 / y <= 191 and stride, h >= 1 (the kernels
; still edge-clip on the right/bottom).

.include "hgr_sprite_geometry.inc"
.include "hgr_clip_axes.inc"
.include "hgr_sprite_row.inc"
        .export hgr_ms_setup := ms_setup, hgr_ms_setup_under := ms_setup_under
        .export hgr_ms_next_row := ms_next_row, hgr_ms_next_under := ms_next_under
        .exportzp hgr_ms_width := ms_w
        .export   _hgr_ms_block
        .exportzp _hgr_ms_x, _hgr_ms_y, _hgr_ms_spr, _hgr_ms_under
        .import   hgr_fixed_rowlo, hgr_fixed_rowhi, _hgr_base, _hgr_col7, _hgr_phase7
        .import   _hgr_build_columns, _hgr_build_phases
        .importzp ptr1, ptr2, ptr3, ptr4, tmp1, tmp3, tmp4

        .segment "BSS"
_hgr_ms_block: .res 1        ; one-call engine block (1..255), zero = generic
; Both x-table builders preserve ptr1. For a draw its high byte is zero,
; ready for the product. The row lookup replaces it after setup.
ms_under_only = ptr1+1
; The page is latched only after tmp3's product-high lifetime ends.
ms_page = tmp3

; --- interface variables (zero page) ----------------------------------------
        .segment "ZEROPAGE"
_hgr_ms_x:     .res 2       ; pixel x (0..279)
_hgr_ms_y:     .res 1       ; pixel y (0..191)
_hgr_ms_spr:   .res 2       ; -> hgr_mspr_t {data lo/hi, mask lo/hi, stride, h}
_hgr_ms_under: .res 2       ; -> linear save-under buffer (stride*h bytes)
; asm-internal state (derived by ms_setup, persists across the row loop):
ms_col:    .res 1            ; start byte column (x / 7)
ms_w:      .res 1            ; bytes drawn per row (right-clipped)
ms_h:      .res 1            ; rows remaining (bottom-clipped)
ms_stride: .res 1            ; source bytes per row (uniform across phases)
ms_blk = tmp4               ; phase block size, low byte (setup only)
ms_blk_hi = tmp3            ; high byte after multiplying the dimensions

; zero-page pointer roles (cc65 leaves ptr1..ptr4/tmp1..tmp4 free for leaf asm):
;   ptr1 = framebuffer row base + col (rebuilt per row from the row tables)
;   ptr2 = data row pointer  (phase-adjusted, advanced by stride per row)
;   ptr3 = mask row pointer  (phase-adjusted, advanced by stride per row)
;   ptr4 = under row pointer (advanced by stride per row)
; tmp1 = phase during setup. X carries the scanline through all row loops.
; tmp3 holds the full height, larger factor, block high byte, then ms_page.
; tmp4 holds the block low byte. The folded builder borrows tmp1 before
; the phase is assigned.
; Setup reads the stride directly from ms_stride; tmp2 remains untouched.

        .segment "CODE"

; --- ms_setup : shared per-call setup for all four kernels --------------------
; From the _hgr_ms_* parameter block, derive col/phase, deref the hgr_mspr_t,
; apply the phase offset to data+mask, clip, and point ptr4 at the under buffer.
ms_setup:
        lda #0
        beq ms_setup_common
ms_setup_under:
        lda #1
ms_setup_common:
        sta ms_under_only
        ; Raw callers may only have selected the draw page (row tables).
        ; Prepare optional x tables before using any shared scratch.
        hgr_sprite_column_phase _hgr_ms_x, ms_col, tmp1
        ; The descriptor pointer already lives in zero page. Save and
        ; restore need only its geometry. Drawing also loads data and mask.
        ldy #4
        lda (_hgr_ms_spr),y       ; stride
        sta ms_stride
        sta ms_w                  ; default w = stride
        iny
        lda (_hgr_ms_spr),y       ; h
        sta ms_h                  ; default h
        sta tmp3                  ; tmp3 = full h (for the phase offset)
        hgr_clip_extent 40, ms_col, ms_stride, ms_w
        hgr_clip_extent 192, _hgr_ms_y, tmp3, ms_h
        lda ms_under_only
        bne @poff               ; save/restore never consume data or mask
        tay                     ; A=0 for drawing
        lda (_hgr_ms_spr),y       ; data low
        sta ptr2
        iny
        lda (_hgr_ms_spr),y       ; data high
        sta ptr2+1
        iny
        lda (_hgr_ms_spr),y       ; mask low
        sta ptr3
        iny
        lda (_hgr_ms_spr),y       ; mask high
        sta ptr3+1

        ; Phase zero skips hint/product reads; both paths consume the hint
        ; through X=0 at @consume. Save/restore branches past that clear.
        ldx tmp1
        beq @consume
        ; A:ptr1+1 (low:high) holds one phase block. An engine hint
        ; already supplies a byte count. Otherwise add the longer side
        ; min(h,stride) times, using the full dimensions before clipping.
        lda _hgr_ms_block
        bne @product_ready
        ldy tmp3
        lda ms_stride
        cmp tmp3
        bcs @sorted
        tay
        lda tmp3
@sorted:
        sta tmp3
        dey
        beq @product_ready
@hloop:
        clc
        adc tmp3
        bcc :+
        inc ptr1+1
:       dey
        bne @hloop
@product_ready:
        dex
        beq @adjust
        ; Form (phase * block) modulo 65536 once for both pointers.
        sta ms_blk
        ldy ptr1+1
        sty ms_blk_hi
@ploop:
        clc
        adc ms_blk
        tay
        lda ptr1+1
        adc ms_blk_hi
        sta ptr1+1
        tya
        dex
        bne @ploop
@adjust:
        tay
        clc
        adc ptr2
        sta ptr2
        lda ptr2+1
        adc ptr1+1
        sta ptr2+1
        tya
        clc
        adc ptr3
        sta ptr3
        lda ptr3+1
        adc ptr1+1
        sta ptr3+1
@consume:
        stx _hgr_ms_block       ; phase zero or the completed loop leaves X=0
@poff:
        ; Phase arithmetic is finished. Latch the page and start row.
        lda _hgr_base
        bne @latepage
        lda #$20
@latepage:
        sta ms_page
        ldx _hgr_ms_y
        ; ptr4 = under buffer
        lda _hgr_ms_under
        sta ptr4
        lda _hgr_ms_under+1
        sta ptr4+1
        ; Fall through to the first row. Later rows enter from ms_next_under.

; --- ms_rowbase : ptr1 = rowbase(X) + ms_col ------------------------------
; Fixed offsets plus the draw base latched by setup; no mutable row reads.
ms_rowbase:
        lda hgr_fixed_rowlo,x
        clc
        adc ms_col
        sta ptr1
        lda hgr_fixed_rowhi,x
        ora ms_page
        ; Clipped column <=39 and row low <=$D0: low addition cannot carry.
        sta ptr1+1                ; high byte includes a nonzero page, so Z=0
        rts

; --- ms_next_row : advance data/mask/under by stride, X += 1, rows -= 1 ------
; Return with Z clear and ptr1 ready when rows remain, or Z set at the end.
; ms_rowbase leaves C=0: row low <=$D0 plus clipped column <=39.
; The byte loops (including unrolled widths) preserve it until this entry.
ms_next_row:
        hgr_add_stride ptr2, ms_stride, 1
        hgr_add_stride ptr3, ms_stride, 1
        ; Save/restore enters this same tail, without data/mask advancement.
; Direct save/restore callers also arrive with C=0 from ms_rowbase.
ms_next_under:
        hgr_add_stride ptr4, ms_stride
        inx
        dec ms_h
        bne ms_rowbase          ; prepare the next row before returning with Z=0
        rts
