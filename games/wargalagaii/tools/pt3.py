#!/usr/bin/env python3
"""WARGALAGA II music -> build/song.pt3 (Vortex Tracker II module, played
by dev/lib/apple2/pt3 on the first AY of the Mockingboard).

The tune is tools/sound.py's (PARTS: original, A minor), one PT3
line per eighth at 150 BPM. Lead, syncopated bass and a drum kit that
shares channel C with chords. The periods are frequency table 1
(PT3NoteTable_ST, made for a 2 MHz AY) on a 1.023 MHz Mockingboard: an
octave lower than written, plus ~40 cents. The notes are written an octave
up: PT3 note n (0 = C-1) sounds MIDI n + 12, ~40 cents sharp (A4 450 Hz).

    tools/pt3.py OUT.pt3          write the module
    tools/pt3.py --table          print table 1 as the player builds it
"""
from pathlib import Path
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'dev/tools'))
from fonts import write_if_changed  # noqa: E402

import sound

SPEED = sound.EIGHTH_TICKS
TABLE = 1


def tone(volume, offset=0):
    return 0, 0x80 | volume, offset


def noise(volume, period):
    return period << 1, 0x10 | volume, 0


# PT3 (loop tick, sample ticks). Period offsets make a descending kick
# and a slight vibrato on held lead notes. Only channel C touches noise.
SAMPLES = {
    1: (5, [tone(15), tone(13), tone(13), tone(12), tone(11),
            tone(11), tone(11, -1), tone(11), tone(11, 1)]),
    2: (4, [tone(14), tone(13), tone(11), tone(12), tone(8)]),
    3: (4, [tone(15, -100), tone(14, 280), tone(13, 540), tone(9, 660), tone(0)]),
    4: (4, [noise(14, 10), noise(12, 14), noise(10, 5), noise(7, 3), tone(0)]),
    5: (1, [noise(10, 1), tone(0)]),
    6: (3, [noise(11, 2), noise(9, 1), noise(7, 2), tone(0)]),
    7: (4, [noise(12, 12), noise(8, 6), tone(0), noise(13, 8), noise(10, 4)]),
    8: (4, [noise(10, 1), tone(11), tone(11), tone(10), tone(8)]),
    9: (4, [tone(15, -90), tone(13, 410), tone(8, 630), tone(14, -60), tone(12, 340)]),
}
KIT = {'K': 3, 'S': 4, 'h': 5, 'H': 6, 'r': 7, 'x': 9}
ORNAMENTS = {
    0: (0,), 1: (0, 0, 0, 12, 12),       # bass octave pickup
    2: (0, 0, 4, 7, 12), 3: (0, 0, 3, 7, 12),  # hat, then a major/minor arpeggio
    4: (0, -1, 0, 0, 0),                    # lead trill
}
BASE1 = [0x0EF8, 0x0E10, 0x0D60, 0x0C80, 0x0BD8, 0x0B28, 0x0A88, 0x09F0, 0x0960, 0x08E0, 0x0858, 0x07E0]


def note_table():
    """The 96 periods pt3_init_song builds for table 1."""
    t = BASE1 + [0] * 84
    for i in range(84):
        t[i + 12] = t[i] >> 1
    t[23] = (t[23] & 0xFF00) | 0xFD
    t[46] -= 1
    return t


def pt3_note(name):
    """PT3 note number (0 = C-1) sounding the MIDI note of `name`."""
    n = sound.midi(name) - 12
    assert 0 <= n < 96, name
    return n


def instrument(token, voice):
    if token in KIT:
        return 'C3', KIT[token], 0
    if token.endswith('^'):
        return token[:-1], 2, 1
    if token.endswith('!'):
        return token[:-1], 1, 4
    if token.endswith(('+', 'm')):
        return token[:-1], 8, 2 if token.endswith('+') else 3
    return token, voice, 0


def channel(notes, voice):
    out = []
    skip = sample = ornament = None
    for token, span in notes:
        assert span % 2 == 0
        if span != skip:
            out += [0xB1, span // 2]
            skip = span
        if token is None:
            out.append(0xC0)
            continue
        name, s, orn = instrument(token, voice)
        if ornament is None:
            out += [0xF0 + orn, s * 2]
        else:
            if orn != ornament:
                out.append(0x40 + orn)
            if s != sample:
                out.append(0xD0 + s)
        sample, ornament = s, orn
        out.append(0x50 + pt3_note(name))
    return bytes(out + [0])


def validate_player_table(data, source=None):
    """Keep the immutable module and the compiled player's table in sync."""
    source = source or Path(__file__).resolve().parents[1] / 'src/music.s'
    match = re.search(r'^\s*PT3_FIXED_NOTE_TABLE\s*=\s*([0-3])\s*(?:;.*)?$',
                      Path(source).read_text(), re.M)
    if match is None:
        raise ValueError('music.s must declare PT3_FIXED_NOTE_TABLE = 0..3')
    expected = int(match.group(1))
    if len(data) <= 0x63 or data[0x63] != expected:
        raise ValueError(f'music.s requires PT3 note table {expected}; module header disagrees')
    return expected


def module():
    count = len(sound.ARRANGEMENT)
    assert 3 * count <= 255
    head = bytearray(0xC9)
    text = b'ProTracker 3.6 compilation of ' + b'WARGALAGA II - ION RUN'.ljust(32) + b' by ' + b'pom2games'.ljust(32)
    head[0:len(text)] = text
    head[0x63], head[0x64], head[0x65], head[0x66] = TABLE, SPEED, count, 0
    data = head + bytes(range(0, 3 * count, 3)) + b'\xFF'
    patterns = len(data)
    data += bytes(6 * count)
    # Share complete channel streams, so reprises can change just one
    # instrument without paying again for the other two.
    streams = {}
    for i, voices in enumerate(sound.ARRANGEMENT):
        assert len(voices) == 3
        for k, notes in enumerate(voices):
            assert sum(d for _, d in notes) == 64
            ptr = patterns + 6 * i + 2 * k
            stream = channel(notes, k + 1)
            if stream not in streams:
                streams[stream] = len(data)
                data += stream
            data[ptr:ptr + 2] = streams[stream].to_bytes(2, 'little')
    data[0x67:0x69] = patterns.to_bytes(2, 'little')
    ornaments = {}
    for i, offsets in ORNAMENTS.items():
        ornaments[i] = len(data)
        data += bytes([0, len(offsets), *(v & 255 for v in offsets)])
    for i in range(16):
        data[0xA9 + 2 * i:0xAB + 2 * i] = ornaments.get(i, ornaments[0]).to_bytes(2, 'little')
    at = {}
    for i, (loop, ticks) in SAMPLES.items():
        at[i] = len(data)
        data += bytes([loop, len(ticks)])
        for b0, b1, offset in ticks:
            data += bytes([b0, b1]) + offset.to_bytes(2, 'little', signed=True)
    for i in range(32):                         # (unused ones: sample 1)
        data[0x69 + 2 * i:0x6B + 2 * i] = at.get(i, at[1]).to_bytes(2, 'little')
    validate_player_table(data)
    return bytes(data)


class Score:
    """Reference for score_tick. Feed a scene name at any time, even
    between beats. Used in the register tests and the AY listening copy."""
    def __init__(self, data=None):
        from pt3play import PT3Player
        self.player = PT3Player(data or module())
        self.starts, self.following = sound.cursors()
        self.current = None
        self.ticks = 0

    def tick(self, name):
        p = self.player
        if self.ticks % (2 * SPEED) == 0 and (self.current != name or p.line == 32):
            i = list(sound.SCENES).index(name)
            p.pattern, p.line = self.starts[i], 0
            self.starts[i] = self.following[p.pattern]
            for c in p.ch:
                c.len_count = 0
            self.current = name
        self.ticks += 1
        return p.tick()


def main():
    if '--table' in sys.argv:
        print(note_table())
        return
    out = Path(sys.argv[1])
    data = module()
    write_if_changed(out, data)


if __name__ == '__main__':
    main()
