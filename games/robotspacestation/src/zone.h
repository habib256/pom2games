/* Robot Space Station — the test zone: missions, room, drones, objects,
 * technician (tools/model.py Zone). */
#ifndef ZONE_H
#define ZONE_H

#define ROOM_Y 10u              /* screen row of room row 0 */
#define ROOM_H 144u
#define DRONE_W 10u
#define DRONE_H 12u
#define DRONE_ART_H 16u         /* dome and aerial above the simulation box */
#define OBJ_W 7u
#define OBJ_H 8u
#define OBJECTS 4u
#define DRONES 2u

extern unsigned char mission;
extern unsigned char drone_n;                     /* 1 or 2 in this mission */
extern unsigned char drone_x[DRONES], drone_y[DRONES];   /* room pixels */
extern unsigned char holding[DRONES];             /* held object, or 0xFF */
extern unsigned char thrust[DRONES][6];           /* sinks 0-5: thrusters, claw, radio */
extern unsigned char obj_n, obj_kind[OBJECTS], obj_x[OBJECTS], obj_y[OBJECTS];
extern unsigned char door_open[2];                /* groups '_'/'|' and ','/'!' */

void zone_init(void);
unsigned char mission_count(void);
unsigned char __fastcall__ mission_goal(unsigned char m);   /* 0 drone, 1 cell, 2 technician */
/* Room (read from RSS.ROOMS), drones, objects, technician; 0: disk error. */
unsigned char __fastcall__ zone_load(unsigned char m);
/* One turn of every drone (tools/model.py Zone.tick); drone B's board is
 * swapped in for its turn. The room shows it after zone_frame(). */
void zone_tick(void);
unsigned char zone_won(void);
/* Doors from what presses the plates; 1 if they changed (then redraw). */
unsigned char zone_doors(void);
void zone_draw_doors(void);
/* The room from scratch (the screen cleared): compositor, tiles, sprites. */
void zone_draw(void);
/* src/sprites.c, the compositor (dev/lib/hgrc dhgr_spr_*) in the room:
 * sprites_room() starts it on the tile map (iobuf as canvas), sprites_doors()
 * picks the door and plate tiles after door_open, zone_sprites() puts the
 * objects (slots 0-3), the drones (4-5) and the technician (6) where they
 * are; zone_frame() = zone_sprites() and an update (each changed byte
 * written once). PLAY overlay only. */
void sprites_room(void);
void sprites_doors(void);
void zone_sprites(void);
void zone_frame(void);
/* Technician (act_x, act_y on screen): one pixel towards x,y; 0 if not moved. */
unsigned char tech_step(unsigned char x, unsigned char y);
/* The drone he touches + 1, or 0. */
unsigned char tech_touches_drone(void);
/* Out of drone d (its board loaded): beside it, behind its way first. */
unsigned char __fastcall__ tech_beside_drone(unsigned char d);

/* The win: gate count and record (persist.best) in resident memory,
 * ready for the victory screen in FRONT. */
const char *zone_won_text(void);
/* The text id for screen point x, y in the room (0: nothing). */
unsigned char zone_hover(unsigned char x, unsigned char y);

#endif
