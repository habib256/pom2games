#!/usr/bin/env python3
"""Build a reproducible local playtest archive, never a saved game."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile
import zlib

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE / 'tools'), str(HERE.parents[1] / 'dev/tools')]
from dos33 import catalog, read_file
from dsk2woz import woz_of
from graphical_topo import render
from install_preview import SYSTEM_SIZE
from pack_overlay import unpack
from scenery import SPRITES
from transfer_save import template, verify_empty

BUILD = HERE / 'build'
ARCHIVE = BUILD / 'WILDERNESS-IIplus.zip'
KIT = BUILD / 'WILDERNESS-IIplus-sans-DOS.zip'


def verify(image):
    if (BUILD / 'map.args').read_text().split() != ['1985', '4']:
        raise SystemExit('Preview requires SEED=1985 LEVEL=4.')
    if (BUILD / 'art.args').read_text().strip() != 'local':
        raise SystemExit('Preview requires ART=local.')
    grid = (BUILD / 'map.bin').read_bytes()
    signature = zlib.crc32(grid)
    if read_file(image, 'WILDTOP') != render(grid):
        raise SystemExit('WILDTOP does not match the playtest map.')
    sprites = ('WILDPLN', 'WILDBER', 'WILDCOU', 'WILDRAT', 'WILDHUT')
    for name, draw in zip(sprites, SPRITES, strict=True):
        if unpack(read_file(image, name)) != draw().encode():
            raise SystemExit(f'Unexpected artwork in {name}.')
    if len([name for name, *_ in catalog(image) if name.startswith('WILDPAK')]) != 2:
        raise SystemExit('Stock map must fit in two boot packages.')
    try:
        header = template(image)
        if int.from_bytes(header[8:12], 'little') != signature:
            raise ValueError('Save module bound to a different map.')
        verify_empty(image, header)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc


def installer_files(image, twin):
    master = (HERE.parents[1] / 'dev/tools/dos33_system.bin').read_bytes()
    if image[:SYSTEM_SIZE] != master:
        raise SystemExit('Unexpected DOS system tracks.')
    hashes = {name: hashlib.sha256(data).hexdigest()
              for name, data in [('system', master), ('dsk', image), ('woz', twin)]}
    # WOZ contains the same tracks in another encoding. Ship neither full
    # image. The installer regenerates the WOZ from a verified DOS-order DSK.
    return {
        'WILDERNESS.tracks': image[SYSTEM_SIZE:],
        'images.json': (json.dumps(hashes, indent=2) + '\n').encode('ascii'),
        'install_preview.py': (HERE / 'tools/install_preview.py').read_bytes(),
        'dsk2woz.py': (HERE.parents[1] / 'dev/tools/dsk2woz.py').read_bytes(),
        'INSTALLER.txt': (HERE / 'docs/INSTALLER.txt').read_bytes(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-dos', action='store_true', help='omit system tracks')
    args = parser.parse_args()
    disk = BUILD / 'WILDERNESS.dsk'
    woz = disk.with_suffix('.woz')
    image = disk.read_bytes()
    verify(image)
    twin = woz.read_bytes()
    if twin != woz_of(disk, verify=False):
        raise SystemExit('WOZ does not match the disk.')
    target = KIT if args.no_dos else ARCHIVE
    files = installer_files(image, twin) if args.no_dos else {disk.name: image, woz.name: twin}
    files['LIREMOI.txt'] = (HERE / 'docs/LIREMOI.txt').read_bytes()
    files['LICENSE'] = (HERE.parents[1] / 'LICENSE').read_bytes()
    files['SHA256SUMS'] = ''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n'
                                  for name, data in files.items()).encode()
    # Store instead of deflating. Neither timestamps nor zlib versions affect it.
    tmp = target.with_suffix('.tmp')
    with zipfile.ZipFile(tmp, 'w') as archive:
        for name, data in files.items():
            entry = zipfile.ZipInfo(name, (1985, 5, 6, 7, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    tmp.replace(target)
    print(f'{target.name}  SHA256 {hashlib.sha256(target.read_bytes()).hexdigest()}')


if __name__ == '__main__':
    main()
