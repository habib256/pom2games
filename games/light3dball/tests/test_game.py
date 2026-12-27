#!/usr/bin/env python3
"""Exercise the real 6502 game: swept collisions, page restore and a full course."""
from pathlib import Path
import sys
import re
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'dev/tools'))
import a2test

ROOT = Path(__file__).resolve().parents[2]
L = a2test.labels(ROOT / 'light3dball/build/game.lbl', strip=True)
DISK = ROOT.parent / 'dist/LIGHT3DBALL.dsk'
STACK_PEAKS=[]


def checked_run(disk, steps):
    """Observe startup, gameplay, menus and exit against the linker reserve."""
    steps=list(steps)
    exit_key='key:\\e'
    if exit_key in steps:
        # DOS exit restores the BASIC caller's stack outside this reservation.
        steps.insert(steps.index(exit_key),'stack')
    else: steps.append('stack')
    result=a2test.run(disk,[L.until('main'),
        f'stackwatch:{L["sp"]:02X}:{L["__STACKSTART__"]:04X}:{L["__STACKSIZE__"]:04X}',
        *steps])
    peak,reserved,overflow=map(int,re.search(r'stack peak=(\d+) reserved=(\d+) overflow=(\d+)',result.out).groups())
    assert peak<reserved and not overflow,('C stack',peak,reserved,overflow)
    STACK_PEAKS.append(peak)
    result.cycles=result.cycles[1:] # exclude the added main-entry checkpoint
    return result


def setv(name, value, word=False):
    steps = [L.poke(name, value)]
    if word:
        steps.append(L.poke(name, value >> 8, 1))
    return steps


def scenario(values, names):
    steps = ['wait:1100', L.until('physics')]
    for name, value, word in values:
        steps += setv(name, value, word)
    steps += [L.until('frame_mark')]
    for name, word in names:
        steps.append(L.peek(name, 2 if word else 1))
    result = checked_run(DISK, steps)
    return [int.from_bytes(result.mem(L[name], 2 if word else 1), 'little', signed=word)
            for name, word in names]


base = [('launched', 1, False), ('advancing', 0, False),
        ('camera_z', 0, True), ('ball_x', 64 * 16, True),
        ('ball_y', 64 * 16, True), ('vel_x', 0, True), ('vel_y', 0, True)]

# The flight HUD stays quiet across outgoing, incoming and close returns,
# including toggling advancement. A sentinel on each page detects full HUD
# clears even if the same static text is subsequently painted again.
steps = ['wait:1100', L.until('physics')]
for name, value, word in base + [('ball_z', 80, True), ('vel_z', 1, False)]:
    steps += setv(name, value, word)
for _ in range(2):
    steps += [L.until('frame_mark'), L.until('physics')]
sentinels = [page+a2test.hgr_offset(190)+39 for page in (0x2000, 0x4000)]
for address in sentinels:
    steps += [f'poke:{address:04X}:40']
for z, direction, toggle in [(80, 1, False), (80, -1, False),
                              (20, -1, False), (20, 1, True), (80, 1, True)]:
    steps += setv('ball_z', z, True) + setv('vel_z', direction)
    if toggle:
        steps += ['key: ']
    for _ in range(2):
        steps += [L.until('frame_mark'), 'peek:2000:16384', L.until('physics')]
r = checked_run(DISK, steps)
for frame in range(10):
    pages = r.mem(0x2000, 16384, frame)
    for page in (0, 8192):
        assert pages[page+a2test.hgr_offset(190)+39] == 0x40, 'flight redrew HUD'
        for y in range(170, 178):
            row = page+a2test.hgr_offset(y)
            assert not any(pages[row:row+40]), 'flight status text remains'

# A swept axial step hits a panel, while the opening passes the same ball.
z, vz, hits = scenario(base + [('ball_z', 125, True), ('vel_z', 1, False),
                             ('ball_x', 100 * 16, True), ('wall_hits', 0, False)],
                       [('ball_z', True), ('vel_z', False), ('wall_hits', False)])
assert z < 126 and vz == 255 and hits == 1, ('panel collision', z, vz, hits)
z, vz = scenario(base + [('ball_z', 125, True), ('vel_z', 1, False), ('ball_x', 32*16, True)],
                  [('ball_z', True), ('vel_z', False)])
assert z == 129 and vz == 1, ('opening', z, vz)

# Floor and ceiling panels stop the ball on Y exactly like side panels on X.
# Level 2 cell 2 (z 384) opens upwards 0..48, cell 3 (z 512) downwards 80..127.
def level_scenario(number, values, names):
    steps = ['wait:1100', f'key:{number}', L.until('physics'), L.until('frame_mark'),
             L.until('physics'), L.until('frame_mark'), L.until('physics')]
    for name, value, word in values:
        steps += setv(name, value, word)
    steps += [L.until('frame_mark')] + [L.peek(name, 2 if word else 1) for name, word in names]
    result = checked_run(DISK, steps)
    return [int.from_bytes(result.mem(L[name], 2 if word else 1), 'little', signed=word)
            for name, word in names]


for plane, y, passes in [(384, 46*16, True), (384, 46*16+1, False), (384, 2*16, True),
                         (512, 82*16, True), (512, 82*16-1, False), (512, 2000, True)]:
    for direction in (1, -1):
        z, vz = level_scenario(2, base + [
            ('camera_z', plane-128, True), ('ball_z', plane-3*direction, True),
            ('vel_z', direction, False), ('ball_y', y, True)], [('ball_z', True), ('vel_z', False)])
        assert vz == (direction if passes else -direction) & 255, \
            ('floor/ceiling panel', plane, y, direction, z, vz)

# The bonus of level 1 (z 640, centre 88,40) gives one life, once, up to nine.
for x, y, lives, expected in [(88, 40, 4, (5, 1)), (77, 29, 4, (5, 1)), (76, 40, 4, (4, 0)),
                              (88, 52, 4, (4, 0)), (88, 40, 9, (9, 1))]:
    got = level_scenario(1, base + [('camera_z', 530, True), ('ball_z', 637, True),
        ('vel_z', 1, False), ('ball_x', x*16, True), ('ball_y', y*16, True),
        ('lives', lives, False)], [('lives', False), ('bonus_taken', False), ('vel_z', False)])
    assert tuple(got) == (*expected, 1), ('bonus', x, y, lives, got)
taken = level_scenario(1, base + [('camera_z', 530, True), ('ball_z', 637, True),
    ('vel_z', 1, False), ('ball_x', 88*16, True), ('ball_y', 40*16, True),
    ('bonus_taken', 1, False)], [('lives', False)])
assert taken == [4], 'bonus collected twice'

# Extra lives follow the player to the next course; fewer than four do not.
for lives, expected in [(6, 6), (2, 4)]:
    steps = ['wait:1100', L.until('frame_mark'), L.poke('won', 1), L.poke('lives', lives),
             'key:\\r', L.until('physics'), L.until('frame_mark'), L.peek('lives'), L.peek('level')]
    r = checked_run(DISK, steps)
    assert (r.mem(L['lives'], 1)[0], r.mem(L['level'], 1)[0]) == (expected, 1), ('carried lives', lives)

# An image that redrew the corridor is followed by six ball substeps instead of
# four but only one player step, so the ball keeps its speed while the player
# advances. The door clock counts the half tick every other time.
for parity in (0, 1):
    steps = ['wait:1100', L.until('physics')]
    for name, value, word in base + [('ball_z', 60, True), ('vel_z', 1, False),
                                     ('scene_redrawn', 1, False), ('ticks', 0, False),
                                     ('frame_count', parity, False)]:
        steps += setv(name, value, word)
    steps += [L.poke('advancing', 1), L.until('frame_mark'), L.peek('ball_z', 2),
              L.peek('camera_z', 2), L.peek('ticks'), L.peek('scene_redrawn')]
    r = checked_run(DISK, steps)
    assert (r.mem(L['ball_z'], 2)[0], r.mem(L['camera_z'], 2)[0], r.mem(L['ticks'], 1)[0],
            r.mem(L['scene_redrawn'], 1)[0]) == (66, 2, 1+parity, 1), 'catch-up tick'

# A close ball reflects off a side wall without escaping the world bounds.
x, vx, hits = scenario(base + [('ball_z', 40, True), ('vel_z', 1, False),
                              ('ball_x', 33, True), ('vel_x', -4, True),
                              ('wall_hits', 0, False)],
                        [('ball_x', True), ('vel_x', True), ('wall_hits', False)])
assert 32 <= x <= 2000 and vx == 4 and hits == 1, ('side wall', x, vx, hits)

# Rebound angle follows the impact offset, and a miss consumes exactly one life.
vz, vx, hits, lives = scenario(base + [('ball_z', 5, True), ('vel_z', -1, False),
                                     ('ball_x', 68 * 16, True), ('hits', 0, False)],
                              [('vel_z', False), ('vel_x', True), ('hits', False), ('lives', False)])
assert (vz, vx, hits, lives) == (1, 2, 1, 4), ('paddle rebound', vz, vx, hits, lives)
lives, launched, advance = scenario(base + [('ball_z', 5, True), ('vel_z', -1, False),
                                          ('ball_x', 12 * 16, True), ('advancing', 1, False)],
                                   [('lives', False), ('launched', False), ('advancing', False)])
assert (lives, launched, advance) == (3, 0, 0), ('miss', lives, launched, advance)

# Left and right edge aiming must be symmetric, without unsigned wraparound.
left_vx, = scenario(base + [('ball_z', 7, True), ('vel_z', -1, False),
                            ('ball_x', 56*16, True)], [('vel_x', True)])
right_vx, = scenario(base + [('ball_z', 7, True), ('vel_z', -1, False),
                             ('ball_x', 72*16, True)], [('vel_x', True)])
assert (left_vx, right_vx) == (-4, 4), ('asymmetric aiming', left_vx, right_vx)

# Wide impacts newly available on the larger paddle steer all four directions.
# Horizontal offsets of exactly +/-256 Q4 must not wrap to a central hit.
for dx, dy, expected in [(256, 0, (8, 0)), (-256, 0, (-8, 0)),
                          (0, 240, (0, 7)), (0, -240, (0, -7))]:
    vx, vy = scenario(base + [('ball_z', 7, True), ('vel_z', -1, False),
                              ('ball_x', 64*16+dx, True), ('ball_y', 64*16+dy, True)],
                      [('vel_x', True), ('vel_y', True)])
    assert (vx, vy) == expected, ('wide impact direction', dx, dy, vx, vy)

# A central paddle hit must preserve the incoming lateral component.
vx, vy = scenario(base + [('ball_z', 7, True), ('vel_z', -1, False),
                          ('vel_x', 4, True), ('vel_y', -4, True)],
                  [('vel_x', True), ('vel_y', True)])
assert (vx, vy) == (4, -4), ('central hit destroyed trajectory', vx, vy)

# The larger paddle catches wider aiming offsets at the center and retains
# perspective tolerance at the edges. One Q4 unit outside still loses a life.
for px, py, dx, dy, expected_hit in [
        (64, 64, 256, 0, True), (64, 64, -256, 0, True),
        (64, 64, 0, 240, True), (64, 64, 0, -240, True),
        (16, 64, 304, 0, True), (112, 64, -304, 0, True),
        (64, 24, 0, 280, True), (64, 104, 0, -280, True),
        (16, 24, 304, 280, True), (112, 104, -304, -280, True),
        (16, 64, 305, 0, False), (112, 64, -305, 0, False),
        (64, 64, 257, 0, False), (64, 64, 0, 241, False)]:
    hits, lives, launched = scenario(base + [('paddle_x', px, False), ('paddle_y', py, False),
                            ('ball_x', px*16+dx, True), ('ball_y', py*16+dy, True),
                            ('ball_z', 7, True), ('vel_z', -1, False), ('hits', 0, False)],
                           [('hits', False), ('lives', False), ('launched', False)])
    assert (hits, lives, launched) == ((1, 4, 1) if expected_hit else (0, 3, 0)), \
        ('edge tolerance or free rebound', px, py, dx, dy, hits, lives, launched)

# The back face reflects an approaching ball, not a ball moving away from it.
z, vz, hits = scenario(base + [('ball_z', 387, True), ('vel_z', -1, False),
                              ('ball_x', 100 * 16, True), ('wall_hits', 0, False)],
                       [('ball_z', True), ('vel_z', False), ('wall_hits', False)])
assert z > 386 and vz == 1 and hits == 1, ('back face', z, vz, hits)
z, vz, hits = scenario(base + [('ball_z', 126, True), ('vel_z', -1, False),
                              ('ball_x', 100 * 16, True), ('wall_hits', 0, False)],
                       [('ball_z', True), ('vel_z', False), ('wall_hits', False)])
assert z == 122 and vz == 255 and hits == 0, ('repeated contact', z, vz, hits)

# After a miss near a wall, serving must not place the ball through the panel.
for plane, cases in [(128, ((46, 0), (47, 1), (100, 1))),
                     (256, ((81, 2), (82, 0)))]:
    for camera in range(plane-10, plane, 2):
        for x, hint in cases:
            steps = ['wait:1100', L.until('frame_mark')]
            steps += setv('camera_z', camera, True) + setv('paddle_x', x)
            steps += ['key:\\r', L.until('physics'), L.until('frame_mark'),
                      L.peek('launched'), L.peek('blocked')]
            r = checked_run(DISK, steps)
            assert (r.mem(L['launched'], 1)[0], r.mem(L['blocked'], 1)[0]) == \
                (int(hint == 0), hint), ('serve at panel', camera, x, hint)

# The camera cannot push the paddle through a solid barrier.
camera, blocked = scenario(base + [('camera_z', 118, True), ('ball_z', 160, True),
                                  ('vel_z', 1, False), ('advancing', 1, False),
                                  ('paddle_x', 100, False)],
                           [('camera_z', True), ('blocked', False)])
assert camera == 118 and blocked == 1, ('camera barrier', camera, blocked)
camera, blocked = scenario(base + [('camera_z', 118, True), ('ball_z', 160, True),
                                  ('vel_z', 1, False), ('advancing', 1, False),
                                  ('paddle_x', 34, False)],
                           [('camera_z', True), ('blocked', False)])
assert camera == 120 and blocked == 0, ('camera opening', camera, blocked)
camera, blocked = scenario(base + [('camera_z', 118, True), ('ball_z', 160, True),
                                  ('vel_z', 1, False), ('advancing', 1, False),
                                  ('paddle_x', 35, False)],
                           [('camera_z', True), ('blocked', False)])
assert camera == 118 and blocked == 1, ('larger paddle clips opening', camera, blocked)
camera, blocked = scenario(base + [('camera_z', 246, True), ('ball_z', 300, True),
                                  ('vel_z', 1, False), ('advancing', 1, False),
                                  ('paddle_x', 30, False)],
                           [('camera_z', True), ('blocked', False)])
assert camera == 246 and blocked == 2, ('right alignment hint', camera, blocked)

# Only the target cell wins; merely reaching the back of the corridor does not.
z, vz, victory = scenario(base + [('ball_z', 1533, True), ('camera_z', 1280, True), ('vel_z', 1, False),
                                ('ball_x', 90*16, True)],
                          [('ball_z', True), ('vel_z', False), ('won', False)])
assert z < 1534 and vz == 255 and victory == 0, ('back-wall miss', z, vz, victory)
victory, = scenario(base + [('ball_z', 1533, True), ('camera_z', 1280, True), ('vel_z', 1, False)], [('won', False)])
assert victory == 1, 'target hit did not win'
victory, = scenario(base + [('camera_z', 1502, True), ('ball_z', 1524, True),
                            ('vel_z', 1, False), ('ball_x', 90*16, True),
                            ('advancing', 1, False)], [('won', False)])
assert victory == 0, 'camera reaching the end won without a target hit'
victory, = scenario(base + [('ball_z', 1533, True), ('vel_z', 1, False)], [('won', False)])
assert victory == 0, 'distant target won before reaching final chamber'

# Pause stabilizes BOTH pages (including overlaps), even through many renders.
steps = ['wait:1100', 'key:P', 'wait:60', L.until('frame_mark'),
         'peek:2000:16384', 'wait:100', L.until('frame_mark'), 'peek:2000:16384',
         L.peek('paused'), 'key:P', 'wait:80', L.peek('paused'),
         'key:L', 'wait:20', L.peek('paddle_x'), 'key:I', 'wait:20', L.peek('paddle_y'),
         'key:R', 'wait:20', L.peek('lives')]
r = checked_run(DISK, steps)
assert r.mem(0x2000, 16384, 0) == r.mem(0x2000, 16384, 1), 'pause changed page contents'
assert r.mem(L['paused'], 1, 0) == b'\x01' and r.mem(L['paused'], 1, 1) == b'\0'
assert r.mem(L['paddle_x'], 1)[0] > 64 and r.mem(L['paddle_y'], 1)[0] < 64
assert r.mem(L['lives'], 1) == b'\x04'

# Inject firmware polling results to exercise the mouse contract in the actual
# game binary. This checks the game logic; it is not a mouse-hardware test.
steps = ['wait:1100', L.until('frame_mark'), L.poke('mouse_enabled', 1),
         f'poke:{L["mouse_poll"]:04X}:60', L.poke('mouse_x', 70),
         L.poke('mouse_y', 96), L.poke('mouse_buttons', 0),
         L.until('physics'), L.until('frame_mark')]
for x, y, control in [(110, 60, 'click'), (30, 140, 'return')]:
    steps += ['key:R', L.until('physics'), L.until('frame_mark'),
              L.poke('mouse_buttons', 0), L.until('physics'), L.until('frame_mark'),
              L.poke('mouse_x', x), L.poke('mouse_y', y)]
    if control == 'click':
        steps += [L.poke('mouse_buttons', 128)]
    else:
        steps += ['key:\\r']
    steps += [L.until('physics'), L.until('frame_mark'), L.peek('paddle_x'),
              L.peek('paddle_y'), L.peek('ball_x', 2), L.peek('ball_y', 2), L.peek('launched')]
r = checked_run(DISK, steps)
for index in range(2):
    assert r.mem(L['launched'], 1, index) == b'\x01'
    for ball, paddle in [('ball_x', 'paddle_x'), ('ball_y', 'paddle_y')]:
        position = int.from_bytes(r.mem(L[ball], 2, index), 'little')
        assert position == 16*r.mem(L[paddle], 1, index)[0], 'serve used old paddle position'

steps = ['wait:1100', L.until('frame_mark'), L.poke('mouse_enabled', 1),
         f'poke:{L["mouse_poll"]:04X}:60', L.poke('mouse_x', 70),
         L.poke('mouse_y', 96), L.poke('mouse_buttons', 0),
         L.until('physics'), L.until('frame_mark'),
         L.poke('mouse_buttons', 128), L.until('physics'), L.until('frame_mark'),
         L.peek('launched'), L.peek('camera_z', 2),
         L.poke('mouse_buttons', 0), L.until('physics'), L.until('frame_mark'),
         L.peek('advancing')]
steps += setv('ball_z', 60, True) + setv('vel_z', -1)
steps += [L.poke('mouse_buttons', 128), L.until('physics'), L.until('frame_mark'),
          L.peek('launched'), L.peek('vel_z'), L.peek('ball_z', 2),
          L.peek('camera_z', 2), L.peek('lives')]
r = checked_run(DISK, steps)
assert r.mem(L['launched'], 1, 0) == b'\x01'
assert r.mem(L['advancing'], 1) == b'\0', 'button release did not stop advance'
assert r.mem(L['launched'], 1, 1) == b'\x01' and r.mem(L['vel_z'], 1) == b'\xff'
assert int.from_bytes(r.mem(L['ball_z'], 2), 'little') == 56, 'click caught/relaunched an incoming ball'
cam0 = int.from_bytes(r.mem(L['camera_z'], 2, 0), 'little')
cam1 = int.from_bytes(r.mem(L['camera_z'], 2, 1), 'little')
assert cam1-cam0 == 2, ('mouse advance speed', cam0, cam1)
assert r.mem(L['lives'], 1) == b'\x04'

# A button already down at mouse initialization is not a new click.
steps = [L.until('mouse_init')] + a2test.pokes(L['mouse_init'], [0xA9, 1, 0xA2, 0, 0x60])
steps += [f'poke:{L["mouse_poll"]:04X}:60', L.poke('mouse_x', 70), L.poke('mouse_y', 96)]
for button in (128, 0, 128):
    steps += [L.poke('mouse_buttons', button), L.until('physics'), L.until('frame_mark'),
              L.peek('launched')]
r = checked_run(DISK, steps)
assert [r.mem(L['launched'], 1, i)[0] for i in range(3)] == [0, 0, 1]

# Both devices can steer. A stationary mouse axis leaves keyboard input in place.
steps = ['wait:1100', L.until('frame_mark'), L.poke('mouse_enabled', 1),
         f'poke:{L["mouse_poll"]:04X}:60', L.poke('mouse_x', 70), L.poke('mouse_y', 96)]
for inputs in ([], ['key:J'], ['key:I'], [], [L.poke('mouse_y', 191)],
               [L.poke('mouse_x', 0)], ['key:J'], [L.poke('mouse_x', 137)], ['key:L']):
    steps += inputs + [L.until('physics'), L.until('frame_mark'), L.peek('paddle_x'),
                       L.peek('paddle_y')]
r = checked_run(DISK, steps)
positions = [(r.mem(L['paddle_x'], 1, i)[0], r.mem(L['paddle_y'], 1, i)[0]) for i in range(9)]
assert positions == [(64, 64), (61, 64), (61, 60), (61, 60), (61, 116),
                     (8, 116), (8, 116), (118, 116), (120, 116)], positions

# Space toggles camera movement even when an AppleMouse is present and idle.
steps = ['wait:1100', L.until('frame_mark'), L.poke('mouse_enabled', 1),
         f'poke:{L["mouse_poll"]:04X}:60', L.poke('mouse_buttons', 0),
         'key:\\r', L.until('physics'), L.until('frame_mark')]
for key in ('key: ', None, 'key: ', None):
    if key:
        steps.append(key)
    steps += [L.until('physics'), L.until('frame_mark'), L.peek('camera_z', 2)]
r = checked_run(DISK, steps)
positions = [int.from_bytes(r.mem(L['camera_z'], 2, i), 'little') for i in range(4)]
assert positions[0] > 0 and positions[1:] == [positions[0] + 2] * 3, \
    ('Space with idle mouse', positions)

# Repeated paddle contacts keep the ball free, including fresh clicks. Moving
# the mouse and pressing Return after a contact must not move/re-serve it.
steps = ['wait:1100', L.until('frame_mark'), L.poke('mouse_enabled', 1),
         f'poke:{L["mouse_poll"]:04X}:60', L.poke('mouse_x', 70),
         L.poke('mouse_y', 96), L.poke('launched', 1), L.poke('hits', 0), 'spk']
for button in (0, 128, 0, 128):
    steps += [L.poke('mouse_buttons', button), L.until('physics')]
    for name, value, word in [('ball_z', 7, True), ('ball_x', 1024, True),
                              ('ball_y', 1024, True), ('vel_x', 0, True),
                              ('vel_y', 0, True), ('vel_z', -1, False)]:
        steps += setv(name, value, word)
    steps += [L.until('frame_mark'), L.peek('launched'), L.peek('hits'),
              L.peek('vel_z'), L.peek('ball_z', 2), L.peek('lives'), 'spk']
steps += [L.poke('mouse_x', 110), L.poke('mouse_y', 60),
          L.poke('mouse_buttons', 0), 'key:\\r', L.until('physics'),
          L.until('frame_mark'), L.peek('ball_x', 2), L.peek('ball_y', 2),
          L.peek('paddle_x'), L.peek('paddle_y'), L.peek('launched')]
r = checked_run(DISK, steps)
for index in range(4):
    assert r.mem(L['launched'], 1, index) == b'\x01', 'paddle contact caught ball'
    assert r.mem(L['hits'], 1, index) == bytes([index+1]), 'missing/duplicate rebound'
    assert r.mem(L['vel_z'], 1, index) == b'\x01'
    assert int.from_bytes(r.mem(L['ball_z'], 2, index), 'little') > 7
    assert r.mem(L['lives'], 1, index) == b'\x04'
    assert r.spk[index+1] == 12, 'paddle cue missing or repeated'
assert r.mem(L['ball_x'], 2) == r.mem(L['ball_y'], 2) == b'\0\x04'
assert r.mem(L['paddle_x'], 1)[0] != 64 and r.mem(L['paddle_y'], 1)[0] != 64
assert r.mem(L['launched'], 1, 4) == b'\x01', 'Return recaptured ball'

# A held mouse button cannot automatically relaunch after losing a life.
steps = ['wait:1100', L.until('frame_mark'), L.poke('mouse_enabled', 1),
         f'poke:{L["mouse_poll"]:04X}:60', L.poke('mouse_x', 70),
         L.poke('mouse_y', 96), L.poke('mouse_buttons', 128), L.until('physics')]
for name, value, word in [('ball_z', 7, True), ('ball_x', 192, True),
                          ('vel_x', 0, True), ('vel_y', 0, True), ('vel_z', -1, False)]:
    steps += setv(name, value, word)
steps += [L.until('frame_mark'), L.peek('lives'), L.peek('launched'),
          L.until('physics'), L.until('frame_mark'), L.peek('launched'),
          L.poke('mouse_buttons', 0), L.until('physics'), L.until('frame_mark'),
          L.poke('mouse_buttons', 128), L.until('physics'), L.until('frame_mark'),
          L.peek('launched'), L.peek('lives')]
r = checked_run(DISK, steps)
assert r.mem(L['lives'], 1, 0) == r.mem(L['lives'], 1, 1) == b'\x03'
assert r.mem(L['launched'], 1, 0) == r.mem(L['launched'], 1, 1) == b'\0'
assert r.mem(L['launched'], 1, 2) == b'\x01'

# Mouse presses consumed during pause do not become serves upon resuming.
steps = ['wait:1100', L.until('frame_mark'), L.poke('mouse_enabled', 1),
         f'poke:{L["mouse_poll"]:04X}:60', L.poke('mouse_buttons', 0),
         'key:P', L.until('physics'), L.until('frame_mark'),
         L.poke('mouse_buttons', 128), L.until('physics'), L.until('frame_mark'),
         'key:P', L.until('physics'), L.until('frame_mark'), L.peek('paused'), L.peek('launched')]
r = checked_run(DISK, steps)
assert r.mem(L['paused'], 1) == r.mem(L['launched'], 1) == b'\0'

# Sound can be muted; restarting preserves that preference. A serve is one
# short cue, with no repeated sound on the next display page.
steps = ['wait:1100', L.until('frame_mark')]
for _ in range(2):
    steps += ['key:M', L.until('physics'), L.until('frame_mark'),
              'key:R', L.until('physics'), L.until('frame_mark'), 'spk',
              'key:\\r', L.until('physics'), L.until('frame_mark'), 'spk',
              L.until('physics'), L.until('frame_mark'), 'spk']
r = checked_run(DISK, steps)
assert r.spk[1:3] == [0, 0] and r.spk[4:6] == [12, 0], ('mute/serve cues', r.spk)

# A centered shot must NOT complete the course. The first broad wall stops
# both the ball and the advancing player until the paddle moves left.
r = checked_run(DISK, ['wait:1100', 'key:\\r', 'wait:8', 'key: ', 'wait:3000',
                     L.until('frame_mark'), L.peek('won'), L.peek('lives'), L.peek('camera_z', 2),
                     'key:R', 'wait:20', L.peek('won'), L.peek('camera_z', 2),
                     'key:\\e', 'wait:30', 'peek:03F2:3', 'text'])
assert r.mem(L['won'], 1, 0) == b'\0', 'centered shot bypassed the chicanes'
assert r.mem(L['lives'], 1) == b'\x04', 'centered course lost lives'
assert 0 < int.from_bytes(r.mem(L['camera_z'], 2, 0), 'little') <= 118
assert r.mem(L['won'], 1, 1) == b'\0' and r.mem(L['camera_z'], 2, 1) == b'\0\0'
assert r.mem(0x03F2, 3)[:2] == b'\xbf\x9d', 'DOS reset vector not restored'
assert any(']' in screen for screen in r.text_screens()), 'DOS prompt missing'

# Report completed image costs, distinguishing cached frames from redraws.
steps = ['wait:1100', L.until('frame_mark')]
for _ in range(16):
    steps += [L.until('physics'), L.until('frame_mark')]
r = checked_run(DISK, steps)
cycles = r.cycles[::2]
costs = [b-a for a, b in zip(cycles, cycles[1:])]
assert min(costs) < 60000 and max(costs) < 250000, ('frame budget', costs)
print('LIGHT3DBALL: collisions, aiming, barriers, double-page pause, controls, straight-shot blocking and DOS exit passed.')
print(f'Frame costs including delay: {min(costs):,}–{max(costs):,} cycles at 1.02 MHz.')

print(f'Observed C stack peak: {max(STACK_PEAKS)} / {L["__STACKSIZE__"]} bytes.')
