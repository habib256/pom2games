#!/usr/bin/env python3
"""Read one complete revolution per track from a local A2R2 program disk.

Preserve the captured bit sequence (including inter-sector gaps). Never
synthesize sector headers or change program data. Only for local comparisons.
"""
from pathlib import Path
import struct
import sys
import zlib

DEV = Path(__file__).resolve().parents[3] / 'dev/tools'
sys.path[:0] = [str(DEV / 're6502'), str(DEV)]
import flux2dsk
from dsk2woz import TRACK0_BLOCK


def revolution(track, bits):
    # A2R2 captures extend past a full turn. Locate an exact overlap near
    # 200 ms at 4 microseconds per bit. A repeated gap alone is ambiguous.
    stream = bytes(bits)
    for begin in range(0, min(len(bits) - 49000 - 1024, 8192), 1024):
        pattern = stream[begin:begin+1024]
        repeat = stream.find(pattern, begin+49000, begin+52000+1024)
        if repeat < 0:
            continue
        if stream.find(pattern, repeat+1, begin+52000+1024) >= 0:
            continue
        candidate = bits[begin:repeat]
        sectors = {i: data for t, i, data in flux2dsk.sectors(candidate) if t == track}
        if len(sectors) == 16:
            return candidate


def convert(capture):
    if not capture.startswith(b'A2R2\xff\n\r\n'):
        raise ValueError('Expected a local 5.25-inch A2R2 capture.')
    tracks = {}
    for t, bits in flux2dsk.a2r_tracks(capture):
        if t in tracks or t >= 35:
            continue
        full = revolution(t, bits)
        if full:
            tracks[t] = full
    missing = sorted(set(range(35)) - set(tracks))
    if missing:
        raise ValueError(f'No complete revolution with all sectors for tracks {missing}.')
    info = bytearray(60)
    info[:3] = bytes([2, 1, 1])  # WOZ2, 5.25", read only
    info[5:37] = b'pom2games local reference'.ljust(32)
    info[37:40] = bytes([1, 1, 32])
    tmap = bytearray([255] * 160)
    directory = bytearray(1280)
    data = bytearray()
    largest = 0
    for t in range(35):
        bits = tracks[t]
        count = (len(bits) + 4095) // 4096
        largest = max(largest, count)
        for q in range(max(0, 4*t-1), 4*t+2):
            tmap[q] = t
        start = TRACK0_BLOCK + len(data)//512
        struct.pack_into('<HHI', directory, t*8, start, count, len(bits))
        raw = bytearray(count*512)
        for i, bit in enumerate(bits):
            raw[i//8] |= bit << (7-i%8)
        data += raw
    struct.pack_into('<H', info, 44, largest)
    chunks = [(b'INFO', info), (b'TMAP', tmap), (b'TRKS', directory+data)]
    body = b''.join(tag + struct.pack('<I', len(chunk)) + chunk for tag,chunk in chunks)
    woz = b'WOZ2\xff\n\r\n' + struct.pack('<I', zlib.crc32(body)) + body
    if dict(flux2dsk.woz_tracks(woz)) != tracks:
        raise ValueError('Round trip failed for local program disk.')
    return woz
