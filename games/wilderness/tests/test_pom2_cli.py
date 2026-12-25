#!/usr/bin/env python3
"""Verify DOS disk persistence in separate standalone POM2 processes."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

from common import HERE
from preview import ARCHIVE
from player_woz import read_preview
from transfer_save import template, transfer, verify_empty


def run(host, disk, seconds, commands):
    exe, rom, prom = host
    args = [exe, '--no-setup', '--rom', rom, '--prom', prom, '--disk', disk,
            '--screen-text', '--frames', str(seconds*60)]
    for when, keys in commands:
        args.extend(['--type', f'{when}:{keys}'])
    # Each launch gets an empty configuration. Only the writable player
    # disk survives between the two launches.
    with tempfile.TemporaryDirectory(dir=disk.parent) as config:
        result = subprocess.run(args, cwd=config, capture_output=True, text=True,
                                env=dict(os.environ, POM2_CONFIG_DIR=config),
                                timeout=1800)
    if result.returncode:
        raise RuntimeError(f'{exe.name} exited {result.returncode}\n'
                           f'{result.stdout}\n{result.stderr}')
    return result.stdout


def check(host, image, disk):
    decode = read_preview if disk.suffix == '.woz' else bytes
    fresh = decode(image)
    verify_empty(fresh, template(fresh))
    disk.write_bytes(image)
    # Allow for boot, rendering and actual DOS sector I/O at 1 MHz.
    page = run(host, disk, 284, [
        (52, r'DRINK WATER 4 OZ\r'), (82, r'SAVE\r'),
        (117, r'DRINK WATER 8 OZ\r'), (147, r'SAVE\r'),
        (182, r'DRINK WATER 4 OZ\r'), (212, r'QUIT\r'),
        (237, 'Y'), (265, r'PRINT 13+29\r')])
    assert '42' in {row.strip() for row in page.splitlines()}, page
    saved = disk.read_bytes()
    logical = decode(saved)
    rebuilt, generations, warnings = transfer(logical, fresh)
    assert not warnings and generations == {'WSAVE.A': 1, 'WSAVE.B': 2}, (generations, warnings)
    assert rebuilt == logical, 'unexpected changes outside the save records'
    print(f'{disk.suffix} both saves verified, BASIC returned 42')
    page = run(host, disk, 122, [(52, r'RESTORE\r'), (87, r'DRINK WATER 1 OZ\r')])
    assert 'ACCESSIBLE BEFORE: 116 OZ.' in page, page
    assert disk.read_bytes() == saved, 'RESTORE changed the disk'
    print(f'{disk.suffix} cold restore found 116 oz, disk unchanged')
    return logical


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=HERE.parents[2]/'pom2',
                        help='local POM2 tree with build/pom2_headless and roms/')
    root = parser.parse_args().root.expanduser().resolve()
    host = (root/'build/pom2_headless', root/'roms/apple2.rom', root/'roms/disk2.rom')
    for path in (*host, ARCHIVE):
        if not path.is_file():
            parser.error(f'Missing local file {path}')
        print(path.name, hashlib.sha256(path.read_bytes()).hexdigest())
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(ARCHIVE) as archive:
        disks = [check(host, archive.read('WILDERNESS.'+ext), Path(tmp)/('PLAY.'+ext))
                 for ext in ('dsk', 'woz')]
        assert disks[0] == disks[1], 'logical DSK and WOZ sectors differ'
    print('POM2 CLI: all 560 written sectors agree')


if __name__ == '__main__':
    main()
