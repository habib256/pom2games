#!/usr/bin/env python3
"""Check optional local A2R2 input without using any reference media."""
from pathlib import Path
import struct
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from reference_flux import convert, flux2dsk, revolution
from dsk2woz import DOS_ORDER, track_bits


def timing(bits):
    ticks = bytearray()
    gap = 0
    for bit in bits:
        gap += 32
        if bit:
            while gap >= 255:
                ticks.append(255)
                gap -= 255
            ticks.append(gap)
            gap = 0
    return ticks


def main():
    disk = bytes((17*i+i//256) % 256 for i in range(35*4096))
    original = {}
    stream = bytearray()
    for track in range(35):
        bits = track_bits(disk, track, DOS_ORDER, 254)
        original[track] = bits
        # A quarter of a turn overlaps the beginning of each capture.
        data = timing(bits + bits[:len(bits)//4])
        stream += struct.pack('<BBII', 4*track, 1, len(data), 32*len(bits)) + data
    stream.append(255)
    source = b'A2R2\xff\n\r\nSTRM' + struct.pack('<I', len(stream)) + stream
    woz = convert(source)
    assert woz[:8] == b'WOZ2\xff\n\r\n'
    assert struct.unpack_from('<I', woz, 8)[0] == zlib.crc32(woz[12:])
    assert dict(flux2dsk.chunks(woz, 12))[b'INFO'][2] == 1
    assert dict(flux2dsk.woz_tracks(woz)) == original
    assert revolution(0, original[0]) is None
    assert revolution(0, [1]*65000) is None
    # Replacing a complete sector with a blank gap must not be repaired.
    corrupt = [0]*5000 + original[0][5000:]
    assert revolution(0, corrupt + corrupt[:12500]) is None
    print('  Synthetic capture: unchanged 35 tracks, read-only WOZ, CRC and rejected incomplete turns OK')


if __name__ == '__main__':
    main()
