#!/usr/bin/env python3
"""Rebuild one verified Wilderness player disk from local DOS system tracks."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TRACK = 16 * 256
SYSTEM_SIZE = 3 * TRACK
DISK_SIZE = 35 * TRACK


def require_digest(data, expected, what):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"{what} incompatible. SHA-256 attendu {expected}.")


def assemble(source, extension):
    if extension not in ('.dsk', '.woz'):
        raise ValueError("Choisissez une destination .dsk ou .woz.")
    hashes = json.loads((HERE / 'images.json').read_text(encoding='ascii'))
    if not source.is_file() or source.stat().st_size not in (SYSTEM_SIZE, DISK_SIZE):
        raise ValueError("DOS 3.3 attendu sur 12 288 octets ou une DSK de 143 360 octets.")
    with source.open('rb') as master:
        system = master.read(SYSTEM_SIZE)
    require_digest(system, hashes['system'], 'DOS 3.3')
    tracks = (HERE / 'WILDERNESS.tracks').read_bytes()
    if len(tracks) != DISK_SIZE - SYSTEM_SIZE:
        raise ValueError("Taille des pistes de jeu incorrecte.")
    image = system + tracks
    require_digest(image, hashes['dsk'], 'Image DSK')
    if extension == '.dsk':
        return image

    # The converter is part of the kit. Use its own readback check as well
    # as the release digest. No temporary DSK is written to the filesystem.
    sys.path.insert(0, str(HERE))
    import dsk2woz
    volume = image[17 * TRACK + 6]
    twin = dsk2woz.build(image, dsk2woz.DOS_ORDER, volume)
    require_digest(twin, hashes['woz'], 'Image WOZ')
    return twin


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Pistes DOS 3.3 ou DSK en ordre DOS')
    parser.add_argument('destination', type=Path, help='Nouvelle disquette .dsk ou .woz')
    args = parser.parse_args()
    try:
        image = assemble(args.source, args.destination.suffix.lower())
        # Exclusive creation also rejects dangling symlinks and concurrent
        # installs. Never truncate a donor disk or an existing saved game.
        with args.destination.open('xb') as output:
            output.write(image)
    except FileExistsError:
        parser.exit(1, f"Destination déjà présente. Fichier conservé. {args.destination}\n")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Installation impossible. {exc}\n")
    print(f"{args.destination}   SHA-256 {hashlib.sha256(image).hexdigest()}")


if __name__ == '__main__':
    main()
