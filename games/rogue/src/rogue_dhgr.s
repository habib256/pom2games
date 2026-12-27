; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; ============================================================================
; rogue_dhgr.s -- ROGUE.DHGR: the game on the //e / //c double hi-res screen
; ============================================================================
; Apple //e 128 KB (extended 80-column card) or //c. Started by the ROGUE
; launcher when no E-Z Color card is found (or BRUN ROGUE.DHGR):
;   core/rogue_core.inc   the game (POM1's TMS_Rogue), no hardware access
;   video_dhgr.asm        vid_* on DHGR pages 1 and 2 (docs/VIDEO_API.md: the
;                         virtual TMS9918 screen; the game view the X2 way,
;                         video_x2.asm)
;
; DOS 3.3 loads the file at $0800 (over HELLO, which never gets control back)
; and is then given up: the game needs both DHGR pages ($2000-$5FFF), so the
; part of the file below $6000 moves: the game view's pictures (ART) to
; auxiliary memory at x2_art, the back-end (segments LCCODE / LCDATA) to the language card's RAM ($D000-,
; the Monitor ROM copied to $F800-$FFFF first: tune.asm calls WAIT), the
; constants (RODATA) and the Mockingboard's songs (SNDDATA) to $9600-$BFFF
; (DOS's place), after the BSS. Nothing is loaded afterwards.
; A Mockingboard (sfx.inc, SND_MB): its 50 Hz interrupt through $03FE (the
; Monitor's vectors copied into the language card lead to the //e / //c
; firmware's handler, which puts main memory back for it).
; Leaving (ESC + Y, ESC at the title, Ctrl-RESET): the Mockingboard off, the mark "QU" at
; QUIT_MARK, then the disk boots again: its HELLO sees the mark, clears it
; and ends at the BASIC prompt with DOS 3.3 back (DIRTBIKE's way).
; Memory: src/rogue_dhgr.cfg, docs/PORT.md §6.
; ============================================================================

.include "apple2.inc"
SND_MB = 1                      ; sounds on a Mockingboard when present

QUIT_MARK = $0FFE               ; = src/hello.bas PEEK (4094), (4095): "QU"
                                ; (above HELLO and its variables; DOS's boot
                                ; leaves it alone; the game: DGPAGE's spare)

.import __LCCODE_LOAD__, __LCCODE_RUN__, __LCCODE_SIZE__
.import __LCDATA_LOAD__, __LCDATA_SIZE__
.import __RODATA_LOAD__, __RODATA_RUN__, __RODATA_SIZE__, __SNDDATA_SIZE__

.import __ART_LOAD__, __ART_SIZE__

.segment "ZEROPAGE"
rg_ptr:  .res 2

.segment "STARTUP"

entry:
        APPLE2_PREAMBLE
        LDA     $FBB3           ; //e and //c: $06
        CMP     #$06
        BEQ     @iie
        JMP     @nodhgr
@iie:   SEI
        APPLE2_REBOOT_INIT      ; the boot drive's slot, for the way out
        APPLE2_SOFTEV rg_reset          ; Ctrl-RESET: the same way out
        ; the pictures to auxiliary memory, first (they lie where the game's
        ; low variables go): a black one, then ART. Pointers in page zero:
        ; this code is in main memory, which RAMWRT hides from its stores
        STA     STORE80OFF
        LDA     #<__ART_LOAD__
        STA     rg_ptr
        LDA     #>__ART_LOAD__
        STA     rg_ptr+1
        LDA     #<x2_art
        STA     z:dg_ptr
        LDA     #>x2_art
        STA     z:dg_ptr+1
        LDX     #>(__ART_SIZE__ + 255)
        LDY     #0
        STA     RAMWRTON
        TYA
@blk:   STA     (dg_ptr),Y
        INY
        BNE     @blk
@art:   INC     z:dg_ptr+1
:       LDA     (rg_ptr),Y
        STA     (dg_ptr),Y
        INY
        BNE     :-
        INC     rg_ptr+1
        DEX
        BNE     @art
        STA     RAMWRTOFF
        ; the language card: the Monitor ROM into its RAM, then RAM
        BIT     ROMIN
        BIT     ROMIN
        LDA     #0
        STA     rg_ptr
        TAY
        LDX     #$F8
@rom:   STX     rg_ptr+1
:       LDA     (rg_ptr),Y
        STA     (rg_ptr),Y
        INY
        BNE     :-
        INX
        BNE     @rom
        BIT     LCBANK2
        BIT     LCBANK2
        ; the back-end to its place in the language card
        LDA     #<__LCCODE_LOAD__
        STA     @src+1
        LDA     #>__LCCODE_LOAD__
        STA     @src+2
        LDA     #<__LCCODE_RUN__
        STA     @dst+1
        LDA     #>__LCCODE_RUN__
        STA     @dst+2
        LDX     #>(__LCCODE_SIZE__ + __LCDATA_SIZE__ + 255)
        LDY     #0
@src:   LDA     $FFFF,Y
@dst:   STA     $FFFF,Y
        INY
        BNE     @src
        INC     @src+2
        INC     @dst+2
        DEX
        BNE     @src
        ; the constants and the songs to their place after the BSS
        LDA     #<__RODATA_LOAD__
        STA     @rsrc+1
        LDA     #>__RODATA_LOAD__
        STA     @rsrc+2
        LDA     #<__RODATA_RUN__
        STA     @rdst+1
        LDA     #>__RODATA_RUN__
        STA     @rdst+2
        LDX     #>(__RODATA_SIZE__ + __SNDDATA_SIZE__ + 255)
        LDY     #0
@rsrc:  LDA     $FFFF,Y
@rdst:  STA     $FFFF,Y
        INY
        BNE     @rsrc
        INC     @rsrc+2
        INC     @rdst+2
        DEX
        BNE     @rsrc
        LDA     #0
        STA     QUIT_MARK
        STA     z:dg_cpg        ; the back-end's page operands: page 0's
        STA     sfx_req
        STA     snd_mb          ; (A = 0) no Mockingboard yet
        LDA     #1
        STA     snd_on          ; sounds on
        JSR     snd_init        ; a Mockingboard: sounds on its AY (sfx.inc)
        JMP     start           ; vid_init: DHGR on
@nodhgr:
        JSR     HOME
        LDX     #0
@msg:   LDA     msg_need,X
        BEQ     @key
        ORA     #$80
        JSR     COUT
        INX
        BNE     @msg
@key:   LDA     KBD
        BPL     @key
        BIT     KBDSTRB
        JMP     DOSCOLD        ; DOS is still there; HELLO is not (the file is
                               ; over it): a cold start, no program
DOSCOLD = $03D3

msg_need:
        .byte   "ROGUE.DHGR NEEDS AN APPLE //E 128K OR //C", $0D
        .byte   "PRESS A KEY", $0D, 0

.assert __LCCODE_LOAD__ + __LCCODE_SIZE__ = __LCDATA_LOAD__, error, "LCDATA follows LCCODE"

.segment "CODE"

; plat_quit -- (core hook) ESC: leave (no DOS any more: reboot, see above).
; apple2_reboot (dev/lib/apple2/exit.asm, also the Ctrl-RESET vector): the
; Apple's own screen, the mark for HELLO, then the boot drive's ROM.
; Included here, not at the end: plat_quit falls into it, and the core's
; code after it keeps its addresses (sound.asm's tone loop: one page).
plat_quit:
        JSR     vid_off
; rg_reset -- Ctrl-RESET (SOFTEV) and plat_quit's end: the Mockingboard off
; (main RAM code: RESET has put the language card's ROM back, so no vid_*
; here; apple2_reboot sets the display itself), then the reboot.
rg_reset:
        JSR     snd_exit
        JMP     apple2_reboot   ; (referenced here: exit.asm assembles it)
EXIT_REBOOT_ONLY = 1            ; exit.asm: apple2_reboot alone, in CODE here
EXIT_REBOOT_IIE  = 1            ; //e/c only: LC ROM, main banks, 40 columns
EXIT_REBOOT_MARK = QUIT_MARK
.include "exit.asm"             ; apple2_reboot

; plat_sound_status -- (core hook) nothing to show outside the game screen.
plat_sound_status:
        RTS

.include "core/rogue_core.inc"  ; the game
.include "video_dhgr.asm"       ; its DHGR back-end
