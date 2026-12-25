#!/usr/bin/env python3
"""The lab on an enhanced //e with an AppleMouse (a2shot): build a half adder
with mouse clicks, burn it, reuse it, and compare the machine's board and
simulation with tools/model.py byte for byte."""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1] / 'dev/tools'))
sys.path.insert(0, str(HERE / 'tools'))
import a2test
from apple2img import dhgr_to_rgb
from model import (AND, OR, XOR, NOT, FLIP, CHIP0, SAVE_SIZE, Board, Chip, Sim, burn,
                   compile_board, flat_bytes, layout_bytes, save_bytes)

BOOT = 'wait:1600'                     # (and RSS.TEXT1/2 read)
SHOTS = HERE / 'build/shots'

# Screen points (src/board_ui.c).
PALETTE = {AND: 8, OR: 24, XOR: 40, NOT: 56, FLIP: 72}


def chip_x(c):
    return 83 + 7 * c


def cell(col, row):
    return 14 + 22 * col, 12 + 26 * row


def pin_in(col, row, dy):
    x, y = cell(col, row)
    return x + 2, y + dy


def pin_out(col, row, dy=12):
    x, y = cell(col, row)
    return x + 19, y + dy


def term(k, out):
    """The lab's terminals: input k (its pin), output k."""
    return (128 if out else 11), 17 + 18 * k + 5


def toggle(k):
    return 4, 17 + 18 * k + 5


# RUN STEP BURN CLEAR TEST (src/main.c lab_buttons)
BUTTONS = {'marche': 6, 'pas': 36, 'grave': 60, 'efface': 85, 'essai': 110}


# Where the test left the mouse. a2shot's mouse: step is a closed loop (one
# correction of up to 127 per axis each frame, from what the program last
# read): long moves go in hops of 40 so that no correction can overflow the
# card's 8-bit counter, then the pointer settles and the button is pressed.
POS = [None]
SYNC = []                       # main(): wait for the main loop before a move


POKE = []                       # [labels]: click through the test hook instead


def point(x, y):
    steps = list(SYNC)
    if POS[0] is not None:
        px, py = POS[0]
        n = max(abs(x - px), abs(y - py)) // 40
        for k in range(1, n + 1):
            steps += [f'mouse:{px + (x - px) * k // (n + 1)},{py + (y - py) * k // (n + 1)},0',
                      'wait:6']
    POS[0] = (x, y)
    return steps + [f'mouse:{x},{y},0', 'wait:6', f'mouse:{x},{y},0']


def click(x, y):
    if POKE:
        L = POKE[0]
        return SYNC + [L.poke('_test_x', x), L.poke('_test_y', y), L.poke('_test_click', 1),
                       'wait:30']
    return point(x, y) + [f'mouse:{x},{y},1', 'wait:8', f'mouse:{x},{y},0', 'wait:30']


def title(button):
    """From the title screen (just booted): PLAY (0), then PLAY on the
    next mission's briefing, or LAB (1)."""
    POS[0] = None
    steps = click((8, 30)[button], 167) + ['wait:120']
    return steps + click(8, 167) + ['wait:120'] if button == 0 else steps


def clicks(*points):
    return [s for p in points for s in click(*p)]


def button(name):
    return click(BUTTONS[name], 167)


MACHINE = ['--iie', '--mouse']         # --iic: the //c and its own mouse


def run(disk, steps):
    out = subprocess.run([str(a2test.A2SHOT)] + MACHINE + ['--disk', str(disk)]
                         + a2test.escape(steps), capture_output=True, text=True, timeout=300)
    if out.returncode:
        raise RuntimeError(out.stdout + out.stderr)
    return a2test.Result(out.stdout)


def half_adder_steps():
    """XOR in cell (0,0), AND in (0,1): S1 = E1 xor E2, S2 = E1 and E2."""
    return (clicks((PALETTE[XOR], 156), cell(0, 0))
            + clicks((PALETTE[AND], 156), (cell(0, 1)[0] + 10, cell(0, 1)[1] + 12))
            + clicks(term(0, 0), pin_in(0, 0, 9), term(1, 0), pin_in(0, 0, 16),
                     term(0, 0), pin_in(0, 1, 9), term(1, 0), pin_in(0, 1, 16),
                     pin_out(0, 0), term(0, 1), pin_out(0, 1), term(1, 1)))


def half_adder():
    b = Board()
    x = b.place(XOR, 0, 0)
    a = b.place(AND, 0, 1)
    for g in (x, a):
        b.connect(0, 8 + g * 4)
        b.connect(1, 8 + g * 4 + 1)
    b.connect(8 + x * 4, 0)
    b.connect(8 + a * 4, 1)
    return b


def idle(L, limit=200):
    """Peeks read through the current bank switches: take them in the main
    loop's frame wait, never in the middle of an aux-memory drawing."""
    return L.until('_a2_frame_wait', limit)


def state(L):
    return [idle(L), L.peek('_parts', 48), L.peek('_wires', 72), L.peek('_fl_count', 1),
            L.peek('_fl_kind', 64), L.peek('_fl_a', 64), L.peek('_fl_b', 64),
            L.peek('_fl_sinks', 8), L.peek('_values', 72)]


def decode(r, L, n):
    """The n-th state() snapshot (contiguous peeks merge into one dump)."""
    def m(name, length, offset=0):
        return r.mem(L[name] + offset, length, n)
    layout = m('_parts', 48) + m('_wires', 72)
    flat = m('_fl_count', 1) + m('_fl_kind', 64) + m('_fl_a', 64) + m('_fl_b', 64) \
        + m('_fl_sinks', 8)
    return layout, flat, m('_values', 72)


def check(name, got, want):
    if got != want:
        print(f'FAIL {name}\n  got  {got.hex()}\n  want {want.hex()}')
        return 1
    print(f'ok   {name}')
    return 0


def small_machine(disk):
    """A 64 KB machine (MACHID $BF98 poked to $A2 at RSS.SYSTEM's $2001, past
    ProDOS's own $2000 entry): the refusal, a key, the ProDOS launcher, /RAM kept."""
    r = a2test.run(disk, ['until:2001:600', 'poke:BF98:A2', 'wait:60', 'peek:400:1024',
                          'key: ', 'wait:300', 'peek:400:1024', 'peek:BF31:4'], iie=True)
    t0, t1 = (bytes(b & 0x7F for b in r.mem(0x400, 0x400, k)).decode('latin-1') for k in (0, 1))
    ok = 'ROBOT SPACE STATION NEEDS A 65C02 CPU:' in t0 and '128K.' in t0 and 'BITSY' in t1 \
        and 0xBF in r.mem(0xBF31, 4)[1:]
    return check('64 KB machine: "ROBOT SPACE STATION NEEDS A 65C02 CPU: ... 128K.", a key -> ProDOS, /RAM kept',
                 bytes([ok]), b'\x01')


def parts_in_hand(disk, L):
    # Wire E2 to S1, take an AND gate, click S1 and place the gate.
    drop = [f'key:{chr(27)}', 'wait:30']
    steps = [BOOT] + title(1) + clicks(term(1, 0), term(0, 1), (PALETTE[AND], 156),
                                      term(0, 1), cell(1, 1)) + drop
    steps += [idle(L), L.peek('_wires')] + click(46, 50)
    # Pick a slot with the existing gate lifted, then reopen it over a changed board.
    steps += ['key:G', 'wait:30'] + click(chip_x(0), 156) + ['wait:90', idle(L, 3000),
              L.peek('_persist', 1, offset=5), L.peek('_parts', 3)]
    # As in the half-adder test, let the card settle after the disk write.
    steps += ['wait:60'] + clicks((PALETTE[OR], 156), cell(2, 2)) + drop + click(68, 76)
    steps += ['key:O', 'wait:30'] + click(chip_x(0), 156) + [idle(L), L.peek('_parts', 6),
                                                              L.peek('_mode')]
    r = run(disk, steps)
    fails = check('gate in hand keeps the sink wired', r.mem(L['_wires'], 1), b'\x01')
    fails += check('burn with a lifted gate includes it and the direct wire',
                   r.mem(L['_persist'] + 5, 1) + r.mem(L['_parts'], 3), bytes((2, AND, 1, 1)))
    return fails + check('open with a lifted gate restores the burned layout',
                         r.mem(L['_mode'], 1) + r.mem(L['_parts'], 6, 1), bytes((0, AND, 1, 1, 0, 0, 0)))


def wire_traces(disk, L):
    """Read the actual DHGR colours, including the pixels under a crossing."""
    snapshot = ['wait:20', idle(L), 'ram:main:2000:8192', 'ram:aux:2000:8192']
    # Cross E2 -> S1 with E1 -> S2. Move between two pins with the same tip.
    steps = [BOOT] + title(1) + clicks(term(1, 0), term(0, 1), term(0, 0), term(1, 1))
    steps += point(*term(0, 1)) + snapshot + point(*term(1, 1)) + snapshot
    # Keep the pointer over E2, then leave it without advancing the clock.
    steps += clicks(toggle(1)) + snapshot + point(60, 125) + snapshot
    # A straight wire across the centre of the board has no elbow there.
    steps += button('efface') + button('efface')
    steps += clicks(term(1, 0), term(1, 1), term(0, 0), term(2, 1)) + button('pas') + snapshot
    # Probe right on the bridge, then one pixel beside the vertical (keyboard).
    steps += point(69, 40) + snapshot + point(70, 49) + snapshot
    # Obstruct an existing straight wire, then loop the NOT back to itself.
    steps += button('efface') + button('efface')
    steps += clicks(term(0, 0), term(0, 1), (PALETTE[NOT], 156),
                    cell(2, 0), pin_out(2, 0), pin_in(2, 0, 12))
    steps += point(*term(0, 1)) + snapshot + point(*pin_out(2, 0)) + snapshot
    # Keep tracing the feedback wire across a rising and a falling edge.
    steps += (['key:P'] + snapshot) * 2
    steps += button('pas') + snapshot
    pages = run(disk, steps).dumps
    first, second, switched, normal, straight, across, along, detour, loop, high, low, tick = [
        dhgr_to_rgb(main, aux, range(16)) for main, aux in zip(pages[::2], pages[1::2])]
    white, blue, orange, yellow = 15, 6, 9, 13
    # A highlighted run keeps stripes of the original signal colour.
    def trace(row, start, end):
        return all(row[i] == (blue if i % 8 < 2 else white) for i in range(start, end))
    x = next(x for x in range(20, 120) if all(first[y][x] == (blue if 32 <= y <= 35 else white)
                                             for y in range(22, 41)))
    y = next(y for y in range(23, 40) if trace(second[y], 20, 120))
    fails = check('pin to pin: only the selected wire is white',
                  bytes((first[y][30], second[22][110])), bytes((blue, blue)))
    fails += check('white trace still shows OFF or ON in the key',
                   bytes((first[7][50], first[7][80], switched[7][50], switched[7][80],
                          switched[22][110], normal[7][80])), bytes((white, 0, 0, white, white, 0)))
    fails += check('switch lights the cable and both ends before STEP',
                   bytes((normal[39][10], normal[40][10], normal[40][16], normal[40][18],
                          normal[21][128], normal[22][128], normal[23][128])),
                   bytes((yellow, orange, yellow, orange, yellow, orange, yellow)))
    fails += check('leaving the switch restores the bridge and both signal colours',
                   bytes(normal[j][x] for j in range(y - 2, y + 3)), bytes((orange, 0, blue, 0, yellow)))
    fails += check('crossing at the middle of a straight wire',
                   bytes(straight[j][x] for j in range(38, 43)), bytes((blue, 0, orange, 0, blue)))
    fails += check('probing the bridge selects the live horizontal, then the low vertical',
                   bytes((across[40][30], across[40][32], across[7][80], along[40][30],
                          along[45][x], along[48][x], along[7][50])),
                   bytes((white, orange, white, orange, white, blue, white)))
    bypass = next(y for y in range(16, 40) if trace(detour[y], 20, 120))
    feedback = next(y for y in range(16, 40) if trace(loop[y], 58, 80))
    fails += check('separate bypass and feedback around the gate',
                   bytes((bypass != feedback, tick[bypass][70], tick[feedback][70])), bytes((1, blue, orange)))
    fails += check('the white loop stays selected as its level and input lamp change',
                   bytes(c for p in (high, low) for c in (p[feedback][70], p[7][80], p[7][50], p[23][59])),
                   bytes((white, white, 0, yellow, white, 0, white, 0)))
    fails += check('STEP lights the NOT output and the input it feeds',
                   bytes((detour[23][59], detour[23][77], tick[23][59], tick[23][77])),
                   bytes((0, 0, yellow, yellow)))
    fails += check('NOT probe tracks its input and output and clears on departure',
                   bytes(p[179][x] for p in (high, low, tick) for x in (50, 100, 135)),
                   bytes((orange, 0, orange, blue, 0, blue, 0, 0, 0)))
    return fails + check('recolouring both paths leaves the NOT intact',
                         bytes(c for row in tick[18:31] for c in row[61:77]),
                         bytes(c for row in detour[18:31] for c in row[61:77]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--disk', required=True)
    ap.add_argument('--labels', required=True)
    ap.add_argument('--iic', action='store_true')
    args = ap.parse_args()
    if args.iic:
        MACHINE[:] = ['--iic']
    L = a2test.labels(args.labels)
    SYNC[:] = [idle(L, 3000)]
    SHOTS.mkdir(parents=True, exist_ok=True)
    chips = [Chip() for _ in range(8)]
    board = half_adder()
    fails = 0 if args.iic else small_machine(args.disk)

    fails += parts_in_hand(args.disk, L)
    fails += wire_traces(args.disk, L)

    # 1. Build it, set E1 = E2 = 1, one step: S1 = 0, S2 = 1.
    steps = [BOOT] + title(1) + half_adder_steps() + clicks(toggle(0), toggle(1)) + button('pas') \
        + state(L) + [f'shot:{SHOTS}/half_adder.png']
    # 2. Burn it into P3, clear the board, place P3, wire E1/E2 -> S1/S2.
    steps += button('grave') + click(chip_x(2), 156) + ['wait:60', idle(L, 3000),
                                                       L.peek('_persist', SAVE_SIZE),
                                                       L.peek('_saved_ok')]
    # (wait: right after the burn's tone and save, a2shot's mouse loop can
    # miss its target while the program finishes; not a game state)
    steps += ['wait:60'] + button('efface') + button('efface') + clicks((chip_x(2), 156), cell(1, 1)) \
        + clicks(term(0, 0), pin_in(1, 1, 5), term(1, 0), pin_in(1, 1, 10),
                 pin_out(1, 1, 5), term(0, 1), pin_out(1, 1, 10), term(1, 1))
    # E1 and E2 are still 1: S1 = 0, S2 = 1; then E2 = 0: S1 = 1, S2 = 0.
    steps += button('pas') + state(L) + clicks(toggle(1)) + button('pas') + state(L) \
        + [f'shot:{SHOTS}/chip.png']
    r = run(args.disk, steps)

    layout, flat, values = decode(r, L, 0)
    fails += check('half adder layout', layout, layout_bytes(board))
    fails += check('half adder flat', flat, flat_bytes(compile_board(board, chips)))
    sim = Sim(compile_board(board, chips))
    sim.tick([1, 1, 0, 0, 0, 0, 0, 0])
    fails += check('half adder values', values, bytes(sim.values))
    fails += check('half adder outputs', bytes(sim.sinks()[:2]), bytes((0, 1)))

    chips[2] = burn(board, chips)
    # The whole save record: P3 burned, the lab board copied in by the save.
    fails += check('save record', r.mem(L['_persist'], SAVE_SIZE),
                   save_bytes(chips, lab=board))
    fails += check('saved to disk', r.mem(L['_saved_ok'], 1, 0), b'\x01')

    user = Board()
    c = user.place(CHIP0 + 2, 1, 1)
    user.connect(0, 8 + c * 4)
    user.connect(1, 8 + c * 4 + 1)
    user.connect(8 + c * 4, 0)
    user.connect(8 + c * 4 + 1, 1)
    sim = Sim(compile_board(user, chips))
    for n, inputs in enumerate(([1, 1], [1, 0])):
        sim.tick(inputs + [0] * 6)
        layout, flat, values = decode(r, L, 1 + n)
        fails += check(f'chip layout {n}', layout, layout_bytes(user))
        fails += check(f'chip flat {n}', flat, flat_bytes(compile_board(user, chips)))
        fails += check(f'chip values {n}', values, bytes(sim.values))
    fails += check('chip outputs', bytes(sim.sinks()[:2]), bytes((1, 0)))
    print(f'shots in {SHOTS}')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
