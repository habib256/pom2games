; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Exercise all six cc65 register bytes independently of the library macros.
; The alignment fixtures supply _stack_low and a fail trap.
.importzp regbank
.macro guarded_vector_call argument, entry
        .local seed, verify, saved
        .bss
saved:  .res 6
        .code
        ldx #5
seed:   lda regbank,x
        sta saved,x
        txa
        eor _stack_low
        sta regbank,x
        dex
        bpl seed
        lda argument
        jsr entry
        ldx #5
verify: txa
        eor _stack_low
        cmp regbank,x
        bne fail
        lda saved,x
        sta regbank,x
        dex
        bpl verify
.endmacro
