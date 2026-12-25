#!/usr/bin/env python3
"""Exercise the actual DSK and WOZ writes across fresh POM2 processes."""
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile
import zlib

from common import HERE, L, a2test, hgr_rows
from dos33 import file_sectors
from preview import ARCHIVE, verify
from test_release import check_dos, number, screen
from test_save import A, B, AREAS, LOADED, SAVED, record
from transfer_save import write_copy


def command(s, text, expect=None):
    s.step('key:' + text)
    s.step('press:\\r')
    s.step('wait:1')
    s.step(L.until('idle', 70000))
    if expect:
        page = screen(s)
        assert expect in page, (text, page)


def snapshot(s):
    return b''.join(s.step(f'peek:{addr:04X}:{count}').data for addr, _, count in AREAS)


def private_copy(s, disk):
    # a2shot mounts a private file and removes it when the session closes.
    match = re.search(r'^provenance copy=(.+) sha256=', s.step('provenance').out, re.M)
    assert match, 'a2shot did not report its private disk'
    mounted = Path(match[1])
    assert not mounted.samefile(disk) and mounted.read_bytes() == disk.read_bytes()
    return mounted


def eject(s, mounted, replacement):
    s.step('key:QUIT')
    s.step('press:\\r')
    s.step(L.until('wait_key', 10000))
    s.step('press:Y')
    check_dos(s)
    # Swapping disks flushes the real image, including WOZ track data and CRC.
    s.step('insert:' + str(replacement))
    return mounted.read_bytes()


def write_protected(disk, stored, saved):
    # Our DSK converter emits WOZ2 with INFO first. Set its write-protect bit.
    protected = bytearray(stored)
    assert protected[12:16] == b'INFO' and protected[22] == 0
    protected[22] = 1
    protected[8:12] = zlib.crc32(protected[12:]).to_bytes(4, 'little')
    disk.write_bytes(protected)
    with a2test.Session(disk, timeout=1000) as s:
        mounted = private_copy(s, disk)
        s.step(L.until('idle', 30000))
        command(s, 'RESTORE', LOADED)
        assert snapshot(s) == saved
        command(s, 'DRINK WATER 4 OZ')
        before = snapshot(s)
        assert before != saved
        command(s, 'SAVE', 'WRITE PROTECTED OR LOCKED.')
        assert snapshot(s) == before
        command(s, 'RESTORE', LOADED)
        assert snapshot(s) == saved
        assert eject(s, mounted, disk) == protected
    print('  Write-protected WOZ unchanged, live state intact and RESTORE still works')


def resume(disk, stored, saves):
    if disk.suffix == '.dsk':
        assert record(stored, A, 1) == saves[0]
        assert record(stored, B, 2) == saves[1]
    else:
        assert stored[:4] == b'WOZ2'
        assert int.from_bytes(stored[8:12], 'little') == zlib.crc32(stored[12:])
    checkpoint = disk.with_name('resume' + disk.suffix)
    checkpoint.write_bytes(stored)
    with a2test.Session(checkpoint, timeout=1000) as s:
        s.step(L.until('idle', 30000))
        command(s, 'RESTORE', LOADED)
        assert snapshot(s) == saves[1]
        command(s, 'DRINK WATER 1 OZ', 'ACCESSIBLE BEFORE: 116 OZ.')
    print(f'  {disk.suffix} two saves, cold boot and latest state ({len(saves[1])} bytes) OK',
          flush=True)
    if disk.suffix == '.woz':
        # Exercise the actual Disk II writes, including sector framing in
        # tracks rewritten by the emulator, before testing a locked copy.
        migrated = checkpoint.with_name('transferred.dsk')
        clean = disk.with_suffix('.dsk')
        assert write_copy(checkpoint, clean, migrated) == ({A: 1, B: 2}, {})
        assert checkpoint.read_bytes() == stored
        for generation, name in enumerate((A, B), 1):
            assert record(migrated.read_bytes(), name, generation) == saves[generation-1]
        print('  Both generations transferred from a POM2-written WOZ to a clean DSK')
        write_protected(checkpoint, stored, saves[1])


def boot(disk):
    source = disk.read_bytes()
    with a2test.Session(disk, timeout=1000) as s:
        mounted = private_copy(s, disk)
        ready = s.step(L.until('idle', 30000)).cycles[0]
        print(f'  {disk.name} ready in {ready/a2test.CPU_HZ:.2f} Apple II seconds', flush=True)
        s.step('wait:2')
        image = hgr_rows(s.step('peek:2000:8192').data)
        assert 'RANGERS' in screen(s) and number(s, 'nature_frequency') == 1
        if disk.suffix == '.dsk':
            s.step(f'shot:{HERE}/build/preview-start.png')
            s.step('key:TOPO\\r')
            s.step('wait:1')
            s.step(L.until('graphical_topo_key', 30000))
            s.step('wait:2')
            s.step(f'shot:{HERE}/build/preview-topo.png')
            s.step('press:\\e')
            s.step('wait:1')
            s.step(L.until('idle', 30000))
        command(s, 'RESTORE', 'NO SAVED GAME YET.')
        command(s, 'NATURE 23')
        saves = []
        for amount in (4, 8):
            command(s, f'DRINK WATER {amount} OZ')
            command(s, 'SAVE', SAVED)
            assert number(s, 'nature_frequency') == 23
            saves.append(snapshot(s))
        assert saves[0] != saves[1]
        command(s, 'NATURE 0')
        assert number(s, 'nature_frequency') == 0
        command(s, 'RESTORE', LOADED)
        assert number(s, 'nature_frequency') == 23 and snapshot(s) == saves[1]
        command(s, 'DRINK WATER 4 OZ')  # Unsaved change must disappear on reboot.
        assert snapshot(s) != saves[1]
        stored = eject(s, mounted, disk)
    assert disk.read_bytes() == source and stored != source
    resume(disk, stored, saves)
    return image


def reject_changes(image):
    # A DOS-binary read omits sector padding. A used disk can also carry
    # player data in that padding, even if its generation was reset.
    for name in ('WSAVE.A', 'WSAVE.B', 'WILDCOU', 'WILDTOP'):
        changed = bytearray(image)
        sectors = file_sectors(image, name)
        pos = sectors[-1]+255 if name.startswith('WSAVE') else sectors[0]+12
        changed[pos] ^= 1
        try:
            verify(bytes(changed))
        except SystemExit as error:
            assert name in str(error), error
        else:
            raise AssertionError(f'Preview accepted modified {name}')
    print('  Nonblank record padding, substituted artwork and incorrect TOPO refused')


def player_disk(disk):
    dest = disk.with_name('Player copy' + disk.suffix.swapcase())
    create = ['make', '-s', 'playdisk', f'PLAYDISK={dest}']
    subprocess.run(create, cwd=HERE, check=True, stdout=subprocess.DEVNULL)
    assert dest.read_bytes() == disk.read_bytes()
    # A later launch must not replace the player's modified file.
    dest.write_bytes(b'changed by player')
    subprocess.run(create, cwd=HERE, check=True, stdout=subprocess.DEVNULL)
    assert dest.read_bytes() == b'changed by player'


def main():
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(ARCHIVE) as archive:
        assert archive.testzip() is None
        for line in archive.read('SHA256SUMS').decode().splitlines():
            checksum, name = line.split('  ')
            assert hashlib.sha256(archive.read(name)).hexdigest() == checksum
        disks = [Path(tmp) / ('WILDERNESS' + ext) for ext in ('.dsk', '.woz')]
        for disk in disks:
            disk.write_bytes(archive.read(disk.name))
            player_disk(disk)
        print('  New player copies match the DSK/WOZ format and existing files survive')
        verify(disks[0].read_bytes())
        reject_changes(disks[0].read_bytes())
        assert boot(disks[0]) == boot(disks[1])
    print('  Archive, checksums and identical starting views OK')


if __name__ == '__main__':
    main()
