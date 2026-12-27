/*
 * animals -- four 16x16 sprites (wolf, bat, lion, dragon) on the E-Z Color
 * card's bitmap screen.
 *
 * Ported from POM1 @ 662486c (sketchs/tms9918/demo_sprite_animals). C runtime:
 * cc65 port of Antonino "Nino" Porcino's apple1-videocard-lib
 * (https://github.com/nippur72/apple1-videocard-lib).
 * Sprites: SCROLL-O-SPRITES "Fauna" by Quale, CC-BY-3.0.
 */
#include "tms9918.h"
#include "screen2.h"
#include "sprites.h"

#define FAUNA_PAT_BYTES 32U

typedef const unsigned char *fauna_ptr_t;

extern const fauna_ptr_t fauna_pats[4];         /* fauna.s */

static void upload_fauna_slot(unsigned char slot, fauna_ptr_t pat) {
    unsigned dest = TMS_SPRITE_PATTERNS + (unsigned)slot * FAUNA_PAT_BYTES;
    tms_copy_to_vram(pat, FAUNA_PAT_BYTES, dest);
}

/* sin(2*pi*i/32)*12 */
static const signed char sin32[32] = {
    0, 2, 5, 7, 8, 10, 11, 12, 12, 12, 11, 10, 8, 7, 5, 2,
    0, -2, -5, -7, -8, -10, -11, -12, -12, -12, -11, -10, -8, -7, -5, -2
};

static unsigned char clamp_x(signed int x) {
    if (x < 8) {
        return 8U;
    }
    if (x > 232) {
        return 232U;
    }
    return (unsigned char)x;
}

static unsigned char clamp_y(signed int y) {
    if (y < 24) {
        return 24U;
    }
    if (y > 160) {
        return 160U;
    }
    return (unsigned char)y;
}

void main(void) {
    tms_sprite s[4];
    unsigned int t = 0U;
    unsigned char phase;
    unsigned char i;
    signed int px, py;
    signed char dx, dy;

    if (!demo_open("FOUR 16X16 SPRITES ON THE BITMAP SCREEN\rWOLF, BAT, LION, DRAGON\rSPRITES: QUALE, CC-BY-3.0\r")) {
        return;
    }
    tms_init_regs(SCREEN2_TABLE);           /* ships display OFF (R1=$80) */
    tms_set_color(FG_BG(COLOR_DARK_GREEN, COLOR_BLACK));

    /* Sprite patterns FIRST, while the display is still off: the unpaced
     * tms_copy_to_vram bursts ride the free ScreenOff window (they used to
     * run display-ON after init, paced only by cc65 codegen luck). They
     * live at $1800+ (R6=$03), just past the $0000-$17FF pattern table
     * that screen2_init_bitmap clears, so they survive the init below. */
    for (i = 0U; i < 4U; ++i) {
        upload_fauna_slot(i, fauna_pats[i]);
    }

    screen2_init_bitmap(FG_BG(COLOR_DARK_GREEN, COLOR_BLACK));

    screen2_puts((const char *)"Fauna wolf bat lion dragon", 1U, 1U, FG_BG(COLOR_WHITE, COLOR_DARK_GREEN));

    /* Native 16x16: no magnification (REG1 MAG bit = 0). */
    tms_set_sprite_double_size(1U);
    tms_set_sprite_magnification(0U);
    tms_clear_collisions();

    s[0].name = 0U;
    s[0].color = (unsigned char)(COLOR_WHITE & 15U);
    s[1].name = 4U;
    s[1].color = (unsigned char)(COLOR_LIGHT_BLUE & 15U);
    s[2].name = 8U;
    s[2].color = (unsigned char)(COLOR_GREY & 15U);
    s[3].name = 12U;
    s[3].color = (unsigned char)(COLOR_DARK_YELLOW & 15U);

    /* Terminator FIRST: writing sprite 0 overwrites the $D0 the screen2
     * init parked at SAT[0]; on real silicon the SAT would then run
     * unterminated over slots 1..31 until the loop completes — ghost
     * sprites for a frame. Placing the slot-4 terminator before touching
     * slot 0 keeps the SAT well-formed at every instant. */
    tms_set_total_sprites(4U);
    for (i = 0U; i < 4U; ++i) {
        s[i].y = (signed char)(36 + (signed char)(i * 26));
        s[i].x = (unsigned char)(32 + i * 52U);
        tms_set_sprite(i, &s[i]);
    }

    for (;;) {
        phase = (unsigned char)(t >> 2);

        dx = sin32[phase & 31U];
        dy = sin32[(unsigned char)(phase + 8U) & 31U];
        px = 88 + (signed int)dx;
        py = 44 + (signed int)dy;
        s[0].x = clamp_x(px);
        s[0].y = (signed char)clamp_y(py);

        dx = sin32[(unsigned char)((phase * 2U) & 31U)];
        dy = sin32[(unsigned char)(phase + 17U) & 31U];
        px = 132 + (signed int)dx;
        py = 76 + ((signed int)dy * 3) / 5;
        s[1].x = clamp_x(px);
        s[1].y = (signed char)clamp_y(py);

        dx = sin32[(unsigned char)((phase * 3U) & 31U)];
        dy = sin32[(unsigned char)((phase * 3U + 11U) & 31U)];
        px = 116 + ((signed int)dx * 2) / 3;
        py = 100 + ((signed int)dy * 2) / 3;
        s[2].x = clamp_x(px);
        s[2].y = (signed char)clamp_y(py);

        dx = sin32[(unsigned char)(phase + 3U) & 31U];
        px = 48 + (signed int)dx + (signed int)((t >> 4) & 31U);
        py = 124 + ((signed int)sin32[(unsigned char)((phase * 5U) & 31U)] * 2) / 7;
        s[3].x = clamp_x(px);
        s[3].y = (signed char)clamp_y(py);

        /* VBlank discipline (best-practices §6): compute above in active
         * display, then wait for the frame flag and flush the 4 SAT entries
         * inside the retrace window — the old order (flush, then wait)
         * landed the 16 SAT bytes mid-frame after the ~5-8k-cycle compute
         * phase, tearing sprite positions (Y updated before the raster
         * passed, X after). */
        tms_wait_end_of_frame();
        for (i = 0U; i < 4U; ++i) {
            tms_set_sprite(i, &s[i]);
        }

        ++t;

        /* ESC: sprites parked, display blanked, back to the menu. */
        if (a2_readkey() == 27U) {
            tms_set_total_sprites(0);
            tms_write_reg(1, 0x80U);
            return;
        }
    }
}