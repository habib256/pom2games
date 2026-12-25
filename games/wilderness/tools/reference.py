#!/usr/bin/env python3
"""Check or prepare the local Sierra comparison fixtures. No network access."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1]
DEV = HERE.parents[1] / 'dev/tools'
sys.path[:0] = [str(HERE / 'tools'), str(DEV)]
import a2test
from re_surv_run import boot
from smalldos import Disk

BUILD = HERE / 'build'
SIERRA = BUILD / 'SIERRA.woz'
JOURNEY = BUILD / 'JOURNEY.dsk'
TOPO = BUILD / 'files/TOPO.B'
MEMORY = BUILD / 'game.bin'
DOS = BUILD / 're/smalldos_lo.bin'
SAMPLES = [BUILD / 're_geography' / name for name in ('heights.bin', 'types.bin')]
# Test probes read the $5800-$5FFF overlay window starting at each sector.
# The same energy module is used by the survival and environment probes.
MODULES = {
    **{f're_surv/m{key}.bin': (int(key[:2], 16), int(key[2], 16))
       for key in ('098', '0A5', '0B7', '0BD', '0E2', '0EA')},
    **{f're_env/ch/t{track:02X}s{sector:02X}.bin': (track, sector)
       for track, sector in ((8, 7), (9, 0), (9, 8), (10, 12), (12, 3))},
}


def missing():
    required = {SIERRA: None, JOURNEY: 143360, TOPO: None, MEMORY: 0xc000,
                DOS: 256, **{path: 224*168 for path in SAMPLES}}
    required.update({BUILD / name: None for name in MODULES})
    for path, size in required.items():
        if not path.is_file() or not path.stat().st_size or (size and path.stat().st_size != size):
            yield str(path.relative_to(HERE))


def run(*args):
    subprocess.run([sys.executable, *args], cwd=HERE, check=True)


def prepare():
    program = HERE / 'original/WILDERNESS.woz'
    capture = HERE / 'original/extras/Wilderness - Sierra Nevadas.a2r'
    data = HERE / 'original/extras/Wilderness - Journey.a2r'
    if not any(path.is_file() for path in (SIERRA, program, capture)):
        raise SystemExit('Missing local build/SIERRA.woz, original/WILDERNESS.woz '
                         'or original/extras/Wilderness - Sierra Nevadas.a2r. '
                         'The Journey data disk alone cannot run Sierra.')
    if not JOURNEY.is_file() and not data.is_file():
        raise SystemExit('Missing local build/JOURNEY.dsk or original/extras/Wilderness - Journey.a2r.')
    BUILD.mkdir(exist_ok=True)
    if not SIERRA.is_file():
        if program.is_file():
            shutil.copyfile(program, SIERRA)
        else:
            from reference_flux import convert
            print('Reading the local Sierra flux capture for comparison.', flush=True)
            try:
                woz = convert(capture.read_bytes())
            except (KeyError, ValueError, IndexError) as error:
                raise SystemExit(f'Incomplete Sierra capture. {error}') from error
            SIERRA.write_bytes(woz)
    if not JOURNEY.is_file():
        run('-I', DEV / 're6502/flux2dsk.py', data, JOURNEY)
    if JOURNEY.stat().st_size != 143360:
        raise SystemExit('Invalid JOURNEY.dsk length.')
    if not TOPO.is_file():
        program_disk = BUILD / 'SIERRA.dsk'
        run('-I', DEV / 're6502/flux2dsk.py', SIERRA, program_disk)
        program = Disk(program_disk.read_bytes())
        for typ, n, track, sector, _, name in program.catalog():
            if name == 'TOPO' and typ == 'B':
                TOPO.parent.mkdir(exist_ok=True)
                TOPO.write_bytes(program.run(track, sector, n))
                break
        else:
            raise SystemExit('TOPO.B missing from Sierra catalog.')
    journey = Disk(JOURNEY.read_bytes())
    journey.flip = True
    for name, (track, sector) in MODULES.items():
        path = BUILD / name
        if not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(journey.run(track, sector, 8))
    if not MEMORY.is_file():
        ram = a2test.run(SIERRA, boot() + ['peek:0000:49152'], cwd=HERE,
                         emulator=a2test.A2SHOT, timeout=900).data
        if len(ram) != 0xc000:
            raise SystemExit('Incomplete RAM snapshot at first command.')
        MEMORY.write_bytes(ram)
    if not DOS.is_file():
        DOS.parent.mkdir(exist_ok=True)
        DOS.write_bytes(MEMORY.read_bytes()[0x300:0x400])
    if not all(path.is_file() for path in SAMPLES):
        SAMPLES[0].parent.mkdir(exist_ok=True)
        run('tools/re_geography_probe.py')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare', action='store_true', help='generate missing local fixtures')
    if parser.parse_args().prepare:
        prepare()
    absent = list(missing())
    if absent:
        raise SystemExit('Missing or incomplete Sierra fixtures:\n  ' + '\n  '.join(absent) +
                         '\nRun make prepare-original with the local program and Journey disks. '
                         'The generated-map suites do not require these files.')
    print('Local Sierra comparison fixtures present.')


if __name__ == '__main__':
    main()
