/* LIGHT3DBALL — original Light Corridor-inspired prototype. GPL-3.0.
 * World: square section 0..127, five courses up to 3072. Ball XY uses Q4.
 * Four swept axial substeps per tick. Rendering never drives collisions.
 */
#include "hgr.h"
#include "hgr_internal.h"
#include "apple2io.h"
#include "apple2frame.h"
#include "mouse.h"
#include "corridor.h"
#pragma rodata-name(push, "ASSETS")
#include "assets.h"
#include "background.h"
#include "levels.h"
#include "mousemap.h"
#pragma rodata-name(pop)

extern unsigned char line_x0, line_y0, line_x1, line_y1;
#pragma zpsym("line_x0")
#pragma zpsym("line_y0")
#pragma zpsym("line_x1")
#pragma zpsym("line_y1")
extern void fast_line(void), frame_mark(void);
extern void erase_scene(void), refresh_rays(void), scene_rectangle(void);
extern unsigned char *rect_cursor;
extern unsigned char scene_line_count, scene_clip_left, scene_clip_right;
extern unsigned char scene_clip_top, scene_clip_bottom;
extern void scene_line(void);
extern unsigned char ray_left_top, ray_left_bottom, ray_right_top, ray_right_bottom;
extern unsigned char ray_row0, ray_row1;
#pragma zpsym("rect_cursor")
#pragma zpsym("scene_line_count")
#pragma zpsym("scene_clip_left")
#pragma zpsym("scene_clip_right")
#pragma zpsym("scene_clip_top")
#pragma zpsym("scene_clip_bottom")
#pragma zpsym("ray_left_top")
#pragma zpsym("ray_left_bottom")
#pragma zpsym("ray_right_top")
#pragma zpsym("ray_right_bottom")
#pragma zpsym("ray_row0")
#pragma zpsym("ray_row1")

/* Exported state also supports deterministic emulator checks. */
int ball_x, ball_y, vel_x, vel_y, ball_z;
int camera_z;
signed char vel_z;
unsigned char paddle_x, paddle_y, lives, launched, advancing, paused, won;
unsigned char door_phase, ticks, hits, wall_hits, blocked;
unsigned frame_count;
unsigned char draw_page, mouse_enabled;
unsigned char level, level_slots, door_visible, aperture_moving;
int level_length, end_contact, camera_limit, plane;
/* levels.s: the opening of the last cell read, and the ball/paddle tests on
 * it. They index paddle_x/paddle_y and ball_x/ball_y as pairs. */
extern unsigned char aperture_l, aperture_r, aperture_t, aperture_b;
extern unsigned char bonus_x, bonus_y;
extern unsigned char panel_hit(void), bonus_hit(void);
extern unsigned char __fastcall__ clearance(unsigned char margin);
unsigned char bonus_taken;
/* The last image redrew the scene and took about twice as long. */
unsigned char scene_redrawn;
extern void __fastcall__ load_level(unsigned char number);
extern void __fastcall__ opening(unsigned char slot);

static unsigned char mouse_old, page_door[2], page_hud[2], page_bonus[2];
static unsigned char page_lives[2];
static unsigned char last_mouse_x, last_mouse_y;
static unsigned page_camera[2];
static unsigned char keyboard_advance;
static unsigned char dirty_hud;
static unsigned char hud_status;
static unsigned char sound_period, muted;
static char level_title[]="LIGHT3D L1 LIVES:4";
extern void __fastcall__ game_sound(unsigned char period);
extern void step_xy(void);
extern unsigned char paddle_contact(void);
extern int __fastcall__ aim_bias(int offset);
extern void __fastcall__ depth_gauge(unsigned char page);
/* render.s: draw page by patched row-table reads; HUD rows to page 1 and back. */
extern void __fastcall__ select_page(unsigned char page);
extern void hud_rows(void);
extern void pace_wait(void);
extern void __fastcall__ reset_gauge(unsigned char page);
static unsigned char scene_lines[2][128], scene_count[2];
static unsigned char old_rays[2][4];
unsigned char sx, sy, left, top, depth;
static unsigned char ball_size, bx, by;
#define project_x a2_corridor_x
#define project_y a2_corridor_y
#define perspective a2_corridor_select
extern void clip_ball(void);
extern void draw_paddle(void), restore_paddle(void);
extern void __fastcall__ shadow_draw(unsigned char page);
extern void __fastcall__ shadow_restore(unsigned char page);
extern unsigned char ball_clip_left, ball_clip_right;
extern unsigned char ball_clip_top, ball_clip_bottom;
#pragma zpsym("ball_clip_left")
#pragma zpsym("ball_clip_right")
#pragma zpsym("ball_clip_top")
#pragma zpsym("ball_clip_bottom")
static unsigned char paddle_screen_x, paddle_screen_y;

/* Geometry and shape used for each page's previous sprites. Restore in reverse
 * order before changing the background, so overlaps and size changes are safe. */
static const hgr_mspr_t *old_shape[2][2];
static unsigned old_x[2][2];
static unsigned char old_y[2][2];
#pragma bss-name(push, "LOWBSS")
/* The ball's stride * height, and the bytes draw_paddle really changes. */
static unsigned char ball_under[2][16];
static unsigned char paddle_under[2][136];
#pragma bss-name(pop)
static unsigned char *const under[2][2] = {
    {ball_under[0], paddle_under[0]}, {ball_under[1], paddle_under[1]}
};

static void position_waiting_ball(void)
{
    ball_x=(int)paddle_x<<4; ball_y=(int)paddle_y<<4;
    ball_z=camera_z+8;
}

/* Only reset or a lost life enters the waiting state. A paddle hit never
 * touches launched, and controls cannot recapture a ball that is in flight. */
static void prepare_ball(void)
{
    launched=0; advancing=0; keyboard_advance=0; blocked=0;
    position_waiting_ball();
    vel_x=0; vel_y=0; vel_z=1;
}

/* Within ten units of a panel the serve position (camera + 8) already
 * reaches its near face. Check the launch path before starting flight. */
static unsigned char serve_blocked(void)
{
    if ((camera_z&127)<118) return 0;
    opening(camera_z>>7);
    return clearance(2);
}

static void serve(void)
{
    if (launched || serve_blocked()) return;
    position_waiting_ball();
    blocked=0; launched=1; sound_period=64;
}

static void reset(void)
{
    load_level(level);
    end_contact=level_length-2; camera_limit=level_length-32;
    last_mouse_x=last_mouse_y=255;
    bonus_taken=0; scene_redrawn=0;
    camera_z=0; paddle_x=64; paddle_y=64; lives=4;
    paused=0; won=0; ticks=0; door_phase=0;
    frame_count=0; hits=0; wall_hits=0; blocked=0;
    page_camera[0]=page_camera[1]=0xFFFFu;
    page_door[0]=page_door[1]=255;
    dirty_hud=1; hud_status=255; page_hud[0]=page_hud[1]=0;
    sound_period=0;
    prepare_ball();
}

static unsigned char input(void)
{
    unsigned char extra, k=apple2_readkey();
    if (k>='a' && k<='z') k-=32;
    if (k==KC_ESC || k=='Q') return 0;
    if (k>='1' && k<='5') { level=k-'1'; reset(); }
    if (k=='R') { if (won && level==4) level=0; reset(); }
    if (k=='P') { paused=!paused; ++dirty_hud; }
    if (k=='M') muted=!muted;
    /* Sample the button even while paused: holding it through a pause must
     * not become a fresh serve edge when play resumes. */
    if (mouse_enabled) mouse_poll();
    if (won && level<4 && (k==KC_RET || k==' ' ||
        ((mouse_buttons&128) && !(mouse_old&128)))) {
        /* Bonus lives above the usual four are kept for the next course. */
        extra=lives; ++level; reset();
        if (extra>lives) lives=extra;
    }
    if (!paused && !won && lives) {
        if (mouse_enabled) {
            /* An idle mouse must leave keyboard movement on each axis intact. */
            if (mouse_x!=last_mouse_x) paddle_x=mouse_map_x[mouse_x];
            if (mouse_y!=last_mouse_y) paddle_y=mouse_map_y[mouse_y];
            last_mouse_x=mouse_x; last_mouse_y=mouse_y;
        }
        if (k=='J' || k==KC_LEFT) paddle_x-=3;
        if (k=='L' || k==KC_RIGHT) paddle_x+=3;
        if (k=='I' || k==KC_UP) paddle_y-=4;
        if (k=='K' || k==KC_DOWN) paddle_y+=4;
        if (paddle_x<8) paddle_x=8;
        if (paddle_x>120) paddle_x=120;
        if (paddle_y<12) paddle_y=12;
        if (paddle_y>116) paddle_y=116;
        if (k==' ' && launched) keyboard_advance=!keyboard_advance;
        if (mouse_enabled && (mouse_buttons&128) && !(mouse_old&128)) serve();
        advancing=keyboard_advance || (launched && mouse_enabled && (mouse_buttons & 128));
        if (k==KC_RET || (k==' ' && !launched)) serve();
    }
    if (mouse_enabled) mouse_old=mouse_buttons;
    return 1;
}

/* Axial substeps of the next tick: four, less when catching up. */
static unsigned char substeps=4;

static void tick(void)
{
    unsigned char step, i, old_wall_hits;
    int dx, dy;
    if (paused || won || !lives) return;
    /* Door changes every eight simulation ticks, independent of page parity.
     * A half tick (two substeps) counts every other time. */
    if (substeps==4 || (frame_count&1)) ++ticks;
    door_phase=(ticks>>3)&31;
    if (!launched) { position_waiting_ball(); blocked=serve_blocked(); return; }
    old_wall_hits=wall_hits;
    for (step=0; step<substeps; ++step) {
        step_xy();
        ball_z+=vel_z;
        /* Axial substeps are exactly +/-1. The packed 128-unit grid locates
         * both faces of any wall in constant time, even in a long course. */
        i=255;
        if (vel_z>0 && (ball_z&127)==126) i=ball_z>>7;
        if (vel_z<0 && (ball_z&127)==2 && ball_z>=128) i=(ball_z>>7)-1;
        if (i<level_slots && i>=(unsigned char)(camera_z>>7)) {
            opening(i);
            if (bonus_x) {
                if (bonus_hit()) {
                    bonus_taken=1; if (lives<9) ++lives;
                    ++dirty_hud; sound_period=16;
                }
            } else if (panel_hit()) {
                vel_z=-vel_z; ++wall_hits;
            }
        }
        if (vel_z<0 && ball_z<=camera_z+6) {
            dx=ball_x-((int)paddle_x<<4); dy=ball_y-((int)paddle_y<<4);
            if (paddle_contact()) {
                /* Preserve tangential motion on a central hit. Off-center
                 * impacts add a bounded aiming bias instead of replacing it. */
                vel_x+=aim_bias(dx); vel_y+=aim_bias(dy);
                if (vel_x>8) vel_x=8;
                if (vel_x<-8) vel_x=-8;
                if (vel_y>8) vel_y=8;
                if (vel_y<-8) vel_y=-8;
                vel_z=1; ball_z=camera_z+7; ++hits; sound_period=40;
            } else {
                --lives; ++dirty_hud; prepare_ball(); sound_period=200; return;
            }
        }
        /* The ball wins by hitting the marked cell on the back wall.
         * A miss reflects off the wall, allowing another aimed return. */
        if (vel_z>0 && ball_z>=end_contact) {
            if (camera_z>=level_length-256 && ball_x>=896 && ball_x<=1152 && ball_y>=896 && ball_y<=1152) {
                won=1; advancing=0; keyboard_advance=0; ++dirty_hud;
                ball_z=end_contact; sound_period=24; return;
            }
            ball_z=end_contact+end_contact-ball_z; vel_z=-1; ++wall_hits;
        }
    }
    if (wall_hits!=old_wall_hits && !sound_period) sound_period=112;
    blocked=0;
    if (advancing && ball_z>camera_z+12) {
        if ((camera_z&127)>=118) {
            opening(camera_z>>7);
            /* A side opening reaches the corridor edge: only solid panel
             * edges block the paddle, not the open side of the passage. */
            blocked=clearance(14);
        }
        if (!blocked && camera_z<camera_limit) camera_z+=2;
    }
}

/* An image that redraws the corridor lasts about two still ones. Give the
 * ball and the doors a second tick then, so that they keep the same speed on
 * screen whether the player advances or not. The player moves once. */
void physics(void)
{
    unsigned char hold;
    if (scene_redrawn) {
        scene_redrawn=0;
        hold=advancing; advancing=0;
        substeps=2; tick(); substeps=4;
        if (launched && !won) advancing=hold;
    }
    tick();
}

/* Outline of the whole section at the selected depth; callers narrow it. */
static void section(void)
{
    line_x0=left; line_x1=left+sx; line_y0=top; line_y1=top+sy;
}

#define LOWER(v,n) if ((n)<(v)) (v)=(n)
#define RAISE(v,n) if ((n)>(v)) (v)=(n)

static void scene(unsigned char pg)
{
    unsigned char i, a, b, bottom, first=(unsigned char)(camera_z>>7), last=first+4;
    if (last>level_slots) last=level_slots;
    door_visible=0;
    perspective(level_length-camera_z);
    ray_left_top=ray_right_top=top;
    ray_left_bottom=ray_right_bottom=top+sy;
    for (i=first; i<last; ++i) {
        opening(i);
        door_visible|=aperture_moving;
        perspective(plane-camera_z);
        bottom=top+sy;
        /* Each diagonal hides from its first covered row to the centre. A
         * floor or ceiling panel covers both sides over its own rows. */
        if (aperture_l) {
            LOWER(ray_left_top,top); RAISE(ray_left_bottom,bottom);
        }
        if (aperture_r<127) {
            LOWER(ray_right_top,top); RAISE(ray_right_bottom,bottom);
        }
        if (aperture_t) {
            a=project_y(aperture_t);
            LOWER(ray_left_top,top); RAISE(ray_left_bottom,a);
            LOWER(ray_right_top,top); RAISE(ray_right_bottom,a);
        }
        if (aperture_b<127) {
            a=project_y(aperture_b);
            LOWER(ray_left_top,a); RAISE(ray_left_bottom,bottom);
            LOWER(ray_right_top,a); RAISE(ray_right_bottom,bottom);
        }
        /* A broad panel can also cover the opposite corridor diagonal.
         * Clip at its actual raster intersection, not just its own side. */
        if (aperture_l) {
            a=project_x(aperture_l);
            if (a>140) {
                b=ray_upper_y[254-a];
                LOWER(ray_right_top,b); b=160-b; RAISE(ray_right_bottom,b);
            }
        }
        if (aperture_r<127) {
            a=project_x(aperture_r);
            if (a<116) {
                b=ray_upper_y[a-2];
                LOWER(ray_left_top,b); b=160-b; RAISE(ray_left_bottom,b);
            }
        }
    }
    rect_cursor=scene_lines[pg];
    scene_line_count=scene_count[pg];
    erase_scene();
    if (page_camera[pg]==0xFFFFu) {
        ray_row0=0; ray_row1=159; refresh_rays();
    } else {
        /* Only rows whose visibility changed need their old rays removed. */
        if (ray_left_top!=old_rays[pg][0]) {
            ray_row0=ray_left_top<old_rays[pg][0] ? ray_left_top : old_rays[pg][0];
            ray_row1=(ray_left_top>old_rays[pg][0] ? ray_left_top : old_rays[pg][0])-1;
            refresh_rays();
        }
        if (ray_left_bottom!=old_rays[pg][1]) {
            ray_row0=(ray_left_bottom<old_rays[pg][1] ? ray_left_bottom : old_rays[pg][1])+1;
            ray_row1=ray_left_bottom>old_rays[pg][1] ? ray_left_bottom : old_rays[pg][1];
            refresh_rays();
        }
        if (ray_right_top!=old_rays[pg][2]) {
            ray_row0=ray_right_top<old_rays[pg][2] ? ray_right_top : old_rays[pg][2];
            ray_row1=(ray_right_top>old_rays[pg][2] ? ray_right_top : old_rays[pg][2])-1;
            refresh_rays();
        }
        if (ray_right_bottom!=old_rays[pg][3]) {
            ray_row0=(ray_right_bottom<old_rays[pg][3] ? ray_right_bottom : old_rays[pg][3])+1;
            ray_row1=ray_right_bottom>old_rays[pg][3] ? ray_right_bottom : old_rays[pg][3];
            refresh_rays();
        }
    }
    old_rays[pg][0]=ray_left_top; old_rays[pg][1]=ray_left_bottom;
    old_rays[pg][2]=ray_right_top; old_rays[pg][3]=ray_right_bottom;
    rect_cursor=scene_lines[pg];
    scene_clip_left=0; scene_clip_right=255;
    scene_clip_top=0; scene_clip_bottom=159;
    /* Near-to-far visibility windows: hidden strokes are never drawn. */
    for (i=first; i<last; ++i) {
        opening(i); perspective(plane-camera_z);
        if (aperture_l) {
            a=project_x(aperture_l);
            section(); line_x1=a; scene_rectangle();
            if (a>=scene_clip_left) scene_clip_left=a+1;
        }
        if (aperture_r<127) {
            b=project_x(aperture_r);
            section(); line_x0=b; scene_rectangle();
            if (b<=scene_clip_right) scene_clip_right=b-1;
        }
        if (aperture_t) {
            a=project_y(aperture_t);
            section(); line_y1=a; scene_rectangle();
            if (a>=scene_clip_top) scene_clip_top=a+1;
        }
        if (aperture_b<127) {
            b=project_y(aperture_b);
            section(); line_y0=b; scene_rectangle();
            if (b<=scene_clip_bottom) scene_clip_bottom=b-1;
        }
        if (bonus_x) {
            /* A box with a plus sign: hides nothing, so no window change. */
            line_x0=a=project_x(bonus_x-8); line_x1=b=project_x(bonus_x+8);
            line_y0=project_y(bonus_y-8); line_y1=project_y(bonus_y+8);
            scene_rectangle();
            line_x0=a; line_x1=b;
            line_y0=line_y1=project_y(bonus_y);
            scene_line();
            line_x0=line_x1=project_x(bonus_x);
            line_y0=project_y(bonus_y-8); line_y1=project_y(bonus_y+8);
            scene_line();
        }
    }
    perspective(level_length-camera_z);
    section(); scene_rectangle();
    if (level_length-camera_z<=256) {
        line_x0=project_x(54); line_x1=project_x(74);
        line_y0=project_y(54); line_y1=project_y(74);
        scene_rectangle();
    }
    scene_count[pg]=(rect_cursor-scene_lines[pg])>>2;
}

static void restore(unsigned char pg)
{
    signed char id;
    for (id=1; id>=0; --id) {
        if (!old_shape[pg][id]) continue;
        hgr_ms_x=old_x[pg][id]; hgr_ms_y=old_y[pg][id];
        hgr_ms_spr=old_shape[pg][id]; hgr_ms_under=under[pg][id];
        if (id) restore_paddle(); else hgr_ms_restore_run();
        old_shape[pg][id]=0;
    }
    shadow_restore(pg);
}

static void sprite(unsigned char pg, unsigned char id, unsigned char x,
                   unsigned char y, const hgr_mspr_t *shape)
{
    hgr_ms_x=x; hgr_ms_y=y; hgr_ms_spr=shape; hgr_ms_under=under[pg][id];
    if (id) draw_paddle(); else hgr_msu_run();
    old_shape[pg][id]=shape; old_x[pg][id]=x; old_y[pg][id]=y;
}

static char *const blocked_text[4]={
    "BLOCKED:MOVE LEFT", "BLOCKED:MOVE RIGHT", "BLOCKED:MOVE UP", "BLOCKED:MOVE DOWN"
};

static void hud(unsigned char pg)
{
    unsigned char status=won ? 5 : !lives ? 4 : paused ? 3 : blocked ? blocked+8 :
        !launched ? 0 : 1;
    if (hud_status!=status) { hud_status=status; ++dirty_hud; }
    if (page_hud[pg]==dirty_hud) return;
    if (!pg) hud_rows();
    level_title[9]='1'+level;
    level_title[17]='0'+lives;
    /* The full panel only after a reset; then the changed line alone. */
    if (!page_hud[pg]) {
        hgr_fill_rect(160,32,0,40,0);
        hgr_puts8(7,182,"1-5:LEVEL P:PAUSE M:SOUND Q:QUIT");
        reset_gauge(pg);
        page_lives[pg]=0;
    } else hgr_fill_rect(170,8,0,40,0);
    if (page_lives[pg]!=lives+1) {
        page_lives[pg]=lives+1;
        hgr_fill_rect(160,8,0,23,0);
        hgr_puts8(7,160,level_title);
    }
    hgr_puts8(7,170,status==5 ? (level<4 ? "TARGET HIT! CLICK/RETURN" : "FINAL CLEAR! R:NEW GAME") : status==4 ? "GAME OVER  R:RESTART" :
        status==3 ? "PAUSED  P:RESUME" : status==0 ?
        (mouse_enabled ? "CLICK:SERVE  MOVE MOUSE" : "RETURN:SERVE  IJKL:MOVE") :
        status>8 ? blocked_text[status-9] : "");
    if (!pg) hud_rows();
    page_hud[pg]=dirty_hud;
}

void render(void)
{
    unsigned char pg=draw_page-1, i, edge, ground, first=(unsigned char)(camera_z>>7), last=first+4;
    int dist;
    select_page(draw_page);
    restore(pg);
    /* Cache the exact pose used to draw each page. A four-unit cache key
     * retained different two-unit projections on alternating pages at rest. */
    if (page_camera[pg]!=(unsigned)camera_z || page_bonus[pg]!=bonus_taken ||
        (door_visible && page_door[pg]!=door_phase)) {
        scene(pg); page_camera[pg]=(unsigned)camera_z; page_door[pg]=door_phase;
        page_bonus[pg]=bonus_taken; scene_redrawn=1;
    }
    dist=ball_z-camera_z;
    if (dist<0) dist=0;
    perspective(dist);
    ball_size=depth<32 ? 2 : depth<64 ? 1 : 0;
    bx=project_x(ball_x>>4); by=project_y(ball_y>>4); ground=top+sy;
    /* Intersect the nearer openings. Clip the sprite's actual pixels instead
     * of making the whole sphere vanish when its centre crosses an edge. */
    ball_clip_left=0; ball_clip_right=255;
    ball_clip_top=0; ball_clip_bottom=159;
    if (last>level_slots) last=level_slots;
    for (i=first; i<last; ++i) {
        opening(i);
        if (plane>=ball_z) continue;
        perspective(plane-camera_z);
        if (aperture_l) {
            edge=project_x(aperture_l)+1;
            if (edge>ball_clip_left) ball_clip_left=edge;
        }
        if (aperture_r<127) {
            edge=project_x(aperture_r)-1;
            if (edge<ball_clip_right) ball_clip_right=edge;
        }
        if (aperture_t) {
            edge=project_y(aperture_t)+1;
            if (edge>ball_clip_top) ball_clip_top=edge;
        }
        if (aperture_b<127) {
            edge=project_y(aperture_b)-1;
            if (edge<ball_clip_bottom) ball_clip_bottom=edge;
        }
    }
    i=balls[ball_size]->h>>1;
    /* The shadow on the floor, straight below the ball, shows its depth. A
     * nearer panel hides it like the ball. */
    if (lives && ground<=ball_clip_bottom) {
        line_x0=bx-i; line_x1=bx+i-1; line_y0=line_y1=ground;
        if (line_x0<ball_clip_left) line_x0=ball_clip_left;
        if (line_x1>ball_clip_right) line_x1=ball_clip_right;
        if (line_x0<=line_x1) shadow_draw(pg);
    }
    if (ball_clip_left<=ball_clip_right && ball_clip_top<=ball_clip_bottom && lives) {
        sprite(pg,0,bx-i,by-i,balls[ball_size]);
        clip_ball();
    }
    perspective(4);
    paddle_screen_x=project_x(paddle_x)-24;
    paddle_screen_y=project_y(paddle_y)-14;
    sprite(pg,1,paddle_screen_x,paddle_screen_y,&paddle);
    hud(pg);
    depth_gauge(pg);
    if (sound_period) {
        if (!muted) game_sound(sound_period);
        sound_period=0;
    }
    if (!scene_redrawn && !a2_frame_mode()) pace_wait();
    a2_frame_wait();
    hgr_show_page(); draw_page=3-draw_page;
    ++frame_count; frame_mark();
}

void main(void)
{
    unsigned char i;
    /* Before hgr_init: the AppleMouse INITMOUSE firmware selects TEXT and LORES. */
    mouse_enabled=mouse_init();
    mouse_old=mouse_buttons;
    hgr_init();
    hgr_build_tables(); /* Native wireframe renderer reads the shared X tables. */
    /* Leaves _hgr_rowhi on page 2 for good: select_page relies on it. */
    for (i=1; i<=2; ++i) { hgr_set_draw_page(i); hgr_clear(0); }
    a2_frame_init(); a2_frame_set_delay(1);
    old_shape[0][0]=old_shape[0][1]=old_shape[1][0]=old_shape[1][1]=0;
    draw_page=2; reset();
    while (input()) { physics(); render(); }
    mouse_close(); hgr_text_restore();
}
