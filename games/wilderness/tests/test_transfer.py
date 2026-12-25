#!/usr/bin/env python3
"""Migrate real saves between different DOS allocations. Resume and save again."""
import binascii
from pathlib import Path
import struct
import tempfile
import zlib

from common import DISK, HERE
from build_disk import build_disk
from dos33 import file_sectors, read_file, replace_file
from player_woz import read_preview
from test_save import A, B, LOADED, SAVED, minutes, record, run, same
from transfer_save import FIELDS_V1, transfer, write_copy


def refuse(reason, function, *args):
    try:
        function(*args)
    except (ValueError, FileExistsError) as exc:
        assert reason in str(exc), (reason, exc)
    else:
        raise AssertionError(f'Expected refusal: {reason}')


def cases(work):
    donor = work / 'old.dsk'
    build_disk(donor, HERE / 'build/map.bin', track_skew=4)
    clean = DISK.read_bytes()
    assert file_sectors(clean, A) != file_sectors(donor.read_bytes(), A)
    source = work / 'player.dsk'
    _, first, save1, _, second, save2 = run(donor, [
        'NATURE 0', 'DRINK WATER 8 OZ', 'SAVE', 'USE COMPASS', 'WALK 18 MIN', 'SAVE'], source)
    assert SAVED in save1[0] and SAVED in save2[0]
    original = source.read_bytes()
    out = work / 'upgrade.dsk'
    assert write_copy(source, DISK, out) == ({A: 1, B: 2}, {})
    migrated = out.read_bytes()
    # No program code, padding, catalog or allocation bytes from the donor.
    expected = bytearray(clean)
    for name in (A, B):
        replace_file(expected, name, read_file(original, name))
    assert migrated == expected
    next_disk = work / 'next.dsk'
    resume, future, save3 = run(out, ['RESTORE', 'WAIT 15 MIN', 'SAVE'], next_disk)
    same(second, resume, LOADED)
    assert minutes(future) == minutes(second)+15 and SAVED in save3[0]
    assert record(next_disk.read_bytes(), A, 3) == future[2]
    assert record(next_disk.read_bytes(), B, 2) == second[2]
    print('  New DOS allocation, cold restore, next generation and game state OK', flush=True)

    refuse('File exists', write_copy, source, DISK, source)
    refuse('File exists', write_copy, source, DISK, out)
    refuse('not empty', transfer, original, migrated)
    refuse('No valid', transfer, clean, clean)
    refuse('140 KB', transfer, original[:-1], clean)
    refuse('new .dsk', write_copy, source, DISK, work / 'mistake.zip')
    assert source.read_bytes() == original and out.read_bytes() == migrated
    assert DISK.read_bytes() == clean
    for index, reason in ((7, 'format'), (11, 'Map mismatch')):
        foreign = bytearray(original)
        foreign[file_sectors(foreign, 'WILDSAV')[0]+4+index] ^= 1
        refuse(reason, transfer, foreign, clean)

    bad = bytearray(original)
    bad[file_sectors(bad, B)[1]+16] ^= 1
    recovered, copied, warnings = transfer(bad, clean)
    assert copied == {A: 1} and 'checksum' in warnings[B]
    assert record(recovered, B, 0) == bytes(len(second[2]))
    fallback = work / 'fallback.dsk'
    fallback.write_bytes(recovered)
    same(first, run(fallback, ['RESTORE'])[0], LOADED)
    # Even a correct CRC must not rescue impossible game state.
    payload = bytearray(read_file(bad, A))
    payload[FIELDS_V1['won']-4] = 1
    crc = binascii.crc_hqx(read_file_header(bad, A) + payload[:-2], 0xffff)
    struct.pack_into('<H', payload, len(payload)-2, crc)
    replace_file(bad, A, payload)
    refuse('No valid', transfer, bad, clean)
    print('  No clobber, incompatible maps/versions, damaged and fallback records OK')

    woz = work / 'upgrade.woz'
    assert write_copy(source, DISK, woz) == ({A: 1, B: 2}, {})
    assert read_preview(woz.read_bytes()) == migrated
    recovered = work / 'recovered.dsk'
    assert write_copy(woz, DISK, recovered) == ({A: 1, B: 2}, {})
    assert recovered.read_bytes() == migrated
    refuse('File exists', write_copy, woz, DISK, woz)
    damaged = bytearray(woz.read_bytes())
    refuse('preview WOZ2', read_preview, damaged[:1024])
    damaged[-1] ^= 1
    refuse('checksum', read_preview, damaged)
    # Refuse a missing or misdirected track even if the WOZ CRC was refreshed.
    damaged[88] = 1
    damaged[8:12] = zlib.crc32(damaged[12:]).to_bytes(4, 'little')
    refuse('track layout', read_preview, damaged)
    damaged[88] = 0
    damaged[1536:1536+6656] = bytes(6656)
    damaged[8:12] = zlib.crc32(damaged[12:]).to_bytes(4, 'little')
    damaged_path = work / 'damaged.woz'
    damaged_path.write_bytes(damaged)
    output = work / 'refused.dsk'
    refuse('Incomplete', write_copy, damaged_path, DISK, output)
    assert not output.exists() and damaged_path.read_bytes() == damaged
    print('  DSK to WOZ to DSK identical, wrong checksums, layout and missing tracks refused')


def read_file_header(image, name):
    pos = file_sectors(image, name)[0]
    return image[pos:pos+4]


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        cases(Path(tmp))
