#!/usr/bin/env python3
"""WARGALAGA II fast tier: volume, boot, cadence, oracle, input, exits.

The //e parts run on a2shot (enhanced //e, 128 KB, NTSC and PAL); an
NMOS Apple II+ must get the refusal message. The logic is compared with
tools/model.py at every step: inputs are poked at logic_step's entry and
the state is read at logic_done.
"""
import argparse
from pathlib import Path
import random
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / 'wargalagaii'
sys.path.insert(0, str(ROOT.parent / 'dev/tools'))
sys.path.insert(0, str(GAME / 'tools'))
import a2test
from block import Block
from boot import boot, launch
import hud as hud_py
import model
import sound
import sprites

SYS_NAMES = ('WG2.SYSTEM', 'WG2.SYS')
# The level record's fields (tools/bonus.py -> src/bonus.inc)
LV = {k: int(v) for k, v in re.findall(r'^(LV_\w+) = (\d+)$', (GAME / 'src/bonus.inc').read_text(), re.M)}
HUD_N = len(hud_py.layout()[0])


def skip_bonuses(L):
    """After a game, the title's GAME BONUSES panel (lot 10): a key, the menu."""
    return [L.until('fb_wait', 600), 'wait:30', 'key: ', L.until('fr_loop', 300)]   # (keys up first)


def model_invariants(games=30, steps=3000):
    """What logic hands the drawing stays drawable (render.s has rows 0..191,
    columns 0..39), and gauges stay in range, over random games of the model
    (the 6502 equals it). Bug hunt 2026-10-23: an object poked at row 188
    is drawn into the zero page; the rules can't produce one (drop guards
    it anyway), this keeps it so."""
    import random as rnd
    M = model
    dropped = set()
    for seed in range(games):
        g, rng = M.Game(), rnd.Random(seed)
        drop = g.drop

        def spy(i, g=g, drop=drop):
            before = list(g.obj_y)
            drop(i)
            dropped.update(g.obj_kind[k] for k in range(M.N_OBJ) if g.obj_y[k] and not before[k])
        g.drop = spy
        for k in range(steps):
            g.step(rng.choice((-1, 0, 1)), rng.random() < 0.5, rng.random() < 0.5)
            where = f'game {seed} step {k + 1}'
            assert 0 <= g.ship_c <= M.SHIP_MAX, where
            for y, c in zip(g.shot_y, g.shot_c):
                assert not y or (M.FIELD_TOP <= y <= 192 - M.SHOT_H and c < M.FIELD_CELLS), (where, y, c)
            assert all(not y or M.FIELD_TOP <= y <= 192 - M.BOMB_H for y in g.e_y), (where, g.e_y)
            assert all(c < M.FIELD_CELLS for y, c in zip(g.e_y, g.e_c) if y), (where, g.e_c)
            for y, kk, kind in zip(g.obj_y, g.obj_k, g.obj_kind):
                assert not y or (M.FIELD_TOP <= y <= 192 - M.OBJ_H and kk <= 19
                                 and kind < len(M.KINDS)), (where, y, kk, kind)
            assert all(x <= M.ALIEN_MAX for x in g.a_x), where
            assert 0 <= g.lives <= 4 and 0 <= g.armour <= 2, where
            assert 1 <= g.s_level <= M.S_MAX and M.B_MIN <= g.shot_limit <= M.B_MAX, where
            assert M.T_MIN <= g.t_level <= M.T_MAX and g.mult in (1, 2, 5), where
            assert g.credits <= 9999 and g.weapon in (0, 1, 2), where
            assert 0 <= g.chain <= M.NOVA_KILLS and bool(g.chain) == bool(g.nova_t), where
            assert g.nova_t <= (M.NOVA_TIME if g.chain == M.NOVA_KILLS else M.NOVA_WINDOW), where
            assert max(g.autofire_t, g.mult_t, g.shield_t, g.freeze_t) <= M.duration(M.T_MAX), where
    # Bug hunt 2026-10-23: the kind came from the low byte of a second draw,
    # the first one shifted: only coins and S ever dropped. drop() itself,
    # called on and on: every kind but the rarest few comes out.
    g = M.Game()
    g.a_y[0], g.a_x[0] = 100, 60
    kinds = set()
    for _ in range(20000):
        g.obj_y = [0] * M.N_OBJ
        g.drop(0)
        kinds.update(g.obj_kind[k] for k in range(M.N_OBJ) if g.obj_y[k])
    assert len(kinds) >= 28, sorted(M.KINDS[k] for k in kinds)   # the bug: 5
    # Bug hunt 6: the boss's life and 200 coin fell half-way, then the level
    # ended (40 steps after the boss) and wiped them. They stay collectible
    # during the teleport, even after its normal countdown runs out.
    g = M.Game(24)
    for k in range(2000):
        if k == 300:                     # shot down
            g.boss_hp = 0
            g.boss_down()
        under = [7 * g.obj_k[i] for i in range(M.N_OBJ) if g.obj_y[i]]
        if under:
            g.ship_c = min(under[0], M.SHIP_MAX)
        g.invul_t = 50
        g.step(0, False, False)
        if g.draft:                      # (a boss gives a module: test_builds)
            g.draft_exit()
        if g.level != 24:
            break
    assert g.level == 25 and g.credits >= 200, ('the boss coin', g.credits)
    assert g.lives == M.LIVES + 1, ('the boss life', g.lives)
    print(f'PASS model invariants: {games} random games x {steps} steps, everything drawable, '
          f'gauges in range; drop() gives {len(kinds)} of {len(M.KINDS)} kinds; the boss life caught')


def volume(disk, build):
    import importlib.util
    spec = importlib.util.spec_from_file_location('prodos_read', ROOT.parent / 'dev/tools/prodos/read_volume.py')
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    image = reader.Image(disk.read_bytes())       # header() and the boot blocks
    assert image.header()['name'] == 'WARGALAGAII'
    assert image.header()['blocks'] == 280 and len(image.d) == 143360
    files = a2test.prodos_files(disk)
    assert set(files) == {'PRODOS', *SYS_NAMES, 'WG2.AUX', 'HIGHSCORES'}, sorted(files)
    assert all(files[n][0] == (0x06 if n in ('WG2.AUX', 'HIGHSCORES') else 0xFF) for n in files)
    assert files['WG2.AUX'][2] == (build / 'WG2.AUX').read_bytes()
    assert files['HIGHSCORES'][2] == (build / 'HIGHSCORES').read_bytes()
    assert files['PRODOS'][2] == (ROOT.parent / 'dev/tools/prodos/PRODOS').read_bytes()
    for name in SYS_NAMES:
        assert files[name][2] == (build / name).read_bytes(), name
    assert image.d[:1024] == (ROOT.parent / 'dev/tools/prodos/boot.bin').read_bytes()
    print('PASS bootable ProDOS volume /WARGALAGAII, WG2.SYSTEM + WG2.SYS + WG2.AUX + HIGHSCORES round trip')


def text(result, occurrence=0):
    """Text page 1 as ASCII (rows in memory order, bit 7 stripped)."""
    return bytes(b & 0x7F for b in result.mem(0x400, 0x400, occurrence)).decode('latin-1')


def word(data):
    return data[0] | data[1] << 8


def cadence(disk, L, pal):
    """Game speed = refreshes / 2 from the start (entry waves included:
    a late frame there must not slow the game), and no late frame once the
    formation is seated (from refresh 1200)."""
    names = ('frame_count', 'step_count', 'late_count')
    peeks = [L.peek(n, 2) for n in names]
    # (9 lives: nobody plays, and GAME OVER would go to the title, lot 9)
    r = a2test.run(disk, [*boot(L), L.poke('lives', 9), *peeks, 'wait:1200', *peeks,
                          'wait:2000', *peeks], iie=True, pal=pal)
    at = [[word(r.mem(L[n], 2, k)) for n in names] for k in range(3)]
    frames, steps, late = (at[2][i] - at[0][i] for i in range(3))
    assert abs(steps - 3200 // 2) <= 1, (steps, 'game speed')
    steady = [at[2][i] - at[1][i] for i in range(3)]
    assert steady[2] == 0, f'{steady[2]} late frames with the formation seated'
    assert abs(steady[0] - 1000) <= 1, steady
    print(f'PASS {"PAL" if pal else "NTSC"} cadence: {steps} logic steps in 3200 refreshes '
          f'({late} late frames during the entry waves); seated: {steady[0]} frames in 2000, none late')


def bench(disk, L, frames=300):
    """TODO.md lot 2 scene: 40 seated aliens, divers, 10 shots fired
    continuously (passing through: nohit), bombs falling: no late frame."""
    fire = [L.until('logic_step', 10), L.poke('fire_req', 0x80), L.until('logic_done', 10)]
    # Keep the original 40-alien / six-diver load, independent of the
    # gentler opening and later-level tuning.
    steps = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', 16),
             L.until('game_tick', 3000),
             *[L.poke(n, v) for n, v in (('dive_gap', 20), ('dive_t', 20),
                                        ('max_divers', 6), ('fire_gap', 12),
                                        ('fire_t', 12), ('bomb_dy', 4))],
             *[L.poke(n, v, k) for k in range(4) for n, v in
               (('entry_lo', L['entry'] & 255), ('entry_hi', L['entry'] >> 8))],
             L.poke('shot_limit', 10), L.poke('nohit', 1),
             # (lot 10b: the full grid, not level 17's shape)
             *[L.poke('lv_rec', 0xFF, LV['LV_MASK'] + r) for r in range(model.ROWS)],
             L.poke('lv_rec', model.ROWS, LV['LV_ROWS']),
             L.poke('armour', 99), L.poke('invul_t', 250), 'wait:500', L.poke('invul_t', 250),
             'wait:500', L.poke('invul_t', 250), 'wait:200']
    steps += [L.peek('late_count', 2), L.peek('frame_count', 2)]
    for k in range(frames):              # (kept invulnerable: a diver kills anyway)
        steps += fire + ([L.poke('invul_t', 250)] if k % 100 == 0 else [])
    steps += [L.peek('late_count', 2), L.peek('frame_count', 2), L.peek('shot_y', 10),
              L.peek('a_state', model.NALIENS)]
    r = a2test.run(disk, steps, iie=True, timeout=600)
    late = word(r.mem(L['late_count'], 2, 1)) - word(r.mem(L['late_count'], 2, 0))
    count = word(r.mem(L['frame_count'], 2, 1)) - word(r.mem(L['frame_count'], 2, 0))
    shots = sum(map(bool, r.mem(L['shot_y'], 10)))
    states = r.mem(L['a_state'], model.NALIENS)
    assert shots >= 9 and states.count(model.FORM) >= 34, (shots, states.hex())
    assert late == 0, f'{late} late frames out of {count}'
    print(f'PASS bench: {count} frames with {shots} shots, {model.NALIENS - states.count(model.FORM)} '
          'aliens off their seats, none late')
    # One small alien: draw (STA, seated), EOR (flying, both ways), erase.
    costs = []
    for name in ('alien_sta', 'alien_eor', 'alien_clr'):
        r = a2test.run(disk, [L.until('main', 3000), L.poke('front_skip', 1),
                              L.poke('start_level', 16), L.until('game_tick', 3000),
                              *[s for _ in range(6) for s in (L.poke('invul_t', 250), 'wait:200')],
                              L.until(name, 60), L.until(name + '_done', 1)], iie=True)
        costs.append(r.cycles[-1] - r.cycles[-2])
    print(f'PASS 14x8 alien: STA {costs[0]}, EOR {costs[1]}, zeros {costs[2]} cycles')
    assert costs[0] <= 650 and costs[2] <= 400, costs


def vbl_edges(disk, L):
    """The //e clock counts each refresh: timing_scan must run at least once
    in every vertical blank (~4 550 cycles), drawing included. A missed
    edge slows the game and shows a frame late unnoticed (bug hunt
    2026-10-23: aliens_pass and the column clears ran ~6 000 cycles
    without a scan). Every vbl_count increment comes <= 1.5 refresh after
    the previous one, during the entry waves and the 10-shot bench, and
    through level changes with the card (bug hunt 5: the new pack's tables
    came from aux in one AUXMOVE under SEI, ~50 000 cycles without a scan
    or the music; now 64 bytes at a time)."""
    vc = L['_a2_vbl_count']
    fire = [L.until('logic_step', 10), L.poke('fire_req', 0x80), L.until('logic_done', 10)]
    scenes = (('entry waves', ['wait:1', f'storewatch:{vc:04X}:{vc:04X}', 'wait:1500']),
              ('bench', [L.poke('shot_limit', 10), L.poke('nohit', 1), L.poke('armour', 99),
                         'wait:1100', f'storewatch:{vc:04X}:{vc:04X}'] + fire * 600),
              ('level changes, Mockingboard', 'levels'))
    cheat = [L.poke('invul_t', 60), L.poke('fire_held', 0x80), L.poke('autofire_t', 255), 'wait:40']
    for name, steps in scenes:
        start = [*boot(L)]
        if steps == 'levels':            # level 4 -> 5: a new pack
            start = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', 3), L.until('game_tick', 3000),
                     L.poke('weapon', 2), L.poke('shot_limit', 10), L.poke('noshop', 1)]
            steps = [f'storewatch:{vc:04X}:{vc:04X}'] + cheat * 120 + [L.peek('level')]
        r = a2test.run(disk, start + steps, iie=True, timeout=900, mockingboard=name.endswith('board'))
        if name.endswith('board'):
            assert r.mem(L['level'], 1)[0] >= 4, ('a new pack', r.mem(L['level'], 1))
        stamps = [int(c) for c in re.findall(r'^store \w+ \w+ .* cycles=(\d+)', r.out, re.M)]
        gaps = [b - a for a, b in zip(stamps, stamps[1:])]
        assert len(stamps) > 500 and max(gaps) < 17030 * 3 // 2, (name, len(stamps), max(gaps))
        print(f'PASS VBL edges, {name}: {len(stamps)} counted, none missed '
              f'(longest interval {max(gaps)} cycles)')


def oracle(disk, L, count=2000, every=1, seed=1983, armour=0):
    """Poke random inputs at each logic step; compare the state with the
    model at logic_done (every `every` steps, always the last). armour is
    poked into both at the first step."""
    rng = random.Random(seed)
    game = model.Game()
    game.armour = armour
    names = [n for n in game.state() if n != 'prng']
    blk = Block(L, {n: len(v) for n, v in game.state().items() if n != 'prng'})
    steps, inputs, checked = [*boot(L), L.until('logic_step', 10),
                              L.poke('armour', armour)], [], []
    move = 0
    for k in range(count):
        if rng.random() < 0.15:
            move = rng.choice((-1, 0, 1))
        fire = rng.random() < 0.3
        held = rng.random() < 0.5
        inputs.append((move, fire, held))
        steps += [L.until('logic_step', 10), L.poke('move_dir', move & 0xFF),
                  L.poke('fire_req', 0x80 if fire else 0), L.poke('fire_held', 0x80 if held else 0),
                  L.poke('over_wait', 0), L.until('logic_done', 10)]   # (GAME OVER stays: no title)
        if k % every == every - 1 or k == count - 1:
            steps += [*blk.peeks(), L.peek('prng_lo', 2)]
            checked.append(k)
    r = a2test.run(disk, steps, iie=True, timeout=900)
    seen = 0
    deaths = []
    for k, (move, fire, held) in enumerate(inputs):
        lives = game.lives
        game.step(move, fire, held)
        if game.lives != lives:
            deaths.append(k + 1)
        if k not in checked:
            continue
        got = blk.read(r, seen)
        state = game.state()
        for name in names:
            want = state[name]
            have = got[name]
            assert have == want, f'step {k + 1} {name}: 6502 {have.hex()} model {want.hex()}'
        assert r.mem(L['prng_lo'], 2, seen) == state['prng'], f'step {k + 1} prng'
        seen += 1
    assert game.score and (game.level or game.a_state.count(model.DEAD) > 10)
    print(f'PASS logic oracle, seed {seed}, armour {armour}: {count} steps == tools/model.py '
          f'(score {game.score}, ship lost at steps {deaths}'
          f'{", GAME OVER" if game.game_over else ""})')
    return game, deaths


def game_over(disk, L):
    """Nobody plays: the model's game ends at a known step; the 6502 shows
    GAME OVER and 0 lives in the HUD of both pages, goes to the title after
    OVER_END frames (lot 9), where SPACE starts anew."""
    g = model.Game()
    elapsed = 0
    while not g.game_over:
        g.step()
        elapsed += 1
    # Wait for the actual end of this difficulty curve, then the title.
    wait_end = f'wait:{2 * elapsed + 600}'
    # Check both HUD pages and the restart state in the same long run.
    r = a2test.run(disk, [*boot(L), L.peek('ram_unit'), L.peek('zp_save', 80), 'peek:0:256', wait_end,
                          L.peek('game_over'), L.peek('lives'), L.peek('msg_drawn', 2),
                          L.peek('hud_seen', 2 * HUD_N), L.peek('over_wait'), *skip_bonuses(L), 'key: ', *launch(L), 'wait:30',
                          L.peek('game_over'), L.peek('lives'), L.peek('score', 4),
                          L.peek('msg_drawn', 2), 'wait:30', L.peek('_a2_vbl_mode'),
                          L.peek('ram_unit'), L.peek('zp_save', 80)], iie=True, timeout=900)
    assert r.mem(L['game_over'], 1, 0) == b'\x01' and r.mem(L['lives'], 1, 0) == b'\x00'
    assert r.mem(L['msg_drawn'], 2, 0) == b'\x01\x01', 'GAME OVER on both pages'
    assert r.mem(L['over_wait'], 1)[0] == 240, 'the title after OVER_END frames'
    hud = r.mem(L['hud_seen'], 2 * HUD_N)
    lives = hud_py.layout()[2]['lives']           # (lot 10: ships in the left wall)
    for page in (hud[:HUD_N], hud[HUD_N:]):
        assert page[:6] == b'000000' and page[lives:lives + 4] == b'    ', page
    assert r.mem(L['game_over'], 1, 1) == b'\x00' and r.mem(L['lives'], 1, 1) == b'\x03'
    assert r.mem(L['score'], 4, 0) == bytes(4) and r.mem(L['msg_drawn'], 2, 1) == b'\0\0'
    # render_init/game_init once cleared whole pages past their variables:
    # the clock (//e fell back to delays after a restart), /RAM's unit and
    # crt0's saved zero page (bug hunt 2026-10-23).
    saved, live = r.mem(L['zp_save'], 80, 0), r.mem(0, 256)
    keep = range(0x20, 0x3A)        # text window, hooks ($3A-$4F: MLI and AUXMOVE scratch)
    assert [saved[a] for a in keep] == [live[a] for a in keep] and sum(map(bool, saved)) > 20, \
        'crt0 zero page kept'
    assert r.mem(L['ram_unit'], 1, 0)[0] & 0xF0 == 0xB0, '/RAM unit kept for the release'
    assert r.mem(L['_a2_vbl_mode'], 1)[0] == 1 and r.mem(L['ram_unit'], 1, 1) == r.mem(L['ram_unit'], 1, 0)
    assert r.mem(L['zp_save'], 80, 1) == saved, 'restart keeps crt0 state'
    print('PASS no player: 3 lives lost, GAME OVER and 0 lives on both pages, the title, SPACE: new game '
          '(clock, /RAM unit and saved zero page intact)')


def level_oracle(disk, L, start, count=3000, every=5, seed=5, cheats=(), later=None, mode=model.NORMAL):
    """Lot 6: from level `start` (poked before game_init), a strong cheating
    player (kept invulnerable, triple shot, 10 shots, autofire) goes through
    level ends, teleports and the next levels; state == model at every
    `every` steps. Returns the model and the levels it saw."""
    rng = random.Random(seed)
    game = model.Game(start, mode)
    names = [n for n in game.state() if n != 'prng']
    blk = Block(L, {n: len(v) for n, v in game.state().items() if n != 'prng'})
    cheats0 = [('weapon', 2), ('shot_limit', 10), ('s_level', 5), ('noshop', 1), *cheats]
    steps = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', start), L.poke('mode', mode),
             L.until('game_tick', 3000)]
    plan, seen = [], []
    move = 0
    for k in range(count):
        if rng.random() < 0.2:
            move = rng.choice((-1, 0, 1))
        pokes = list(cheats0) if k == 0 else []
        pokes += (later or {}).get(k, [])
        plan.append((move, pokes))
        steps += [L.until('logic_step', 10), L.poke('move_dir', move & 0xFF), L.poke('fire_req', 0x80),
                  L.poke('fire_held', 0x80)] + [L.poke(n, v >> 8 * b, b) for n, v in pokes
                                                for b in range(1 + (v > 255))]
        steps.append(f'invul:{k}')       # placeholder, filled below
        steps += [L.until('logic_done', 10)]
        if k % every == every - 1 or k == count - 1:
            steps += [*blk.peeks(), L.peek('prng_lo', 2)]
    # invulnerability: decided by the model's state before each step
    sim = model.Game(start, mode)
    out, k = [], 0
    for st in steps:
        if st.startswith('invul:'):
            move, pokes = plan[k]
            for n, v in pokes:
                setattr(sim, n, v)
            if sim.invul_t < 5:
                out.append(L.poke('invul_t', 60))
                plan[k] = (move, pokes + [('invul_t', 60)])
            sim.step(move, True, True)
            if sim.station:              # noshop: closed at once (lot 8)
                sim.station_exit()
            if sim.draft:
                sim.draft_exit()
            if sim.shop:                 # noshop: closed at once
                sim.shop_exit()
            k += 1
        else:
            out.append(st)
    r = a2test.run(disk, out, iie=True, timeout=1200)
    seen_k = hurried = 0
    states = set()
    for k, (move, pokes) in enumerate(plan):
        for n, v in pokes:
            setattr(game, n, v)
        game.step(move, True, True)
        if game.station:
            game.station_exit()
        if game.draft:
            game.draft_exit()
        if game.shop:
            game.shop_exit()
        states.update(game.a_state)
        hurried += game.hurry
        if not seen or seen[-1] != (game.level, game.loop):
            seen.append((game.level, game.loop))
        if k % every == every - 1 or k == count - 1:
            got = blk.read(r, seen_k)
            for name, want in game.state().items():
                if name == 'prng':
                    assert r.mem(L['prng_lo'], 2, seen_k) == want, f'level {start}: step {k + 1} prng'
                    continue
                have = got[name]
                assert have == want, f'level {start}: step {k + 1} {name}: 6502 {have.hex()} model {want.hex()}'
            seen_k += 1
    game.states_seen = states
    game.hurried = hurried
    return game, seen


def bonus_effects(disk, L):
    """Lot 5: every object kind falls onto the ship (poked into slot 0 of the
    6502 and of the model at the same step), gauges pushed to their maximum,
    EXTRA completed twice; fire pressed and held (weapons, autofire). The
    state is compared at every step; every kind must have been taken."""
    names = list(model.KINDS)
    # (lot 11: the Meteor Storm icon ends the level at once: last)
    seq = [n for n in names if n != 'meteor'] + ['s'] * 5 + ['b'] * 6 + ['t'] * 7 + ['armour'] * 3 \
        + ['life'] * 2 + ['e', 'x', 'lt', 'r', 'a'] * 2 + ['a'] + ['skull'] * 7 \
        + ['w3', 'auto', 'w2', 'x5', 'freeze', 'w1', 'meteor']
    game = model.Game()
    taken, named = {}, set()
    take = game.take
    game.take = lambda kind: (taken.__setitem__(kind, taken.get(kind, 0) + 1), take(kind),
                              named.add(game.pick_msg))
    state = game.state()
    names_cmp = [n for n in state if n != 'prng']
    blk = Block(L, {n: len(v) for n, v in state.items() if n != 'prng'})
    steps, plan, gap = [*boot(L)], [], 12
    for k in range(len(seq) * gap + 40):
        pokes = []
        if k % gap == 0 and k // gap < len(seq):
            kind = model.K[seq[k // gap]]
            pokes = [('obj_y', model.SHIP_Y - 10), ('obj_k', (model.SHIP_MAX // 2 + 3) // 7),
                     ('obj_kind', kind), ('invul_t', 200)]
        fire, held = k % 5 == 0, k % 3 != 0
        plan.append((pokes, fire, held))
        steps += [L.until('logic_step', 10), L.poke('move_dir', 0), L.poke('fire_req', 0x80 if fire else 0),
                  L.poke('fire_held', 0x80 if held else 0)]
        steps += [L.poke(name, value) for name, value in pokes]
        steps += [L.until('logic_done', 10), *blk.peeks(), L.peek('prng_lo', 2)]
    r = a2test.run(disk, steps, iie=True, timeout=900)
    peak = [0, 0, 0, 0]
    for k, (pokes, fire, held) in enumerate(plan):
        for name, value in pokes:
            if name in ('obj_y', 'obj_k', 'obj_kind'):
                getattr(game, name)[0] = value
            else:
                setattr(game, name, value)
        game.step(0, fire, held)
        peak = [max(a, b) for a, b in zip(peak, (game.s_level, game.shot_limit, game.t_level,
                                                 game.score > 0 and game.mult))]
        got = blk.read(r, k)
        for name, want in game.state().items():
            if name == 'prng':
                assert r.mem(L['prng_lo'], 2, k) == want, f'step {k + 1} prng'
                continue
            have = got[name]
            assert have == want, f'step {k + 1} {name}: 6502 {have.hex()} model {want.hex()}'
    missing = [n for n in names if n not in taken]
    assert not missing, ('kinds never taken', missing)
    unnamed = set(range(len(model.PICK_TEXT))) - named - {model.K['skull']}   # (a skull: its malus)
    unnamed -= set(range(model.PM_MEGA, model.PM_CLEAN))  # storm prizes: test_subgames
    unnamed -= {model.PM_CLEAN, model.PM_CLEAN5}          # level rewards: clean_clear, test_builds
    assert not unnamed, ('pickup texts never shown', [model.PICK_TEXT[m] for m in unnamed])
    assert peak[:3] == [model.S_MAX, model.B_MAX, model.T_MAX] and peak[3] == 5, peak
    print(f'PASS bonus effects: all {len(names)} kinds taken ({sum(taken.values())} pickups), gauges '
          f'to their maximum, EXTRA twice, skulls, weapons and autofire, every pickup named; {len(plan)} steps == model '
          f'(score {game.score}, credits {game.credits}, marks {game.marks:06b})')


def pickup_feedback(disk, L):
    """Both pages show the reward in the rail, then restore its artwork."""
    from hgr_tables import hgr_offset
    import fonts
    sfx = [n for n, _ in sound.SFX]
    pages = [0x2000, 0x4000]
    sample = [f'peek:{p:04X}:8192' for p in pages]
    for kind, sfx_name in (('shield', 'bonus'), ('markdark', 'malus')):
        r = a2test.run(disk, [*boot(L), *sample, L.until('logic_step', 10),
                              L.poke('obj_y', model.SHIP_Y - 10), L.poke('obj_k', (model.SHIP_MAX // 2 + 3) // 7),
                              L.poke('obj_kind', model.K[kind]), L.poke('invul_t', 200), 'wait:8',
                              L.peek('msg_text', 12), L.peek('sfx_rank'), L.peek('pick_t'), *sample,
                              f'wait:{2 * model.PICK_T + 8}', L.peek('pick_t'), *sample], iie=True)
        assert r.mem(L['msg_text'], 12).strip(b' \0') == b''
        assert r.mem(L['sfx_rank'], 1)[0] == sfx.index(sfx_name), (kind, r.mem(L['sfx_rank'], 1))
        assert r.mem(L['pick_t'], 1)[0] and not r.mem(L['pick_t'], 1, 1)[0]
        for p in pages:
            before, active, after = [r.mem(p, 8192, k) for k in range(3)]
            for k, ch in enumerate(model.RAIL_TEXT[model.K[kind]]):
                for i, v in enumerate(fonts.glyph(ord(ch))):
                    off = hgr_offset(160 + (k // 4) * 8 + i) + 36 + k % 4
                    assert active[off] == v and after[off] == before[off], (kind, p, k, i)
    print('PASS right rail: shield and dark mark, effects and restoration on both pages')


def bomb_crossings(disk, L):
    """Shoot through two overlapping bombs, then clear each layer separately."""
    from hgr_tables import hgr_offset
    sample = ['wait:8', 'peek:2000:8192', 'peek:4000:8192']
    steps = [*boot(L), L.poke('paused', 1), *sample]
    for k in range(7):
        steps += [L.poke('shot_y', 110, k), L.poke('shot_c', 28 + 7*k + k, k)]
    steps += sample
    for shift in range(7):
        cell = 28 + 8*shift
        for i in range(2):
            steps += [L.poke('e_c', cell, i), L.poke('e_y', 111+i, i)]
        steps += [*sample, L.poke('e_y', 0), L.poke('e_y', 0, 1), *sample]
    steps += [L.poke('shot_y', 0, k) for k in range(7)] + sample
    r = a2test.run(disk, steps, iie=True)
    for page in (0x2000, 0x4000):
        before, lasers = [r.mem(page, 8192, k) for k in (0, 1)]
        for shift in range(7):
            col = model.FIELD_COL + (28 + 8*shift)*2 // 7
            active, clear = [r.mem(page, 8192, k + shift*2) for k in (2, 3)]
            for i in range(2):
                for j, (bits,) in enumerate(sprites.bomb_rows(shift)):
                    off = hgr_offset(111+i+j) + col
                    assert active[off] & bits == bits, (page, shift, i, j)
            assert clear == lasers, (page, shift)
        assert r.mem(page, 8192, 16) == before
    print('PASS overlapping bombs on lasers: seven shifts and both pages restored')


def play(disk, L):
    r = a2test.run(disk, [*boot(L), L.peek('ship_c'), 'key:\\>', 'key:\\>', 'wait:4', L.peek('ship_c'),
                          'key:\\<', 'wait:4', L.peek('ship_c'),
                          'key: ', 'wait:2', L.peek('shot_y', model.MAX_SHOTS),
                          'btn:0,1', 'wait:4', 'btn:0,0', 'wait:2', L.peek('shot_y', model.MAX_SHOTS),
                          'key:\t', 'joy:1,0', 'wait:20', L.peek('ship_c'),
                          'joy:-1,0', 'wait:120', L.peek('ship_c'), 'joy:0,0', 'wait:10', L.peek('ship_c'),
                          'wait:10', L.peek('ship_c')], iie=True)
    ship = [r.mem(L['ship_c'], 1, k)[0] for k in range(6)]
    assert ship[1] > ship[0] and ship[2] < ship[1], ('arrow keys', ship[:3])
    shots = [r.mem(L['shot_y'], model.MAX_SHOTS, k) for k in range(2)]
    assert sum(map(bool, shots[0])) == 1, ('space fires', shots[0].hex())
    assert sum(map(bool, shots[1])) == 2, ('open apple fires', shots[1].hex())
    assert ship[3] > ship[2] + 10, ('joystick right', ship)
    assert ship[4] == 0, ('joystick left to the wall', ship)
    assert ship[5] == ship[4], ('centred stick holds', ship)
    print('PASS arrows move, SPACE and open apple fire, TAB -> joystick moves and stops')


def flight_controls(disk, L):
    """Run through the input reader, including both pause controls. Keep the
    field frozen from the first step, with space to see every volley."""
    M = model
    step = [L.until('logic_step', 10), L.until('logic_done', 10)]
    shots = L.peek('shot_y', M.MAX_SHOTS)
    sample = [L.peek('step_count', 2), L.peek('freeze_t', 2), L.peek('msg_text', 12), shots]
    steps = [*boot(L), L.poke('mode', M.EASY), L.poke('shot_limit', 10), L.poke('freeze_t', 240),
             'btn:0,1', *step * 11, *sample,
             'press:P', 'wait:12', 'btn:0,0', 'key: ', 'wait:50', *sample,
             'key:P', 'wait:6', L.until('game_tick', 10), *sample, 'btn:1,1', 'wait:50', *sample,
             'btn:1,0', 'wait:10', *sample, 'btn:1,1', 'wait:8', 'btn:1,0', *sample,
             'wait:60', L.peek('a_y', M.NALIENS), 'wait:40', L.peek('a_y', M.NALIENS)]
    r = a2test.run(disk, steps, iie=True)

    def values(name, size):
        return [r.mem(L[name], size, k) for k in range(6)]

    count = [int.from_bytes(b, 'little') for b in values('step_count', 2)]
    assert count[0] == count[1] < count[2] == count[3] == count[4] < count[5], count
    assert [b[0] + n for b, n in zip(values('freeze_t', 2), count)] == [240] * 6
    for k, msg in enumerate(values('msg_text', 12)):
        assert (msg == b'   PAUSED   ') == (k in (1, 3, 4)), (k, msg)
    ys = values('shot_y', M.MAX_SHOTS)
    assert ys[0] == ys[1] and ys[2] == ys[3] == ys[4]
    assert sorted(filter(None, ys[0])) == [M.SHOT_Y0 - age * M.SHOT_DY for age in (10, 4)]
    assert sum(map(bool, ys[2])) == 2, 'no shot queued by SPACE during pause'
    first = r.mem(L['a_y'], M.NALIENS)
    assert any(M.FIELD_TOP <= y < M.SHIP_Y for y in first) and first == r.mem(L['a_y'], M.NALIENS, 1)
    print('PASS EASY held fire, P and button 1 pause/resume, FREEZE admits then stops a wave')


def volleys(disk, L):
    """Test partial salvos directly, including holes beyond the B limit."""
    steps = boot(L)
    cases = []
    for gun in range(3):
        for ship in (0, model.SHIP_MAX):
            for free in ((), (2,), (4, 1), (4, 2, 0), (4, 3, 2, 1, 0)):
                # Slots 5..9 are empty but unavailable at B0.
                ys = [0 if i in free or i >= 5 else 80 + i for i in range(model.MAX_SHOTS)]
                steps += [L.poke('tmp2', 0), L.poke('weapon', gun), L.poke('ship_c', ship),
                          L.poke('shot_limit', 5), L.poke('fire_req', 128), L.poke('auto_cnt', model.EASY_GAP - 1)]
                for i, y in enumerate(ys):
                    steps += [L.poke('shot_y', y, i), L.poke('shot_c', 42, i), L.poke('shot_dx', 0, i)]
                steps += [f'call:{L["fire_weapon"]:04X}:2', L.peek('shot_y', 10), L.peek('shot_c', 10),
                          L.peek('shot_dx', 10), L.peek('fire_buf'), L.peek('auto_cnt')]
                cases.append((gun, ship, free, ys))
    r = a2test.run(disk, steps, iie=True)
    patterns = [(), ((3, 0),), ((1, 0), (5, 0)), ((3, 0), (1, 255), (5, 1))]
    for k, (gun, ship, free, ys) in enumerate(cases):
        cs, dxs = [42] * 10, [0] * 10
        game = model.Game()
        game.weapon, game.ship_c, game.shot_limit, game.auto_cnt = gun, ship, 5, model.EASY_GAP - 1
        game.shot_y, game.shot_c = ys.copy(), cs.copy()
        game.fire_weapon(fire=True, held=False)
        state = game.state()
        pattern = patterns[min(gun + 1, len(free))]
        for slot, (cell, dx) in zip(free, pattern):
            ys[slot], cs[slot], dxs[slot] = model.SHOT_Y0, ship + cell, dx
        for name, want in (('shot_y', ys), ('shot_c', cs), ('shot_dx', dxs),
                           ('fire_buf', [0 if free else model.FIRE_BUFFER]), ('auto_cnt', [0 if free else model.EASY_GAP])):
            assert state[name] == bytes(want), ('model', gun, ship, free, name)
            assert r.mem(L[name], len(want), k) == bytes(want), ('6502', gun, ship, free, name)
    print(f'PASS {len(cases)} volley cases: centred singles, parallel pairs, full fans and buffered taps')


def precision(disk, L):
    """At maximum speed: tap in either direction, then use both stick speeds."""
    steps = [*boot(L), 'wait:12', L.until('game_tick', 10), L.poke('s_level', model.S_MAX), L.peek('ship_c')]
    for key in 'ZXLJzx':
        steps += ['press:' + key, L.until('logic_done', 10), L.peek('ship_c'), L.until('game_tick', 10)]
    steps += ['key:\t', 'wait:14']
    for x in (0.62, 1, 0, -0.62, -1):
        steps += [f'joy:{x},0', 'wait:8', L.peek('move_dir')]
    # Start just inside a known blank, with two refreshes of simulated
    # lateness. A random render end can leave less than the 2,800 cycles
    # for a full throw. In that case retaining the old sample is correct.
    steps += [L.until('shown', 10), 'joy:1,0', L.poke('joy_x', 83), L.poke('flip_count', 0),
              L.poke('_a2_vbl_count', 2), L.peek('late_count'), 'regs:00:00:00',
              f'call:{L["timing_present"]:04X}:5', L.peek('joy_x'), L.peek('late_count')]
    r = a2test.run(disk, steps, iie=True)
    ship = [r.mem(L['ship_c'], 1, k)[0] for k in range(7)]
    assert [b - a for a, b in zip(ship, ship[1:])] == [-1, 1, 6, -6, -1, 1], ship
    dirs = [model.signed(r.mem(L['move_dir'], 1, k)[0]) for k in range(5)]
    assert dirs == [2, 1, 0, -2, -1], dirs
    assert r.mem(L['late_count'], 1, 1)[0] == r.mem(L['late_count'], 1)[0] + 1
    assert r.mem(L['joy_x'], 1)[0] > 150, 'late flip skipped the new stick position'
    print('PASS Z/X and partial stick move one cell at S5, full speed retained, stick read on late frame')


def hull(disk, L):
    """Sweep a bomb past every cell of the vulnerable part of the drawing."""
    M = model
    ship = sprites.SPRITES['ship'][1]
    steps = [*boot(L)]
    cases = []
    for x in range(len(ship[0])):
        for y in range(M.SHIP_Y - M.BOMB_H, 192 - M.BOMB_H + 1):
            want = 1 <= x <= 5 and any(ship[row][x] != '.' for row in range(2, len(ship))
                                       if y <= M.SHIP_Y + row < y + M.BOMB_H)
            g = M.Game()
            g.armour, g.e_c[0], g.e_y[0] = 1, g.ship_c + x, y
            steps += [L.poke('armour', 1), L.poke('e_c', g.e_c[0]), L.poke('e_y', y),
                      f'call:{L["ship_hits"]:04X}:5', L.peek('armour')]
            g.ship_hits()
            assert (g.armour == 0) == want, ('model', x, y, want)
            cases.append((x, y, want))
    r = a2test.run(disk, steps, iie=True)
    for k, (x, y, want) in enumerate(cases):
        assert (r.mem(L['armour'], 1, k)[0] == 0) == want, ('6502', x, y, want)
    print(f'PASS bomb hits match the drawn hull at {len(cases)} positions in both the model and the 6502')


def stick_off_centre(disk, L):
    """A stick resting off centre (0.6: ~132 counts, past the old fixed
    third at 124) is the centre: the ship stays; full right and left still
    move it (2026-10-30, the dead zone around the rest point)."""
    r = a2test.run(disk, ['joy:0.6,0', *boot(L), 'wait:20', L.peek('ship_c'), 'key:\t', 'wait:60',
                          L.peek('ship_c'), L.peek('joy_x'), 'joy:1,0', 'wait:20', L.peek('ship_c'),
                          'joy:-1,0', 'wait:40', L.peek('ship_c')], iie=True)
    ship = [r.mem(L['ship_c'], 1, k)[0] for k in range(4)]
    x = r.mem(L['joy_x'], 1, 0)[0]
    assert x > 124 and ship[1] == ship[0], ('rest off centre holds', x, ship)
    assert ship[2] > ship[1] + 5 and ship[3] < ship[2] - 5, ('full throws move', ship)
    print(f'PASS stick resting off centre ({x} counts) holds the ship, full throws move it')


def score_cap(disk, L):
    """The score stops at 99 999 999 (bug hunt 6: it wrapped to 0)."""
    steps = [*boot(L), L.poke('score', 0x90), L.poke('score', 0x99, 1),
             L.poke('score', 0x99, 2), L.poke('score', 0x99, 3), L.poke('shot_limit', 10), L.poke('weapon', 2)]
    for _ in range(60):
        steps += [L.poke('invul_t', 60), 'press: ', 'wait:20']
    steps += [L.peek('score', 4)]
    for _ in range(60):
        steps += [L.poke('invul_t', 60), 'press: ', 'wait:20']
    r = a2test.run(disk, steps + [L.peek('score', 4)], iie=True)
    assert r.mem(L['score'], 4, 0) == r.mem(L['score'], 4, 1) == b'\x99' * 4, \
        (r.mem(L['score'], 4, 0).hex(), r.mem(L['score'], 4, 1).hex())
    print('PASS score stops at 99999999 (from 99999990, still there 60 shots later)')


def joystick_delay(disk, L):
    """Without a video clock (delays: a //c whose interrupt stopped, no
    mouse firmware) the stick is read too (bug hunt 5: it stayed centred)."""
    r = a2test.run(disk, [*boot(L), L.poke('_a2_vbl_mode', 0), 'key:\t',
                          'joy:1,0', 'wait:60', L.peek('joy_x'), 'joy:-1,0', 'wait:60', L.peek('joy_x')],
                   iie=True)
    right, left = r.mem(L['joy_x'], 1, 0)[0], r.mem(L['joy_x'], 1, 1)[0]
    assert 150 < right < 180 and left < 10, (right, left)   # (17 cycles a count, as the others)
    print(f'PASS joystick with the delay clock: right {right}, left {left}')


def exits(disk, L):
    """ESC in a game: the title, ESC there: ProDOS (lot 9); Ctrl-RESET."""
    for how in ('key:\\e', 'reset'):
        quit = [how, L.until('front_main', 300), *skip_bonuses(L), 'wait:30', how] if how != 'reset' else [how]
        r = a2test.run(disk, [*boot(L), 'wait:30', *quit, 'wait:300',
                              'peek:C01A', 'peek:BF31:16', 'peek:400:1024'], iie=True)
        assert r.mem(0xC01A, 1)[0] & 0x80, 'text mode'
        devices = r.mem(0xBF31, 16)
        units = devices[1:2 + devices[0]]
        assert any(u & 0xF0 == 0xB0 for u in units), ('/RAM back in the device list', units.hex())
        assert 'BITSY' in text(r), 'ProDOS launcher'
        print(f'PASS {"ESC, title, ESC" if how.startswith("key") else "Ctrl-RESET"} -> text, /RAM rebuilt, '
              'ProDOS QUIT launcher')


def small_machine(disk):
    """MACHID says 64 KB (poked as WG2.SYSTEM starts, $2001: ProDOS's own
    loader runs at $2000 first): WG2.SYSTEM's message, a key, the ProDOS
    launcher; /RAM ($BF) untouched."""
    r = a2test.run(disk, ['until:2001:600', 'poke:BF98:A2', 'wait:30', 'peek:400:1024',
                          'key: ', 'wait:300', 'peek:400:1024', 'peek:BF31:4'], iie=True)
    assert 'WARGALAGA II NEEDS A 65C02 CPU:' in text(r, 0) and '128K.' in text(r, 0), text(r, 0)
    assert 'BITSY' in text(r, 1), 'a key returns to ProDOS'
    assert 0xBF in r.mem(0xBF31, 4)[1:], '/RAM still in the device list'
    print('PASS 64 KB machine: WG2.SYSTEM\'s message, a key back to ProDOS, /RAM untouched')


def missing_sys(build, keep=('WG2.SYSTEM',), message='WG2.SYS ERROR'):
    """A volume with WG2.SYSTEM but no WG2.SYS: the loader's message, then a
    key back to ProDOS (it used to hang, bug hunt 2026-10-23). With
    keep=(WG2.SYSTEM, WG2.SYS): no WG2.AUX, the game's message."""
    import tempfile
    with tempfile.TemporaryDirectory(prefix='wargalagaii-') as tmp:
        disk = a2test.prodos_volume(Path(tmp) / 'NOSYS.po', {
            'PRODOS#FF0000': (ROOT.parent / 'dev/tools/prodos/PRODOS').read_bytes(),
            **{f'{n}#FF2000': (build / n).read_bytes() for n in keep}}, 'WARGALAGAII')
        r = a2test.run(disk, ['wait:1500', 'peek:400:1024', 'key: ', 'wait:300', 'peek:400:1024'],
                       iie=True)
    assert message in text(r, 0) and 'BITSY' in text(r, 1), text(r, 0)
    print(f'PASS no {"WG2.SYS" if len(keep) == 1 else "WG2.AUX"} on the volume: '
          f'"{message}", a key back to ProDOS')


def malformed_aux(build, L):
    """Reject wrong-sized auxiliary images before copying beyond AUX_ALL."""
    import tempfile
    original = (build / 'WG2.AUX').read_bytes()
    # The image ends where the auxiliary RAM does ($C000): the guard is its
    # last 64 bytes. An oversized last chunk is refused before it is stored.
    guard = bytes([0x5A]) * 64
    end = 0xC000 - len(guard)
    assert len(original) == 0xC000 - 0x0800
    cases = [('empty', b''), ('short', original[:-1]),
             ('one extra byte', original + b'\xA5'),
             ('extra chunk', original + bytes([0xA5]) * 8192)]
    with tempfile.TemporaryDirectory(prefix='wargalagaii-aux-') as tmp:
        for name, payload in cases:
            disk = a2test.prodos_volume(Path(tmp) / 'BADAUX.po', {
                'PRODOS#FF0000': (ROOT.parent / 'dev/tools/prodos/PRODOS').read_bytes(),
                **{f'{n}#FF2000': (build / n).read_bytes() for n in SYS_NAMES},
                'WG2.AUX#060000': payload}, 'WARGALAGAII')
            steps = [L.until('aux_load'), 'peek:BF58:24', 'poke:C005:0']
            steps += a2test.pokes(end, guard)
            steps += ['poke:C004:0', L.until('aux_fail'), 'peek:BF58:24',
                      'poke:C003:0', f'peek:{end:04X}:{len(guard)}', 'poke:C002:0',
                      'wait:30', 'peek:400:1024', 'key: ', 'wait:300', 'peek:400:1024']
            result = a2test.run(disk, steps, iie=True)
            assert name == 'short' or result.mem(end, len(guard)) == guard, (name, 'stored before it was refused')
            assert result.mem(0xBF58, 24, 0) == result.mem(0xBF58, 24, 1), (name, 'bitmap')
            assert 'WG2.AUX: LOAD ERROR' in text(result, 0), name
            assert 'BITSY' in text(result, 1), (name, 'return to ProDOS')
    print('PASS malformed WG2.AUX: empty, short and oversized images rejected; '
          'auxiliary guard and bitmap preserved, return to ProDOS')


def nova(disk, L):
    """Four simultaneous kills just as a bomb crosses the cockpit. Fire
    with a purchased double gun in NORMAL, through both timer boundaries."""
    M = model
    steps = boot(L) + [L.until('logic_step', 10), L.poke('mode', M.NORMAL), L.poke('weapon', 1),
                       L.poke('shot_limit', 6), L.poke('freeze_t', 4), L.poke('invul_t', 0),
                       L.poke('row_off', 0), L.poke('row_sh', 0), L.poke('entry_t', 40)]
    for i in range(4):
        steps += [L.poke('a_state', M.FORM, i), L.poke('a_y', M.FORM_Y0, i),
                  L.poke('shot_c', M.FORM_X0 + i * M.FORM_DX + 3, i),
                  L.poke('shot_y', M.FORM_Y0 + M.SHOT_DY, i)]
    for i in range(M.E_SHOTS):
        steps += [L.poke('e_c', M.SHIP_MAX // 2 + 3, i), L.poke('e_y', M.SHIP_Y - 2, i)]
    steps += [L.until('logic_done', 10), L.peek('chain'), L.peek('nova_t'), L.peek('lives'),
              L.peek('e_y', M.E_SHOTS), L.until('sound_done', 10), L.peek('sfx_rank'),
              L.poke('fire_held', 128), L.poke('auto_cnt', 0)]
    fire = [L.poke('tmp2', 0), f'call:{L["fire_weapon"]:04X}:2']
    tick = [f'call:{L["ship_timers"]:04X}:2']
    steps += fire * 3 + [L.peek('shot_y', 10)] + fire + [L.peek('shot_y', 10), L.peek('shot_dx', 10)]
    steps += [L.poke('shot_y', 0, i) for i in range(10)]
    steps += tick * (M.NOVA_TIME - 1) + [L.peek('chain'), L.peek('nova_t')] + tick
    steps += [L.peek('chain'), L.peek('nova_t'), L.peek('weapon'), L.peek('shot_limit'), L.poke('fire_req', 128)]
    steps += fire + [L.peek('shot_y', 10)]
    steps += ['regs:00:00:00', f'call:{L["shot_kill"]:04X}:2'] + tick * M.NOVA_WINDOW
    steps += [L.peek('chain'), L.peek('nova_t')] + tick + [L.peek('chain'), L.peek('nova_t')]
    r = a2test.run(disk, steps, iie=True)
    assert r.mem(L['lives'], 1)[0] == M.LIVES and not any(r.mem(L['e_y'], M.E_SHOTS))
    assert sound.SFX[r.mem(L['sfx_rank'], 1)[0]][0] == 'nova'
    for k, expected in enumerate(((4, 90), (4, 1), (0, 0), (1, 1), (0, 0))):
        assert (r.mem(L['chain'], 1, k)[0], r.mem(L['nova_t'], 1, k)[0]) == expected, k
    assert not any(r.mem(L['shot_y'], 10, 0))
    assert r.mem(L['shot_y'], 10, 1) == bytes([0] * 7 + [M.SHOT_Y0] * 3)
    assert r.mem(L['shot_dx'], 10)[7:] == bytes([1, 255, 0])
    assert r.mem(L['weapon'], 1)[0] == 1 and r.mem(L['shot_limit'], 1)[0] == 6
    assert r.mem(L['shot_y'], 10, 2) == bytes([0] * 4 + [M.SHOT_Y0] * 2 + [0] * 4)
    print('PASS NOVA: last-instant save, held fan, timeout, double gun and shot limit restored')


def boss_patterns(disk, L):
    """Fire two salvos from each boss, then repeat with just its right gun."""
    M = model
    steps = boot(L) + [L.poke('boss_hp', 60), L.poke('boss_x', M.BOSS_X0), L.poke('boss_gap', 40)]
    expected = []
    for level in sorted(M.BOSS_LEVELS):
        for left in (6, 0):
            steps += [L.poke('level', level), L.poke('boss_wave', 0), L.poke('boss_gun', left), L.poke('boss_gun', 6, 1)]
            for angles in M.GUN_ANGLES[level // 25]:
                steps += [L.poke('e_y', 0, k) for k in range(M.E_SHOTS)]
                steps += [L.poke('boss_mv', 8), L.poke('boss_t', 1), f'call:{L["boss_move"]:04X}:2']
                steps += [L.peek(name, M.E_SHOTS) for name in ('e_y', 'e_c', 'e_dx')]
                expected.append([(12, 0)] + [(c, dx & 255) for c, dx in zip(M.GUN_CELLS, angles) if left or c > 12])
    r = a2test.run(disk, steps, iie=True)
    for k, pattern in enumerate(expected):
        bombs = zip(*(r.mem(L[name], M.E_SHOTS, k) for name in ('e_y', 'e_c', 'e_dx')))
        actual = [(c - M.BOSS_X0, dx) for y, c, dx in bombs if y]
        assert actual[::-1] == pattern, (k, actual, pattern)
    print('PASS four boss patterns, alternating waves, with both guns and after losing one')


def rush_and_score(disk, L):
    """Three final attackers aim at fixed lanes. Intercept near the hull."""
    M = model
    steps = boot(L) + [L.poke('entry_w', M.ROWS), L.poke('dive_gap', 40), L.poke('dive_t', 1)]
    for i in range(3):
        steps += [L.poke('a_state', M.FORM, i), L.poke('a_x', 24, i), L.poke('a_y', 60, i)]
    steps += [L.until('logic_done', 10), L.peek('a_plo', 3), L.peek('a_state', 3), L.peek('dive_gap'),
              L.poke('ship_c', 10), L.until('game_tick', 10), L.until('logic_done', 10),
              L.peek('a_plo', 3), L.peek('a_y', 3)]
    r = a2test.run(disk, steps, iie=True)
    assert r.mem(L['a_state'], 3) == bytes([M.DIVE]*3) and r.mem(L['dive_gap'], 1)[0] == 30
    assert r.mem(L['a_plo'], 3, 0) == r.mem(L['a_plo'], 3, 1) == bytes([62, 42, 52])
    assert r.mem(L['a_y'], 3) == bytes([66]*3)

    # Start just below the old six-digit limit. The second interception,
    # one row lower, earns the extra 200 as well as a 100-point link.
    steps = boot(L) + [L.poke('score', n, i) for i, n in enumerate(M.bcd(999950, 4))]
    for i, y in enumerate((127, 128, 128, 128)):
        steps += [L.until('logic_step', 10), L.poke('a_state', M.DIVE, i), L.poke('a_y', y-3, i),
                  L.poke('a_x', 30, i), L.poke('a_plo', 30, i), L.poke('a_phi', 0, i),
                  L.poke('shot_y', y + M.SHOT_DY), L.poke('shot_c', 33),
                  L.until('logic_done', 10), L.peek('score', 4)]
    r = a2test.run(disk, steps, iie=True)
    for k, expected in enumerate((1000050, 1000450, 1000950, 1001550)):
        assert r.mem(L['score'], 4, k) == M.bcd(expected, 4), (k, r.mem(L['score'], 4, k))
    print('PASS final three commit to fixed lanes, risk and chain points carry through one million')


def clean_clear(disk, L):
    """A spent armour plate is fine. Replacing a lost life still costs the prize."""
    M = model
    for hit, armour in ((False, 0), (True, 1), (True, 0)):
        steps = boot(L)
        if hit:
            steps += [L.poke('armour', armour), L.poke('e_c', M.SHIP_MAX // 2 + 3),
                      L.poke('e_y', M.SHIP_Y), f'call:{L["ship_hits"]:04X}:5',
                      L.peek('lives'), L.poke('lives', M.LIVES)]
        steps += [L.poke('entry_w', M.ROWS), L.until('logic_done', 10), L.peek('score', 4),
                  L.peek('phase'), L.peek('pick_msg'), L.peek('lost_ship'), 'wait:20', L.peek('score', 4)]
        r = a2test.run(disk, steps, iie=True)
        lost = hit and not armour
        if hit:
            assert r.mem(L['lives'], 1)[0] == M.LIVES - lost
        assert r.mem(L['phase'], 1)[0] and r.mem(L['lost_ship'], 1)[0] == lost
        assert r.mem(L['pick_msg'], 1)[0] == (0 if lost else M.PM_CLEAN)
        assert r.mem(L['score'], 4) == r.mem(L['score'], 4, 1) == M.bcd(0 if lost else 1000, 4)
    print('PASS one clean-clear bonus, armour allowed, a replaced life still counts as a loss')


def ray_window(disk, L):
    """Enter the first hold one tick before movement and fire are both due."""
    M = model
    steps = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', 24),
             L.until('game_tick', 3000), L.poke('boss_hp', 30), L.poke('ray_clock', 31),
             L.poke('boss_mv', 1), L.poke('boss_t', 1), L.peek('boss_x')]
    for k in range(33):
        steps += [L.until('logic_step', 10), L.until('logic_done', 10), L.peek('boss_x'), L.peek('ray_clock')]
        if k == 0:
            steps += [L.peek('e_y', M.E_SHOTS)]
    r = a2test.run(disk, steps, iie=True)
    x = r.mem(L['boss_x'], 1)[0]
    assert r.mem(L['e_y'], M.E_SHOTS)[:10].count(M.BOSS_Y + M.BOSS_H) == 5
    assert [r.mem(L['ray_clock'], 1, k)[0] for k in range(33)] == [*range(32, 64), 0]
    assert [r.mem(L['boss_x'], 1, k+1)[0] for k in range(33)] == [x]*32 + [x+1]
    print('PASS RAY keeps firing during a 32-step hold and resumes its sweep')


def boss_phases(disk, L):
    """Cross half HP in a live game, then check each second attack."""
    M = model
    for level in sorted(M.BOSS_LEVELS):
        steps = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', level),
                 L.until('game_tick', 3000), L.peek('boss_hp'), L.peek('boss_half')]
        half = M.Game(level).boss_hp // 2
        for hp in (half + 1, half):
            steps += [L.poke('boss_hp', hp), L.poke('boss_mv', 1), L.poke('boss_t', 1),
                      L.poke('boss_wave', 0), L.until('logic_done', 10), L.peek('boss_mv'),
                      L.peek('boss_y'), L.peek('a_state', 20), L.peek('e_y', M.E_SHOTS),
                      L.peek('e_dx', M.E_SHOTS), L.until('game_tick', 10)]
        r = a2test.run(disk, steps, iie=True)
        assert r.mem(L['boss_hp'], 1)[0] // 2 == r.mem(L['boss_half'], 1)[0] == half
        assert r.mem(L['boss_mv'], 1, 0)[0] == (16 if level == 99 else 8)
        assert r.mem(L['boss_mv'], 1, 1)[0] == (4 if level == 24 else 8)
        assert r.mem(L['boss_y'], 1, 0)[0] == M.BOSS_Y
        assert r.mem(L['boss_y'], 1, 1)[0] == M.BOSS_Y + (8 if level == 99 else 0)
        assert r.mem(L['a_state'], 20, 1)[18:] == (bytes([M.PASS]*2) if level == 74 else bytes(2))
        y = M.BOSS_Y + M.BOSS_H + (8 if level == 99 else 0)
        assert r.mem(L['e_y'], M.E_SHOTS, 1)[:5] == bytes([y]*5)
        angles = {24: (0, 0, 255, 1), 49: (1, 255, 1, 255), 74: (1,)*4, 99: (0,)*4}
        assert r.mem(L['e_dx'], M.E_SHOTS, 1)[:5][::-1] == bytes((0, *angles[level])), level
    print('PASS half-health attacks: RAY speed, CLAW pincers, MOTH escorts, DOOM descent and wall')


def aimed_salvos(disk, L):
    """Aim one cell right across 43 ticks. Two spreads must coexist."""
    M = model
    steps = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', 24),
             L.poke('mode', M.EASY), L.until('game_tick', 3000), L.poke('invul_t', 100), L.peek('ship_c')]
    for tick in range(1, 81):
        steps += [L.until('logic_step', 10), L.until('logic_done', 10)]
        if tick in (20, 40, 63, 80):
            steps += [L.peek('e_y', M.E_SHOTS), L.peek('e_c', M.E_SHOTS)]
    r = a2test.run(disk, steps, iie=True)
    target = r.mem(L['ship_c'], 1)[0] + 3
    assert r.mem(L['e_c'], M.E_SHOTS, 0)[11] == target - 1
    assert r.mem(L['e_c'], M.E_SHOTS, 2)[11] == target
    assert r.mem(L['e_y'], M.E_SHOTS, 2)[11] == 181
    for k in (1, 3):
        assert r.mem(L['e_y'], M.E_SHOTS, k)[:10].count(M.BOSS_Y + M.BOSS_H) == 5
    assert all(r.mem(L['e_y'], M.E_SHOTS, 3)[:10])
    print('PASS RAY: aimed shot reaches the captured cell, two full five-shot spreads overlap')


def boss_guns(disk, L):
    """Keep the boss in place. Destroy each gun, shoot the wreckage and
    check the next spread. Finish the core just as a bomb reaches the ship."""
    M = model
    steps = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', 24),
             L.until('game_tick', 3000), L.poke('mult', 2), L.poke('mult_t', 100)]
    samples = []
    def tick(offset=None, spread=False):
        steps.extend([L.until('logic_step', 10), L.poke('boss_mv', 8), L.poke('entry_t', 30),
                      L.poke('boss_t', 1 if spread else 8)])
        steps.extend(L.poke('e_y', 0, k) for k in range(M.E_SHOTS))
        if offset is not None:
            steps.extend([L.poke('shot_y', M.BOSS_Y + M.BOSS_H + M.SHOT_DY - 1),
                          L.poke('shot_c', M.BOSS_X0 + offset)])
        if offset == 12:
            steps.extend([L.poke('boss_hp', 1), L.poke('e_y', M.SHIP_Y - 2),
                          L.poke('e_dx', 0), L.poke('e_c', M.SHIP_MAX // 2 + 3)])
        steps.extend([L.poke('hit_t', 0), L.until('logic_done', 10), L.peek('hit_t')])
        if spread or offset == 12:
            steps.extend([L.peek('boss_gun', 2), L.peek('boss_hp'), L.peek('score', 4),
                          L.peek('e_y', M.E_SHOTS), L.peek('e_c', M.E_SHOTS), L.peek('lives')])

    tick(7)  # inert hull
    tick(spread=True)
    samples.append(([6, 6], 60, 0, [1, 4, 12, 19, 22]))
    for offset in (0, 23):
        for _ in range(7):    # six hits, then a shot into the spent gun
            tick(offset)
        tick(spread=True)
    samples += [([0, 6], 60, 1000, [12, 19, 22]), ([0, 0], 60, 2000, [12])]
    tick(12)
    samples.append(([0, 0], 0, 42020, []))
    r = a2test.run(disk, steps, iie=True)
    # No flash on the hull, spent guns or the ticks between hits.
    flashes = [r.mem(L['hit_t'], 1, k)[0] for k in range(19)]
    assert flashes == [0, 0] + ([3] * 6 + [0, 0]) * 2 + [3], flashes
    for i, (guns, hp, score, cells) in enumerate(samples):
        assert r.mem(L['boss_gun'], 2, i) == bytes(guns)
        assert r.mem(L['boss_hp'], 1, i)[0] == hp
        assert r.mem(L['score'], 4, i) == M.bcd(score, 4)
        bombs = zip(r.mem(L['e_y'], M.E_SHOTS, i), r.mem(L['e_c'], M.E_SHOTS, i))
        assert sorted(c - M.BOSS_X0 for y, c in bombs if y) == cells
        assert r.mem(L['lives'], 1, i)[0] == M.LIVES
    print('PASS side guns: spreads of 5, 3, 1, one reward per gun, final hit clears incoming bomb')


def early_boss(disk, L):
    """Kill the frozen boss with its first escorts still waiting to enter."""
    steps = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', 24),
             L.until('logic_step', 3000), L.poke('freeze_t', 4), L.poke('entry_t', 1),
             L.poke('boss_hp', 1), L.poke('shot_y', model.BOSS_Y + model.SHOT_DY),
             L.poke('shot_c', model.BOSS_X0 + model.BOSS_CORE0), L.until('logic_done', 10), L.peek('boss_hp')]
    for _ in model.BURSTS:
        steps += [L.peek('a_state', model.NALIENS), L.peek('a_x', 4), L.peek('a_y', 4)]
        steps += [L.until('logic_step', 12), L.until('logic_done', 12)] * model.BOOM_T
    steps += [L.peek('a_state', model.NALIENS), L.poke('drafted', 1), 'wait:600', L.peek('level')]
    r = a2test.run(disk, steps, iie=True)
    assert not r.mem(L['boss_hp'], 1)[0]
    for k, group in enumerate(model.BURSTS):
        assert r.mem(L['a_state'], model.NALIENS, k) == bytes([model.BOOM] * 4 + [0] * (model.NALIENS - 4))
        assert r.mem(L['a_x'], 4, k) == bytes(model.BOSS_X0 + x for x, y in group)
        assert r.mem(L['a_y'], 4, k) == bytes(y for x, y in group)
    assert not any(r.mem(L['a_state'], model.NALIENS, len(model.BURSTS)))
    assert r.mem(L['level'], 1)[0] == 25, 'level 26 after the boss drops fall'
    print('PASS frozen boss defeated before its escorts enter: five bursts, drops fall, level 26 follows')


def nmos(disk):
    r = a2test.run(disk, ['wait:1500', 'peek:400:1024'], emulator=a2test.A2SHOT)
    assert 'NEEDS A 65C02' in text(r), text(r)
    print('PASS NMOS 6502 (Apple II+): refusal message, no crash')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--disk', type=Path, default=ROOT.parent / 'dist/WARGALAGAII.po')
    ap.add_argument('--labels', type=Path, default=GAME / 'build/game.lbl')
    a = ap.parse_args()
    model_invariants()
    volume(a.disk, a.labels.parent)
    if not a2test.have_a2shot('//e execution'):
        return
    L = a2test.labels(a.labels, strip=True)
    cadence(a.disk, L, pal=False)
    cadence(a.disk, L, pal=True)
    pickup_feedback(a.disk, L)
    bomb_crossings(a.disk, L)
    # With the new entrances this replay loses all three ships, testing
    # both respawns and the final GAME OVER against the reference model.
    game, deaths = oracle(a.disk, L, seed=10)
    assert len(deaths) == 3 and game.game_over, 'the scripted random game loses its three lives'
    game, _ = oracle(a.disk, L, count=1500, seed=7, armour=2)
    assert game.armour < 2, 'armour took a bomb'
    for start, why, count in ((0, 'normal', 3000), (2, 'big aliens', 3000), (7, 'bonus', 3000),
                              (3, 'kamikaze', 3000), (24, 'boss', 5000), (99, 'boss of level 100, loop', 6000)):
        # With parallel pairs, seed 5 takes a rank mark on level 3.
        # With the new hold pattern the same random walk clears RAY at step 4,776.
        game, seen = level_oracle(a.disk, L, start, count, every=10, seed=3 if start == 99 else 5)
        assert len(seen) >= 2, (why, seen)
        # (bug hunt 2026-10-23: kamikaze aliens died on their first step)
        need = {7: model.PASS, 3: model.KAMI}.get(start)
        assert need is None or need in game.states_seen, (why, sorted(game.states_seen))
        assert start != 2 or game.marks, 'a big alien shot: its rank mark taken'
        assert start not in (24, 99) or len(seen) >= 2, 'the boss shot down'
        print(f'PASS level oracle from level {start + 1} ({why}): levels {[l + 1 + 100 * p for l, p in seen]} '
              f'== model (score {game.score})')
    # bug hunt 6: frozen on a big level, the seated big aliens stay targets
    # (the 6502 let shots through them, the model hit them)
    game, seen = level_oracle(a.disk, L, 2, 1500, every=10, later={140: [('freeze_t', 300)]})
    print(f'PASS level oracle, frozen big aliens: levels {[l + 1 for l, p in seen]} == model')
    # a level that drags: the hurry-up saucer, its aimed bombs, gone at the level's end
    game, seen = level_oracle(a.disk, L, 1, 1500, every=10, cheats=[('level_t', model.HURRY_T - 60)])
    assert game.hurried > 100 and len(seen) >= 2 and not game.hurry, (game.hurried, seen)
    print(f'PASS level oracle, hurry-up: the saucer out {game.hurried} steps, levels '
          f'{[l + 1 for l, p in seen]} == model')
    # 2026-10-30, the modes: EASY's spaced dives and bombs, HARD and ACE's
    # extra steps, the same in the 6502 as in the model
    for mode, start, name in ((model.EASY, 0, 'EASY'), (model.EASY, 3, 'EASY, kamikaze'),
                              (model.HARD, 4, 'HARD'), (model.ACE, 96, 'ACE')):
        game, seen = level_oracle(a.disk, L, start, 2000, every=10, mode=mode)
        assert len(seen) >= 2, (name, seen)
        print(f'PASS level oracle, {name}: levels {[l + 1 for l, p in seen]} == model '
              f'(dive gap {game.dive_gap}, fire gap {game.fire_gap}, divers {game.max_divers})')
    bonus_effects(a.disk, L)
    nova(a.disk, L)
    boss_patterns(a.disk, L)
    rush_and_score(a.disk, L)
    clean_clear(a.disk, L)
    ray_window(a.disk, L)
    boss_phases(a.disk, L)
    aimed_salvos(a.disk, L)
    boss_guns(a.disk, L)
    early_boss(a.disk, L)
    bench(a.disk, L)
    vbl_edges(a.disk, L)
    game_over(a.disk, L)
    play(a.disk, L)
    flight_controls(a.disk, L)
    volleys(a.disk, L)
    precision(a.disk, L)
    hull(a.disk, L)
    joystick_delay(a.disk, L)
    stick_off_centre(a.disk, L)
    score_cap(a.disk, L)
    exits(a.disk, L)
    small_machine(a.disk)
    missing_sys(a.labels.parent)
    missing_sys(a.labels.parent, ('WG2.SYSTEM', 'WG2.SYS'), 'WG2.AUX: LOAD ERROR')
    malformed_aux(a.labels.parent, L)
    nmos(a.disk)


if __name__ == '__main__':
    main()
