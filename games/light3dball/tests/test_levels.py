#!/usr/bin/env python3
"""Packed levels, unobstructed-shot exclusion, transitions and actual campaign."""
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'dev/tools'))
import a2test
from layout import CORNERS, LEVELS, MOVING, opening, phases

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / 'light3dball'
L = a2test.labels(GAME / 'build/game.lbl', strip=True)
DISK = ROOT.parent / 'dist/LIGHT3DBALL.dsk'


def polygon_clip(points, a, b, c):
    """Keep a*start_x+b*target_x >= c, using exact rational intersections."""
    result = []
    for p, q in zip(points, points[1:]+points[:1]):
        dp, dq = a*p[0]+b*p[1]-c, a*q[0]+b*q[1]-c
        if dp >= 0:
            result.append(p)
        if (dp < 0) != (dq < 0):
            t = Fraction(dp, dp-dq)
            result.append((p[0]+t*(q[0]-p[0]), p[1]+t*(q[1]-p[1])))
    return result


def word(value):
    return list((value & 65535).to_bytes(2, 'little'))


write = a2test.pokes


for index, level in enumerate(LEVELS):
    assert level['length'] == [1536, 1792, 2048, 2560, 3072][index]
    obstacles = level['obstacles']
    assert len(obstacles) == [8, 10, 12, 14, 18][index]
    assert len([o for o in obstacles if o['kind'] in MOVING]) == [0, 0, 3, 0, 4][index]
    # Both axes matter from level 2 on; level 1 only teaches left and right.
    assert (sum(o['kind'] in 'UBV' for o in obstacles) >= 4) == (index > 0)
    assert level['bonus']['z'] not in [o['z'] for o in obstacles]
    assert level['bonus']['z'] < obstacles[-1]['z']
    assert obstacles[-1]['z'] == level['length']-256
    assert all(o['z'] % 128 == 0 and 0 < o['z'] < level['length'] for o in obstacles)
    assert len({o['z'] for o in obstacles}) == len(obstacles)
    # 32 contour records per page: a wall is one box, a door two, the bonus a
    # box and a plus sign; the back wall and the target add two boxes.
    lines = [0]*28
    for o in obstacles:
        lines[o['z']//128-1] = 8 if o['kind'] in MOVING else 4
    lines[level['bonus']['z']//128-1] = 6
    assert max(sum(lines[first:first+4]) + 8 for first in range(24)) <= 32
    polygon = [(Fraction(x), Fraction(y)) for x, y in [(0, 56), (127, 56), (127, 72), (0, 72)]]
    for obstacle in obstacles:
        if obstacle['kind'] not in 'LR':
            continue  # fixed side walls alone must block every straight shot
        left, right = opening(obstacle)[:2]
        z, length = obstacle['z']-2, level['length']-2
        polygon = polygon_clip(polygon, length-z, z, (left+2)*length)
        polygon = polygon_clip(polygon, -(length-z), -z, -(right-2)*length)
        if not polygon:
            break
    assert not polygon, ('direct shot possible', index+1)

# Inspect native opening() for every grid cell and representative door phases.
for index, level in enumerate(LEVELS):
    obstacles = {o['z']//128-1:o for o in level['obstacles']}
    body = [0xAD,0,7,0x20,L['opening']&255,L['opening']>>8,
            0x20,L['frame_mark']&255,L['frame_mark']>>8,0x4C,0,4]
    steps = ['wait:1100', f'key:{index+1}', L.until('physics'), L.until('frame_mark'),
             L.peek('level_length',2), L.peek('level_slots')]
    steps += write(0x0400,body) + write(L['physics'], [0x4C,0,4])
    expected = []
    for slot in range(level['length']//128):
        obstacle=obstacles.get(slot)
        for phase in phases(obstacle):
            steps += ['poke:0700:%02X'%slot, L.poke('door_phase',phase),
                      L.until('opening'), L.until('frame_mark'),
                      L.peek('plane',2), L.peek('aperture_l'), L.peek('aperture_r'),
                      L.peek('aperture_t'), L.peek('aperture_b'), L.peek('aperture_moving'),
                      L.peek('bonus_x'), L.peek('bonus_y')]
            expected.append((slot, opening(obstacle,phase)))
    r = a2test.run(DISK,steps)
    assert int.from_bytes(r.mem(L['level_length'],2),'little') == level['length']
    assert r.mem(L['level_slots'],1) == bytes([level['length']//128])
    for occurrence,(slot,values) in enumerate(expected):
        assert r.mem(L['plane'],2,occurrence) == bytes(word((slot+1)*128))
        for name,value in zip(('aperture_l','aperture_r','aperture_t','aperture_b','aperture_moving'),values):
            assert r.mem(L[name],1,occurrence) == bytes([value]), (index,slot,name,values)
        bonus = level['bonus']
        if slot == bonus['z']//128-1:
            assert (r.mem(L['bonus_x'],1,occurrence)[0], r.mem(L['bonus_y'],1,occurrence)[0]) \
                == CORNERS[bonus['corner']], ('bonus corner',index)
        else:
            assert r.mem(L['bonus_x'],1,occurrence) == b'\0', ('bonus outside its cell',index,slot)

# Campaign progression requires a target hit, then a deliberate new input.
steps = ['wait:1100', L.until('frame_mark')]
for index,level in enumerate(LEVELS):
    steps += [L.until('physics'), L.poke('launched',1), L.poke('advancing',0),
              L.poke('vel_z',1)]
    for name,value in [('camera_z',level['length']-256), ('ball_z',level['length']-3),
                       ('ball_x',1024), ('ball_y',1024), ('vel_x',0), ('vel_y',0)]:
        steps += write(L[name],word(value))
    steps += [L.until('frame_mark'), L.until('physics'), L.until('frame_mark'),
              L.peek('won'),L.peek('level')]
    if index < 4:
        steps += ['key:\\r',L.until('physics'),L.until('frame_mark'),L.peek('level'),L.peek('camera_z',2)]
steps += ['key:R',L.until('physics'),L.until('frame_mark'),L.peek('won'),L.peek('level')]
r = a2test.run(DISK,steps)
for index in range(5):
    assert r.mem(L['won'],1,index) == b'\x01'
    assert r.mem(L['level'],1,2*index if index<4 else 8) == bytes([index])
    if index < 4:
        assert r.mem(L['level'],1,2*index+1) == bytes([index+1])
        assert r.mem(L['camera_z'],2,index) == b'\0\0'
assert r.mem(L['won'],1,5) == b'\0' and r.mem(L['level'],1,9) == b'\0'

# A click to continue on the victory screen must yield to either DOS exit key.
for exit_key in ('Q', '\\e'):
    steps = ['wait:1100', L.until('frame_mark'), L.poke('won',1),
             L.poke('mouse_enabled',1), L.poke('mouse_poll',0x60),
             L.poke('mouse_buttons',128), f'key:{exit_key}', 'wait:30', L.peek('level'), 'text']
    result = a2test.run(DISK, steps)
    assert result.mem(L['level'],1) == b'\0', ('advanced while quitting', exit_key)
    assert any('|]' in screen for screen in result.text_screens()), ('exit on victory', exit_key)

# Complete all five levels by steering only simulated mouse input. The
# production ball, lives, obstacles, timing and win conditions stay intact.
with tempfile.TemporaryDirectory(prefix='light3d-pilot-') as tmp:
    work = Path(tmp)
    names = ['frame_mark','mouse_enabled','mouse_poll','mouse_x','mouse_y','mouse_buttons',
             'level','level_length','level_slots','door_phase','level_maps','lives','won',
             'launched','camera_z','ball_x','ball_y','ball_z','vel_x','vel_y','vel_z']
    (work/'game_labels.h').write_text(''.join(f'#define {n.upper()} 0x{L[n]:04X}\n' for n in names))
    native = ROOT.parent/'dev/tools/a2run'
    pilot = work/'pilot'
    subprocess.run(['cc','-O2','-std=c99','-DA2RUN_LIB','-I'+str(native),'-I'+str(work),
                    str(GAME/'tests/pilot.c'),str(native/'a2run.c'),str(native/'cpu6502.c'),
                    '-lz','-o',str(pilot)],check=True)
    r = subprocess.run([str(pilot),str(DISK),str(ROOT.parent/'dev/tools/a2shot/roms')],
                       capture_output=True,text=True,timeout=120)
    print(r.stdout,end='')
    assert r.returncode == 0, r.stdout+r.stderr
print('LIGHT3DBALL levels: all layouts, no direct shots, moving doors, progression and actual five-level campaign passed.')
