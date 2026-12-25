#!/usr/bin/env python3
"""WARGALAGA II records (lot 9): the HIGHSCORES file and its rules.

HIGHSCORES (ProDOS BIN, REC_SIZE bytes), as src/front.s reads and writes it:
  0     'W' (a file of this game)
  1     REC_VERSION
  2     settings: bit 0 the controls (0 keyboard, 1 joystick); bits 1-2
        reserved for legacy unlock flags, bits 3-4 the one
        chosen (0 EASY, 1 NORMAL, 2 HARD, 3 ACE)
  3..   REC_N entries of 8 bytes, best first: initials (3 ASCII), score
        (4 BCD bytes, low first), level reached (1..255)
  Version 1 has 7-byte entries, 3 score bytes and zero padding to 64 bytes.

A new score enters the table when it beats an entry (an equal score goes
below the old one); the entries under it move down, the last one leaves.

    tools/records.py OUT        the HIGHSCORES of a new disk
"""
from pathlib import Path
import sys

REC_N = 8
REC_ENTRY = 8
REC_SIZE = 3 + REC_N * REC_ENTRY
REC_VERSION = 2
DEFAULTS = [('WAR', 50000, 10), ('GAL', 40000, 8), ('AGA', 30000, 6), ('POM', 20000, 5),
            ('APL', 15000, 4), ('HGR', 10000, 3), ('ZAP', 5000, 2), ('ACE', 2000, 1)]


def bcd(v):
    assert 0 <= v <= 99999999
    return bytes.fromhex(f'{v:08d}')[::-1]


def unbcd(b):
    return int(b[::-1].hex())


def encode(table, joy=0):
    assert len(table) == REC_N
    out = b'W' + bytes([REC_VERSION, joy])
    for name, score, level in table:
        out += name.encode() + bcd(score) + bytes([level])
    return out.ljust(REC_SIZE, b'\0')


def decode(data):
    """-> (table, joy)."""
    if data[:2] == b'W\x01' and len(data) == 64:
        stride = 7
    elif data[:2] == bytes((87, REC_VERSION)) and len(data) == REC_SIZE:
        stride = REC_ENTRY
    else:
        raise ValueError('bad HIGHSCORES version or length')
    table = []
    for k in range(REC_N):
        e = data[3 + stride * k:3 + stride * (k + 1)]
        table.append((e[:3].decode('latin-1'), unbcd(e[3:-1]), e[-1]))
    return table, data[2]


def rank(table, score):
    """Where score enters (0..REC_N-1), or None."""
    for k, (_, s, _) in enumerate(table):
        if score > s:
            return k
    return None


def insert(table, name, score, level):
    k = rank(table, score)
    if k is None:
        return list(table)
    return (table[:k] + [(name, score, level)] + table[k:])[:REC_N]


def level_reached(level, loop):
    """The level number shown (level 0..99, loops past 100), at most 255."""
    return min(255, 100 * loop + level + 1)


def main():
    Path(sys.argv[1]).write_bytes(encode(DEFAULTS))


if __name__ == '__main__':
    main()
