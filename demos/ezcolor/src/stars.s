; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; ============================================================================
; stars.s -- three-layer star field, 32 sprites (Graphics I)
;
; POM1 only keeps this demo as a program image ("software/Graphic TMS9918/
; TMS_Stars.txt" @ 662486c): this source was rewritten from its disassembly,
; with the same tables and the same loop. 11 near stars move 3 pixels a
; frame, 11 middle ones 2, 10 far ones 1; the X bytes wrap. Key: ESC menu.
; ============================================================================

.include "ezdemo.inc"

KEY_ESC   = $9B
NEAR      = 11                  ; stars 0..10
MIDDLE    = 22                  ; stars 11..21
STARS     = 32                  ; stars 22..31: far

.segment "BSS"
star_x:   .res STARS

.segment "STARTUP"
start:
        DEMO_ENTRY greeting
        JMP     demo_main

.segment "CODE"
demo_main:
        JSR     init_vdp_g1     ; clears VRAM, black backdrop, 8x8 sprites
        LDA     #$00            ; 3 star patterns -> $3800
        LDX     #$38
        JSR     ez_vram_addr_w
        LDY     #0
@pat:   LDA     star_patterns,Y
        JSR     ez_data_w
        INY
        CPY     #24
        BNE     @pat
        LDX     #STARS-1
@copy:  LDA     star_x0,X
        STA     star_x,X
        DEX
        BPL     @copy

frame:
        LDX     #0
@near:  LDA     star_x,X
        SEC
        SBC     #3
        STA     star_x,X
        INX
        CPX     #NEAR
        BNE     @near
@mid:   LDA     star_x,X
        SEC
        SBC     #2
        STA     star_x,X
        INX
        CPX     #MIDDLE
        BNE     @mid
@far:   DEC     star_x,X
        INX
        CPX     #STARS
        BNE     @far

        WAIT_VBLANK_SAFE
        LDA     KBD
        BPL     @nokey
        BIT     KBDSTRB
        CMP     #KEY_ESC
        BNE     @nokey
        JMP     demo_quit
@nokey:
        LDA     #$00            ; the whole sprite table, $1B00
        LDX     #$1B
        JSR     ez_vram_addr_w
        LDX     #0
@sat:   LDA     star_y,X
        JSR     ez_data_w
        LDA     star_x,X
        JSR     ez_data_w
        LDA     star_name,X
        JSR     ez_data_w
        LDA     star_colour,X
        JSR     ez_data_w
        INX
        CPX     #STARS
        BNE     @sat
        JMP     frame

.segment "RODATA"
star_x0:
        .byte   $07, $1E, $35, $4C, $63, $7A, $91, $A8
        .byte   $BF, $D6, $ED, $04, $1B, $32, $49, $60
        .byte   $77, $8E, $A5, $BC, $D3, $EA, $01, $18
        .byte   $2F, $46, $5D, $74, $8B, $A2, $B9, $D0
star_y:
        .byte   $00, $60, $33, $93, $1A, $7A, $4D, $A2
        .byte   $13, $68, $3B, $9B, $22, $82, $55, $B5
        .byte   $0B, $6B, $33, $93, $25, $7A, $4D, $AD
        .byte   $14, $74, $47, $9C, $2E, $8E, $56, $B6
star_name:
        .byte   $00, $00, $00, $00, $00, $00, $00, $00
        .byte   $00, $00, $00, $01, $01, $01, $01, $01
        .byte   $01, $01, $01, $01, $01, $01, $02, $02
        .byte   $02, $02, $02, $02, $02, $02, $02, $02
star_colour:
        .byte   $0F, $0F, $0F, $0F, $0F, $0F, $0F, $0F
        .byte   $0F, $0F, $0F, $07, $07, $07, $07, $07
        .byte   $07, $07, $07, $07, $07, $07, $0E, $0E
        .byte   $0E, $0E, $0E, $0E, $0E, $0E, $0E, $0E
star_patterns:
        .byte   $00, $00, $00, $18, $18, $00, $00, $00
        .byte   $00, $00, $00, $10, $00, $00, $00, $00
        .byte   $00, $00, $00, $00, $08, $00, $00, $00

greeting:
        .byte   "STAR FIELD: 32 SPRITES, 3 SPEEDS", $0D, 0

.include "ezdemo_lib.inc"
