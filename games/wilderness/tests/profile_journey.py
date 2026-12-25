#!/usr/bin/env python3
"""Time a real keyboard route, including a save and a second cold boot.

The DSK inside each archive stays untouched. The optional old build must
contain its own wild.lbl and support the two-line compass and WLS 1.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

from common import HERE, a2test, hgr_rows, text_screen
from preview import ARCHIVE
from transfer_save import SLOTS, inspect_slot, template, verify_empty


LEGS = (
    ('BOOT', 'MAP', 'D', 'D', 'USE COMPASS', 'LOOK AZ 68', 'STATUS',
     'WALK 1 H', 'MAP', 'WALK 30 MIN', 'MAP', 'SWIM 1 H', 'MAP', 'STATUS',
     'SWIM 1 H', 'MAP', 'LOOK AZ 66', 'RUN 1 H', 'MAP', 'STATUS',
     'RUN 40 MIN', 'MAP', 'WALK 18 MIN', 'MAP', 'ENTER SHELTER', 'SAVE'),
    ('BOOT', 'RESTORE', 'STATUS', 'MAP', 'D', 'D', 'D', 'D', 'D',
     'EXIT SHELTER', 'DRINK WATER 8 OZ', 'EAT CHEESE 8 OZ', 'LOOK AZ 63',
     'RUN 2 H', 'MAP', 'STATUS', 'LOOK AZ 72', 'RUN 2 H', 'MAP', 'STATUS',
     'DRINK WATER 8 OZ', 'WALK 1 H', 'MAP', 'STATUS', 'REST 20 MIN',
     'STATUS', 'RUN 80 MIN', 'MAP', 'STATUS', 'RUN 40 MIN'),
)


def keys(leg, inline):
    for action in leg:
        if not inline and action.startswith('LOOK AZ '):
            yield 'LOOK AZ'
            yield action.split()[-1]
        else:
            yield action


def play(disk, symbols, commands, save_to=None):
    steps = []
    checks = []
    for i, key in enumerate(commands):
        ending = save_to is None and i == len(commands)-1
        menu = key in ('MAP', 'D', 'STATUS')
        close = menu and commands[i+1] != 'D'
        if key == 'D':
            steps += ['press:D', 'wait:1']
        elif key != 'BOOT':
            steps += ['key:'+key, 'press:\\r', 'wait:1']
        target = 'keyboard_wait' if menu or ending else 'idle'
        if key == 'LOOK AZ':
            target = 'input_number_idle'
        steps += [symbols.until(target, 130000), 'wait:2',
                  'peek:0400:1024', 'peek:2000:8192']
        if close:
            steps += ['press:\\e', 'wait:1', symbols.until('idle', 30000)]
        steps.append(symbols.peek('overlay_reads', 2))
        checks.append((key, menu or ending, close))
    if save_to:
        steps.append('dsk:'+str(save_to))
    result = a2test.run(disk, steps, timeout=3600)
    assert len(result.dumps) == 3*len(commands)
    times = iter(result.cycles)
    previous = reads = 0
    frames = []
    for i, (key, full, close) in enumerate(checks):
        text, hgr, count = result.dumps[3*i:3*i+3]
        ready = next(times)
        end = next(times) if close else ready
        total = int.from_bytes(count, 'little')
        rows = text_screen(text)
        frames.append(dict(command=key, cycles=end-previous, close_cycles=end-ready,
                           reads=total-reads, text='\n'.join(rows if full else rows[20:]),
                           view=hashlib.sha256(hgr_rows(hgr, 0, 160)).hexdigest()))
        previous, reads = end, total
    assert next(times, None) is None
    return frames


def measure(build, inline):
    archive = build/ARCHIVE.name
    labels = a2test.labels(build/'wild.lbl')
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp)/'fresh.dsk'
        resume = Path(tmp)/'resume.dsk'
        with zipfile.ZipFile(archive) as z:
            image = z.read('WILDERNESS.dsk')
        header = template(image)
        verify_empty(image, header)
        fresh.write_bytes(image)
        trip = play(fresh, labels, list(keys(LEGS[0], inline)), resume)
        assert 'GAME SAVED AND VERIFIED.' in trip[-1]['text']
        generation, record = inspect_slot(resume.read_bytes(), SLOTS[0], header)
        assert generation == 1
        second = play(resume, labels, list(keys(LEGS[1], inline)))
        assert 'GAME RESTORED.' in second[1]['text']
        trip += second
    for line in ('RANGER OUTPOST REACHED', 'JOURNEY TIME: 677 MINUTES',
                 'TRAVEL STEPS: 130', 'FINAL HEALTH: 77%'):
        assert line in trip[-1]['text'], trip[-1]['text']
    return dict(archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                save_sha256=hashlib.sha256(record).hexdigest(),
                seconds=sum(f['cycles'] for f in trip)/a2test.CPU_HZ,
                reads=sum(f['reads'] for f in trip), frames=trip)


def compare(reference, other, inline):
    assert reference['save_sha256'] == other['save_sha256'], 'different cabin save'
    expected = (f for f in reference['frames'] if not inline or f['command'] != 'LOOK AZ')
    for i, (a, b) in enumerate(zip(expected, other['frames'], strict=True), 1):
        command = a['command']
        if inline and command.isdigit():
            command = 'LOOK AZ '+command
        assert command == b['command'], (i, command, b['command'])
        for field in ('view', 'text'):
            assert a[field] == b[field], (i, command, field, a[field], b[field])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, help='older build directory')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    jobs = [('prompt', HERE/'build'), ('inline', HERE/'build')]
    if args.baseline:
        jobs.append(('baseline', args.baseline))
    report = {}
    for mode, build in jobs:
        result = measure(build, mode == 'inline')
        if report:
            compare(report['prompt'], result, mode == 'inline')
        report[mode] = result
        print(f"{mode:9} {len(result['frames'])} stops, {result['seconds']:.2f} Apple II s, "
              f"{result['reads']} module loads, cabin save {result['save_sha256']}", flush=True)
    if args.out:
        args.out.write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
