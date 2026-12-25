#!/usr/bin/env python3
"""Rebuild both preview disks with the offline installer from the kit."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parents[1]
BUILD = HERE / 'build'
TOOLS = HERE.parents[1] / 'dev/tools'
KIT = BUILD / 'WILDERNESS-IIplus-sans-DOS.zip'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def test(directory):
    kit = directory / 'Jeu extrait'
    master = (TOOLS / 'dos33_system.bin').read_bytes()
    assert len(master) == 3 * 16 * 256
    with zipfile.ZipFile(BUILD / 'WILDERNESS-IIplus.zip') as preview:
        disk = preview.read('WILDERNESS.dsk')
        twin = preview.read('WILDERNESS.woz')
        expected = {
            'WILDERNESS.tracks': disk[len(master):],
            'INSTALLER.txt': (HERE / 'docs/INSTALLER.txt').read_bytes(),
            'install_preview.py': (HERE / 'tools/install_preview.py').read_bytes(),
            'dsk2woz.py': (TOOLS / 'dsk2woz.py').read_bytes(),
            'LIREMOI.txt': preview.read('LIREMOI.txt'),
            'LICENSE': preview.read('LICENSE'),
        }
    assert len(disk) == 35 * 16 * 256 and disk[:len(master)] == master
    with zipfile.ZipFile(KIT) as archive:
        assert sorted(archive.namelist()) == sorted([*expected, 'images.json', 'SHA256SUMS'])
        hashes = archive.read('images.json')
        assert json.loads(hashes) == {
            'system': digest(master), 'dsk': digest(disk), 'woz': digest(twin)}
        expected['images.json'] = hashes
        for name, data in expected.items():
            assert archive.read(name) == data and master not in data, name
        lines = archive.read('SHA256SUMS').decode().splitlines()
        assert sorted(lines) == sorted(f'{digest(data)}  {name}' for name, data in expected.items())
        archive.extractall(kit)

    def install(source, dest, error=None):
        # A separate working directory and -I exercise the standalone kit.
        result = subprocess.run([sys.executable, '-I', kit / 'install_preview.py', source, dest],
                                cwd=directory, text=True, capture_output=True, timeout=300)
        if error is None:
            assert result.returncode == 0, result.stderr
        else:
            assert result.returncode == 1 and error in result.stderr, result.stderr

    source = directory / 'DOS 3.3.bin'
    donor = directory / 'Système.dsk'
    play = directory / 'Ma partie.DsK'
    other = directory / 'Autre partie.woz'
    source.write_bytes(master)
    # Never use the donor's catalog, game tracks or saves.
    contents = master + b'X' * (len(disk) - len(master))
    donor.write_bytes(contents)
    install(source, play)
    install(donor, other)
    assert play.read_bytes() == disk and other.read_bytes() == twin
    print('  Standalone install from tracks and full donor: identical DSK and WOZ OK')

    play.write_bytes(b'preserve my save')
    install(source, play, 'Destination')
    install(donor, donor, 'Destination')
    assert play.read_bytes() == b'preserve my save' and donor.read_bytes() == contents
    bad = directory / 'bad.dsk'
    install(source, bad.with_suffix('.po'), 'destination')
    assert not bad.with_suffix('.po').exists()
    source.write_bytes(master[:-1])
    install(source, bad, '12 288')
    source.write_bytes(bytes([master[0] ^ 1]) + master[1:])
    install(source, bad, 'SHA-256')
    payload = kit / 'WILDERNESS.tracks'
    tracks = payload.read_bytes()
    payload.write_bytes(tracks[1:])
    install(donor, bad, 'Taille')
    payload.write_bytes(tracks[:-1] + bytes([tracks[-1] ^ 1]))
    install(donor, bad, 'Image DSK')
    assert not bad.exists()
    print('  Existing player and donor protected, invalid format, DOS and game tracks refused OK')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        test(Path(tmp).resolve())
