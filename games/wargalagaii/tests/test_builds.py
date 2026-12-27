#!/usr/bin/env python3
"""WARGALAGA II builds (lot 14) on a2shot, checked against tools/model.py.

Modules, grazing, remixed squadrons and event levels: the 6502 step by step
against the model, the ship vulnerable (so that bombs graze and hit it).
The draft: cards dealt, taken by key, arrows or stick, dealt again, scrapped.
The model's own rules: pools, launch, bosses, a chain reaction's bounds.

    tests/test_builds.py
"""
import argparse
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / 'wargalagaii'
sys.path.insert(0, str(ROOT.parent / 'dev/tools'))
sys.path.insert(0, str(GAME / 'tools'))
sys.path.insert(0, str(GAME / 'tests'))
import a2test
from block import Block
from boot import boot
import model

M = model
MOD = M.MOD


def close(g):
    """noshop: every screen closed at once."""
    if g.station:
        g.station_exit()
    if g.draft:
        g.draft_exit()
    if g.shop:
        g.shop_exit()
    g.ending = 0                 # (logic.s does not raise it under noshop)


def rules():
    """Every pool gives distinct cards; the drafts of a loop; the bounds."""
    for owned in range(M.MODS_ALL + 1):
        g = M.Game()
        g.mods, g.prng = owned, 0x1234 + owned
        g.draft_deal()
        cards = [c for c in g.d_card if c != 0xFF]
        missing = [i for i in range(len(M.MODULES)) if not owned >> i & 1]
        assert len(cards) == min(3, len(missing)) == len(set(cards)) and set(cards) <= set(missing), (owned, cards)
    offers = []
    for level in range(M.LEVELS):
        g = M.Game(level)
        if g.wants_draft():
            offers.append(level + 1)
        g.mods = M.MODS_ALL
        assert not g.wants_draft()
    assert offers == [4, 8, 12, 16, 20, 24, 25, 50, 75, 100], offers
    dealt = set()
    for seed in range(1, 400):
        g = M.Game()
        g.prng = seed * 157 & 0xFFFF
        g.draft_deal()
        dealt.update(g.d_card)
    assert dealt == set(range(len(M.MODULES))), 'every module can come first'
    hands = {}                   # 41 of the 220 hands came up, one of them 11 % of the time (2026-12-26)
    for seed in range(1, 65536, 5):
        g = M.Game()
        g.prng = seed
        g.draft_deal()
        hand = tuple(sorted(g.d_card))
        hands[hand] = hands.get(hand, 0) + 1
    assert len(hands) == 220 and max(hands.values()) < 0.015 * sum(hands.values()), (len(hands), max(hands.values()))
    steps = [4 * loop + level // 25 for loop in range(3) for level in range(M.LEVELS)]
    assert steps == sorted(steps)
    late, again = (M.level_params(level, loop, M.NORMAL, 1) for level, loop in ((40, 0), (40, 1)))
    assert again[0] <= late[0] and again[2] <= late[2] and again[3] >= late[3], 'the next loop is no easier'
    g = M.Game()
    g.hurry = 1
    g.graze()
    assert g.grazes == g.score == 0, 'no mine of points under the saucer'
    events, shapes = set(), set()
    for seed in range(1, 2000, 7):
        g = M.Game(13)
        g.remix, g.prng = 1, seed * 31 & 0xFFFF
        g.setup_level()
        events.add(g.event)
        shapes.add((tuple(g.f_mask), tuple(g.row_sh), g.route))
        assert g.dive_gap >= 8 and g.fire_gap >= 5 and g.max_divers <= 7
    assert events == set(range(5)) and len(shapes) >= 20, (events, len(shapes))
    print(f'PASS rules: {M.MODS_ALL + 1} pools, drafts after levels {offers}, '
          f'all 4 events and {len(shapes)} squadrons for level 14')


def oracle(disk, L, name, start, mods, count=2500, every=5, seed=1, remix=1, dry=False):
    """Random moves, fire held (latched), armour and lives given back. dry:
    the model alone (to look for a seed)."""
    rng = random.Random(seed)
    names = {n: len(v) for n, v in M.Game().state().items() if n != 'prng'}
    blk = Block(L, names)
    steps = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', start), L.until('game_tick', 3000)]
    g = M.Game(start)
    want, move, seen = [], 0, set()
    for k in range(count):
        if rng.random() < 0.15:
            move = rng.choice((-2, -1, 0, 1, 2))
        pokes = [('noshop', 1), ('trigger', 1), ('remix', remix), ('weapon', seed % 3), ('s_level', 3),
                 ('mods', mods & 255), ('mods+1', mods >> 8)] if k == 0 else []
        if g.lives < 3:
            pokes.append(('lives', 3))
        for n, v in pokes:
            if n.startswith('mods'):
                g.mods = mods
            else:
                setattr(g, n, v)
        steps += [L.until('logic_step', 10), L.poke('move_dir', move & 0xFF), L.poke('fire_req', 0), L.poke('fire_held', 0)]
        steps += [L.poke('mods', v, 1) if n == 'mods+1' else L.poke(n, v) for n, v in pokes]
        steps.append(L.until('logic_done', 10))
        g.step(move, False, False)
        close(g)
        seen.add(g.event)
        if k % every == every - 1:
            steps += [*blk.peeks(), L.peek('prng_lo', 2)]
            want.append((k, g.state()))
    if dry:
        return g, seen
    r = a2test.run(disk, steps, iie=True, timeout=1500)
    for j, (k, state) in enumerate(want):
        got = blk.read(r, j)
        got['prng'] = r.mem(L['prng_lo'], 2, j)
        for n, v in state.items():
            assert got[n] == v, f'{name}: step {k + 1} {n}: 6502 {got[n].hex()} model {v.hex()}'
    print(f'PASS build oracle, {name}: {count} steps == model (level {start + 1} to {g.level + 1}, '
          f'score {g.score}, {g.grazes} grazes, {g.novas} NOVA, events {sorted(seen)})')
    return g, seen


def open_draft(L, credits=0, pokes=()):
    """Level 4 cleared, the draft open."""
    hi, lo = divmod(credits, 100)
    return [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', 3), L.until('game_tick', 3000),
            L.poke('credits', int(str(lo), 16)), L.poke('credits', int(str(hi), 16), 1), *pokes,
            L.poke('entry_w', M.ROWS), *[L.poke('a_state', 0, i) for i in range(M.NALIENS)],
            L.until('dr_loop', 3000)]


def draft_scene(disk, L, name, inputs, credits=0, mods=0, joystick=False):
    look = [L.peek('d_card', 3), L.peek('mods', 2), L.peek('credits', 2), L.peek('prng_lo', 2), L.peek('level')]
    pokes = [L.poke('mods', mods & 255), L.poke('mods', mods >> 8, 1), L.poke('joy_mode', int(joystick))]
    steps = [*open_draft(L, credits, pokes), 'wait:10', *look]   # (keys held from the fight: ignored first)
    for inp in inputs:
        if isinstance(inp, tuple):
            steps += [f'joy:0,{inp[1]}', 'wait:3', 'joy:0,0', 'wait:12'] if inp[0] == 'joy' \
                else ['btn:0,1', 'wait:3', 'btn:0,0', 'wait:4']
        else:
            steps += a2test.keys([inp], 6)
    cash = credits + 150 * ('\\e' in inputs) - 100 * sum(k in ('r', 'R') for k in inputs) * (credits >= 100)
    if cash >= M.SHOP_MIN:               # the shop follows: left at once
        steps += [L.until('sh_loop', 600), 'wait:20', 'key:\\e']
    steps += ['wait:60', L.until('game_tick', 600), *look]
    r = a2test.run(disk, steps, iie=True, timeout=600)

    def state(k):
        return (list(r.mem(L['d_card'], 3, k)), int.from_bytes(r.mem(L['mods'], 2, k), 'little'),
                int(r.mem(L['credits'], 2, k)[::-1].hex()), int.from_bytes(r.mem(L['prng_lo'], 2, k), 'little'),
                r.mem(L['level'], 1, k)[0])
    cards, have, cash, prng, level = state(0)
    assert level == 3 and have == mods
    g = M.Game(3)
    g.d_card, g.mods, g.credits, g.prng = cards, have, cash, prng
    cur = 0
    for inp in inputs:
        key = inp[1] if isinstance(inp, tuple) and inp[0] == 'joy' else inp
        if key in ('\\<', -1):
            cur = (cur - 1) % 3
        elif key in ('\\>', 1):
            cur = (cur + 1) % 3
        elif key in ('R', 'r'):
            cur = 0 if g.draft_reroll() else cur
        elif key == '\\e':
            g.draft_scrap()
            break
        else:
            card = cur if key in ('\\r', ('btn',)) else int(key) - 1
            if g.d_card[card] == 0xFF:   # (no card there: refused)
                continue
            g.draft_take(card)
            break
    cards, have, cash, _, level = state(1)
    assert (cards, have, cash, level) == (g.d_card, g.mods, g.credits, 4), (name, state(1), g.d_card, g.mods, g.credits)
    got = [n for n, b in MOD.items() if (have & ~mods) & b]
    print(f'PASS draft, {name}: {", ".join(got) or "nothing"} taken, credits {credits} -> {cash}, level 5 next == model')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--disk', type=Path, default=ROOT.parent / 'dist/WARGALAGAII.po')
    ap.add_argument('--labels', type=Path, default=GAME / 'build/game.lbl')
    a = ap.parse_args()
    rules()
    if not a2test.have_a2shot('builds'):
        return
    L = a2test.labels(a.labels, strip=True)
    events = set()
    for name, start, mods, seed in (
            ('no module, remixed', 8, 0, 1),
            ('PIERCE SHRAPNEL', 9, MOD['PIERCE'] | MOD['SHRAPNEL'], 2),
            ('SHRAPNEL, big aliens', 14, MOD['SHRAPNEL'] | MOD['LUCKY'], 5),
            ('MAGNET LUCKY MIDAS', 12, MOD['MAGNET'] | MOD['LUCKY'] | MOD['MIDAS'], 3),
            ('OVERCLOCK CRYO REPAIR', 16, MOD['OVERCLOCK'] | MOD['CRYO'] | MOD['REPAIR'], 4),
            ('NOVA build', 28, MOD['AFTERBURN'] | MOD['PRIMER'] | MOD['TEMPO'] | MOD['GRAZER'], 6),
            ('GRAZER against RAY', 24, MOD['GRAZER'] | MOD['PRIMER'], 7),
            ('RUSH, all twelve', 25, M.MODS_ALL, 21), ('BLITZ and GOLD, no module', 16, 0, 2),
            ('all twelve', 40, M.MODS_ALL, 8)):
        events |= oracle(a.disk, L, name, start, mods, seed=seed)[1]
    assert events == set(range(5)), events
    draft_scene(a.disk, L, 'first card', ['1'])
    draft_scene(a.disk, L, 'third card, by key', ['3'])
    draft_scene(a.disk, L, 'arrows', ['\\>', '\\>', '\\<', '\\r'])
    draft_scene(a.disk, L, 'dealt again', ['r', '\\<', '\\r'], credits=250)
    draft_scene(a.disk, L, 'too poor to deal again', ['R', '2'], credits=90)
    draft_scene(a.disk, L, 'none', ['\\e'])
    draft_scene(a.disk, L, 'last module left', ['2', '1'], mods=M.MODS_ALL ^ MOD['TEMPO'])
    draft_scene(a.disk, L, 'stick', [('joy', 1), ('btn',)], joystick=True)


if __name__ == '__main__':
    main()
