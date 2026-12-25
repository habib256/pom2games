; The compact font already contains the immutable DHGR row and colour
; pixel tables. Use them for drawing too, saving 664 resident bytes.
; dhgr_small_data.inc checks the offsets against this same layout.
.include "dhgr_small_layout.inc"
.import _dhgr_small_font
.export dhgr_rowlo      := _dhgr_small_font + DhgrSmallLayout::row_lo
.export dhgr_rowhi      := _dhgr_small_font + DhgrSmallLayout::row_hi
.export _dhgr_cellbyte  := _dhgr_small_font + DhgrSmallLayout::xbyte
.export _dhgr_cellphase := _dhgr_small_font + DhgrSmallLayout::xphase
