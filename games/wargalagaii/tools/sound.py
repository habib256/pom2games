#!/usr/bin/env python3
"""WARGALAGA II sound data -> src/sound.inc.

Sound effects, one step per frame (30 Hz NTSC), for both back-ends:
  Mockingboard: second AY chip, voice A, with or without noise;
  speaker: a half-period counted in turns of timing.s's wait loop, played
  only in the time a frame waits for its flip (never delaying it).
Music: PARTS below, (note, sixteenths), None = rest. With the
Mockingboard (first AY chip) tools/pt3.py makes the PT3 module of them; on
the speaker, at the title, in the shop and in Memory Station, duet.asm plays them
from duet_mel / duet_bass: half-periods in its 33-cycle turns, one event a
DUET_STEP sixteenths.
Original tune in A minor.

    tools/sound.py            write src/sound.inc (if changed)
    tools/sound.py --check    fail if src/sound.inc is stale
"""
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / 'dev/tools/audio'))
sys.path.insert(0, str(ROOT.parents[1] / 'dev/tools'))
from fonts import write_if_changed  # noqa: E402
from notes import CPU, DUET_SLICE, DUET_TURN, half_period, hz, midi  # noqa: E402,F401
OUT = ROOT / 'src/sound.inc'
AY_CLOCK = 1_023_000            # Mockingboard AY: the Apple II clock
MUS_HZ = 25                     # PT3 ticks a second (timer 1; tools/pt3.py's
                                # SPEED follows): half the usual 50, half the
                                # cost (~1 600 cycles a tick, lot 6 measures)
SPK_TURN = 63                   # cycles of one wait-loop turn (timing.s; the
                                # test checks it: bug hunts 5 and 6)

def ay_period(f):
    return max(1, min(4095, round(AY_CLOCK / (16 * f))))


def spk_turns(f):
    """Speaker half-period in wait-loop turns (1..255), 0 = silent."""
    return 0 if not f else max(1, min(255, half_period(f, SPK_TURN)))


# Sound effects: (frequency Hz or 0, noise 0/1, AY volume 0-15) per frame.
# Events from logic.s, highest priority first (bit 0 = most important).
rng = random.Random(1983)
SFX = [
    ('death', [(rng.randint(90, 400), 1, max(0, 15 - k // 2)) for k in range(26)]),
    ('over', [(hz(midi(n)), 0, 13) for n in ('E4', 'E4', 'E4', 'C4', 'C4', 'C4', 'A3', 'A3', 'A3', 'A3',
                                             'A3', 'A3')] + [(0, 0, 0)]),
    ('nova', [(175, 1, 15), (90, 1, 14)] +
             [(f, 0, v) for f, v in ((330, 13), (660, 14), (990, 15), (1320, 14),
                                      (1980, 13), (1760, 12), (1320, 10), (990, 7))]),
    ('armour', [(1180, 1, 15), (710, 0, 14), (390, 1, 12), (210, 0, 9)]),
    ('bonus', [(hz(midi(n)), 0, 12) for n in ('C5', 'C5', 'E5', 'E5', 'G5', 'G5', 'C6', 'C6', 'C6')]),
    ('malus', [(hz(midi(n)), 0, 12) for n in ('E4', 'E4', 'D#4', 'D#4', 'D4', 'D4', 'C#4', 'C#4',
                                               'C#4', 'C#4')]),
    ('kill', [(1450, 1, 15), (680, 1, 15), (330, 0, 14), (195, 1, 13),
              (136, 1, 12), (107, 1, 10), (85, 1, 7), (69, 1, 4)]),
    ('shot', [(2200 - 250 * k, 0, 11 - k) for k in range(6)]),
]

# « Ion Run » — 150 BPM. Each token is one eighth, five 25 Hz ticks.
# A dash ties a note. Dots release the voice. The bass can jump up an
# octave on the last two ticks (^). The third channel switches from the
# drum kit to fast major (+) and minor (m) chord stabs on the offbeats.
EIGHTH_TICKS = 5


def phrase(*bars):
    notes = []
    for bar in bars:
        assert len(bar.split()) == 8, bar
        for token in bar.split():
            note = None if token == '.' else token
            if token == '-' or (note is None and notes and notes[-1][0] is None):
                prev, span = notes[-1]
                notes[-1] = (prev, span + 2)
            else:
                notes.append((note, 2))
    assert sum(span for _, span in notes) == 64
    return notes


# K kick, S snare, h closed hi-hat, H open hi-hat, r two quick snare hits.
# Patterns can share any one of their three parts in the PT3 module.
DRIVE = phrase('K h S h K K S H', 'K h S K h K S h',
               'K h S h K K S H', 'K K S h K S r H')
SPARK = phrase('K A3m S h K A3m S H', 'K F3+ S h K K S F3+',
               'K C4+ S h K C4+ S H', 'K G3+ S K h K S r')
BREAK = phrase('K . h H S . h K', 'K . h K S h h H',
               'K . h H S . h K', 'K h S h K S r r')
RUSH = phrase('K H S h K H S K', 'K h S K K H S h',
              'K H S h K H S K', 'K K S r K S r H')
ENGINE = phrase('A2 E3 A2^ A2 E3 A2^ C3 E3', 'F2 C3 F2^ A2 C3 F2^ E3 C3',
                'C3 G2 C3^ C3 G2 C3^ E3 G3', 'G2 D3 G2^ B2 D3 G2^ A2 B2')
CLIMB = phrase('F2 C3 F2^ A2 C3 E3 F3 C3', 'G2 D3 G2^ B2 D3 G2^ B2 D3',
               'A2 E3 A2^ C3 E3 A2^ G3 E3', 'E2 B2 E2^ G#2 B2 E3 D3 B2')

PULSE = phrase('K h S H x h S h', 'K K S h K H S r',
               'K h S K x H S h', 'K H S h K K r S')
STEPS = phrase('K h S h K . S H', 'K H S K . h S h',
               'K h S h K . S H', 'K . S K h K r H')
BELLS = phrase('K A3m h E4m S A3m h E4m', 'K F3+ h C4+ S F3+ h C4+',
               'K C4+ h G3+ S C4+ h G3+', 'K G3+ h D4m S G3+ h D4m')
CHASE = phrase('A2^ A2 E3 A2^ A2 C3 E3 G3', 'F2^ F2 C3 F2^ A2 C3 A2 F2',
               'D3^ A2 D3 F3 A2 D3^ F3 A3', 'E2^ E2 B2 E2^ G#2 B2 D3 B2')
PEDAL = phrase('A2 A3 E3 A2^ C3 A2 E3 A3', 'G2 G3 D3 G2^ B2 G2 D3 G3',
               'F2 F3 C3 F2^ A2 F2 C3 F3', 'E2 E3 B2 E2^ G#2 E2 B2 E3')
SOFT = phrase('A2 - E3 - A2 . E3 .', 'F2 - C3 - F2 . A2 .',
              'C3 - G2 - C3 . E3 .', 'G2 - D3 - G2 . B2 .')
AIR = phrase('. . h . . . h .', '. . h . . . H .', '. . h . . . h .', '. . h . . . h H')


def cue(bass, drums, *bars):
    return phrase(*bars), bass, drums


HOOK = cue(ENGINE, SPARK, 'A4 C5 E5! A5 - . G5 E5', 'F5 - A5 G5 E5 C5 . A4',
           'G4 C5 E5! G5 - C6 B5 G5', 'D5 - G5 B4 - D5 E5 G5')
REPLY = cue(ENGINE, PULSE, 'A5 - E5 C5 E5! - . C5', 'F5 A5 - C6 A5 F5 E5 C5',
            'G5 - E5 C5 G4 . C5 E5', 'D5 B4 G4 A4 B4 D5 G5 -')
PARTS = [
    HOOK,
    # Answer in the upper octave, back to a dominant pickup.
    (phrase('A4 C5 E5 - . D5 E5 A5', '- B5 A5 G5 E5 - D5 -',
            'C5 E5 A5 - G5 - E5 D5', 'B4 - G#4 B4 E5 . B4 E5'),
     phrase('A2 E3 A2^ C3 E3 A2^ G3 E3', 'G2 D3 G2^ B2 D3 G2^ B2 D3',
            'F2 C3 F2^ A2 C3 E3 F3 C3', 'E2 B2 E2^ G#2 B2 E3 D3 B2'), DRIVE),
    # Lift into the chorus. Notes cross bar lines against the short bass.
    (phrase('F5 - - E5 C5 . A4 C5', 'D5 - G5 - - F5 D5 B4',
            'C5 - E5 A5 - - G5 E5', 'D5 B4 - G#4 B4 D5 E5 -'), CLIMB, DRIVE),
    (phrase('A5 - G5 E5 - C5 D5 E5', 'G5 - F5 D5 - B4 C5 D5',
            'E5 - C5 A4 - C5 E5 G5', 'G#5 - F5 E5 B4 . E5 G#5'), CLIMB, RUSH),
    # Half time. Leave space for the bass to sing through the rests.
    (phrase('A5 - - - . E5 F5 -', 'D5 - - C5 . G4 B4 -',
            'C5 - - - . G4 A4 C5', 'F5 - E5 - D5 - - .'),
     phrase('D3 - A2 D3 F3 - E3 D3', 'G2 - D3 B2 G2 - B2 D3',
            'C3 - G2 C3 E3 - D3 C3', 'F2 - C3 A2 D3 A2 D3 C3'), BREAK),
    # Rebuild with short calls, then a run up to the hook.
    (phrase('. A4 C5 A4 D5 - . F5', '. G4 B4 G4 D5 - . G5',
            '. A4 C5 A4 E5 G5 A5 C6', 'B5 A5 G#5 E5 D5 B4 G#4 E4'),
     phrase('D3 A2 D3^ F3 A2 D3^ E3 D3', 'G2 D3 G2^ B2 D3 G2^ B2 D3',
            'A2 E3 A2^ C3 E3 A2^ G3 E3', 'E2 B2 E2^ G#2 B2 E3 D3 B2'), RUSH),
    REPLY,
    # Final cadence leaves the downbeat to the first A.
    (phrase('C5 - A4 C5 F5 - E5 C5', 'B4 D5 G5 - E5 D5 B4 G4',
            'A4 C5 E5 A5 - G5 E5 C5', 'B4 D5 E5 - . B4 G#4 .'), CLIMB, RUSH),
]

# The card changes phrase on the next beat. All parts start on an attack
# or a rest, so a held note from the previous scene cannot bleed through.
# '!' ornaments a lead with a quick lower neighbour. 'x' is a kick with
# a second offbeat hit. All melodies here are original.
SCENES = {
    'flight': [*PARTS[:6], (*HOOK[:2], RUSH), REPLY, (*PARTS[2][:2], BREAK), PARTS[7]],
    'ray': [
        cue(PEDAL, STEPS, 'E5 - A5 G5 E5 - C5 E5', 'D5 - G5 F5 D5 - B4 D5',
            'C5 - F5 E5 C5 A4 . C5', 'B4 D5 G#5 B5 - G#5 E5 D5'),
        cue(CHASE, DRIVE, 'C5 E5 A5 - - E5 C5 A4', 'C5 F5 A5 - - G5 E5 C5',
            'F5 - D5 A4 D5 F5 E5 D5', 'E5! - B4 G#4 B4 D5 E5 -')],
    'claw': [
        cue(CHASE, PULSE, 'A4 . C5 A4 E5 . C5 A4', 'F4 . A4 F4 C5 . A4 F4',
            'D5 F5 . D5 A4 D5 F5 A5', 'G#5 - . E5 D5 B4 G#4 E4'),
        cue(PEDAL, RUSH, 'A4 . A5 G5 . E5 C5 E5', 'G4 . G5 F5 . D5 B4 D5',
            'F4 . F5 E5 . C5 A4 C5', 'E4 G#4 B4 E5! - G#5 B5 .')],
    'moth': [
        cue(ENGINE, BELLS, 'A5 - E5 C5 E5 G5 A5 C6', 'A5 . F5 C5 F5 G5 A5 C6',
            'G5 - E5 C5 E5 G5 B5 C6', 'B5 A5 G5 D5 B4 D5 G5 B5'),
        cue(CLIMB, PULSE, 'C6 A5 G5 F5 E5 C5 A4 C5', 'B5 G5 F5 D5 B4 D5 G5 -',
            'A5! - C6 B5 A5 E5 C5 E5', 'G#5 - E5 D5 B4 E5 G#5 B5')],
    'doom': [
        cue(PEDAL, PULSE, 'A4 E5 A4 A#4 A4 . E5 A5', 'G4 D5 G4 A4 G4 . D5 G5',
            'F4 C5 F4 G4 F4 . C5 F5', 'E4 B4 E4 F4 E4 G#4 B4 E5'),
        cue(CHASE, RUSH, 'A5! . E5 A5 C6 B5 A5 E5', 'F5 . C5 F5 A5 G5 F5 C5',
            'D5 . A4 D5 F5 E5 D5 A4', 'B4 D5 E5 G#5 B5 - G#5 E5')],
    'rage': [
        cue(PEDAL, RUSH, 'A5 E5 A5 C6 A5 E5 C5 A4', 'G5 D5 G5 B5 G5 D5 B4 G4',
            'F5 C5 F5 A5 F5 C5 A4 F4', 'E5 B4 E5 G#5 B5 G#5 E5 B4'),
        cue(CHASE, PULSE, 'A4! A4 C5 E5 A5 . E5 C5', 'F4! F4 A4 C5 F5 . C5 A4',
            'D5! D5 F5 A5 D6 C6 A5 F5', 'E5 D5 B4 G#4 E4 G#4 B4 E5')],
    'nova': [
        cue(ENGINE, BELLS, 'A4 C5 E5 A5 C6 - B5 A5', 'F5 A5 C6 A5 F5! E5 C5 A4',
            'C5 E5 G5 C6 - B5 G5 E5', 'D5 G5 B5 D6 B5 G5 D5 B4'),
        cue(CLIMB, PULSE, 'C5 F5 A5 C6 A5 - G5 F5', 'D5 G5 B5 D6 B5 - A5 G5',
            'E5! A5 C6 E6 C6 A5 G5 E5', 'G#5 E5 B4 G#4 E4 G#4 B4 E5')],
    'chase': [
        cue(CHASE, PULSE, 'A4 . E5 A4 . C5 E5 G5', 'A5 . F5 C5 . A4 C5 E5',
            'F5 . D5 A4 . D5 F5 A5', 'G#5 B5 G#5 E5 D5 B4 G#4 .'),
        cue(PEDAL, RUSH, 'A5 - C6 A5 E5 A5 C6 A5', 'G5 - B5 G5 D5 G5 B5 G5',
            'F5 - A5 F5 C5 F5 A5 F5', 'E5! . B4 D5 E5 G#5 A5 B5')],
    'bonus': [
        cue(ENGINE, SPARK, 'C5 E5 G5 A5 - E5 . C5', 'A4 C5 F5 G5 A5 . G5 F5',
            'E5 G5 C6 - B5 G5 E5 C5', 'D5 - B4 D5 G5 - . B4'),
        cue(CLIMB, STEPS, 'C5 A4 C5 F5 - E5 D5 C5', 'D5 B4 D5 G5 - F5 E5 D5',
            'E5! C5 E5 A5 C6 - A5 G5', 'E5 D5 B4 . E5 . G#5 .')],
    'clear': [cue(SOFT, AIR, 'C5 E5 A5! - C6 - - .', 'A5 - - . E5 - - .',
                  'G5 - - . E5 - - .', 'D5 - - . B4 - - .')],
    'win': [cue(ENGINE, SPARK, 'A4 E5 A5 C6 - A5 B5 C6', 'A5 - - G5 F5 E5 C5 .',
                'C5 G5 C6 E6 - D6 C6 G5', 'G5 - - D5 B4 D5 G5 -')],
    'loss': [cue(SOFT, AIR, 'E5 D5 B4 A4 - . . .', 'C5 A4 F4 . . . . .',
                 'G4 - - . . . . .', 'D4 - - . . . . .')],
    'over': [cue(SOFT, BREAK, 'A4 - E4 - C4 - . E4', 'F4 - A4 C5 - A4 F4 .',
                 'E4 - G4 E4 C4 - . G4', 'B4 - A4 G4 D4 - - .')],
    'rest': [cue(SOFT, AIR, 'E4 - A4 - C5 - B4 A4', 'C5 - - . A4 C5 - .',
                 'G4 - C5 - E5 - D5 C5', 'B4 - - . G4 B4 - .'),
             cue(SOFT, AIR, 'A4 - C5 E5 - - C5 .', 'F4 - A4 C5 - - A4 .',
                 'E4 - G4 C5 - - G4 .', 'D4 - G4 B4 - - D5 .')],
}
ARRANGEMENT = [part for parts in SCENES.values() for part in parts]


def cursors():
    starts, following = [], []
    for parts in SCENES.values():
        start = len(following)
        starts.append(start)
        following.extend(range(start + 1, start + len(parts)))
        following.append(start)
    return starts, following


DUET_STEP = 2                   # sixteenths an event
DUET_TICK = 4                   # slices the shop plays at a time (~1/30 s)


def duet_events(notes):
    """One half-period count (0 = silent) per DUET_STEP sixteenths."""
    out = []
    for name, sixteenths in notes:
        assert sixteenths % DUET_STEP == 0
        count = half_period(hz(midi(name.rstrip('^!'))), DUET_TURN) if name else 0
        assert count < 256, name
        out += [count] * (sixteenths // DUET_STEP)
    return out


def emit():
    out = ['; Generated by tools/sound.py -- do not edit.', f'SPK_TURN = {SPK_TURN}', f'MUS_HZ = {MUS_HZ}',
           f'NSFX = {len(SFX)}']
    out += [f'CUE_{name.upper()} = {i}' for i, name in enumerate(SCENES)]
    starts, following = cursors()
    out += ['.pushseg', '.segment "CUES"', 'cue_entry: .byte ' + ','.join(map(str, starts)),
            'cue_next: .byte ' + ','.join(map(str, following)), '.popseg']
    for k, (name, _) in enumerate(SFX):
        out.append(f'EV_{name.upper()} = {1 << k}')
    out.append('sfx_lo: .lobytes ' + ','.join(f'sfx_{n}' for n, _ in SFX))
    out.append('sfx_hi: .hibytes ' + ','.join(f'sfx_{n}' for n, _ in SFX))
    out.append('; a step: AY period lo, hi, mixer (chip 2: $3E tone, $37 noise), volume,')
    out.append('; speaker turns (0 silent); a volume of $FF ends the effect')
    for name, steps in SFX:
        out.append(f'sfx_{name}:')
        for f, noise, vol in steps:
            p = ay_period(f) if f else 0
            mixer = 0x37 if noise else 0x3E
            out.append(f'        .byte ${p & 255:02X},${p >> 8:02X},${mixer:02X},{vol},{spk_turns(f)}')
        out.append('        .byte 0,0,$3E,$FF,0')
    # the speaker's duet (the shop): one event per two sixteenths
    mel, bass = (duet_events([event for p in PARTS for event in p[v]]) for v in range(2))
    assert len(mel) == len(bass) == 256
    out.append(f'DUET_EVENTS = {len(mel)}')
    ticks = round(EIGHTH_TICKS / MUS_HZ / (DUET_SLICE / CPU) / DUET_TICK)
    out.append(f'DUET_TICK = {DUET_TICK}')
    out.append(f'DUET_EVENT_SLICES = {ticks * DUET_TICK}         ; (a whole number of ticks)')
    out.extend(['.pushseg', '.segment "SHOP"'])
    for label, notes in (('duet_mel', mel), ('duet_bass', bass)):
        out.append(label + ':')
        for i in range(0, len(notes), 16):
            out.append('        .byte ' + ','.join(map(str, notes[i:i+16])))
    out.append('.popseg')
    return '\n'.join(out) + '\n'


def main():
    text = emit()
    if '--check' in sys.argv:
        if OUT.read_text() != text:
            sys.exit(f'{OUT} is stale: run tools/sound.py')
        return
    write_if_changed(OUT, text)


if __name__ == '__main__':
    main()
