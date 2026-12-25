; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; cc65 register variables are callee-saved. Reserve the first count bytes
; of the private C frame for the caller's bank before making backend calls.
.include "zeropage.inc"

.macro gfx_save_registers count
        .local save
        .assert count > 0 .and count <= regbanksize, error, "invalid cc65 register count"
        ldy #count-1
save:   lda regbank,y
        sta (sp),y
        dey
        bpl save
.endmacro

.macro gfx_restore_registers count
        .local restore
        ldy #count-1
restore:
        lda (sp),y
        sta regbank,y
        dey
        bpl restore
.endmacro
