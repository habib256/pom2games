#!/usr/bin/env python3
"""WG2.AUX, the auxiliary memory image: each part at its address, zeros up to
the next one, $0800 to $BFFF. A part that runs into the next is an error.

    tools/auxfile.py OUT ADDR:FILE...      (addresses in hex, ascending)
"""
from pathlib import Path
import sys

BASE, END = 0x0800, 0xC000


def build(parts):
    image = bytearray()
    for k, (addr, name, data) in enumerate(parts):
        limit = parts[k + 1][0] if k + 1 < len(parts) else END
        assert addr == BASE + len(image), f'{name}: parts must follow each other'
        if len(data) > limit - addr:
            sys.exit(f'{name}: {len(data)} bytes at ${addr:04X}, {limit - addr} available')
        image += data.ljust(limit - addr, b'\0')
    assert len(image) == END - BASE
    return bytes(image)


def main():
    parts = []
    for arg in sys.argv[2:]:
        addr, name = arg.split(':', 1)
        parts.append((int(addr, 16), name, Path(name).read_bytes()))
    Path(sys.argv[1]).write_bytes(build(parts))


if __name__ == '__main__':
    main()
