; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; ported from POM1 @ 662486c (sketchs/tms9918/demo_nyan_cat/TMS_Nyan_CodeTank.asm)
; ============================================================================
; nyan.s -- Nyan Cat, 12 frames in the TMS9918's Multicolor mode
;
; The frames are those of J.B. Langston's nyan.bin (github.com/jblang/
; TMS9918A), 1,536 bytes each, run-length coded (18,432 -> 6,830 bytes) in
; nyan_rle.inc and decoded straight into the card. Key: ESC menu.
;
; RLE, until 1,536 bytes are out:
;   header $00-$7F: copy the next H + 1 bytes
;   header $80-$FF: repeat the next byte H - 127 times
; ============================================================================
.include "ezdemo.inc"

DEMO_OWN_VDP = 1                ; own init and disable_sprites (ezdemo_lib.inc)

KEY_ESC   = $9B
VSYNC_DIV = 3                     ; ≈ 20 fps (matches jblang's nyan.asm)

; =============================================
.segment "ZEROPAGE"
src_lo:        .res 1
src_hi:        .res 1
out_lo:        .res 1
out_hi:        .res 1
rle_cnt:       .res 1
rle_val:       .res 1
frame_idx:     .res 1
vsync_count:   .res 1
section_base:  .res 1
section_cnt:   .res 1
line_cnt:      .res 1

; =============================================
.segment "CODE"
; =============================================

.segment "STARTUP"
start:
        DEMO_ENTRY greeting
        JMP demo_main
.segment "CODE"
demo_main:

        JSR init_vdp_g3           ; Mode III + 6-section name-table fan-out
                                  ;   (display kept OFF by the reg loop)
        JSR disable_sprites       ; Y=$D0 sentinel + $D1 scrub at SAT[0..]

        LDA #0
        STA frame_idx
        JSR upload_current_frame  ; decode frame 0 while still blanked

        ; Display ON only now — tables, SAT and frame 0 are all valid, so
        ; real silicon never flashes power-on VRAM garbage / ghost sprites
        ; (best-practices §1: init order is display-off → tables → SAT →
        ; display-on). The blanked init also rides the free ScreenOff slot
        ; table, so the ~3 KB of setup writes cannot drop.
        LDA #$C8                  ; R1 = 16K | display ON | M2 (Multicolor)
        JSR ez_ctrl_w
        LDA #$81
        JSR ez_ctrl_w

        LDA #VSYNC_DIV
        STA vsync_count

main_loop:
        ; VBlank sync via the shared hang-proof macro (drain + bounded
        ; poll). The old manual `BIT/BPL @v_wait` spin here was
        ; UNBOUNDED — on silicon revisions that occasionally miss the
        ; F flag (the TMS_Rogue black-screen class, see tms9918.inc)
        ; it froze the animation for good.
        WAIT_VBLANK_SAFE

        LDA KBD
        BPL @no_key
        BIT KBDSTRB
        CMP #KEY_ESC
        BEQ exit_to_menu
@no_key:

        DEC vsync_count
        BNE main_loop
        LDA #VSYNC_DIV
        STA vsync_count

        LDA frame_idx
        CLC
        ADC #1
        CMP #nyan_num_frames
        BCC @no_wrap
        LDA #0
@no_wrap:
        STA frame_idx
        JSR upload_current_frame
        JMP main_loop

exit_to_menu:
        JMP demo_quit


; ----------------------------------------------------------------------------
; upload_current_frame — set VDP write addr to $0000, then RLE-decode
;   nyan_frame[frame_idx] streaming into VDP_DATA.
; ----------------------------------------------------------------------------
upload_current_frame:
        ; src = nyan_frame{frame_idx}
        LDX frame_idx
        LDA nyan_frame_lo,X
        STA src_lo
        LDA nyan_frame_hi,X
        STA src_hi

        ; Set VDP write addr to $0000.
        LDA #$00
        JSR ez_ctrl_w
        LDA #$00 | $40            ; $40 = write flag (NOT $80 = register-write)
        JSR ez_ctrl_w

        ; fall through to rle_decode


; ----------------------------------------------------------------------------
; rle_decode — stream-decode 1 536 bytes to VDP_DATA from (src_lo:hi).
;   Outputs are tracked via a 16-bit countdown (out_lo:out_hi) so the
;   decoder stops cleanly at 1 536 regardless of where the source ends.
;   Y indexes within the current source page; src_hi advances on Y wrap.
; ----------------------------------------------------------------------------
rle_decode:
        LDA #$00
        STA out_lo
        LDA #$06                  ; 1 536 = $0600
        STA out_hi
        LDY #0
@chunk:
        LDA (src_lo),Y            ; header byte; A's N flag = bit 7 of header
        BMI @repeat               ; MUST branch BEFORE the INY/INC that follows —
                                  ; INY clobbers N (reflects Y after increment),
                                  ; so testing BMI after would branch on Y's bit 7.
                                  ; A itself is preserved across INY/INC, so we
                                  ; can reuse it after the src advance below.
        ; advance src past the header byte (literal path)
        INY
        BNE @hdr_lit_done
        INC src_hi
@hdr_lit_done:
        ; --- LITERAL: count = A + 1 (1..128) ---
        STA rle_cnt
        INC rle_cnt
@lit_lp:
        LDA (src_lo),Y
        JSR ez_data_w
        INY
        BNE @lit_no_inc
        INC src_hi
@lit_no_inc:
        ; decrement output countdown
        LDA out_lo
        BNE @lit_no_borrow
        DEC out_hi
@lit_no_borrow:
        DEC out_lo
        LDA out_hi
        ORA out_lo
        BEQ @done
        DEC rle_cnt
        BNE @lit_lp
        JMP @chunk

@repeat:
        ; --- REPEAT: count = A - 127 (1..128) ---
        ; A still holds the header (128..255). Advance src past it first.
        INY
        BNE @hdr_rep_done
        INC src_hi
@hdr_rep_done:
        SEC
        SBC #127
        STA rle_cnt
        ; Read the value-to-repeat byte, then advance src past it.
        LDA (src_lo),Y
        STA rle_val
        INY
        BNE @rep_no_inc
        INC src_hi
@rep_no_inc:
@rep_lp:
        LDA rle_val
        JSR ez_data_w
        LDA out_lo
        BNE @rep_no_borrow
        DEC out_hi
@rep_no_borrow:
        DEC out_lo
        LDA out_hi
        ORA out_lo
        BEQ @done
        DEC rle_cnt
        BNE @rep_lp
        JMP @chunk

@done:
        RTS


; ----------------------------------------------------------------------------
; init_vdp_g3 — Mode III register init + 6-section name-table fan-out.
; ----------------------------------------------------------------------------
init_vdp_g3:
        LDX #0
@rg:    LDA vdp3_regs,X
        CPX #1
        BNE @nomask
        AND #$BF                  ; R1: keep display OFF for the whole init —
                                  ; hides power-on VRAM garbage on real
                                  ; silicon and opens the free ScreenOff
                                  ; write window (mirrors init_vdp_g1).
                                  ; start: re-arms $C8 after frame 0.
@nomask:
        JSR ez_ctrl_w
        TXA
        ORA #$80
        JSR ez_ctrl_w
        INX
        CPX #8
        BNE @rg

        ; Set VDP write addr to $1800 (name table base).
        LDA #$00
        JSR ez_ctrl_w
        LDA #$18 | $40            ; = $58 (write flag), NOT $98 (register-write)
        JSR ez_ctrl_w

        LDA #6
        STA section_cnt
        LDA #0
        STA section_base
@sec:
        LDA #4
        STA line_cnt
@line:
        LDX #0
@cell:
        TXA
        CLC
        ADC section_base
        JSR ez_data_w
        INX
        CPX #32
        BNE @cell
        DEC line_cnt
        BNE @line
        LDA section_base
        CLC
        ADC #32
        STA section_base
        DEC section_cnt
        BNE @sec
        RTS

vdp3_regs:
        .byte $00, $C8, $06, $00, $00, $36, $03, $04


; ----------------------------------------------------------------------------
; disable_sprites — defensive SAT init at $1B00. $D0 at SAT[0].Y terminates the
;   chain; SAT[1..127].Y = $D1 (off-screen) scrubs power-on noise. A lone $D0
;   was observed insufficient under POM1 silicon-strict (ghost sprites from
;   noise SAT entries past slot 0) — matches dev/lib/tms9918/tms9918m1.asm.
; ----------------------------------------------------------------------------
disable_sprites:
        LDA #$00
        JSR ez_ctrl_w
        LDA #$1B | $40
        JSR ez_ctrl_w
        LDA #$D0            ; SAT[0].Y = chain terminator
        JSR ez_data_w
        LDX #127           ; SAT[1..127].Y = $D1 off-screen via auto-increment
        LDA #$D1
@sat:   JSR ez_data_w
        DEX
        BNE @sat
        RTS

greeting:
        .byte "NYAN CAT, 12 FRAMES IN THE 64X48", $0D
        .byte "MULTICOLOR MODE", $0D
        .byte "PICTURES: J.B. LANGSTON'S NYAN DEMO", $0D, 0

.include "nyan_rle.inc"

.include "ezdemo_lib.inc"
