; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; The four sprites of animals.c: SCROLL-O-SPRITES "Fauna" by Quale, CC-BY-3.0
.export _fauna_pats
.rodata
_fauna_pats:
        .addr   fauna_wolf_pat, fauna_bat_pat, fauna_lion_pat, fauna_dragon_pat
.include "sprites_fauna.asm"
