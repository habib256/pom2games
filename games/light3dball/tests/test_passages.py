#!/usr/bin/env python3
"""Check actual player clearance at every wall and every moving-door phase."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'dev/tools'))
import a2test
from layout import LEVELS as levels, opening, phases

ROOT = Path(__file__).resolve().parents[2]
L = a2test.labels(ROOT/'light3dball/build/game.lbl', strip=True)
DISK = ROOT.parent/'dist/LIGHT3DBALL.dsk'
total = 0
for level, layout in enumerate(levels):
    cases = []
    for obstacle in layout['obstacles']:
        width = obstacle['width']
        assert width >= 48, ('large paddle has too little clearance', level+1, obstacle)
        vertical = obstacle['kind'] in 'UBV'
        for phase in phases(obstacle):
            low, high = opening(obstacle, phase)[2:4] if vertical else opening(obstacle, phase)[:2]
            first, last, step = (12, 116, 4) if vertical else (8, 120, 3)
            lo = max(first, low+14) if low else first
            hi = min(last, high-14) if high<127 else last
            assert hi-lo >= 18, ('insufficient steering margin', level+1, phase, lo, hi)
            assert sum(lo <= 64+step*n <= hi for n in range(-19,20)) >= (4 if vertical else 6), \
                ('opening unreachable at keyboard step', level+1, phase, lo, hi)
            for at in (lo-1, lo, (lo+hi)//2, hi, hi+1):
                if first <= at <= last:
                    way = 2 if low and at-14 < low else 1 if high<127 and at+14 > high else 0
                    cases.append((obstacle['z'], phase, 64 if vertical else at,
                                  at if vertical else 64, way+2 if way and vertical else way))
    for start in range(0, len(cases), 96):
        batch = cases[start:start+96]
        steps = ['wait:1100', f'key:{level+1}', L.until('physics')]
        for plane, phase, x, y, blocked in batch:
            values = [('camera_z', plane-10, True), ('ball_z', plane+40, True),
                      ('ball_x', 64*16, True), ('ball_y', 64*16, True),
                      ('vel_x', 0, True), ('vel_y', 0, True), ('vel_z', 1, False),
                      ('paddle_x', x, False), ('paddle_y', y, False),
                      ('launched', 1, False), ('advancing', 1, False),
                      ('paused', 0, False), ('ticks', phase*8, False)]
            for name, value, word in values:
                steps += [L.poke(name, value)]
                if word:
                    steps += [L.poke(name, value>>8, 1)]
            steps += [L.until('frame_mark'), L.peek('camera_z', 2), L.peek('blocked'),
                      L.until('physics')]
        result = a2test.run(DISK, steps)
        for index, (plane, phase, x, y, blocked) in enumerate(batch):
            expected_camera = plane-10+(0 if blocked else 2)
            assert result.mem(L['camera_z'], 2, index) == expected_camera.to_bytes(2, 'little'), \
                ('player passage', level+1, plane, phase, x, y, blocked,
                 result.mem(L['camera_z'], 2, index), result.mem(L['blocked'], 1, index))
            assert result.mem(L['blocked'], 1, index) == bytes([blocked]), \
                ('alignment direction', level+1, plane, phase, x, y, blocked)
        total += len(batch)
print(f'LIGHT3DBALL passages: {total} native clearance cases, all five levels and 32 door phases passed.')
