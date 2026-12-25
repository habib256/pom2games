#!/usr/bin/env python3
"""Exercise two seeds at every difficulty on private disks, including 3-pack boots."""
from pathlib import Path
import tempfile
import zlib

from common import disk_with
from dos33 import catalog, read_file, replace_file
import mkmap
from test_mapgen import check_paths
from test_save import A, B, LOADED, field, minutes, run, same, saved_after_hint


def exercise(tmp, seed, level, foreign):
    terrain = mkmap.Map(seed, level)
    check_paths(terrain)
    heading = mkmap.heading_to(*terrain.start, mkmap.W//2, mkmap.H//2)
    grid = mkmap.map_bin(terrain.h, terrain.water, terrain.start, terrain.goal,
                         heading, level, woods=terrain.forest)
    assert not grid[64 + grid[18]*mkmap.GW + grid[17]] & 128
    disk = disk_with(tmp, grid)
    image = disk.read_bytes()
    files = catalog(image)
    packs = sum(name.startswith('WILDPAK') for name, *_ in files)
    signature = zlib.crc32(grid).to_bytes(4, 'little')
    for slot in (A, B):
        assert read_file(image, slot)[4:10] == signature + bytes(2)
    written = tmp / 'written.dsk'
    future = ['WAIT 8 MIN', 'EXIT TENT', 'VIEW']
    frames = run(disk, ['USE TENT', 'REST 7 H', 'DRINK WATER 4 OZ', 'SAVE', *future], written)
    assert 'TENT UP.' in frames[0][0]
    saved = frames[3]
    assert minutes(saved) == 430 and field(saved, 'shelter_inside') == b'\x02'
    saved_after_hint(frames[2], saved)
    assert catalog(written.read_bytes()) == files
    cold = run(written, ['RESTORE', *future])
    same(saved, cold[0], LOADED)
    for left, right in zip(frames[4:], cold[1:], strict=True):
        same(left, right)
    assert minutes(cold[-1]) == 438 and field(cold[-1], 'shelter_inside') == b'\0'
    if foreign is not None:
        # A real save from the previous map has a valid checksum of its own.
        assert foreign[4:8] != signature
        different = bytearray(image)
        replace_file(different, A, foreign)
        disk.write_bytes(different)
        copy = tmp / 'untouched.dsk'
        before, refused, blocked = run(disk, ['', 'RESTORE', 'SAVE'], copy)
        same(before, refused, 'WRONG MAP OR SAVE VERSION.')
        same(before, blocked, 'WRONG MAP OR SAVE VERSION.')
        assert copy.read_bytes() == different
    print(f'  Seed {seed:4} level {level:2}: {packs} packs, saved in tent, cold resume and exit OK',
          flush=True)
    return read_file(written.read_bytes(), A)


if __name__ == '__main__':
    previous = None
    for seed in (1985, 7):
        for difficulty in range(1, 11):
            with tempfile.TemporaryDirectory() as work:
                previous = exercise(Path(work), seed, difficulty, previous)
    print('  20 playable starts and 19 cross-map refusals OK')
