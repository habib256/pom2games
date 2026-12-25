#!/usr/bin/env python3
"""Replay ten fixed victories and the first level-seven loss on private disks.

The route finder used player coordinates during exploration. These runs
have fixed keyboard sequences, no memory writes and no adaptive decisions.
Usage: python3 tests/test_routes.py [LEVEL ...]
"""
import argparse
import json
from pathlib import Path
import re
import tempfile

from common import L, a2test, disk_with, text_screen
import mkmap

FIXTURE = Path(__file__).with_name('fixtures') / 'generated_routes.json'


def replay(case):
    level = case['level']
    world = mkmap.Map(case['seed'], level)
    heading = mkmap.heading_to(*world.start, mkmap.W//2, mkmap.H//2)
    grid = mkmap.map_bin(world.h, world.water, world.start, world.goal,
                         heading, level, woods=world.forest)
    keys = case['commands']
    steps = [L.until('idle', 30000)]
    for i, key in enumerate(keys):
        target = 'input_number_idle' if key == 'LOOK AZ' else 'idle'
        if i == len(keys)-1:
            target = 'ending_key'
        steps += ['key:' + key, 'press:\\r', 'wait:1', L.until(target, 130000),
                  L.peek('nature_frequency'), 'peek:7010:3']
    steps += ['peek:0400:1024', L.peek('won'), L.peek('dead')]
    with tempfile.TemporaryDirectory() as work:
        disk = disk_with(work, grid)
        raw = a2test.run(disk, steps, timeout=1800).data
    # Compare every sampled frequency and cabin position, including at the end.
    assert raw[:-1026] == (b'\x01' + bytes(grid[16:19])) * len(keys), level
    page = '\n'.join(text_screen(raw[-1026:-2]))
    won = case['won']
    assert raw[-2:] == bytes([won, not won]), (level, page)
    title = 'RANGER OUTPOST REACHED' if won else 'LOST IN THE WILDERNESS'
    assert title in page, (level, page)
    for name, value in case['expected'].items():
        result = re.search(re.escape(name) + r': (\d+)', page)
        assert result and int(result.group(1)) == value, (level, name, value, page)
    print(f'  Level {level}, {len(keys)} inputs, {title}, all seven statistics OK', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('levels', type=int, nargs='*')
    args = parser.parse_args()
    cases = json.loads(FIXTURE.read_text())
    levels = set(range(1, 11))
    if not set(args.levels) <= levels:
        parser.error('Levels must be between 1 and 10.')
    assert {c['level'] for c in cases if c['won']} == levels
    assert [c['level'] for c in cases if not c['won']] == [7]
    for case in cases:
        if not args.levels or case['level'] in args.levels:
            replay(case)


if __name__ == '__main__':
    main()
