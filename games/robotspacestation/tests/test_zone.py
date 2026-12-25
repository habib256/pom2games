#!/usr/bin/env python3
"""The test zone on an enhanced //e with an AppleMouse, or a //c (a2shot);
clicks go through the game's test hook (src/ui.c test_click).

1. Mission 1 from a fresh disk: walk into the drone, wire a NOT to its
   west thruster, step it (positions against tools/model.py), run it to the
   charger: won, saved, congratulations then mission 2 without a click.
2. Mission 4 from a save file made by the model (missions 1-3 won): wire the
   fetch-the-cell board from the inside, run it: the drone grabs the cell,
   brings it back and lets it go on the charger, tick for tick like the
   model.
3. The overlays: the window holds the right code on each screen.
4. Write-once (dev/lib/hgrc dhgr_spr_*): missions 4 and 7 running with
   their solutions, the technician walking and the pointer moving in the
   room: during each compositor update every byte of page 1 is stored at
   most once (aux stores with IRQs masked), and nothing else stores into
   the room's rows."""
import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / 'tests'))
sys.path.insert(0, str(HERE / 'tools'))
from test_lab import POKE, SYNC, BOOT, title, MACHINE, SHOTS, PALETTE, cell, check, click, idle, pin_in, pin_out, run
import a2test
from apple2img import dhgr_to_rgb
from model import (AND, BEST_SLOTS, CHIP0, NONE, FLIP, NOT, OR, MISSIONS, SAVE_SIZE, Board, Chip, Zone, compile_board, layout_bytes,
                   WALL, room_start, room_tiles, save_bytes)

ROOM_Y = 10
WALK = 'wait:80'                # the technician crosses the board
EMPTY = [Chip() for _ in range(8)]


def zone_button(i):
    """RUN 0-14, STEP 18-37, RESET 41-65, GOAL 69-88, MENU 92-111 /
    EXIT 41-60 (src/main.c)."""
    return click((6, 36, 60, 88, 110)[i], 167)


def brief_play():
    """PLAY on a briefing."""
    return click(8, 167) + ['wait:120']


def victory(L, limit=3000):
    """Capture the winning turn after the save, before the next room loads."""
    return [L.until('_mission_complete', limit), idle(L, 3000)]


def after_victory(L):
    """No clicks or keys. Allow for the timer and the new screen drawing."""
    return ['wait:320', idle(L, 3000)]


def inside(*points):
    """Board clicks inside: the technician walks to each one first, then the
    board is redrawn (the main loop idle again: SYNC)."""
    return [s for p in points for s in click(*p) + [WALK] + SYNC]


def src(k):
    """Source k on its row; the power (source 7) on row 6."""
    return 11, 17 + 18 * (6 if k == 7 else k) + 5


def sink(k):
    """Sink k on its row: the thrusters are shown as motors by where they
    send the drone (thruster N, sink 0, is MOTOR S on row 2)."""
    return 128, 17 + 18 * (k ^ 2 if k < 4 else k) + 5


def enter_drone(L, mission):
    x, y = room_start('D', MISSIONS[mission][2])
    return click(x + 5, y + ROOM_Y + 6) + ['wait:150', idle(L), L.peek('_screen')]


GAME_PO = HERE.parents[1] / 'dist/ROBOTSTATION.po'     # main(): --disk


def disk_with_save(data, name, rooms=True):
    """The game's volume plus an RSS.SAVE file (data None: none); rooms
    False drops RSS.ROOMS."""
    out = HERE / 'build' / f'{name}.po'
    return a2test.prodos_variant(GAME_PO, out, replace={} if data is None else {'RSS.SAVE#060000': data},
                                 drop=() if rooms else ('RSS.ROOMS',))


def room_art(disk):
    """Only walls can have alternate skins in the packed room data."""
    data = a2test.prodos_files(disk)['RSS.ROOMS'][2]
    seen = set()
    for m, (name, _, room) in enumerate(MISSIONS):
        packed = data[m * 256 + 19:m * 256 + 199]
        tiles = [t for b in packed for t in (b & 15, b >> 4)]
        seen.update(tiles)
        logical = bytes(WALL if t in (9, 10, 11) else t for t in tiles)
        if logical != room_tiles(room):
            return check(f'{name} collision map', logical, room_tiles(room))
    return check('hull panels, joints and lamps preserve all mission maps',
                 bytes([seen.issuperset((WALL, 9, 10, 11))]), b'\x01')


def mission_one(disk, L):
    fails = 0
    steps = [BOOT] + title(0) + [idle(L), L.peek('_screen'), L.peek('_mission')]
    steps += ['ram:main:2000:8192', 'ram:aux:2000:8192']
    # Click on the raised aerial, above the drone's collision box.
    dx, dy = room_start('D', MISSIONS[0][2])
    dy += ROOM_Y
    steps += click(dx + 2, dy - 4) + ['wait:150', idle(L), L.peek('_screen')]
    steps += click(PALETTE[NOT], 156) + inside(cell(0, 0)) + inside(pin_out(0, 0), sink(3))
    steps += [idle(L), L.peek('_wires', 4)]
    steps += ['key:P', 'wait:2', idle(L)] * 5 + [L.peek('_drone_x'), L.peek('_drone_y')]
    steps += ['key:M'] + victory(L) + [L.peek('_drone_x'), L.peek('_drone_y'), L.peek('_won', 2),
              L.peek('_persist', 5), L.peek('_screen'), 'wait:75', idle(L), f'shot:{SHOTS}/m1_won.png']
    steps += after_victory(L) + [L.peek('_screen'), L.peek('_mission'), L.peek('_won'),
                                 L.peek('_running'), L.peek('_wires', 4), f'shot:{SHOTS}/m2.png']
    r = run(disk, steps)
    screens = [r.mem(L['_screen'], 1, n)[0] for n in range(4)]
    pixels = dhgr_to_rgb(r.mem(0x2000, 8192), r.mem(0x2000, 8192, 1), range(16))
    tx, ty = room_start('T', MISSIONS[0][2])
    ty += ROOM_Y
    fails += check('helmet, visor, boots and both drone eyes at spawn',
                   bytes([pixels[ty - 7][tx + 2], pixels[ty - 4][tx + 3],
                          pixels[ty + 8][tx], pixels[ty + 8][tx + 3],
                          pixels[dy + 2][dx + 4], pixels[dy + 2][dx + 6]]),
                   bytes([15, 14, 7, 15, 7, 7]))

    b = Board()
    i = b.place(NOT, 0, 0)
    b.connect(8 + i * 4, 3)
    z = Zone(0, compile_board(b, EMPTY))
    for _ in range(5):
        z.tick()
    fails += check('zone -> drone -> congratulations -> zone', bytes(screens), bytes((1, 2, 6, 1)))
    fails += check('wired inside', r.mem(L['_wires'], 4)[3:], bytes((8 + i * 4,)))
    fails += check('5 turns', (r.mem(L['_drone_x'], 1, 0) + r.mem(L['_drone_y'], 1, 0)), bytes((z.x, z.y)))
    t = 5
    while not z.won():
        z.tick()
        t += 1
    fails += check(f'on the charger (turn {t})', (r.mem(L['_drone_x'], 1, 1) + r.mem(L['_drone_y'], 1, 1)), bytes((z.x, z.y)))
    fails += check('won and saved', r.mem(L['_won'], 2), b'\x01\x01')
    fails += check('mission 1 recorded', r.mem(L['_persist'], 5), b'RSS3\x01')
    fails += check('automatic mission 2, motors stopped, wiring kept',
                   r.mem(L['_mission'], 1, 1) + r.mem(L['_won'], 1, 1) + r.mem(L['_running'], 1)
                   + r.mem(L['_wires'], 4, 1), bytes((1, 0, 0)) + r.mem(L['_wires'], 4))
    return fails


def fetch_board():
    """tests/test_model.py solution(3), placed in the same order."""
    b = Board()
    f = b.place(FLIP, 1, 0)
    k = b.place(NOT, 2, 0)
    j = b.place(NOT, 2, 1)
    a = b.place(AND, 3, 1)
    out = lambda i: 8 + i * 4
    b.connect(1, out(f))
    b.connect(out(f), out(k))
    b.connect(out(k), 3)
    b.connect(out(f), 1)
    b.connect(3, out(j))
    b.connect(out(f), out(a))
    b.connect(out(j), out(a) + 1)
    b.connect(out(a), 4)
    return b


def mission_four(disk, L):
    fails = 0
    steps = [BOOT] + title(0) + ['wait:20', 'key:4', 'wait:120', idle(L),
                                          L.peek('_mission'), f'shot:{SHOTS}/m4.png']
    steps += enter_drone(L, 3)
    steps += click(PALETTE[FLIP], 156) + inside(cell(1, 0))
    steps += click(PALETTE[NOT], 156) + inside(cell(2, 0), cell(2, 1))
    steps += click(PALETTE[AND], 156) + inside(cell(3, 1))
    steps += inside(src(1), pin_in(1, 0, 9), pin_out(1, 0), pin_in(2, 0, 12),
                    pin_out(2, 0), sink(3), pin_out(1, 0), sink(1),
                    src(3), pin_in(2, 1, 12), pin_out(1, 0), pin_in(3, 1, 9),
                    pin_out(2, 1), pin_in(3, 1, 16), pin_out(3, 1), sink(4))
    steps += [idle(L), L.peek('_parts', 48), L.peek('_wires', 72),
              f'shot:{SHOTS}/m4_inside.png', 'ram:main:2000:8192', 'ram:aux:2000:8192']
    steps += ['key:M'] + victory(L) + [L.peek('_drone_x'), L.peek('_drone_y'), L.peek('_obj_x', 1),
              L.peek('_obj_y', 1), L.peek('_holding'), L.peek('_won', 2),
              L.peek('_persist', SAVE_SIZE), L.peek('_sfx_count'), L.peek('_sound_on')]
    steps += [f'shot:{SHOTS}/m4_won.png'] + after_victory(L) + [L.peek('_mission')]
    steps += ['key:S', 'wait:30', idle(L), L.peek('_sound_on')]
    r = run(disk, steps)

    b = fetch_board()
    z = Zone(3, compile_board(b, EMPTY))
    t = 0
    while not z.won() and t < 2000:
        z.tick()
        t += 1
    fails += check('key 4: mission 4', r.mem(L['_mission'], 1), b'\x03')
    fails += check('fetch board wired', r.mem(L['_parts'], 48) + r.mem(L['_wires'], 72),
                   layout_bytes(b))
    # The pointer is over CLAW. Only its wire from the AND should light
    # up, even as it crosses the blue west motor wire.
    pixels = dhgr_to_rgb(r.mem(0x2000, 8192), r.mem(0x2000, 8192, 1), range(16))
    # Compare the white letters under the symbols to their toolbox buttons.
    def letters(x, y):
        return bytes(c == 15 for row in pixels[y:y + 5] for c in row[x:x + 14])
    fails += check('drone AND, NOT and MEM labels match the toolbox',
                   letters(84, 58) + letters(62, 32) + letters(40, 22),
                   letters(1, 154) + letters(49, 154) + letters(65, 154))
    fails += check('gate colours and OFF indicator for the claw',
                   bytes((pixels[44][87], pixels[18][64], pixels[18][41],
                          pixels[7][50], pixels[7][80])), bytes((12, 13, 7, 15, 0)))
    fails += check('claw trace through the motor wire',
                   bytes((pixels[50][103], pixels[76][103], pixels[94][119],
                          any(all(pixels[y][x] == (6 if y % 16 < 4 else 15) for y in range(52, 94))
                              for x in range(103, 121)))),
                   bytes((15, 6, 15, 1)))
    fails += check(f'drone back (turn {t})', (r.mem(L['_drone_x'], 1) + r.mem(L['_drone_y'], 1)), bytes((z.x, z.y)))
    fails += check('cell on the charger', r.mem(L['_obj_x'], 1) + r.mem(L['_obj_y'], 1),
                   bytes(z.objects[0][1:]))
    fails += check('cell let go', r.mem(L['_holding'], 1), b'\xff')
    fails += check('won and saved', r.mem(L['_won'], 2), b'\x01\x01')
    fails += check('mission 4 recorded', r.mem(L['_persist'], 5), b'RSS3\x04')
    fails += check('cell delivered inside A, straight to mission 5', r.mem(L['_mission'], 1, 1), b'\x04')
    best = r.mem(L['_persist'], SAVE_SIZE)[SAVE_SIZE - BEST_SLOTS:]
    fails += check('its record: 4 gates (+ 1)', best[:5], bytes((0, 0, 0, 5, 0)))
    # sounds: at least the claw's grab and drop, the contacts, the win
    sounds = r.mem(L['_sfx_count'], 1)[0]
    fails += check(f'sounds played ({sounds})', bytes((sounds >= 4, r.mem(L['_sound_on'], 1, 0)[0])), b'\x01\x01')
    fails += check('S: sound off', r.mem(L['_sound_on'], 1, 1), b'\x00')
    return fails


def doors(disk, L):
    """Missions 5 and 6 from a save with 5 missions won."""
    fails = 0
    prog = ['wait:20', 'key:5', 'wait:120', idle(L)]
    steps = [BOOT] + title(0) + prog + enter_drone(L, 4)
    steps += click(PALETTE[NOT], 156) + inside(cell(0, 0)) + inside(pin_out(0, 0), sink(3))
    steps += zone_button(2) + ['wait:150']                          # EXIT
    steps += click(62, 74) + ['wait:200', idle(L), L.peek('_door_open'),
                              f'shot:{SHOTS}/m5_plate.png']          # onto the plate
    steps += ['key:M'] + victory(L) + [L.peek('_drone_x'), L.peek('_drone_y'), L.peek('_won', 2),
              f'shot:{SHOTS}/m5_won.png']
    # Mission 6: the same board; the drone parks on the plate, he walks on.
    steps += after_victory(L) + [L.peek('_mission')]
    steps += enter_drone(L, 5) + zone_button(2) + ['wait:150']        # nothing to change
    steps += click(118, 66) + ['wait:250', idle(L), L.peek('_door_open'), L.peek('_act_x', 2),
                               L.peek('_won', 2)]                  # door closed: stuck
    steps += ['key:M', 'wait:600', idle(L, 3000), L.peek('_drone_x'), L.peek('_drone_y'), L.peek('_door_open'),
              f'shot:{SHOTS}/m6_parked.png']
    steps += click(118, 66)[:-1] + victory(L) + [L.peek('_won', 2),
                               L.peek('_persist', 5), f'shot:{SHOTS}/m6_won.png']
    steps += after_victory(L) + [L.peek('_mission')]
    r = run(disk, steps)
    fails += check('5: plate pressed', r.mem(L['_door_open'], 1, 0), b'\x01')
    b = Board()
    b.connect(8 + b.place(NOT, 0, 0) * 4, 3)
    z = Zone(4, compile_board(b, EMPTY))
    z.tech = (60, 60)
    t = 0
    while not z.won():
        z.tick()
        t += 1
    fails += check(f'5: through the door (turn {t})', (r.mem(L['_drone_x'], 1, 0) + r.mem(L['_drone_y'], 1, 0)), bytes((z.x, z.y)))
    fails += check('5: won', r.mem(L['_won'], 1, 0), b'\x01')
    fails += check('automatic mission 6', r.mem(L['_mission'], 1), b'\x05')
    fails += check('technician reached the goal, automatic mission 7', r.mem(L['_mission'], 1, 1), b'\x06')
    fails += check('6: door shut on him', r.mem(L['_door_open'], 1, 1) + r.mem(L['_won'], 1, 1),
                   b'\x00\x00')
    fails += check('6: drone parked, door open', (r.mem(L['_drone_x'], 1, 1) + r.mem(L['_drone_y'], 1, 1)) + r.mem(L['_door_open'], 1, 2),
                   bytes((60, 16, 1)))
    fails += check('6: he reached the charger', r.mem(L['_won'], 2, 2), b'\x01\x01')
    fails += check('all six recorded', r.mem(L['_persist'], 5), b'RSS3\x06')
    return fails


def relay(disk, L):
    """Mission 7, LE RELAIS: wire drone A, crawl through the tunnel, wire
    drone B, run: B parks on its plate and calls, A crosses the second door."""
    fails = 0
    steps = [BOOT] + title(0) + ['wait:30', idle(L), L.peek('_mission'), L.peek('_drone_n')]
    steps += click(40, 32) + ['wait:150', idle(L), L.peek('_screen'), L.peek('_cur_drone')]
    steps += click(PALETTE[FLIP], 156) + inside(cell(0, 0))
    steps += click(PALETTE[NOT], 156) + inside(cell(1, 0))
    steps += click(PALETTE[OR], 156) + inside(cell(2, 0))
    steps += inside(src(5), pin_in(0, 0, 9), pin_out(0, 0), pin_in(1, 0, 12),
                    pin_out(0, 0), sink(0), pin_out(1, 0), pin_in(2, 0, 9),
                    src(2), pin_in(2, 0, 16), pin_out(2, 0), sink(3))
    steps += [f'shot:{SHOTS}/m7_a.png']
    steps += zone_button(2) + ['wait:150']                          # out of A
    steps += click(66, 98) + ['wait:200']                           # into the tunnel
    steps += click(82, 135) + ['wait:250', idle(L), L.peek('_screen'), L.peek('_cur_drone')]
    steps += click(PALETTE[NOT], 156) + inside(cell(0, 0))
    steps += inside(pin_out(0, 0), sink(2), src(0), sink(5))
    steps += [f'shot:{SHOTS}/m7_b.png']
    steps += zone_button(2) + ['wait:150']                          # out of B
    steps += ['key:M'] + victory(L, 4000) + [L.peek('_drone_x', 2), L.peek('_drone_y', 2),
              L.peek('_won', 2), L.peek('_persist', 5), f'shot:{SHOTS}/m7_won.png']
    steps += after_victory(L) + [L.peek('_mission'), L.peek('_cur_drone')]
    steps += ['key:1', 'wait:150', idle(L), L.peek('_cur_drone'), L.peek('_fl_count')]
    r = run(disk, steps)
    from test_model import relay as boards
    a, b = boards()
    z = Zone(6, compile_board(a, EMPTY), compile_board(b, EMPTY))
    t = 0
    while not z.won() and t < 2000:
        z.tick()
        t += 1
    fails += check('mission 7, two drones', r.mem(L['_mission'], 1) + r.mem(L['_drone_n'], 1),
                   b'\x06\x02')
    fails += check('inside A, then B', bytes(r.mem(L['_screen'], 1, n)[0] for n in (0, 1))
                   + bytes(r.mem(L['_cur_drone'], 1, n)[0] for n in (0, 1)), b'\x02\x02\x00\x01')
    fails += check(f'relay done (turn {t})', r.mem(L['_drone_x'], 2) + r.mem(L['_drone_y'], 2),
                   bytes((z.drones[0].x, z.drones[1].x, z.drones[0].y, z.drones[1].y)))
    fails += check('won and saved', r.mem(L['_won'], 2), b'\x01\x01')
    fails += check('seven missions', r.mem(L['_persist'], 5), b'RSS3\x07')
    fails += check('two drones to one, automatic mission 8 on A',
                   r.mem(L['_mission'], 1, 1) + r.mem(L['_cur_drone'], 1, 2), b'\x07\x00')
    fails += check('single-drone replay counts A after editing B', r.mem(L['_cur_drone'], 1, 3)
                   + r.mem(L['_fl_count'], 1), bytes((0, 3)))
    return fails


def ending(L):
    """STEP on the last charger ends the campaign and returns to the title."""
    m = len(MISSIONS) - 1
    disk = disk_with_save(save_bytes(EMPTY, reached=m), 'lastroom')
    x, y = room_start('X', MISSIONS[m][2])
    steps = [BOOT] + title(0) + [idle(L), L.poke('_drone_x', x), L.poke('_drone_y', y), 'key:P']
    steps += victory(L) + [L.peek('_screen'), L.peek('_won', 2), L.peek('_persist', 5)]
    # A click during the message must not trigger PLAY on the title.
    steps += click(8, 167) + [idle(L), L.peek('_screen'), f'shot:{SHOTS}/ending.png']
    steps += after_victory(L) + [L.peek('_screen'), L.peek('_mission'), L.peek('_title_page')]
    r = run(disk, steps)
    fails = check('last win saved', r.mem(L['_won'], 2) + r.mem(L['_persist'], 5),
                  b'\x01\x01RSS3' + bytes([m + 1]))
    return fails + check('congratulations, no room past the last, title page 2',
                         bytes(r.mem(L['_screen'], 1, n)[0] for n in range(3)) +
                         r.mem(L['_mission'], 1) + r.mem(L['_title_page'], 1),
                         bytes((6, 6, 3, m, 1)))


def module_two(disk, L):
    """Missions 8-12 (2026-10-30): the title lists them in two columns; a
    click on the 10th (THE GUARD, second column) shows its briefing, PLAY
    plays it; key 8 plays ZIGZAG; H there: its briefing, H again: the first
    hint, PLAY: back in the room; key 0 the 10th again; MENU, then the 12th
    (AIRLOCK). The model proves them (tests/test_model.py)."""
    steps = [BOOT, 'wait:60', f'shot:{SHOTS}/title10.png'] + click(72 + 30, 92 + 2 * 9 + 2) \
        + ['wait:60', idle(L), L.peek('_screen'), f'shot:{SHOTS}/brief10.png'] + brief_play() \
        + [idle(L), L.peek('_screen'), L.peek('_mission'), f'shot:{SHOTS}/m10.png']
    steps += ['key:8', 'wait:120', idle(L), L.peek('_mission'), 'key:H', 'wait:60', idle(L),
              L.peek('_screen'), 'key:H', 'wait:30', idle(L), f'shot:{SHOTS}/brief8.png'] + brief_play() \
        + [idle(L), L.peek('_screen'), L.peek('_mission'), f'shot:{SHOTS}/m8.png']
    # V: the drone's turns twice as often (ZIGZAG, an empty board, running)
    steps += ['key:M', 'wait:30', L.peek('_tick_count', 2), 'wait:120', L.peek('_tick_count', 2), 'key:V',
              'wait:30', L.peek('_tick_count', 2), 'wait:120', L.peek('_tick_count', 2), 'key:V', 'key:M',
              'wait:30', idle(L)]
    steps += ['key:0', 'wait:120', idle(L), L.peek('_mission'), f'shot:{SHOTS}/m10_key.png', 'key:9', 'wait:120', idle(L),
              L.peek('_mission'), f'shot:{SHOTS}/m9.png']
    steps += zone_button(4) + ['wait:120', idle(L)] + click(72 + 30, 92 + 4 * 9 + 2) + ['wait:60'] \
        + brief_play() + [idle(L), L.peek('_mission'), f'shot:{SHOTS}/m12.png']   # MENU, AIRLOCK
    r = run(disk, steps)
    screens = bytes(r.mem(L['_screen'], 1, n)[0] for n in range(4))
    fails = check('title click: the briefing, PLAY: the room; H: the briefing, PLAY: back',
                  screens, b'\x05\x01\x05\x01')
    fails += check('the 10th mission', r.mem(L['_mission'], 1, 0), b'\x09')
    turns = [int.from_bytes(r.mem(L['_tick_count'], 2, n), 'little') for n in range(4)]
    normal, fast = turns[1] - turns[0], turns[3] - turns[2]
    # (//e ~1.5x; the //c's normal pace is already near what a turn costs)
    fails += check(f'V: {normal} then {fast} turns in 120 frames', bytes((fast > normal * 11 // 10 > 0,)), b'\x01')
    fails += check('keys 8, (H, PLAY: still 8), 0, 9', bytes(r.mem(L['_mission'], 1, n)[0] for n in (1, 2, 3, 4)),
                   b'\x07\x07\x09\x08')
    return fails + check('MENU, the 12th', r.mem(L['_mission'], 1, 5), b'\x0b')


def crate(disk, L):
    """LA CAISSE (13): tests/test_model.py solution(12) wired inside: the
    claw takes the crate east, lets it go on the plate, whose door it holds
    open; the drone goes south through it == the model (objects on plates,
    the claw, a horizontal door, in C)."""
    from test_model import solution
    AND_, FLIP_ = PALETTE[AND], PALETTE[FLIP]
    steps = [BOOT, 'wait:60'] + click(72 + 30, 92 + 5 * 9 + 2) + ['wait:60'] + brief_play() \
        + [idle(L), L.peek('_mission')]
    steps += enter_drone(L, 12)
    for kind, c in ((FLIP_, (0, 0)), (FLIP_, (1, 0)), (AND_, (2, 0)), (PALETTE[NOT], (3, 0)),
                    (PALETTE[NOT], (0, 1)), (AND_, (1, 1))):
        steps += click(kind, 156) + inside(cell(*c))
    steps += inside(src(0), pin_in(0, 0, 9), src(1), pin_in(2, 0, 9), pin_out(0, 0), pin_in(2, 0, 16),
                    pin_out(2, 0), pin_in(1, 0, 9), pin_out(0, 0), pin_in(3, 0, 12), pin_out(3, 0), sink(2),
                    pin_out(1, 0), pin_in(0, 1, 12), pin_out(0, 1), pin_in(1, 1, 9),
                    pin_out(0, 0), pin_in(1, 1, 16), pin_out(1, 1), sink(4), pin_out(1, 1), sink(3),
                    pin_out(1, 0), sink(0))
    steps += [idle(L), L.peek('_parts', 48), L.peek('_wires', 72), f'shot:{SHOTS}/m13_inside.png']
    steps += ['key:M'] + victory(L) + [L.peek('_drone_x'), L.peek('_drone_y'),
              L.peek('_obj_x', 1), L.peek('_obj_y', 1), L.peek('_door_open', 1), L.peek('_won', 1),
              f'shot:{SHOTS}/m13_won.png']
    r = run(disk, steps)
    b = solution(12)
    z = Zone(12, compile_board(b, EMPTY))
    t = 0
    while not z.won() and t < 2000:
        z.tick()
        t += 1
    fails = check('LA CAISSE: mission 13', r.mem(L['_mission'], 1), b'\x0c')
    fails += check('crate board wired', r.mem(L['_parts'], 48) + r.mem(L['_wires'], 72), layout_bytes(b))
    fails += check(f'drone through the door (turn {t})', r.mem(L['_drone_x'], 1) + r.mem(L['_drone_y'], 1),
                   bytes((z.x, z.y)))
    fails += check('crate on the plate, door open', r.mem(L['_obj_x'], 1) + r.mem(L['_obj_y'], 1)
                   + r.mem(L['_door_open'], 1), bytes(z.objects[0][1:]) + b'\x01')
    return fails + check('won', r.mem(L['_won'], 1), b'\x01')


def help_page(disk, L):
    """HELP on the title (or H): ten pages (how to play, the electronics in
    six, the lab, the keys, the rooms), a click outside the buttons or a key
    the next one, after the last back to the title; BACK the previous one,
    DONE or ESC back at once. GATES on a briefing opens the electronics and
    comes back to it; H in the lab opens the lab's page and comes back."""
    peek = lambda: ['wait:60', idle(L), L.peek('_screen')]
    steps = [BOOT, 'wait:60'] + click(50, 167) + peek() + [f'shot:{SHOTS}/help.png']
    for n in range(1, 10):
        steps += click(70, 80) + peek() + [f'shot:{SHOTS}/help{n}.png']
    steps += ['key:X'] + peek()                                      # ordinary key on last page: title
    steps += ['key:H'] + peek() + click(8, 167) + peek() + click(30, 167) + peek() \
        + click(50, 167) + peek()                                    # NEXT, BACK, DONE
    steps += ['key:H'] + peek() + [f'key:{chr(27)}'] + peek()          # ESC
    steps += [L.poke('_px', 50), L.poke('_py', 167), 'key: '] + peek() + ['key: '] + peek()   # SPACE once
    steps += [f'key:{chr(27)}'] + peek()
    steps += click(8, 167) + peek() + click(55, 167) + peek() + [f'shot:{SHOTS}/gates.png'] \
        + click(50, 167) + peek()                                    # PLAY: briefing, GATES, DONE
    steps += click(80, 167) + ['wait:120'] + peek() + ['key:H'] + peek() + [f'key:{chr(27)}'] + peek()
    r = run(disk, steps)
    want = (4,) * 10 + (3,) + (4, 4, 4, 3) + (4, 3) + (4, 4, 3) + (5, 4, 5) + (0, 4, 0)
    return check('help: pages, NEXT, BACK, DONE, ESC; GATES from a briefing; H in the lab',
                 bytes(r.mem(L['_screen'], 1, n)[0] for n in range(len(want))), bytes(want))


def next_page(disk, L):
    """14 missions won: the title opens on the second page (the next one)."""
    r = run(disk, [BOOT, 'wait:60', idle(L), L.peek('_title_page')])
    return check('14 won: the title on page 2', r.mem(L['_title_page'], 1), b'\x01')


def records_page(disk, L):
    """RECORDS on the title: the missions won with their fewest gates."""
    steps = [BOOT, 'wait:60'] + click(80, 167) + ['wait:60', idle(L), L.peek('_screen'),
                                                 f'shot:{SHOTS}/records.png'] + click(70, 80) \
        + ['wait:60', idle(L), L.peek('_screen')]
    r = run(disk, steps)
    return check('RECORDS: the page, a click: the title', bytes(r.mem(L['_screen'], 1, n)[0] for n in range(2)),
                 bytes((4, 3)))


def old_save(disk, L, magic='RSS2'):
    """An RSS2 save (before the records) or RSS1 (before drone B): read,
    migrated to RSS3, no record, drone B's board empty."""
    steps = [BOOT, 'wait:60', idle(L), L.peek('_persist', SAVE_SIZE)]
    r = run(disk, steps)
    data = r.mem(L['_persist'], SAVE_SIZE)
    drone2 = data[SAVE_SIZE - BEST_SLOTS - 120:SAVE_SIZE - BEST_SLOTS]
    return check(f'{magic} save: reached 5, migrated, no record, no board B',
                 data[:5] + data[SAVE_SIZE - BEST_SLOTS:] + drone2,
                 b'RSS3\x05' + bytes(BEST_SLOTS) + bytes(48) + bytes([0xFF] * 72))


def overlays(disk, L):
    """The overlay window $4000-$5FFF (src/overlay.s) holds exactly what
    RSS.OVL has: FRONT on the title, PLAY in a mission, FRONT again on its
    briefing (GOAL), PLAY again back in the room, FRONT on the title. (The
    DHGR compositor's code in PLAY, DHGRSPRCODE, patches its own operands:
    left out.)"""
    ovl = (HERE / 'build/game.bin.ovl').read_bytes()
    play, front = ovl[:0x2000].rstrip(b'\0'), ovl[0x2000:]
    s0 = L['__DHGRSPRCODE_RUN__'] - 0x4000
    s1 = s0 + L['__DHGRSPRCODE_SIZE__']
    mask = lambda b: b[:s0] + bytes(len(b[s0:s1])) + b[s1:] if b is not front else b
    seen = lambda: [idle(L, 3000), L.peek('_overlay_cur'), f'peek:4000:{len(play)}']
    steps = [BOOT] + seen() + title(0) + seen() + zone_button(3) + ['wait:60'] + seen() \
        + brief_play() + seen() + zone_button(4) + ['wait:60'] + seen()
    r = run(disk, steps)
    fails = 0
    for n, (name, want) in enumerate((('title', front), ('mission', play), ('briefing', front),
                                      ('room again', play), ('title again', front))):
        got = r.mem(0x4000, len(play), n)[:len(want)]
        if want is play:
            got, want = mask(got), mask(want)
        got = bytes([r.mem(L['_overlay_cur'], 1, n)[0]]) + got
        fails += check(f'overlay on the {name}', got, bytes([1 if want is not front else 2]) + want)
    return fails


STORE = re.compile(r'^store ([0-9A-F]{4}) ([0-9A-F]{4}) \S+ A=\w+ X=\w+ Y=\w+ S=\w+ P=([0-9A-F]{2}) '
                   r'LC=\d\d\d\d(\d)')


def write_once(L, updates=120):
    from test_campaign import title_click
    from test_model import solution
    code0 = L['__DHGRSPRCODE_RUN__']
    code1 = code0 + L['__DHGRSPRCODE_SIZE__']
    room = {a2test.hgr_offset(y) + 0x2000 + b for y in range(ROOM_Y, ROOM_Y + 144) for b in range(40)}
    fails = 0
    for m, walk in ((3, (70, 120)), (6, (40, 60))):
        b = solution(m)
        a, b2 = b if isinstance(b, tuple) else (b, None)
        disk = disk_with_save(save_bytes(EMPTY, reached=m, drone=a, drone2=b2), f'once{m}')
        steps = [BOOT] + title_click(m) + ['wait:200', idle(L), 'key:M', 'wait:10'] + click(*walk)[:-1] \
            + ['storewatch:2000:3FFF', 'tracepc:%04X:%d:3000' % (L['_dhgr_spr_update'], updates),
               'unstorewatch']
        raw = subprocess_run(disk, steps)
        groups, stores, outside, twice, unmasked = raw.split('\ntracepc '), 0, 0, 0, 0
        for g in groups[1:]:
            seen = set()
            for line in g.split('\n'):
                mm = STORE.match(line)
                if not mm:
                    continue
                pc, ea, p, aux = int(mm[1], 16), int(mm[2], 16), int(mm[3], 16), mm[4] == '1'
                if not code0 <= pc < code1:
                    outside += ea in room
                    continue
                stores += 1
                twice += (aux, ea) in seen
                seen.add((aux, ea))
                unmasked += aux and not p & 4
        fails += check(f'mission {m + 1}: {len(groups) - 1} updates, {stores} stores, each byte once, '
                       'aux stores masked, the room drawn by nothing else',
                       bytes((len(groups) - 1 == updates, stores > 1000, twice, unmasked, outside)),
                       bytes((1, 1, 0, 0, 0)))
    return fails


def subprocess_run(disk, steps):
    import subprocess
    out = subprocess.run([str(a2test.A2SHOT)] + MACHINE + ['--disk', str(disk)] + a2test.escape(steps),
                         capture_output=True, text=True, timeout=600)
    if out.returncode:
        raise RuntimeError(out.stdout[-2000:] + out.stderr)
    return out.stdout


def board_limits(L):
    # A and B have 64 gates each, but A's second part starts at gate 32
    # and B's at gate 1. A's NOT there must keep its own output pin.
    chips = list(EMPTY)
    chips[0] = Chip([(OR, NONE, NONE)] * 32)
    a, b = Board(), Board()
    for i, kind in enumerate([CHIP0, NOT, CHIP0 + 1]):
        a.place(kind, i, 0)
    a.connect(7, 5)                  # radio active until the board goes over capacity
    chips[1] = Chip([(OR, NONE, NONE)] * 31)
    for i, kind in enumerate([OR, CHIP0, CHIP0 + 1]):
        b.place(kind, i, 0)
    disk = disk_with_save(save_bytes(chips, reached=6, drone=a, drone2=b), 'boardlimits')
    def call(name, arg=0):
        return [f'regs:{arg:02X}:00:00', f'call:{L[name]:04X}:100']
    steps = [BOOT] + title(0) + [idle(L)] + call('_board_tick') + call('_source_value', 12)
    steps += call('_zone_won_text')
    # Replacing the 31-gate chip with a 32-gate one puts A over by one.
    # A successful repair removes the single NOT and lands exactly at 64.
    steps += [L.poke('_parts', CHIP0, offset=6)] + call('_board_compile')
    steps += [L.peek('_fl_count'), L.peek('_fl_sinks', 8)] + call('_part_remove', 1)
    steps += call('_board_compile') + [L.peek('_fl_count')]
    # Dump the message last: a BSS dump also contains rows at other labels.
    steps += [L.peek('__BSS_RUN__', L['__BSS_SIZE__'])]
    r = run(disk, steps)
    pin = re.search(rf'^call {L["_source_value"]:04X} .*? A=(\w\w)', r.out, re.M)
    fails = check('board swap preserves the layout pin value', bytes.fromhex(pin[1]), b'\x01')
    fails += check('two full boards display 128 gates', bytes([b'128 GATES - NEW RECORD!' in r.data]), b'\x01')
    return fails + check('65 gates disable all sinks, removing one restores the board',
                         r.mem(L['_fl_count'], 1) + r.mem(L['_fl_sinks'], 8) + r.mem(L['_fl_count'], 1, 1),
                         bytes([0] + [NONE] * 8 + [64]))


def blocked_exit(L):
    disk = disk_with_save(save_bytes(EMPTY, reached=9), 'blockedexit')
    steps = [BOOT] + title(0) + enter_drone(L, 9)
    steps += click(PALETTE[NOT], 156) + inside(cell(1, 1)) + [f'key:{chr(27)}', 'wait:30']
    steps += inside((46, 50))
    # THE GUARD, on the grate in the lower corridor. Move the drone back
    # to open floor to verify the same EXIT button subsequently succeeds.
    steps += [L.poke('_drone_x', 57), L.poke('_drone_y', 106)] + zone_button(2)
    steps += ['wait:150', idle(L), L.peek('_screen'), L.peek('_held_part'),
              L.poke('_drone_x', 14), L.poke('_drone_y', 8)]
    steps += zone_button(2) + ['wait:150', idle(L), L.peek('_screen')]
    r = run(disk, steps)
    return check('blocked exit keeps the lifted part until there is room', r.mem(L['_screen'], 1, 1)
                 + r.mem(L['_held_part'], 1) + r.mem(L['_screen'], 1, 2), bytes((2, 0, 1)))


def suspended_mission(disk, L):
    """Interrupt a walk with GOAL, then visit the briefing and lab from inside A."""
    position = [idle(L, 3000), L.peek('_act_x'), L.peek('_act_y')]
    steps = [BOOT] + title(0)
    steps += [idle(L, 3000), L.poke('_test_x', 128), L.poke('_test_y', 35), L.poke('_test_click', 1),
              'wait:2'] + position + ['key:H', 'wait:120'] + brief_play() + position
    steps += ['key:1', 'wait:120'] + enter_drone(L, 0)
    steps += click(PALETTE[NOT], 156) + inside(cell(2, 1)) + [f'key:{chr(27)}', 'wait:30']
    steps += inside((68, 50)) + position + ['key:H', 'wait:90'] + brief_play() + position
    steps += ['key:H', 'wait:90'] + click(78, 167) + ['wait:80'] + zone_button(4) + ['wait:120']
    steps += position + [L.peek('_screen'), L.peek('_parts', 3)]
    r = run(disk, steps)
    def xy(n):
        return r.mem(L['_act_x'], 1, n) + r.mem(L['_act_y'], 1, n)
    fails = check('GOAL cancels the current walk', xy(1), xy(0))
    fails += check('PLAY resumes inside at the same cell', xy(3), xy(2))
    dx, dy = room_start('D', MISSIONS[0][2])
    fails += check('LAB, TEST puts him beside the drone', r.mem(L['_screen'], 1, 1) + xy(4),
                   bytes((1, dx + 11, ROOM_Y + dy + 1)))
    return fails + check('part in hand returns to its cell', r.mem(L['_parts'], 3), bytes((NOT, 2, 1)))


def saved_part_in_hand(L):
    board = Board()
    board.place(AND, 0, 0)
    i = board.place(NOT, NONE, 1)      # old off-grid marker while held
    board.connect(8 + i * 4, 3)
    disk = disk_with_save(save_bytes(EMPTY, drone=board), 'oldhand')
    r = run(disk, [BOOT] + title(0) + [idle(L), L.peek('_parts', 6), L.peek('_wires', 4)])
    return check('saved part in hand returns to a free cell with its wire',
                 r.mem(L['_parts'], 6) + r.mem(L['_wires'], 4)[3:],
                 bytes((AND, 0, 0, NOT, 1, 0, 8 + i * 4)))


def short_room(disk, L):
    """A partial second room must leave the loaded first mission intact."""
    rooms = a2test.prodos_files(disk)['RSS.ROOMS'][2]
    short = a2test.prodos_variant(disk, HERE / 'build' / 'shortroom.po',
                                  replace={'RSS.ROOMS#060000': rooms[:300],
                                           'RSS.SAVE#060000': save_bytes(EMPTY, reached=1)})
    snapshot = [idle(L), L.peek('_tiles', 360), L.peek('_screen')]
    steps = [BOOT] + click(25, 93) + ['wait:100'] + brief_play() + snapshot
    steps += ['key:2', 'wait:180'] + click(30, 167) + ['wait:100'] + zone_button(4) + ['wait:120'] + snapshot
    r = run(short, steps)
    return check('TEST after a short room read resumes the intact mission',
                 r.mem(L['_screen'], 1, 1) + r.mem(L['_tiles'], 360, 1),
                 b'\x01' + r.mem(L['_tiles'], 360))


def missing_rooms(disk, L):
    """Without RSS.ROOMS, PLAY comes back to the title with a message."""
    r = run(disk, [BOOT] + title(0) + ['wait:60', idle(L, 3000), L.peek('_screen')])
    return check('no RSS.ROOMS: back to the title', r.mem(L['_screen'], 1), b'\x03')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--disk', required=True)
    ap.add_argument('--labels', required=True)
    ap.add_argument('--iic', action='store_true')
    args = ap.parse_args()
    if args.iic:
        MACHINE[:] = ['--iic']
    global GAME_PO
    GAME_PO = Path(args.disk)
    L = a2test.labels(args.labels)
    SYNC[:] = [idle(L, 3000)]
    # The missions click through the game's test hook (ui.c test_click): the
    # mouse itself is exercised by tests/test_lab.py.
    POKE[:] = [L]
    SHOTS.mkdir(parents=True, exist_ok=True)
    fails = room_art(args.disk)
    fails += mission_one(args.disk, L)
    fails += mission_four(disk_with_save(save_bytes(EMPTY, reached=3), 'reached3'), L)
    fails += doors(disk_with_save(save_bytes(EMPTY, reached=4), 'reached4'), L)
    fails += relay(disk_with_save(save_bytes(EMPTY, reached=6), 'reached6'), L)
    fails += module_two(disk_with_save(save_bytes(EMPTY, reached=11), 'reached11'), L)
    fails += crate(disk_with_save(save_bytes(EMPTY, reached=12), 'reached12'), L)
    fails += ending(L)
    fails += board_limits(L)
    fails += blocked_exit(L)
    fails += help_page(args.disk, L)
    fails += records_page(disk_with_save(save_bytes(EMPTY, reached=9, best=(2, 3, 4, 5, 2, 2, 7, 4, 10)),
                                         'records'), L)
    fails += next_page(disk_with_save(save_bytes(EMPTY, reached=14), 'reached14'), L)
    rss2 = b'RSS2' + save_bytes(EMPTY, reached=5)[4:SAVE_SIZE - BEST_SLOTS]
    fails += old_save(disk_with_save(rss2, 'rss2'), L)
    # RSS1: before drone B too (its layout, 120 bytes, and the records)
    rss1 = b'RSS1' + save_bytes(EMPTY, reached=5)[4:SAVE_SIZE - BEST_SLOTS - 120]
    fails += old_save(disk_with_save(rss1, 'rss1'), L, 'RSS1')
    fails += missing_rooms(disk_with_save(None, 'norooms', rooms=False), L)
    fails += suspended_mission(disk_with_save(save_bytes(EMPTY), "suspended"), L)
    fails += short_room(args.disk, L)
    fails += saved_part_in_hand(L)
    fails += overlays(args.disk, L)
    fails += write_once(L)
    print(f'shots in {SHOTS}')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
