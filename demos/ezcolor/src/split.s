; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; ported from POM1 @ 662486c (sketchs/tms9918/demo_split/TMS_Split.asm)
; ============================================================================
; split.s -- two palettes on one screen, split by the fifth-sprite flag
;
; 32 vertical stripes, one per colour group. Five invisible sprites sit on
; line 96: the VDP raises its 5S flag when the beam gets there, the program
; sees it and rewrites the colour table, cool colours above, warm ones below.
; The 32 bytes take a few lines to send: the border is a short staircase,
; not a clean line. Key: ESC menu (POM1's version also left after 10 s).
; ============================================================================
.include "ezdemo.inc"

; ----- Keys (Apple 1 KBD has bit 7 always set) -----
KEY_ESC   = $9B             ; ESC ($1B | $80)

; ----- Trigger scan line (1..192). 96 = mid-screen on the 192-line frame ---
SPLIT_LINE = 96

; ----- Zero page -----
.segment "ZEROPAGE"
tmp:    .res 1              ; required by tms9918m1.asm
src_lo: .res 1
src_hi: .res 1

; =============================================
.segment "CODE"
; =============================================

.segment "STARTUP"
start:
        DEMO_ENTRY greeting
        JMP demo_main
.segment "CODE"
demo_main:

        ; --- TMS9918 init: Mode 1, screen on, sprites OFF (we re-enable
        ;     them by writing to the SAT later, but no sprite is visible).
        JSR init_vdp_g1
        JSR clear_name_table

        ; --- Pattern table: every char = $FF (full 8x8 solid block) ---
        LDA #$00
        STA vdp_lo
        LDA #$00
        STA vdp_hi
        JSR vdp_set_write

        LDX #$08                ; 8 pages × 256 = 2 KB
        LDA #$FF
@pat_pg:
        LDY #$00
@pat_b: JSR ez_data_w
        INY
        BNE @pat_b
        DEX
        BNE @pat_pg

        ; --- Name table: char_id = (col & $1F) << 3 = 32 vertical stripes ---
        LDA #$00
        STA vdp_lo
        LDA #$18
        STA vdp_hi
        JSR vdp_set_write

        LDX #24                 ; 24 rows
@nrow:
        LDY #0                  ; 32 cols
@ncol:  TYA
        ASL
        ASL
        ASL                     ; A = col * 8 (group_id << 3)
        JSR ez_data_w
        INY
        CPY #32
        BNE @ncol
        DEX
        BNE @nrow

        ; =========================================================
        ; Main loop:
        ;   1. WAIT_VBLANK
        ;   2. push palette_top to colour table
        ;   3. arm 5 invisible sprites at SPLIT_LINE
        ;   4. WAIT_5S — spin until raster crosses SPLIT_LINE
        ;   5. push palette_bot to colour table (chars below the split
        ;      adopt the new colours immediately)
        ;   6. ESC check, loop
        ;
        ; The 5S flag latches on the first scan line where 5 sprites
        ; are observed. Reading the status (BIT in WAIT_VBLANK / WAIT_5S)
        ; clears it, so the next frame re-arms via fresh sprites and
        ; the loop self-resets.
        ; =========================================================

@frame:
        WAIT_VBLANK_SAFE        ; clears bits 5/6/7 of status register
                                ; (hang-proof: bounded poll, see tms9918.inc)

        ; --- Push palette_top (cool colours) to colour table $2000 ---
        JSR push_palette_top

        ; --- Arm 5 invisible sprites at SPLIT_LINE ---
        LDA #SPLIT_LINE
        JSR arm_5s_trigger

        ; --- ESC check (cheaper here, off the critical-timing path) ---
        LDA KBD
        BPL @no_key
        BIT KBDSTRB
        CMP #KEY_ESC
        BEQ do_exit
@no_key:

        ; --- Wait for raster to cross SPLIT_LINE ---
        ; (a frame flag first = the split was missed: go on, never hang)
@wait:  JSR ez_status_bit       ; V = 5S, N = F
        BVS @hit
        BPL @wait
@hit:

        ; --- Push palette_bot (warm colours) — live, mid-display ---
        JSR push_palette_bot


        JMP @frame

; ----------------------------------------------------------------------------
; push_palette_top / push_palette_bot — upload 32 colour bytes to $2000.
; ----------------------------------------------------------------------------
push_palette_top:
        LDA #<palette_top
        STA src_lo
        LDA #>palette_top
        STA src_hi
        JMP push_palette        ; tail-call

push_palette_bot:
        LDA #<palette_bot
        STA src_lo
        LDA #>palette_bot
        STA src_hi
        ; fall through

push_palette:
        LDA #$00
        STA vdp_lo
        LDA #$20
        STA vdp_hi
        JSR vdp_set_write       ; $2000 + write bit
        LDY #0
@p_lp:  LDA (src_lo),Y          ; post-indexed indirect: reads from
        JSR ez_data_w            ; (src_lo:src_hi)+Y. Don't touch src_*.
        INY
        CPY #32
        BNE @p_lp
        RTS

do_exit:
        JMP demo_quit

; ----------------------------------------------------------------------------
; Palette tables. TMS9918 colour byte = (FG << 4) | BG.
; FG = 0 means transparent (chars become invisible against backdrop).
; BG = 1 means black.
;
; Cool palette: greens / blues / cyans / light-blue gradient.
; Warm palette: reds / oranges / yellows / magentas / white.
; 32 entries each — one per colour-table group.
; ----------------------------------------------------------------------------
palette_top:
        ; Cool — picks from {2 med-green, 3 light-green, 4 dark-blue,
        ; 5 light-blue, 7 cyan, 12 dark-green, 13 magenta, 14 grey}
        .byte $21, $31, $41, $51, $71, $C1, $D1, $E1
        .byte $21, $31, $41, $51, $71, $C1, $D1, $E1
        .byte $21, $31, $41, $51, $71, $C1, $D1, $E1
        .byte $21, $31, $41, $51, $71, $C1, $D1, $E1

palette_bot:
        ; Warm — picks from {6 dark-red, 8 med-red, 9 light-red,
        ; 10 dark-yellow, 11 light-yellow, 13 magenta, 14 grey, 15 white}
        .byte $61, $81, $91, $A1, $B1, $D1, $E1, $F1
        .byte $61, $81, $91, $A1, $B1, $D1, $E1, $F1
        .byte $61, $81, $91, $A1, $B1, $D1, $E1, $F1
        .byte $61, $81, $91, $A1, $B1, $D1, $E1, $F1

greeting:
        .byte "TWO PALETTES ON ONE SCREEN: THE COLOR", $0D
        .byte "TABLE CHANGES AT LINE 96, TIMED BY", $0D
        .byte "THE FIFTH-SPRITE FLAG", $0D, 0

.include "ezdemo_lib.inc"
