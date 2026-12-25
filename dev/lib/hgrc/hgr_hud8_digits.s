; VERHILLE Arnaud — GPL-3.0. Numeric bank derived at assembly from font master.
; Seven phases of 0..9, eight pairs of packed HGR bytes per digit.
; All phases of the space share one all-zero cell.
.export hgr_hud8_digitlo, hgr_hud8_digithi
.rodata
.macro bbglyph code, r0,r1,r2,r3,r4,r5,r6,r7
 .if code = $20
  .assert (r0|r1|r2|r3|r4|r5|r6|r7) = 0, error, "Expected blank space"
  .res 16, 0
 .elseif code >= $30 .and code <= $39
 .repeat 7, phase
  .byte ((r0 << phase)&$7f), ((r0 << phase)>>7)
  .byte ((r1 << phase)&$7f), ((r1 << phase)>>7)
  .byte ((r2 << phase)&$7f), ((r2 << phase)>>7)
  .byte ((r3 << phase)&$7f), ((r3 << phase)>>7)
  .byte ((r4 << phase)&$7f), ((r4 << phase)>>7)
  .byte ((r5 << phase)&$7f), ((r5 << phase)>>7)
  .byte ((r6 << phase)&$7f), ((r6 << phase)>>7)
  .byte ((r7 << phase)&$7f), ((r7 << phase)>>7)
 .endrepeat
 .endif
.endmacro
digits:
.include "../font/bbfont_glyphs.inc"
.delmacro bbglyph
.assert (*-digits)=(1+7*10)*16, error, "Numeric phase bank size"
.macro digit_addresses emit
 .repeat 7, phase
  emit digits
  .repeat 10, digit
   emit digits + 16 + digit*112 + phase*16
  .endrepeat
 .endrepeat
.endmacro
hgr_hud8_digitlo: digit_addresses .lobytes
hgr_hud8_digithi: digit_addresses .hibytes
