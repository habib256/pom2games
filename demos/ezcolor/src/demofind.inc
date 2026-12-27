; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; ============================================================================
; demofind.inc -- find the E-Z Color card and tell the player where to look
; ============================================================================
; demo_find: clear the text screen; card found: "PICTURE ON THE E-Z COLOR
;   MONITOR (SLOT n)", Z = 0. None: say so, wait for a key, Z = 1.
; Used by the assembly demos (ezdemo_lib.inc) and the C ones (ez_c.s).
; ============================================================================

.segment "CODE"
demo_find:
        JSR     HOME
        LDA     ROMID1
        CMP     #$06
        BNE     @probe
        LDA     ROMID2          ; a //c has no slots: do not probe
        BEQ     @none
@probe: JSR     ez_detect
        BEQ     @none
        LDA     #<demo_found
        LDX     #>demo_found
        JSR     print_str_ax
        LDA     ez_slot
        ORA     #$B0
        JSR     COUT
        LDA     #<demo_found2
        LDX     #>demo_found2
        JSR     print_str_ax
        LDA     ez_slot         ; Z = 0
        RTS
@none:  LDA     #<demo_nocard
        LDX     #>demo_nocard
        JSR     print_str_ax
        BIT     KBDSTRB
@key:   LDA     KBD
        BPL     @key
        BIT     KBDSTRB
        LDA     #0              ; Z = 1
        RTS

.segment "RODATA"
demo_found:
        .byte   "PICTURE ON THE E-Z COLOR MONITOR", $0D
        .byte   "(CARD IN SLOT ", 0
demo_found2:
        .byte   ")", $0D, $0D, 0
demo_esc:
        .byte   $0D, "ESC = BACK TO THE MENU", $0D, $0D, 0
demo_nocard:
        .byte   "NO E-Z COLOR CARD FOUND", $0D, $0D
        .byte   "THESE DEMOS NEED THE E-Z COLOR GRAPHICS", $0D
        .byte   "INTERFACE (TMS9918A) IN ANY SLOT BUT 3,", $0D
        .byte   "WITH ITS OWN MONITOR.", $0D, $0D
        .byte   "IN POM2: SLOT CONFIG, CARD EZCOLOR,", $0D
        .byte   "OR START IT WITH  --SLOT 4=EZCOLOR", $0D, $0D
        .byte   "PRESS A KEY", 0
.segment "CODE"
