; VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
; Point the native converter directly at the local buffer. Size includes
; the terminating NUL. The caller has saved the value in converter scratch.
.import _gfx_text, addysp
.importzp sp
.macro gfx_number_buffer dest, size
        lda sp
        sec
        sbc #size
        sta sp
        sta dest
        bcs :+
        dec sp+1
:       lda sp+1
        sta dest+1
.endmacro

; sp still points at the first character, including a possible minus sign.
.macro gfx_render_number convert, size
        jsr convert
        lda sp
        ldx sp+1
        jsr _gfx_text
        ldy #size
        jmp addysp
.endmacro
