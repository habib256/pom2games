#!/usr/bin/env python3
"""Exercise the actual DOS files on private disk images, including cold boot."""
import binascii
import struct
import tempfile
from pathlib import Path
import zlib

from common import DISK, HERE, L, a2test, fp, hgr_rows, text_screen
from dos33 import catalog, file_sectors, read_file, replace_file
from save_layout import HEADER, RANGES, areas

A, B = 'WSAVE.A', 'WSAVE.B'
AREAS = list(areas(L))
SIZE = sum(n for _, _, n in AREAS)
SNAP = ['peek:0400:1024', 'peek:2000:8192'] + [
    f'peek:{addr:04X}:{count}' for addr, _, count in AREAS]
STRIDE = 1024 + 8192 + SIZE
SAVED = 'GAME SAVED AND VERIFIED.'
LOADED = 'GAME RESTORED.'
RECOVERED = 'BACKUP RESTORED. CHECK DISK.'


def run(disk, commands, out=None, wp=False, setup=()):
    steps = [L.until('idle', 30000), *setup]
    for command in commands:
        if command:
            steps += ['key:' + command, 'press:\r', 'wait:1', L.until('idle', 70000)]
        steps += SNAP
    if out:
        steps.append('dsk:' + str(out))
    data = a2test.run(disk, steps, wp=wp, timeout=1200).data
    assert len(data) == STRIDE * len(commands)
    frames = []
    for pos in range(0, len(data), STRIDE):
        block = data[pos:pos+STRIDE]
        screen = '\n'.join(text_screen(block[:1024])[20:])
        frames.append((screen, hgr_rows(block[1024:9216]), block[9216:]))
    return frames


def field(frame, name, size=1, index=0):
    for base, offset, length in AREAS:
        delta = L[name] + index - base
        if 0 <= delta <= length-size:
            start = offset-HEADER + delta
            return frame[2][start:start+size]
    raise KeyError(name)


def minutes(frame):
    return round(60*fp(field(frame, 's_elap', 5)))


def same(left, right, message=None):
    if message:
        assert message in right[0], (message, right[0])
    for (name, _), (_, offset, count) in zip(RANGES, AREAS):
        section = slice(offset-HEADER, offset-HEADER+count)
        a, b = left[2][section], right[2][section]
        assert a == b, (name, [(i, u, v) for i, (u, v) in enumerate(zip(a, b)) if u != v][:10])
    assert left[1] == right[1], ('display differs', right[0])


def saved_after_hint(previous, saved):
    """SAVE repaints the one-shot notification. Only its HUD panel can differ."""
    assert SAVED in saved[0] and previous[2] == saved[2]
    for i, (a, b) in enumerate(zip(previous[1], saved[1], strict=True)):
        assert a == b or (8 <= i//40 < 16 and i%40 >= 27), divmod(i, 40)


def record(image, name, generation):
    raw = b''.join(image[i:i+256] for i in file_sectors(image, name))
    address, length, magic, signature, actual = struct.unpack_from('<HH4sIH', raw)
    assert (address, length, magic, actual) == (0x2000, HEADER+SIZE-2, b'WLS\x01', generation)
    assert signature == zlib.crc32((HERE / 'build/map.bin').read_bytes())
    raw = raw[:length+4]
    assert int.from_bytes(raw[-2:], 'little') == binascii.crc_hqx(raw[:-2], 0xffff)
    return raw[HEADER:-2]


def roundtrip(work):
    clean = DISK.read_bytes()
    for name in (A, B):
        assert record(clean, name, 0) == bytes(SIZE)
    disk = work / 'after.dsk'
    commands = ['', 'RESTORE', 'NATURE 0', 'DROP ROPE', 'SAVE', 'USE COMPASS',
                'DRINK WATER 4 OZ', 'WALK 18 MIN', 'SAVE', 'WAIT 30 MIN', 'NATURE 99', 'RESTORE']
    exposures = struct.pack('<4H', 15, 17, 19, 257)
    frames = run(DISK, commands, disk, setup=L.poke('exposure_counter', exposures))
    start, empty, _, first, save1, _, _, second, save2, future, changed, resume = frames
    assert first[2].endswith(exposures)
    same(start, empty, 'NO SAVED GAME YET.')
    same(first, save1, SAVED)
    same(second, save2, SAVED)
    assert first[2] != second[2] != changed[2]
    same(second, resume, LOADED)
    written = disk.read_bytes()
    assert catalog(written) == catalog(clean)
    assert record(written, A, 1) == first[2]
    assert record(written, B, 2) == second[2]
    assert DISK.read_bytes() == clean
    print('  Empty disk, two verified writes, fixed DOS allocation and warm resume OK', flush=True)
    cold, later = run(disk, ['RESTORE', 'WAIT 30 MIN'])
    same(second, cold, LOADED)
    same(future, later)
    assert future[2] != second[2]
    print('  Cold boot, inventory, view, timers and next 30 minutes byte-identical OK', flush=True)
    return written, first, second


def replace(image, name, edit):
    """Synthesize a well-checksummed record (e.g. from a different map)."""
    data = bytearray(read_file(image, name))
    for offset, value in edit.items():
        data[offset-4] = value
    head = struct.pack('<HH', 0x2000, len(data))
    data[-2:] = struct.pack('<H', binascii.crc_hqx(head + data[:-2], 0xffff))
    result = bytearray(image)
    replace_file(result, name, data)
    return result


def faults(work, written, first, second):
    disk = work / 'fault.dsk'
    after = work / 'checked.dsk'
    disk.write_bytes(written)
    start, refused, cold = run(disk, ['', 'SAVE', 'RESTORE'], after, wp=True)
    same(start, refused, 'WRITE PROTECTED OR LOCKED.')
    same(second, cold, LOADED)
    assert after.read_bytes() == written
    print('  Write protection preserves both records and allows RESTORE OK', flush=True)

    # Replace the first sector of an older record, leaving its old tail.
    torn = bytearray(written)
    a = file_sectors(written, A)[0]
    b = file_sectors(written, B)[0]
    torn[a:a+256] = replace(written, B, {12: 3})[b:b+256]
    disk.write_bytes(torn)
    fallback, repaired = run(disk, ['RESTORE', 'SAVE'], after)
    same(second, fallback, RECOVERED)
    same(second, repaired, SAVED)
    assert record(after.read_bytes(), A, 3) == second[2]
    assert record(after.read_bytes(), B, 2) == second[2]
    torn[file_sectors(torn, B)[-1]+10] ^= 0x80
    disk.write_bytes(torn)
    start, bad = run(disk, ['NATURE 31', 'RESTORE'])
    same(start, bad, 'DAMAGED SAVE. GAME UNCHANGED.')
    print('  Interrupted overwrite, fallback, repair and two corrupt slots OK', flush=True)

    # A foreign version/map must never be replaced, even with valid CRCs.
    disk.write_bytes(replace(replace(written, A, {7: 2}), B, {8: written[b+8] ^ 1}))
    start, bad, refused = run(disk, ['NATURE 67', 'RESTORE', 'SAVE'], after)
    for frame in (bad, refused):
        same(start, frame, 'WRONG MAP OR SAVE VERSION.')
    assert after.read_bytes() == disk.read_bytes()
    # Also reject an out-of-bounds player even when the checksum is correct.
    px = HEADER + L['px'] - L['tree_in']
    disk.write_bytes(replace(written, B, {px+1: 110}))
    same(first, run(disk, ['RESTORE'])[0], RECOVERED)
    bank = HEADER + L['bank_accum'] - L['tree_in']
    disk.write_bytes(replace(written, B, {bank: 255}))
    same(first, run(disk, ['RESTORE'])[0], RECOVERED)
    print('  Wrong map, unknown format, impossible position or bank refused OK', flush=True)

    # DOS cannot open a missing file. Never create it implicitly or clobber A.
    missing = bytearray(written)
    pos = missing.index(bytes(c | 128 for c in B.encode().ljust(30)))
    missing[pos] = ord('X') | 128
    disk.write_bytes(missing)
    old, refused = run(disk, ['RESTORE', 'SAVE'], after)
    same(first, old, RECOVERED)
    same(first, refused, 'SAVE FILE MISSING.')
    assert after.read_bytes() == missing
    print('  Missing file keeps the readable slot and returns to the game OK', flush=True)

    disk.write_bytes(replace(replace(written, A, {12: 254, 13: 255}), B, {12: 255, 13: 255}))
    before, saved = run(disk, ['NATURE 12', 'SAVE'], after)
    same(before, saved, SAVED)
    assert record(after.read_bytes(), A, 1) == before[2]
    same(before, run(after, ['RESTORE'])[0], LOADED)
    print('  Generation 65535 wraps to 1, newest copy selected OK')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        faults(work, *roundtrip(work))
