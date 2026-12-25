#!/usr/bin/env python3
"""Compare uninterrupted play with a disk write and reboot after every move.

Use only the archived disk, keyboard events and reads. Check each generation
on disk, the restored screen and all persisted bytes before the next action.
"""
from pathlib import Path
import tempfile
import zipfile

from common import L, a2test, hgr_rows, text_screen
from preview import ARCHIVE, verify
from test_expedition import LEGS
from test_save import (A, B, LOADED, SNAP, STRIDE, field, minutes, record,
                       same, saved_after_hint)
from test_trip import ROUTE


def commands(keys):
    """Treat a numeric prompt or a visit to STATUS as one player action."""
    it = iter(keys)
    for key in it:
        if key in ('LOOK AZ', 'STATUS'):
            yield key, next(it)
        else:
            yield key,


def play(disk, moves, ending, reload=False, output=None):
    steps = [L.until('idle', 30000)]
    groups = ([('RESTORE',)] if reload else []) + moves + ([('SAVE',)] if output else [])
    for i, group in enumerate(groups):
        for key in group:
            target = {'LOOK AZ': 'input_number_idle', 'STATUS': 'status_key'}.get(key, 'idle')
            if ending and i == len(groups)-1:
                target = 'ending_key'
            steps += ['press:\\e'] if key == 'ESC' else ['key:' + key, 'press:\\r']
            steps += ['wait:1', L.until(target, 95000)]
        steps += SNAP
    if output:
        steps.append('dsk:' + str(output))
    data = a2test.run(disk, steps, timeout=3600).data
    assert len(data) == STRIDE * len(groups), len(data)
    frames = []
    for pos in range(0, len(data), STRIDE):
        block = data[pos:pos+STRIDE]
        frames.append(('\n'.join(text_screen(block[:1024])),
                       hgr_rows(block[1024:9216]), block[9216:]))
    return frames


def compare(start, keys, total):
    moves = list(commands(keys))
    reference = play(start, moves, True)
    assert 'RANGER OUTPOST REACHED' in reference[-1][0]
    assert minutes(reference[-1]) == total
    disk = start
    last = None
    for i, (move, uninterrupted) in enumerate(zip(moves, reference, strict=True), 1):
        ending = i == len(moves)
        dest = None if ending else start.with_name(f'{total}-{i}.dsk')
        print(f'  {total} min, action {i}/{len(moves)}: {" ".join(move)}', flush=True)
        frames = play(disk, [move], ending, last is not None, dest)
        if last is not None:
            same(last, frames.pop(0), LOADED)
        current = frames[0]
        assert field(current, 'nature_frequency') == b'\1'
        assert current[0] == uninterrupted[0], (current[0], uninterrupted[0])
        if ending:
            # HGR is no longer visible after switching to the end text page.
            assert current[2] == uninterrupted[2]
            print(f'  Same victory and state after {i-1} cold restores OK', flush=True)
            return
        if move == ('STATUS', 'ESC'):
            # STATUS restores the exact picture it hid. An intervening SAVE
            # has already repainted the one-shot notification. The preceding
            # saved_after_hint check constrains that difference to its panel.
            assert uninterrupted[1] == reference[i-2][1]
            assert current[1] == last[1]
            assert current[2] == uninterrupted[2]
        else:
            same(uninterrupted, current)
        saved_after_hint(current, frames[1])
        image = dest.read_bytes()
        new, old = (A, B) if i % 2 else (B, A)
        assert record(image, new, i) == current[2]
        if last is not None:
            assert record(image, old, i-1) == last[2]
        last, disk = frames[1], dest


def main():
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(ARCHIVE) as archive:
        start = Path(tmp) / 'stock.dsk'
        image = archive.read('WILDERNESS.dsk')
        verify(image)
        start.write_bytes(image)
        compare(start, ROUTE, 703)
        compare(start, (key for _, group in LEGS for key in group), 2065)
        assert start.read_bytes() == image
        print('  Both journeys match uninterrupted play at every action OK')


if __name__ == '__main__':
    main()
