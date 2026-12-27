; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; ============================================================================
; ez_c.s -- the C runtime's door to the E-Z Color card and the keyboard
; ============================================================================
; Prototypes in tms9918.h. Accesses are ezcolor.asm's helpers (absolute
; operands patched to the card's slot, 18-cycle pad).
; ============================================================================

.include "apple2.inc"
.include "ezcolor.inc"
EZ_DETECT_BOOT_SLOT = DOS_IOB_SLOT

.export _ez_data_w, _ez_data_r, _ez_ctrl_w, _ez_status
.export _demo_open, _a2_getkey, _a2_readkey

.segment "CODE"
_ez_data_w: JMP ez_data_w
_ez_ctrl_w: JMP ez_ctrl_w
_ez_data_r: JSR ez_data_r
        LDX     #0
        RTS
_ez_status: JSR ez_status
        LDX     #0
        RTS

_demo_open:
        PHA
        TXA
        PHA
        JSR     demo_find
        BNE     @found
        PLA
        PLA
        LDA     #0
        TAX
        RTS
@found: PLA
        TAX
        PLA
        JSR     print_str_ax
        LDA     #<demo_esc
        LDX     #>demo_esc
        JSR     print_str_ax
        BIT     KBDSTRB
        LDX     #0
        LDA     #1
        RTS

_a2_getkey:
        LDA     KBD
        BPL     _a2_getkey
        BMI     a2_take
_a2_readkey:
        LDA     KBD
        BMI     a2_take
        LDA     #0
        TAX
        RTS
a2_take:
        BIT     KBDSTRB
        AND     #$7F
        LDX     #0
        RTS

.include "demofind.inc"
.include "print.asm"
.include "ezcolor.asm"
