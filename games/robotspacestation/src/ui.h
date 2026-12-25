/* Robot Space Station — pointer, input, messages, buttons and the
 * technician's sprite on the board screen. Draw only with the pointer
 * hidden (hide/show): it is ORed into the screen over a saved copy of what
 * it covers (src/pointer.s). In the room (ui_room) it is the compositor's
 * overlay instead (dev/lib/hgrc dhgr_spr_overlay): the room changes under
 * it without hiding it, hide() only matters while it reaches out of the
 * room. The board screen's technician saves what he covers too; hide him
 * before drawing under him. */
#ifndef UI_H
#define UI_H

#define S_LAB 0u
#define S_ZONE 1u
#define S_DRONE 2u
#define S_TITLE 3u
#define S_HELP 4u                      /* the title's help page */
#define S_BRIEF 5u                     /* a mission's briefing and hints */
#define S_WIN 6u                       /* timed congratulations */

#define BOARD_TOP 10u
#define BTN_Y 165u
#define MSG_Y 181u

extern unsigned char screen, running;
extern unsigned char cur_drone;        /* the drone whose board is loaded (0 = A) */
extern unsigned char px, py;          /* pointer, color pixels */
extern unsigned char pressed, key;    /* this frame: a click, a key (upper case) */
extern unsigned char moved;           /* the pointer moved in this ui_poll() */

void pointer_init(void);            /* once at boot in FRONT */
void ui_poll(void);
/* During a long drawing: remember a mouse click for the next ui_poll(). */
void ui_latch(void);
/* Clear the whole screen in strips, latching clicks between them. */
void screen_clear(void);
void hide(void);
void show(void);
/* The room is on screen (zone_draw): the pointer becomes its overlay until
 * the next screen_clear(). */
void ui_room(void);
/* Right-aligned three-character gate count (0 to 128). */
void format_gates(char *out, unsigned char n);
void __fastcall__ message(const char *s);

/* The text bank (tools/gen_text.py, src/text.s): ids T_... in text.h. */
#include "text.h"
extern char text_buf[32];

/* src/overlay.s: one group of screens' code in $4000-$5FFF at a time,
 * copied from aux (src/game.cfg). Call it when a screen of the group opens. */
#define OV_PLAY 1u                      /* zone.c, sprites.c: room and drones */
#define OV_FRONT 2u                     /* title, help, boot and chip burner */
void __fastcall__ overlay_use(unsigned char n);
void __fastcall__ text_open(unsigned char id);
unsigned char text_line(void);          /* into text_buf; 1: another line follows */
void __fastcall__ msg(unsigned char id);              /* on the message line */
/* Text id's lines from page_x, page_y down, 9 pixels apart; page_y ends
 * below the last one. */
extern unsigned char page_x, page_y;
void __fastcall__ text_page(unsigned char id);
/* Its first line at x, y. */
void __fastcall__ text_at(unsigned char id, unsigned char x, unsigned char y);

/* Buttons on row BTN_Y; button 0 reads MARCHE or PAUSE after `running`.
 * tips: each button's text id, shown while the pointer is over it. */
void __fastcall__ buttons_set(const char *const *labels, const unsigned char *tips, unsigned char n);
void buttons_draw(void);
unsigned char __fastcall__ button_at(unsigned char x);
extern const unsigned char *btn_tip;

/* The message line follows the pointer (src/hover.c): what it is over, or
 * else what to do next. hover_force: show it on the next loop even if the
 * pointer stays (a new screen). */
extern unsigned char hover_force, hover_sync;
/* The main loop: 1 if the line must change, then hover_draw(). */
unsigned char hover_poll(void);
void hover_draw(void);

/* In the room act_x,y locate the feet and torso (the simulation box).
 * The suit extends one pixel either side and seven above it. On a
 * drone board act_x,y are the top left of the whole suit. */
#define ACT_W 5u
#define ACT_H 9u
#define SUIT_W 7u
#define SUIT_H 16u
extern unsigned char act_x, act_y;
void actor_show(void);
/* src/sprites.c: the technician in profile at x, y (facing his last walk). */
void __fastcall__ tech_paint(unsigned char x, unsigned char y);
void actor_hide(void);
/* Before drawing: pointer and technician off (the loop puts them back). */
void begin_draw(void);

/* Sound effects on the speaker (S toggles them; sfx_count: tests). */
#define SFX_CONTACT 0u                 /* a sensor touches */
#define SFX_GRAB 1u                    /* the claw takes */
#define SFX_DROP 2u                    /* and lets go */
#define SFX_RADIO 3u                   /* a drone starts sending */
#define SFX_BURN 4u                    /* a chip burned */
#define SFX_WIN 5u                     /* mission accomplished (three notes) */
extern unsigned char sound_on, sfx_count;
void __fastcall__ sfx(unsigned char n);

#endif
