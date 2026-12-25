; Wilderness, GPL-3.0. Persistent game on a generated DOS 3.3 disk.
; A separately linked overlay leaves the resident simulation and DOS intact.
; No saved address, length or instruction ever controls a memory transfer.
.include "save_api.inc"
.macpack longbranch

BEST = $2800
GEN = HEADER - 2
CHECK = RECORD_SIZE - 2
V_SAVE = 41
FM_KEEP_ZP = 1
DOS_ZP_START = $20
DOS_ZP_LEN = $4A-DOS_ZP_START
.assert RECORD_SIZE <= $800, error, "Record must fit one work buffer"

.segment "BSS"
slot:       .res 1
best_slot:  .res 1              ; 2 when no valid nonempty copy was found
damaged:    .res 1
problem:    .res 1              ; 0 or a DOS error, $FE for a foreign header
writing:    .res 1
crc:        .res 2

.segment "CODE"
entry:  jmp     begin
; build_disk.py binds this template and both empty records to the full map.
template:
        .word RECORD, RECORD_SIZE-4
        .byte "WLS", SAVE_VERSION
        .dword 0                 ; CRC32 of the map and woodland data
.assert *-template = GEN, error
.assert template-entry = 3, error

.macro say text
        lda     #<text
        ldx     #>text
        jmp     message
.endmacro

begin:  jsr     view_hide
        lda     #1
        sta     ui_dirty
        sta     sim_loaded       ; finish_simulation repaints HGR after return
        lda     #<checking
        ldx     #>checking
        jsr     message
        lda     #0
        sta     damaged
        sta     problem
        sta     writing
        sta     slot
        lda     #2
        sta     best_slot
        jsr     inspect
        inc     slot
        jsr     inspect
        lda     verb
        cmp     #V_SAVE
        beq     save
restore:
        lda     best_slot
        cmp     #2
        bne     @restore
        lda     problem
        jne     error
        lda     damaged
        beq     :+
        say     invalid
:       say     empty
@restore:
        ; BEST contains a validated copy. Only now change resident state.
        jsr     transfer
        lda     #0
        sta     scene_minutes
        sta     fauna_alert
        sta     scene_cache_valid
        sta     clothing_cache_valid
        lda     damaged
        ora     problem
        beq     :+
        say     recovered
:       say     restored

save:   lda     problem          ; never overwrite an unknown file or unreadable disk
        jne     error
        lda     best_slot
        cmp     #2
        bne     @alternate
        lda     #0
        sta     slot
        sta     BEST+GEN
        sta     BEST+GEN+1
        beq     @prepare
@alternate:
        eor     #1
        sta     slot
@prepare:
        ldx     #GEN-1
:       lda     template,x
        sta     RECORD,x
        dex
        bpl     :-
        clc
        lda     BEST+GEN
        adc     #1
        sta     RECORD+GEN
        lda     BEST+GEN+1
        adc     #0
        sta     RECORD+GEN+1
        ora     RECORD+GEN
        bne     :+
        inc     RECORD+GEN       ; generation zero denotes an empty slot
:       inc     writing
        jsr     transfer
        jsr     checksum
        lda     crc
        sta     RECORD+CHECK
        lda     crc+1
        sta     RECORD+CHECK+1
        jsr     remember
        jsr     io
        bcs     error
        ; Close and reopen by name. Verify the entire record byte for byte.
        dec     writing
        jsr     io
        bcs     error
        ldy     #0
@verify:
        .repeat RECORD_SIZE / 256, I
        lda     RECORD+I*$100,y
        cmp     BEST+I*$100,y
        bne     verify_failed
        .endrepeat
        iny
        bne     @verify
        ldy     #<RECORD_SIZE
        beq     @ok
@tail:  dey
        lda     RECORD+(RECORD_SIZE & $FF00),y
        cmp     BEST+(RECORD_SIZE & $FF00),y
        bne     verify_failed
        tya
        bne     @tail
@ok:    say     saved
verify_failed:
        say     verify_error
error:  cmp     #FM_ERR_PROTECTED
        beq     @protected
        cmp     #FM_ERR_LOCKED
        beq     @protected
        cmp     #FM_ERR_NOT_FOUND
        beq     @missing
        cmp     #$FE
        beq     @foreign
        cmp     #FM_ERR_FULL
        beq     @full
        say     io_error
@protected:
        say     protected
@missing:
        say     missing
@foreign:
        say     foreign
@full:  say     full

; Scan both records independently. A read error can still allow a restore
; from the other file, but SAVE will refuse to guess which file is newest.
inspect:
        jsr     io
        bcc     :+
        sta     problem
        rts
:       ldx     #GEN-1
@header:
        lda     RECORD,x
        cmp     template,x
        bne     @foreign
        dex
        bpl     @header
        jsr     checksum
        lda     crc
        cmp     RECORD+CHECK
        bne     @bad
        lda     crc+1
        cmp     RECORD+CHECK+1
        bne     @bad
        lda     RECORD+GEN
        ora     RECORD+GEN+1
        beq     @done
        jsr     validate
        bcs     @bad
        lda     best_slot
        cmp     #2
        beq     @newest
        ; Adjacent generation numbers wrap from 65535 to 1.
        sec
        lda     RECORD+GEN
        sbc     BEST+GEN
        lda     RECORD+GEN+1
        sbc     BEST+GEN+1
        bmi     @done
@newest:
        lda     slot
        sta     best_slot
        jmp     remember
@foreign:
        lda     #$FE
        sta     problem
        rts
@bad:   inc     damaged
@done:  rts

validate:
        lda     RECORD+field_px+1
        cmp     #2
        bcc     @bad
        cmp     #110
        bcs     @bad
        lda     RECORD+field_py+1
        cmp     #2
        bcc     @bad
        cmp     #82
        bcs     @bad
        lda     RECORD+field_heading
        cmp     #<560
        lda     RECORD+field_heading+1
        sbc     #>560
        bcs     @bad
        lda     RECORD+field_dead
        ora     RECORD+field_won
        bne     @bad
        lda     RECORD+field_nature_frequency
        cmp     #101
        bcs     @bad
        lda     RECORD+field_tree_in
        cmp     #2
        bcs     @bad
        lda     RECORD+field_shelter_inside
        beq     @outdoors
        cmp     #3
        bcs     @bad
        cmp     #2
        bne     @inside
        lda     RECORD+field_it_place+9
        beq     @bad
        cmp     #5
        bcs     @bad
@inside:
        lda     RECORD+field_tree_in
        ora     RECORD+field_animal_kind
        bne     @bad
@outdoors:
        lda     RECORD+field_health_period
        beq     @bad
        lda     RECORD+field_animal_kind
        beq     @bank
        cmp     #6
        bcc     @bad
        cmp     #9
        bcc     @bank
@bad:   sec
        rts
@bank:  lda     RECORD+field_bank_accum
        beq     @ok
        ; A pending half-cell coordinate fits a positive byte (2..255).
        cmp     #$82
        bcc     @bad
        cmp     #$89
        bcs     @bad
        lda     RECORD+field_bank_accum+1
        bmi     @bad
        lda     RECORD+field_bank_heading
        cmp     #<560
        lda     RECORD+field_bank_heading+1
        sbc     #>560
        bcs     @bad
@ok:    clc
        rts

remember:
        ldy     #0
:       .repeat (RECORD_SIZE+255)/256, I
        lda     RECORD+I*$100,y
        sta     BEST+I*$100,y
        .endrepeat
        iny
        bne     :-
        rts

; Ranges are generated from the resident linker symbols. Each spans 1..255
; bytes. Write from live state to RECORD, or restore from BEST to live state.
transfer:
        ldx     #0
@area:  lda     ranges,x
        sta     gp1
        lda     ranges+1,x
        sta     gp1+1
        lda     ranges+2,x
        sta     gp2
        lda     ranges+3,x
        ldy     writing
        bne     @save
        clc
        adc     #>(BEST-RECORD)
        sta     gp2+1
        ldy     ranges+4,x
@load:  dey
        lda     (gp2),y
        sta     (gp1),y
        tya
        bne     @load
        beq     @next
@save:  sta     gp2+1
        ldy     ranges+4,x
@store: dey
        lda     (gp1),y
        sta     (gp2),y
        tya
        bne     @store
@next:  txa
        clc
        adc     #5
        tax
        cpx     #ranges_end-ranges
        bcc     @area
        rts

; CRC-16/CCITT-FALSE over header and payload. The last two bytes hold it
; little-endian. Check for accidental damage before touching the game.
checksum:
        lda     #$FF
        sta     crc
        sta     crc+1
        lda     #<RECORD
        sta     gp1
        lda     #>RECORD
        sta     gp1+1
        ldy     #0
@byte:  lda     (gp1),y
        eor     crc+1
        sta     crc+1
        ldx     #8
@bit:   asl     crc
        rol     crc+1
        bcc     :+
        lda     crc
        eor     #$21
        sta     crc
        lda     crc+1
        eor     #$10
        sta     crc+1
:       dex
        bne     @bit
        iny
        bne     :+
        inc     gp1+1
:       cpy     #<CHECK
        bne     @byte
        lda     gp1+1
        cmp     #>(RECORD+CHECK)
        bne     @byte
        rts

; The preallocated files are never created or deleted at run time. Read a
; fixed byte count into our work area, never BLOAD to an address from disk.
io:     ldx     slot
        lda     filenames,x
        ldy     filenames+2,x
        ldx     #FM_MUST_EXIST
        jsr     fm_open
        bcs     @done
        lda     fm_type
        and     #$7F
        cmp     #FM_BINARY
        bne     @foreign
        lda     #<RECORD_SIZE
        sta     fm_len
        lda     #>RECORD_SIZE
        sta     fm_len+1
        lda     #<RECORD
        ldy     #>RECORD
        ldx     writing
        beq     @read
        jsr     fm_write
        jmp     @close
@read:  jsr     fm_read
@close: bcs     @fail
        jmp     fm_close
@foreign:
        lda     #$FE
@fail:  pha
        jsr     fm_close
        pla
        sec
@done:  rts

.segment "RODATA"
ranges: save_ranges
ranges_end:
.assert ranges_end-ranges < 256, error
filenames: .byte <name_a,<name_b,>name_a,>name_b
name_a: .byte "WSAVE.A",0
name_b: .byte "WSAVE.B",0
checking: .byte "CHECKING SAVES...",0
saved: .byte "GAME SAVED AND VERIFIED.",0
restored: .byte "GAME RESTORED.",0
recovered: .byte "BACKUP RESTORED. CHECK DISK.",0
empty: .byte "NO SAVED GAME YET.",0
invalid: .byte "DAMAGED SAVE. GAME UNCHANGED.",0
verify_error: .byte "SAVE VERIFICATION FAILED.",0
io_error: .byte "SAVE DISK ERROR.",0
protected: .byte "WRITE PROTECTED OR LOCKED.",0
missing: .byte "SAVE FILE MISSING.",0
foreign: .byte "WRONG MAP OR SAVE VERSION.",0
full: .byte "DISK FULL.",0
.include "fm.asm"
