#!/usr/bin/env python3
"""Build Wilderness with packed boot files and DOS-compatible overlays."""
import argparse
import binascii
from pathlib import Path
import struct
import sys
import zlib

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1] / 'dev/tools'))
sys.path.insert(0, str(HERE / 'tools'))
from dos33 import Dos33Image, TYPE_A, TYPE_B, tokenize_applesoft
from pack_boot import write_packages
from pack_overlay import pack, MAGIC
from smalldos import DOS_P2L

# Measured on the Disk II path: small code overlays cost more to decode than
# they save. Keep the large simulation and the three useful sprite streams.
PACKED_MODULES = frozenset(('WILDSIM', 'WILDPLN', 'WILDBER', 'WILDHUT'))
# The comparison disk needs 24 geography files in addition to the game.
# Give it a few spare sectors without moving the generated disk's hot path.
NATIVE_PACKED_MODULES = PACKED_MODULES | {'WILDSCR', 'WILDSTA', 'WILDMED'}


class WildernessDisk(Dos33Image):
    """DOS files with nine-sector interleave and a measured track skew."""

    def __init__(self, master, track_skew=1):
        if not 0 <= track_skew < 16:
            raise ValueError('track skew must be between 0 and 15')
        super().__init__(master, read_fast=True)
        self.track_skew = track_skew

    def alloc(self):
        for track in (*range(18, 35), *range(16, 2, -1)):
            for index in range(16):
                physical = (15 + self.track_skew * (track - 18) + 9 * index) % 16
                sector = DOS_P2L[physical]
                if self.free[track, sector]:
                    self.free[track, sector] = False
                    return track, sector
        raise SystemExit('disk full')


def build_disk(out, map_path=None, build=None, master=None, track_skew=1):
    build = Path(build) if build else HERE / 'build'
    out = Path(out)
    # Alternate-map tests keep their packages alongside their temporary disk.
    packages = write_packages(build, out.parent / 'boot-packages' if map_path else build / 'boot-packages',
                              Path(map_path).read_bytes() if map_path else None)
    disk = WildernessDisk(master or HERE.parents[1] / 'dev/tools/dos33_system.bin', track_skew)
    program = tokenize_applesoft((HERE / 'src/hello.bas').read_text())
    disk.add_file('HELLO', TYPE_A, struct.pack('<H', len(program)) + program)

    def binary(name, path, address, packed=False):
        original = path.read_bytes()
        data = original
        if name == 'WILDINP' and rations:
            assert data[:30] == b'\xff'*30, 'missing WILDINP ration header'
            data = rations + data[30:]
        if packed:
            data = pack(data)
        payload = struct.pack('<HH', address, len(data)) + data
        # The binary header limits BLOAD to the packed bytes. Reserve the old
        # extent, owned by this file, so subsequent overlays retain their
        # physical placement and rotational timing. Padding is never loaded.
        # Native geography adds 24 banks. Its 140 KB volume cannot also
        # afford the empty sectors reserved for generated-map timing.
        if not mapdata[37]:
            payload += bytes(len(original) - len(data))
        disk.add_file(name, TYPE_B, payload)

    from graphical_topo import render
    from mkmap import MAP_BYTES, FOREST_BYTES
    mapdata = Path(map_path or build / 'map.bin').read_bytes()
    rations = b''
    if mapdata[37]:
        # A synthetic geography probe can omit the 15 ration lifetimes.
        fine = mapdata[MAP_BYTES+FOREST_BYTES:]
        assert len(fine) in (252*168, 252*168+30), 'invalid native map size'
        heights, woods = fine[:224*168], fine[224*168:252*168]
        rations = fine[252*168:]
    topo_image = render(mapdata)
    compressed = NATIVE_PACKED_MODULES if mapdata[37] else PACKED_MODULES

    binary('WILDBOOT', build / 'boot.bin', 0x5800)
    for index, path in enumerate(packages, 1):
        binary(f'WILDPAK{index}', path, 0x2000)
    for name, path, address in [
            ('WILDTRE', build / 'wildtre.bin', 0x5800),
            ('WILDADV', build / 'wildadv.bin', 0x5800),
            ('WILDOUT', build / 'wildout.bin', 0x5800),
            ('WILDWAT', build / 'wildwat.bin', 0x5800),
            ('WILDSIM', build / 'wildsim.bin', 0x2000),
            ('WILDPLN', build / 'sprites/wreck.bin', 0x5800),
            ('WILDVOC', build / 'wildvoc.bin', 0x5800),
            ('WILDSCR', build / 'wildscr.bin', 0x5800),
            ('WILDSTA', build / 'wildsta.bin', 0x5800),
            ('WILDHUD', build / 'wildhud.bin', 0x5800),
            ('WILDINP', build / 'wildinp.bin', 0x5800),
            ('WILDITM', build / 'wilditm.bin', 0x5800),
            ('WILDTRV', build / 'wildtrv.bin', 0x5800),
            ('WILDMED', build / 'wildmed.bin', 0x5800),
            ('WILDMVI', build / 'wildmvi.bin', 0x5800),
            ('WILDSIT', build / 'wildsit.bin', 0x5800),
            ('WILDPRJ', build / 'wildprj.bin', 0x5800),
            ('WILDBER', build / 'sprites/bear.bin', 0x5800),
            ('WILDCOU', build / 'sprites/cougar.bin', 0x5800),
            ('WILDRAT', build / 'sprites/rattlesnake.bin', 0x5800),
            ('WILDHUT', build / 'sprites/cabin.bin', 0x5800)]:
        assert not path.read_bytes().startswith(MAGIC), f'{name}: raw compression marker collision'
        binary(name, path, address, packed=name in compressed)
    if mapdata[37]:
        row_bytes = 224 + 28
        lookup = (build / 'wildgeo.bin').read_bytes()[7*row_bytes:]
        for bank in range(24):
            row = bank*7
            data = heights[row*224:(row+7)*224] + woods[row*28:(row+7)*28]
            assert len(data) == 7*row_bytes
            payload = data + lookup
            disk.add_file('WILDG'+chr(ord('A')+bank), TYPE_B,
                          struct.pack('<HH', 0x5800, len(payload)) + payload)
    disk.add_file('WILDTOP', TYPE_B, struct.pack('<HH', 0x2000, len(topo_image)) + topo_image)
    if not mapdata[37]:
        # The overlay starts with JMP followed by the fixed record header.
        # Reserve both DOS files up front. Saving never needs to allocate.
        code = bytearray((build / 'wildsav.bin').read_bytes())
        address, size, magic, signature = struct.unpack_from('<HH4sI', code, 3)
        assert code[0] == 0x4C and len(code) <= 2048
        assert (address, magic, signature) == (0x2000, b'WLS\x01', 0)
        assert 16 <= size+4 <= 2048
        struct.pack_into('<I', code, 11, zlib.crc32(mapdata))
        disk.add_file('WILDSAV', TYPE_B, struct.pack('<HH', 0x5800, len(code)) + code)
        blank = bytes(code[3:15]) + bytes(size+4-12-2)
        blank += struct.pack('<H', binascii.crc_hqx(blank, 0xFFFF))
        for name in ('WSAVE.A', 'WSAVE.B'):
            disk.add_file(name, TYPE_B, blank)
    disk.save(out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    parser.add_argument('--map')
    parser.add_argument('--build')
    parser.add_argument('--master')
    parser.add_argument('--track-skew', type=int, choices=range(16), default=1)
    args = parser.parse_args()
    build_disk(args.out, args.map, args.build, args.master, args.track_skew)
