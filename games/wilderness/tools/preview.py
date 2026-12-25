#!/usr/bin/env python3
"""Build a reproducible local playtest archive, never a saved game."""
import binascii
import hashlib
from pathlib import Path
import struct
import sys
import zipfile
import zlib

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE / 'tools'), str(HERE.parents[1] / 'dev/tools')]
from dos33 import catalog, file_sectors, read_file
from dsk2woz import woz_of
from pack_overlay import unpack
from scenery import SPRITES

BUILD = HERE / 'build'
ARCHIVE = BUILD / 'WILDERNESS-IIplus.zip'


def verify(image):
    if (BUILD / 'map.args').read_text().split() != ['1985', '4']:
        raise SystemExit('Preview requires SEED=1985 LEVEL=4.')
    if (BUILD / 'art.args').read_text().strip() != 'local':
        raise SystemExit('Preview requires ART=local.')
    signature = zlib.crc32((BUILD / 'map.bin').read_bytes())
    sprites = ('WILDPLN', 'WILDBER', 'WILDCOU', 'WILDRAT', 'WILDHUT')
    for name, draw in zip(sprites, SPRITES, strict=True):
        if unpack(read_file(image, name)) != draw().encode():
            raise SystemExit(f'Unexpected artwork in {name}.')
    if len([name for name, *_ in catalog(image) if name.startswith('WILDPAK')]) != 2:
        raise SystemExit('Stock map must fit in two boot packages.')
    template = read_file(image, 'WILDSAV')[3:15]
    address, length, magic, crc = struct.unpack('<HH4sI', template)
    if (address, magic, crc) != (0x2000, b'WLS\x01', signature) or not 12 <= length <= 2044:
        raise SystemExit('Invalid or incompatible save module.')
    empty = template + bytes(length-10)
    empty += struct.pack('<H', binascii.crc_hqx(empty, 0xffff))
    for name in ('WSAVE.A', 'WSAVE.B'):
        raw = b''.join(image[pos:pos+256] for pos in file_sectors(image, name))
        if raw != empty.ljust(len(raw), b'\0'):
            raise SystemExit(f'{name} is not empty. Keep your disk and build in a fresh checkout.')


def main():
    disk = BUILD / 'WILDERNESS.dsk'
    woz = disk.with_suffix('.woz')
    image = disk.read_bytes()
    verify(image)
    twin = woz.read_bytes()
    if twin != woz_of(disk, verify=False):
        raise SystemExit('WOZ does not match the disk.')
    files = {disk.name: image, woz.name: twin,
             'LIREMOI.txt': (HERE / 'docs/LIREMOI.txt').read_bytes(),
             'LICENSE': (HERE.parents[1] / 'LICENSE').read_bytes()}
    files['SHA256SUMS'] = ''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n'
                                  for name, data in files.items()).encode()
    # Store instead of deflating. Neither timestamps nor zlib versions affect it.
    tmp = ARCHIVE.with_suffix('.tmp')
    with zipfile.ZipFile(tmp, 'w') as archive:
        for name, data in files.items():
            entry = zipfile.ZipInfo(name, (1985, 5, 6, 7, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    tmp.replace(ARCHIVE)
    print(f'{ARCHIVE.name}  SHA256 {hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()}')


if __name__ == '__main__':
    main()
