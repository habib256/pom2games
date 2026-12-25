/* Robot Space Station — what the room shows, as shapes of rectangles for
 * the flicker-free DHGR compositor (dev/lib/hgrc dhgr_spr_*): the tiles,
 * the objects, the drones and the technician in profile, facing the way
 * they last went (drawn facing east, mirrored to face west). Each update
 * writes every changed screen byte once with its final value: nothing is
 * erased first. Collisions keep their boxes (zone.h, ui.h). */
#include "dhgr.h"
#include "ui.h"
#include "zone.h"

#define C_BODY 16u              /* the slot's palette (dhgr_spr_palette) */
#define C_TIP 17u
#define C_CLAW 18u
#define C_JET 19u

/* Each row is x, y, width, height, colour. Keep the moving sprites in
 * resident memory: the PLAY overlay also holds the compositor core. */
#define RECTS(a) (sizeof(a) / 5u)
#pragma rodata-name (push, "RODATA")
static const unsigned char drone_r[] = {
    2, 0, 1, 4, DHGR_GRAY2,            /* radio mast */
    1, 0, 2, 2, C_TIP,
    4, 2, 2, 1, C_BODY,
    2, 3, 5, 7, DHGR_WHITE,            /* rounded shell */
    1, 4, 7, 5, DHGR_WHITE,
    3, 4, 5, 5, DHGR_BLACK,            /* glass and two luminous eyes */
    4, 5, 1, 3, C_BODY,
    6, 5, 1, 3, C_BODY,
    0, 5, 2, 3, DHGR_ORANGE,           /* ear cap */
    1, 10, 7, 4, DHGR_DARKBLUE,       /* chassis */
    2, 10, 5, 3, C_BODY,
    4, 11, 2, 1, DHGR_WHITE,
    1, 11, 1, 2, DHGR_WHITE,          /* rear stabiliser */
    7, 9, 1, 5, C_CLAW,               /* open pincer */
    8, 9, 2, 1, C_CLAW,
    8, 13, 2, 1, C_CLAW,
    2, 14, 2, 2, C_JET,               /* hover jets */
    5, 14, 2, 2, C_JET,
    0, 11, 1, 2, DHGR_ORANGE,         /* exhaust only under lateral thrust */
};
const dhgr_shape_t drone_s = {DHGR_SHAPE_RECTS, DRONE_W, DRONE_ART_H, RECTS(drone_r) - 1, drone_r};
const dhgr_shape_t drone_jet_s = {DHGR_SHAPE_RECTS, DRONE_W, DRONE_ART_H, RECTS(drone_r), drone_r};

/* Both poses share the helmet, pack and suit. Only the boots and
 * the hand swing: first three rectangles at rest, last two in stride. */
static const unsigned char tech_r[] = {
    1, 13, 2, 3, DHGR_LIGHTBLUE,
    4, 13, 2, 3, DHGR_WHITE,
    6, 9, 1, 2, DHGR_WHITE,
    2, 0, 3, 7, DHGR_WHITE,            /* helmet */
    1, 1, 5, 5, DHGR_WHITE,
    3, 2, 4, 4, DHGR_DARKBLUE,         /* visor with a catchlight */
    4, 2, 3, 3, DHGR_AQUA,
    5, 2, 1, 1, DHGR_WHITE,
    1, 3, 1, 2, DHGR_BLUE,             /* headset */
    0, 7, 2, 5, DHGR_BLUE,             /* air tank */
    0, 7, 1, 4, DHGR_LIGHTBLUE,
    2, 7, 4, 6, DHGR_ORANGE,           /* pressure suit */
    2, 11, 4, 1, DHGR_BROWN,
    3, 8, 1, 2, DHGR_YELLOW,
    3, 13, 2, 3, DHGR_WHITE,
    4, 10, 2, 2, DHGR_WHITE,
};
const dhgr_shape_t tech_s = {DHGR_SHAPE_RECTS, SUIT_W, SUIT_H, RECTS(tech_r) - 2, tech_r};
const dhgr_shape_t tech_step_s = {DHGR_SHAPE_RECTS, SUIT_W, SUIT_H, RECTS(tech_r) - 3, tech_r + 15};

static const unsigned char cell_r[] = {
    0, 0, OBJ_W, OBJ_H, DHGR_YELLOW,    /* a power cell */
    1, 3, 5, 2, DHGR_ORANGE,
    2, 1, 3, 1, DHGR_WHITE,
};
static const unsigned char crate_r[] = {
    0, 0, OBJ_W, OBJ_H, DHGR_BROWN, 1, 1, 5, 1, DHGR_ORANGE, 3, 0, 1, OBJ_H, DHGR_GRAY2,
};
const dhgr_shape_t cell_s = {DHGR_SHAPE_RECTS, OBJ_W, OBJ_H, 3, cell_r};
const dhgr_shape_t crate_s = {DHGR_SHAPE_RECTS, OBJ_W, OBJ_H, 3, crate_r};
#pragma rodata-name (pop)

/* The tiles, 7 x 8 (zone.c T_*). Floor = the grate's first rectangle. */
static const unsigned char grate_r[] = {
    0, 0, 7, 8, DHGR_BLACK, 0, 1, 7, 1, DHGR_DARKBLUE, 0, 5, 7, 1, DHGR_DARKBLUE,
};
static const unsigned char wall_r[] = {
    0, 0, 7, 8, DHGR_DARKBLUE,         /* horizontal hull: bevel, inset, lip */
    0, 0, 7, 1, DHGR_LIGHTBLUE,
    0, 1, 7, 3, DHGR_GRAY1,
    0, 4, 7, 1, DHGR_BLACK,
    0, 6, 7, 1, DHGR_BLUE,
    5, 1, 1, 2, DHGR_DARKBLUE,         /* countersunk fastener */
    5, 1, 1, 1, DHGR_LIGHTBLUE,
};
static const unsigned char tunnel_r[] = {
    0, 0, 7, 8, DHGR_DARKBLUE,
    0, 0, 6, 7, DHGR_GRAY1,            /* hatch frame */
    0, 1, 1, 5, DHGR_LIGHTBLUE,
    5, 1, 1, 5, DHGR_LIGHTBLUE,
    2, 0, 3, 8, DHGR_BLACK,            /* a crawlway */
};
static const unsigned char rail_r[] = {
    0, 0, 7, 8, DHGR_DARKBLUE,         /* vertical support */
    0, 0, 1, 8, DHGR_LIGHTBLUE,
    1, 0, 2, 8, DHGR_GRAY1,
    3, 0, 1, 8, DHGR_BLACK,
    5, 0, 1, 8, DHGR_BLUE,
    1, 5, 2, 1, DHGR_DARKBLUE,
    1, 5, 1, 1, DHGR_LIGHTBLUE,
};
static const unsigned char joint_r[] = {
    0, 0, 7, 8, DHGR_DARKBLUE,         /* framed joint or inset lamp */
    0, 0, 6, 7, DHGR_GRAY1,
    1, 1, 5, 5, DHGR_BLACK,
    2, 2, 3, 3, DHGR_BLUE,
    1, 3, 5, 1, DHGR_AQUA,
};
static const unsigned char charger_r[] = {
    0, 0, 7, 8, DHGR_DARKGREEN, 3, 1, 1, 6, DHGR_GREEN, 2, 3, 3, 2, DHGR_GREEN,
};
/* Doors: a shutter (orange, or violet for the second group) or open
 * (black) between brown jambs; three rectangles each, overlapping here. */
static const unsigned char door_r[] = {
    1, 0, 5, 8, DHGR_ORANGE, 0, 0, 1, 8, DHGR_BROWN, 6, 0, 1, 8, DHGR_BROWN,
    1, 0, 5, 8, DHGR_BLACK, 0, 0, 1, 8, DHGR_BROWN, 6, 0, 1, 8, DHGR_BROWN,
    1, 0, 5, 8, DHGR_VIOLET,
};
/* Plates: brown (or magenta) while nothing presses them, yellow if so. */
static const unsigned char plate_r[] = {
    0, 0, 7, 8, DHGR_BLACK, 1, 2, 5, 4, DHGR_BROWN,
    0, 0, 7, 8, DHGR_BLACK, 1, 2, 5, 4, DHGR_YELLOW,
    0, 0, 7, 8, DHGR_BLACK, 1, 2, 5, 4, DHGR_MAGENTA,
};
const dhgr_shape_t tile_s[] = {
    {DHGR_SHAPE_RECTS, 7, 8, 1, grate_r},               /* 0 floor */
    {DHGR_SHAPE_RECTS, 7, 8, RECTS(wall_r), wall_r},    /* 1 wall */
    {DHGR_SHAPE_RECTS, 7, 8, 3, grate_r},               /* 2 grate */
    {DHGR_SHAPE_RECTS, 7, 8, 3, charger_r},             /* 3 charger */
    {DHGR_SHAPE_RECTS, 7, 8, 3, door_r},                /* 4 door, closed */
    {DHGR_SHAPE_RECTS, 7, 8, 2, plate_r},               /* 5 plate */
    {DHGR_SHAPE_RECTS, 7, 8, 3, door_r + 20},           /* 6 second door */
    {DHGR_SHAPE_RECTS, 7, 8, 2, plate_r + 20},          /* 7 second plate */
    {DHGR_SHAPE_RECTS, 7, 8, RECTS(tunnel_r), tunnel_r},   /* 8 tunnel */
    {DHGR_SHAPE_RECTS, 7, 8, RECTS(rail_r), rail_r},       /* 9 vertical wall */
    {DHGR_SHAPE_RECTS, 7, 8, RECTS(joint_r) - 1, joint_r}, /* 10 joint */
    {DHGR_SHAPE_RECTS, 7, 8, RECTS(joint_r), joint_r},     /* 11 lamp */
    {DHGR_SHAPE_RECTS, 7, 8, 3, door_r + 5},            /* 12 a door open */
    {DHGR_SHAPE_RECTS, 7, 8, 2, plate_r + 10},          /* 13 a plate pressed */
};
const dhgr_shape_t *tile_set[12];

/* src/sprites_asm.s: his shape and facing for act_x, act_y. */
extern const dhgr_shape_t *pose_s;
extern unsigned char pose_f;
void tech_pose(void);

/* The technician on the board screen (ui.c actor_show: background saved). */
void __fastcall__ tech_paint(unsigned char x, unsigned char y)
{
    static const unsigned char *r;
    static unsigned char n, rx;
    tech_pose();
    r = pose_s->data;
    for (n = pose_s->n; n; --n, r += 5) {
        rx = r[0];
        if (pose_f) rx = SUIT_W - rx - r[2];
        dhgr_fill_rect(x + rx, y + r[1], r[2], r[3], r[4]);
    }
}
