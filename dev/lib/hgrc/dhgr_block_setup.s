; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
.export dhgr_block_setup
.import _dhgr_addr,_dhgr_buffer,_dhgr_count,_dhgr_aux
.importzp ptr1,ptr2
.code
; Private setup shared by transfer and masked-sprite archive members.
; Shared parameter globals remain intact. Return Y=0, X=raw count (0 means 256),
; A=initial bank with Z set for main and C clear. ptr1/ptr2 are scratch.
dhgr_block_setup:
        lda _dhgr_addr
        sta ptr1
        lda _dhgr_addr+1
        sta ptr1+1
        ldy #0
        lda _dhgr_buffer
        sta ptr2
        lda _dhgr_buffer+1
        sta ptr2+1
        ldx _dhgr_count
        lda _dhgr_aux
        clc
        rts
