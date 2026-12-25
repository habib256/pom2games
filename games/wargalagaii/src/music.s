; WARGALAGA II -- adaptive PT3 score, resident in auxiliary RAM.
; The data ends before $1FE0, the player starts at $2000. Timer 1
; enters through sound.s's trampoline. Only zero page is shared.
; Separate module: the player's labels stay out of game.s's.
.setcpu "6502"
.export pt3_init_song, pt3_tick, score_tick, PT3_LOC
.importzp music_request, music_active
.import cue_entry, cue_next
.exportzp AY_REGISTERS

PT3_FIXED_NOTE_TABLE = 1        ; tools/pt3.py validates the immutable header

PT3_ZP = $D0                    ; $D0-$EF (game.cfg leaves $D0-$FF to this)

.segment "AUXMUS"
.include "pt3/pt3.s"

; Five ticks per eighth. On the first eighth of each beat decide whether
; to take a new phrase. Each cue has its own cursor in auxiliary RAM, so
; returning from NOVA or a loss picks up the next phrase of that fight.
; No module reload, timer reset or writes to the second AY.
score_tick:
        lda current_subframe_smc+1
        bne score_play
        lda current_line_smc+1
        and #1
        bne score_play
        ldx music_request
score_beat:
        cpx music_active
        bne @change
        lda current_line_smc+1
        cmp #32                  ; four bars, including the final eighth
        bcc score_play
@change:
        stx music_active
        ldy cue_entry,x
        sty current_pattern_smc+1
        lda cue_next,y
        sta cue_entry,x
        lda #0
        sta current_line_smc+1
        ; A change can interrupt a sustained note. Decode all three new
        ; streams together even if their old durations had not elapsed.
        sta note_a+NOTE_LEN_COUNT
        sta note_b+NOTE_LEN_COUNT
        sta note_c+NOTE_LEN_COUNT
score_play:
        jmp pt3_tick

.segment "AUXSONG"              ; (page aligned: the decoder wants it)
PT3_LOC:
.incbin "song.pt3"
