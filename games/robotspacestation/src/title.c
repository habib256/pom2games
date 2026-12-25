/* Robot Space Station — the title screen: the station among the stars and
 * the missions, won, next or still locked. */
#include <string.h>
#include "apple2frame.h"
#include "dhgr.h"
#include "sim.h"
#include "ui.h"
#include "zone.h"
#include "title.h"
#include "orbit.h"

#define LIST_Y 92u              /* mission m on row LIST_Y + 9 * (m % LIST_N), */
#define LIST_N 7u               /* column 72 * (m / LIST_N): two columns */
#define LIST_DX 72u

/* Each half of the title illustration is 35 colour pixels (20 bytes)
 * wide. Stage the rows outside the video pages in the idle disk buffer. */
extern unsigned char iobuf[1024];

static void panel(unsigned char bx, const unsigned char *data)
{
    static unsigned char y;
    for (y = 4u; y < 76u; y += 24u) {
        memcpy(iobuf, data, 480);
        dhgr_write_block(bx, y, 20, 24, iobuf, 20);
        data += 480;
        ui_latch();
    }
}

/* Each scanline of a title letter is an eight-bit mask. At the DHGR
 * aspect ratio, double the rows and keep one shadow pixel below. */
static const unsigned char glyphs[][7] = {
    {0xfc,0xc6,0xc6,0xfc,0xd8,0xcc,0xc6},  /* R */
    {0x7e,0xc3,0xc3,0xc3,0xc3,0xc3,0x7e},  /* O */
    {0xfc,0xc6,0xc6,0xfc,0xc3,0xc3,0xfe},  /* B */
    {0xff,0xff,0x18,0x18,0x18,0x18,0x18},  /* T */
    {0x7f,0xc0,0xc0,0x7e,0x03,0x03,0xfe},  /* S */
    {0xfe,0xc3,0xc3,0xfe,0xc0,0xc0,0xc0},  /* P */
    {0x3c,0x66,0xc3,0xc3,0xff,0xc3,0xc3},  /* A */
    {0x7e,0xc3,0xc0,0xc0,0xc0,0xc3,0x7e},  /* C */
    {0xff,0xc0,0xc0,0xfc,0xc0,0xc0,0xff},  /* E */
    {0x7e,0x18,0x18,0x18,0x18,0x18,0x7e},  /* I */
    {0xc3,0xe3,0xf3,0xdb,0xcf,0xc7,0xc3},  /* N */
    {0xc3,0xc3,0xc3,0xc3,0x66,0x3c,0x18},  /* V */
    {0x18,0x18,0x18,0x18,0x18,0x00,0x18},  /* ! */
};
static const unsigned char robot[] = {0,1,2,1,3};
static const unsigned char space[] = {4,5,6,7,8};
static const unsigned char station[] = {4,3,6,3,9,1,10};
static const unsigned char bravo[] = {2,0,6,11,1,12};

static void big_text(const unsigned char *word, unsigned char n, unsigned char y,
                     unsigned char color)
{
    static const unsigned char *g;
    static unsigned char x, r, bits, xx, yy, start;
    x = 71u - 5u * n;
    do {
        g = glyphs[*word++];
        for (r = 0u; r < 7u; ++r) {
            xx = x; yy = y + 2u * r;
            bits = g[r];
            while (bits) {
                while (!(bits & 128u)) { bits <<= 1; ++xx; }
                start = xx;
                while (bits & 128u) { bits <<= 1; ++xx; }
                dhgr_fill_rect(start, yy + 2u, xx - start, 2, DHGR_DARKBLUE);
                dhgr_fill_rect(start, yy, xx - start, 2, color);
            }
        }
        x += 10u;
        ui_latch();
    } while (--n);
}

static void star(unsigned char x, unsigned char y)
{
    dhgr_fill_rect(x, y - 2u, 1, 5, DHGR_BLUE);
    dhgr_fill_rect(x - 1u, y, 3, 1, DHGR_WHITE);
}

/* Fourteen missions a page (PAGE on the title turns them). */
#define PAGE_N (2u * LIST_N)
unsigned char title_page;

static void backdrop(void)
{
    panel(0, orbit);
    panel(60, orbit + sizeof orbit / 2);
    star(3, 13);
    star(33, 22);
    star(26, 64);
    star(104, 7);
    star(136, 49);
}

static void centered(const char *line, unsigned char y)
{
    static unsigned char n;
    for (n = 0u; line[n]; ++n) {}
    dhgr_puts_small(line, (140u - 5u * n) / 2u, y);
}

static void caption(unsigned char id, unsigned char y)
{
    text_open(id);
    text_line();
    centered(text_buf, y);
}

/* About 2.5 seconds at 60 Hz. Keep polling during the countdown so
 * taps here cannot start a walk or press a button in the next room. */
extern unsigned char saved_ok;
void __fastcall__ victory_show(const char *score)
{
    static unsigned char next, frame;
    next = mission + 1u;
    title_page = next >= PAGE_N;
    screen_clear();
    backdrop();
    big_text(bravo, sizeof bravo, 25u, DHGR_YELLOW);
    caption(T_H_WON, 51u);
    dhgr_fill_rect(0, 77, 140, 1, DHGR_DARKBLUE);
    centered(score, 88u);
    if (!saved_ok) caption(T_WON_NS, 99u);
    if (next < mission_count()) {
        caption(T_H_NEXT, 117u);
        caption(T_NAME + next, 130u);
        caption(T_GOAL_DRONE + mission_goal(next), 150u);
    } else {
        caption(T_ALL_DONE, 132u);
    }
    dhgr_fill_rect(10, 174, 120, 3, DHGR_DARKBLUE);
    sfx(SFX_WIN);
    a2_frame_set_delay(A2_FRAME_DEFAULT_DELAY);
    for (frame = 0u; frame < 150u; ++frame) {
        a2_frame_wait();
        ui_poll();
        hide();
        if (key == 0x11u) break;
        if (frame % 5u == 0u)
            dhgr_fill_rect(10u + frame / 5u * 4u, 174, 4, 3, DHGR_AQUA);
    }
    a2_frame_set_delay(40u);
}

void title_draw(void)
{
    static unsigned char m, k, x, y;
    static char num[2];
    backdrop();
    big_text(robot, sizeof robot, 9, DHGR_WHITE);
    big_text(space, sizeof space, 30, DHGR_AQUA);
    big_text(station, sizeof station, 51, DHGR_ORANGE);
    dhgr_fill_rect(0, 77, 140, 1, DHGR_DARKBLUE);
    dhgr_fill_rect(0, 88, 140, 1, DHGR_DARKBLUE);
    text_at(title_page ? T_H_MISSIONS2 : T_H_MISSIONS, 0, LIST_Y - 10u);
    num[1] = 0;
    for (m = title_page * PAGE_N, k = 0u; m < mission_count() && k < PAGE_N; ++m, ++k) {
        y = LIST_Y + (k % LIST_N) * 9u;
        x = k < LIST_N ? 0u : LIST_DX;
        /* green: won, orange: the next, gray: locked */
        dhgr_fill_rect(x, y, 5, 5, m < persist.reached ? DHGR_GREEN
                       : m == persist.reached ? DHGR_ORANGE : DHGR_GRAY1);
        num[0] = m < 9u ? '1' + m : '0';            /* its key (10: 0; */
        if (m < 10u) dhgr_puts_small(num, x + 8u, y);   /* none after) */
        if (m <= persist.reached) text_at(T_NAME + m, x + 15u, y);
    }
}

/* The mission on row y, column x (also locked ones), or NONE. */
unsigned char __fastcall__ title_row_at(unsigned char x, unsigned char y)
{
    static unsigned char m;
    if (y < LIST_Y - 2u) return NONE;
    m = (unsigned char)(y - LIST_Y + 2u) / 9u;
    if (m >= LIST_N) return NONE;
    if (x >= LIST_DX) m += LIST_N;
    m += title_page * PAGE_N;
    return m < mission_count() ? m : NONE;
}

unsigned char __fastcall__ title_mission_at(unsigned char x, unsigned char y)
{
    x = title_row_at(x, y);
    return x <= persist.reached ? x : NONE;
}

