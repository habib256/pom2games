; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; ============================================================================
; ezdemo_lib.inc -- end of every assembly demo: shared code, then libraries
; ============================================================================
; Before the include: DEMO_MODE2 = 1 for the Graphics II driver (Graphics I
; by default), DEMO_OWN_VDP = 1 for a demo with its own VDP set-up.
; ============================================================================

.segment "CODE"
demo_quit:
        JSR     vdp_display_off
        JMP     apple2_return

.include "demofind.inc"
.include "print.asm"
.include "tms9918_5strigger.asm"
.ifndef DEMO_OWN_VDP
.ifdef DEMO_MODE2
.include "tms9918m2.asm"
.else
.include "tms9918m1.asm"
.endif
.endif
.include "tms9918_pad.asm"
.include "exit.asm"
.include "ezcolor.asm"          ; LAST
