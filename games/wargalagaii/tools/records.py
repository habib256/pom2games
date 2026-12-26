#!/usr/bin/env python3
"""WARGALAGA II records (lot 9): the HIGHSCORES file and its rules.

HIGHSCORES (ProDOS BIN, REC_SIZE bytes), as src/front.s reads and writes it:
  0     'W' (a file of this game)
  1     REC_VERSION
  2     settings: bit 0 the controls (0 keyboard, 1 joystick); bits 1-2
        reserved for legacy unlock flags, bits 3-4 the one
        chosen (0 EASY, 1 NORMAL, 2 HARD, 3 ACE)
  3..   Four 64-byte boards in menu order starting with the selected mode.
        Each contains eight initials (3 ASCII), score (4 BCD bytes, low
        first), level reached (1..255) entries, best first.
  259   the medals won (tools/model.py MEDALS), medal 0 in bit 0; 2 bytes
  Bits 5-6 of the settings: the ship. Version 3 has no medals.
  Version 2 has one board. Version 1 has one board of 7-byte entries,
  3 score bytes and zero padding to 64 bytes. Both belong to the saved mode.

A new score enters the table when it beats an entry (an equal score goes
below the old one); the entries under it move down, the last one leaves.

    tools/records.py OUT        the HIGHSCORES of a new disk
"""
from pathlib import Path
import sys

REC_N = 8
REC_ENTRY = 8
BOARD_SIZE = REC_N * REC_ENTRY
REC_MEDALS = 3 + 4 * BOARD_SIZE
REC_SIZE = REC_MEDALS + 2
REC_VERSION = 4
DEFAULTS = [('WAR', 50000, 10), ('GAL', 40000, 8), ('AGA', 30000, 6), ('POM', 20000, 5),
            ('APL', 15000, 4), ('HGR', 10000, 3), ('ZAP', 5000, 2), ('ACE', 2000, 1)]


def bcd(v):
    assert 0 <= v <= 99999999
    return bytes.fromhex(f'{v:08d}')[::-1]


def unbcd(b):
    return int(b[::-1].hex())


def encode(table, joy=0, others=None, medals=0):
    """Selected board first, followed by the other three in cycling order."""
    boards = [table, *(others if others is not None else [DEFAULTS] * 3)]
    assert len(boards) == 4
    out = b'W' + bytes([REC_VERSION, joy])
    for board in boards:
        assert len(board) == REC_N
        for name, score, level in board:
            out += name.encode() + bcd(score) + bytes([level])
    out += medals.to_bytes(2, 'little')
    assert len(out) == REC_SIZE
    return out


def medals(data):
    return int.from_bytes(data[REC_MEDALS:REC_SIZE], 'little')


def decode_all(data):
    """Return all boards in EASY..ACE order and the packed settings."""
    sizes = {1: 64, 2: 3 + BOARD_SIZE, 3: REC_MEDALS, REC_VERSION: REC_SIZE}
    if len(data) < 3 or data[0] != ord('W') or sizes.get(data[1]) != len(data):
        raise ValueError('bad HIGHSCORES version or length')
    stride = 7 if data[1] == 1 else REC_ENTRY
    selected = data[2] >> 3 & 3
    boards = [list(DEFAULTS) for _ in range(4)]
    for offset in range(4 if data[1] >= 3 else 1):
        table = []
        start = 3 + BOARD_SIZE * offset
        for k in range(REC_N):
            e = data[start + stride*k:start + stride*(k+1)]
            table.append((e[:3].decode('latin-1'), unbcd(e[3:-1]), e[-1]))
        boards[(selected + offset) % 4] = table
    return boards, data[2]


def decode(data):
    boards, settings = decode_all(data)
    return boards[settings >> 3 & 3], settings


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
