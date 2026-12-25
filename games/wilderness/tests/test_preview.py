#!/usr/bin/env python3
"""Boot both packaged disks in POM2 and save/restore a setting with the keyboard."""
import hashlib
from pathlib import Path
import tempfile
import zipfile

from common import HERE, L, a2test, hgr_rows
from dos33 import file_sectors
from preview import ARCHIVE, verify
from test_release import number, screen


def boot(disk):
    with a2test.Session(disk, timeout=1000) as s:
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
        for key, setting, message in [('NATURE 23', 23, ''), ('SAVE', 23, 'GAME SAVED AND VERIFIED.'),
                                      ('NATURE 0', 0, ''), ('RESTORE', 23, 'GAME RESTORED.')]:
            s.step('key:' + key)
            s.step('press:\\r')
            s.step('wait:1')
            s.step(L.until('idle', 70000))
            assert message in screen(s) and number(s, 'nature_frequency') == setting, screen(s)
        print(f'  {disk.suffix} keyboard SAVE and RESTORE OK', flush=True)
        return image


def reject_changes(image):
    # A DOS-binary read omits sector padding. A used disk can also carry
    # player data in that padding, even if its generation was reset.
    for name in ('WSAVE.A', 'WSAVE.B', 'WILDCOU'):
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
    print('  Nonblank record padding and substituted artwork refused')


def main():
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(ARCHIVE) as archive:
        assert archive.testzip() is None
        for line in archive.read('SHA256SUMS').decode().splitlines():
            checksum, name = line.split('  ')
            assert hashlib.sha256(archive.read(name)).hexdigest() == checksum
        disks = [Path(tmp) / ('WILDERNESS' + ext) for ext in ('.dsk', '.woz')]
        for disk in disks:
            disk.write_bytes(archive.read(disk.name))
        verify(disks[0].read_bytes())
        reject_changes(disks[0].read_bytes())
        assert boot(disks[0]) == boot(disks[1])
    print('  Archive, checksums and identical starting views OK')


if __name__ == '__main__':
    main()
