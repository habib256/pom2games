; VERHILLE Arnaud — GPL-3.0. Doubled 16x16 glyph rows, pre-shifted.
; Index = 16*phase + nibble. Split doubled bits at the HGR cell
; boundary: bits 0..6 and 7..13. Neither fragment contains a palette bit.
.export hgr_dbl_lo, hgr_dbl_hi
.rodata
.macro doubled_table shift
        .repeat 7, phase
                .repeat 16, n
                        .byte ((((n&1)*3 | (n&2)*6 | (n&4)*12 | (n&8)*24) << phase) >> shift) & $7f
                .endrepeat
        .endrepeat
.endmacro
hgr_dbl_lo: doubled_table 0
hgr_dbl_hi: doubled_table 7
