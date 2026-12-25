; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.ifndef HGR_X7_TABLE_INC
HGR_X7_TABLE_INC = 1
.ifndef HGRC_X7_FOLDED
HGRC_X7_FOLDED = 0
.endif

; Each independent builder owns its table and its lazy initialization flag.
.macro hgr_x7_begin entry, table
.export entry, table
.bss
table: .res 280
ready: .res 1
.code
entry:
        lda ready
        beq :+
        rts
:
.endmacro

; 70 is a multiple of 7. A single phase or mask belongs in all four
; quarters at the same offset. Absolute indexed stores work at any alignment.
.macro hgr_x7_store_quarters table
        dey
        .repeat 4, quarter
        sta table+70*quarter,y
        .endrepeat
.endmacro
.endif
