; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; ============================================================================
; ezdemo.inc -- what every assembly demo of this disk starts with
; ============================================================================
; The HELLO menu BLOADs a demo at $6000 and CALLs it; the demo RTSes back.
; Source order: ezdemo.inc, the program, ezdemo_lib.inc (libraries, .ifref).
;   DEMO_ENTRY greeting   first code of the STARTUP segment: DOS's zero page
;                         saved, card found (or a message and back to the
;                         menu), text of the demo on the Apple's own screen
;   JMP demo_quit         card blanked, back to the menu
; Ctrl-RESET leaves to the DOS prompt (exit.asm).
; ============================================================================

.include "apple2.inc"
.include "tms9918.inc"          ; ezcolor.inc, wait macros, driver zero page

EZ_DETECT_BOOT_SLOT = DOS_IOB_SLOT ; never probe the boot drive's slot

.macro DEMO_ENTRY greeting
        APPLE2_PREAMBLE_CALL
        JSR     apple2_zp_save  ; FIRST, at this stack level (apple2_return)
        JSR     demo_find       ; Z = 1: no card, already explained
        BNE     :+
        JMP     apple2_return
:       LDA     #<greeting
        LDX     #>greeting
        JSR     print_str_ax
        LDA     #<demo_esc
        LDX     #>demo_esc
        JSR     print_str_ax
.endmacro
