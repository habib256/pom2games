/* Robot Space Station — the board editor (lab and drone inside). */
#ifndef BOARD_UI_H
#define BOARD_UI_H

#define PAL_Y 152u              /* palette: 5 gates x 16, 8 chips x 7 */
#define PAL_GATE_W 16u
#define PAL_CHIP_X 80u
#define PAL_CHIP_W 7u
/* The drone's door, below the motors, clear of the last row of parts. */
#define DOOR_X 124u
#define DOOR_Y 145u
#define DOOR_W 16u

enum { M_EDIT, M_BURN, M_OPEN, M_CLEAR };

extern unsigned char lab_inputs[4];
extern unsigned char mode, held_kind, held_part, held_src;

void board_draw(void);          /* clear the board area, draw it all */
void board_update(void);        /* after an edit: what changed, no clear */
void board_refresh(void);       /* after a tick: changed values only */
void board_recompile(void);
void board_palette(void);
void board_click(unsigned char x, unsigned char y);
void board_drop(void);
void __fastcall__ board_return_part(unsigned char i);
/* Trace the wire or show the gate readings at px, py. Return the tip id. */
unsigned char board_hover(void);
unsigned char board_parts(void);
void board_clear_all(void);
/* main.c: write RSS.SAVE (1 = written). */
unsigned char board_saved(void);

/* src/symbol.s: gate g's schematic symbol (AND OR XOR NOT: kind - 1),
 * 16 x 13 with its leads (inputs rows 3, 10, NOT 6; output row 6), at
 * sym_x, sym_y. */
extern unsigned char sym_x, sym_y;
void __fastcall__ draw_symbol(unsigned char g);

#endif
