#!/usr/bin/env python3
"""Transfer valid Wilderness saves to a new DSK or preview WOZ2."""
import argparse
import binascii
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE / 'tools'), str(HERE.parents[1] / 'dev/tools')]
from dos33 import TYPE_B, catalog, file_sectors, read_file, replace_file
from player_woz import read_preview, write_preview
from save_layout import BUFFER, FIELDS_V1, HEADER, WIDTHS_V1

SLOTS = ('WSAVE.A', 'WSAVE.B')
SIZE = HEADER + sum(WIDTHS_V1) + 2
DSK_SIZE = 35 * 16 * 256


def template(image):
    if len(image) != DSK_SIZE:
        raise ValueError('Expected a 140 KB DOS-order DSK.')
    names = [name for name, kind, *_ in catalog(image) if kind == TYPE_B]
    if names.count('WILDSAV') != 1:
        raise ValueError('Missing or ambiguous WILDSAV module.')
    header = read_file(image, 'WILDSAV')[3:15]
    if len(header) != 12 or header[:8] != struct.pack('<HH4s', BUFFER, SIZE-4, b'WLS\x01'):
        raise ValueError('Unknown save format. A WLS 1 disk is required.')
    return header


def slot_data(image, name):
    entries = [item for item in catalog(image) if item[0] == name]
    if len(entries) != 1 or entries[0][1] != TYPE_B:
        raise ValueError(f'Missing or ambiguous file {name}.')
    sectors = file_sectors(image, name)
    if len(sectors) != (SIZE+255)//256 or len(set(sectors)) != len(sectors):
        raise ValueError(f'Unexpected sector allocation for {name}.')
    return b''.join(image[pos:pos+256] for pos in sectors)


def verify_empty(image, header):
    blank = header + bytes(SIZE-len(header)-2)
    blank += struct.pack('<H', binascii.crc_hqx(blank, 0xffff))
    for name in SLOTS:
        raw = slot_data(image, name)
        if raw != blank.ljust(len(raw), b'\0'):
            raise ValueError(f'{name} is not empty. Use a fresh build as the base disk.')


def valid_state(raw):
    """Same structural checks as validate in src/save.s."""
    def byte(name, offset=0):
        return raw[FIELDS_V1[name]+offset]

    def word(name):
        return struct.unpack_from('<H', raw, FIELDS_V1[name])[0]

    shelter, animal, tree = byte('shelter_inside'), byte('animal_kind'), byte('tree_in')
    if shelter and (shelter > 2 or tree or animal or
                    (shelter == 2 and not 1 <= byte('it_place', 9) < 5)):
        return False
    bank = byte('bank_accum')
    if bank and (not 0x82 <= bank <= 0x88 or byte('bank_accum', 1) >= 128
                 or word('bank_heading') >= 560):
        return False
    return (2 <= byte('px', 1) < 110 and 2 <= byte('py', 1) < 82 and
            word('heading') < 560 and not byte('dead') and not byte('won') and
            byte('nature_frequency') <= 100 and tree < 2 and
            byte('health_period') > 0 and animal in (0, 6, 7, 8))


def inspect_slot(image, name, header):
    raw = slot_data(image, name)[:SIZE]
    if raw[:12] != header:
        raise ValueError('Wrong map or version.')
    if binascii.crc_hqx(raw[:-2], 0xffff) != int.from_bytes(raw[-2:], 'little'):
        raise ValueError('Damaged checksum.')
    generation = int.from_bytes(raw[12:14], 'little')
    if generation and not valid_state(raw):
        raise ValueError('Invalid game state.')
    return generation, raw


def transfer(source, base):
    """Return a new image. Only the two record payloads may change."""
    header = template(base)
    if template(source) != header:
        raise ValueError('Map mismatch. Use the same seed and difficulty as the player disk.')
    verify_empty(base, header)
    output = bytearray(base)
    copied, warnings = {}, {}
    for name in SLOTS:
        try:
            generation, raw = inspect_slot(source, name, header)
        except ValueError as exc:
            warnings[name] = str(exc)
            continue
        if generation:
            replace_file(output, name, raw[4:])
            copied[name] = generation
    if not copied:
        raise ValueError('No valid saved game on the player disk.')
    for name in SLOTS:
        generation, raw = inspect_slot(output, name, header)
        if generation != copied.get(name, 0) or (generation and raw != slot_data(source, name)[:SIZE]):
            raise ValueError(f'Failed to verify {name} after transfer.')
    return bytes(output), copied, warnings


def write_copy(source, base, out):
    if out.suffix.lower() not in ('.dsk', '.woz'):
        raise ValueError('Choose a new .dsk or .woz file for the output.')
    player = source.read_bytes()
    if source.suffix.lower() == '.woz':
        player = read_preview(player)
    image, copied, warnings = transfer(player, base.read_bytes())
    if out.suffix.lower() == '.woz':
        image = write_preview(image)
    with out.open('xb') as f:
        f.write(image)
    if out.read_bytes() != image:
        raise OSError('Could not verify the new disk. Keep the player disk.')
    return copied, warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='player disk (.dsk or preview .woz)')
    parser.add_argument('out', type=Path, help='new disk (.dsk or .woz), must not exist')
    parser.add_argument('--base', type=Path, default=HERE / 'build/WILDERNESS.dsk',
                        help='clean DSK for the same map, defaults to the current build')
    args = parser.parse_args()
    try:
        copied, warnings = write_copy(args.source, args.base, args.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    for name, reason in warnings.items():
        print(f'Warning: skipped {name}. {reason}', file=sys.stderr)
    for name, generation in copied.items():
        print(f'Verified {name}, generation {generation}.')
    print(f'Boot {args.out} and enter RESTORE. Keep {args.source} as a backup.')


if __name__ == '__main__':
    main()
