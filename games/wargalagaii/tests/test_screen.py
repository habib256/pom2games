#!/usr/bin/env python3
"""WARGALAGA II screen invariant: the page just drawn == the page drawn from
scratch out of the current state.

render.s only rewrites what changed on a page since that page was last drawn
(EOR for flying things, STA for the formation, partial column clears, HUD
character cache...). Whatever the history, the result must be what a full
redraw of the state gives:

    walls (lot 10)        the quarter's texture, STA
    HUD (row 0, walls)    glyphs, STA (tools/hud.py)
    seated aliens         STA, table entry shift*2 + row frame
    GAME OVER             glyphs, STA
    ship / its explosion  STA
    flying aliens, explosions, shots, sparks  EOR, clipped at row 191
    bombs                 OR, even over a shot
    stars                 descending order, only on a black byte

The test plays a random game (arrows, SPACE, a GAME OVER, the title and a restart),
stops at render_done on sampled frames and compares the 8 KB page.

    tests/test_screen.py [--frames N] [--seed S]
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
from boot import boot, launch
from block import Block
from hgr_tables import hgr_offset
import fonts
import hud
import model
import sprites
import walls

M = model


def tables():
    """name -> list of entries (rows of bytes), as sprites.inc has them."""
    out = {}
    for name in ('ship', 'guard', 'shot', 'bomb', 'ufo'):
        pal, drawing = sprites.SPRITES[name]
        nb, shapes = sprites.shifted(drawing, pal, 1 if name in sprites.ONE_BYTE else None)
        out[name] = shapes
    out['bomb'] = [sprites.bomb_rows(k) for k in range(7)]
    boom = [sprites.shifted(f, sprites.BOOM[0])[1] for f in sprites.BOOM[1:]]
    sboom = [sprites.shifted(f, sprites.SHIPBOOM[0])[1] for f in sprites.SHIPBOOM[1:]]
    # per WG2.AUX combo (design x tint): the alien entries, then the explosion
    out['fly'] = {c: sprites.alien_shapes(c // 4, c % 4) + [boom[f][s] for s in range(7) for f in range(3)]
                  for c in range(len(sprites.SMALL) * len(sprites.TINTS))}
    out['shipboom'] = [sboom[f][s] for s in range(7) for f in range(2)]
    out['rock'] = sprites.rock_shapes() + [boom[f][s] for s in range(7) for f in range(3)]
    out['small_rock'] = sprites.small_rock_shapes() + [boom[f][s] for s in range(7) for f in range(3)]
    out['big_rock'] = sprites.big_rock_shapes()        # (lot 11)
    out['big'] = {c: sprites.big_shapes(c // 4, c % 4) for c in range(len(sprites.BIG) * len(sprites.TINTS))}
    out['boss'] = [sprites.boss_shapes(q)[1] for q in range(4)]
    return out


def font():
    """Glyph rows for bbfont followed by the game's own HUD glyphs."""
    glyphs = {c: list(fonts.glyph(c)) for c in range(0x20, 0x60)}
    text = (GAME / 'src/game.s').read_text()
    block = text[text.index('GLYPH_SHIP '):text.index('.assert * = bbfont')]
    for k, line in enumerate(re.findall(r'\.byte ([$0-9A-F,]+)', block)):
        glyphs[0x60 + k] = [int(v[1:], 16) for v in line.split(',')]
    return glyphs


def cell_byte(c):
    return M.FIELD_COL + 2 * (c // 7) + (2 * (c % 7) >= 7)


def hud_state(st):
    """The FIELDS block -> the integers tools/hud.py text() reads."""
    word = lambda b: b[0] | b[1] << 8
    out = {name: st[name] for name in ('lives', 'armour', 's_level', 'shot_limit', 't_level', 'extra_bits', 'weapon',
                                        'storm', 'm_speed', 'level', 'loop', 'lkind', 'mode', 'demo',
                                        'boss_hp', 'boss_gun', 'boss_t', 'chain', 'nova_t', 'trigger')}
    out.update(score=st['score'], credits=st['credits'], hi_score=st['hi_score'], m_dist=st['m_dist'],
               m_time=st['m_time'], m_held=st['m_held'], m_rel=st['m_rel'][0],
               mult=st['mult'][0], rank=st['rank'][0], marks=st['marks'][0],
               **{t: word(st[t]) for t in ('mult_t', 'autofire_t', 'shield_t', 'freeze_t')})
    return out


def level_text(st):
    """LEVEL n: the level teleported to, including a saturated loop."""
    next_level = st['level'] + 1
    if st.get('demo'):
        next_level = M.DEMO_NEXT.get(next_level, next_level)
    wrap, level = divmod(next_level, M.LEVELS)
    loop = min(255, st['loop'] + wrap)
    return f'LEVEL {level + 1 + M.LEVELS * loop}'.ljust(12).encode()


def expected(st, T, glyphs):
    page = bytearray(8192)
    fly = T['rock'] if st['storm'] else T['fly'][M.alien_combo(st['level'])]
    fly2 = T['small_rock'] if st['storm'] else T['fly'][M.alien_combo2(st['level'])]
    design = 2 if st['storm'] else M.level_form(st['level'])[3]     # (lot 11: row 1, small rocks)
    if st['remix'] and not st['storm']:           # (lot 14: the shape drawn, not the level's own)
        design = sum(1 << r for r, base in enumerate(st['row_base']) if base)

    def table(i):
        """Lot 10b: a row of the second species (its explosion is the same)."""
        return fly2 if design >> (i // M.COLS) & 1 else fly
    big = T['big_rock'] if st['storm'] else T['big'][M.big_combo(st['level'])]

    def drawn_big(i):
        return st['a_big'][i] and st['a_state'][i] != M.BOOM

    def shown(i):
        return (16 if drawn_big(i) else M.FIELD_TOP) <= st['a_y'][i] < 192

    def put(rows, col, y, mode):
        for r, row in enumerate(rows):
            if y + r >= 192:
                break
            base = hgr_offset(y + r)
            for b, v in enumerate(row):
                a = base + col + b
                page[a] = v if mode == 'sta' else (page[a] | v if mode == 'or' else page[a] ^ v)

    tile = walls.tile(st['level'] // 25)          # lot 10: the walls, the HUD on them
    for y in range(M.FIELD_TOP, 192):
        # Separators down to row 135, then fighter and helmet.
        row = tile[y % 8 if y < 136 else y - 128]
        put([row[:4]], 0, y, 'sta')
        put([row[4:]], 40 - M.FIELD_COL, y, 'sta')
    places = hud.layout()[0]
    for (col, row), ch in zip(places, hud.text(hud_state(st))):
        put([[v] for v in glyphs[ch]], col, row, 'sta')
    for i in range(M.NALIENS):
        if st['a_state'][i] == M.FORM and shown(i):
            x, anim = st['a_x'][i], st['row_anim'][i // M.COLS]
            if drawn_big(i):
                put(big[(x - 2) % 7 * 2 + anim], cell_byte(x - 2), st['a_y'][i] - 8, 'sta')
            else:
                put(table(i)[x % 7 * 2 + anim], cell_byte(x), st['a_y'][i], 'sta')
    if st['boss_hp'] or st['boss_boom'] & 8:       # (STA, a cell of margin each side)
        x = st['boss_x'] - 1
        rows = [list(row) for row in T['boss'][st['level'] // 25][x % 7]]
        for row in rows[-sprites.GUN_ROWS:]:
            if not st['boss_gun'][0]:
                row[:3] = [0] * 3
            if not st['boss_gun'][1]:
                row[5:] = [0] * (len(row) - 5)
        put(rows, cell_byte(x), st['boss_y'], 'sta')
        if st['ray_clock'] >= 32:
            c = st['boss_x'] + 10
            flare = sprites.ray_flare(c % 7)
            put(flare + flare[::-1], cell_byte(c), M.BOSS_Y + 7, 'or')
    msg = b' GAME OVER  ' if st['game_over'] else level_text(st) if st['phase'] else \
        b'METEOR STORM' if st['storm'] and st['m_wait'] else \
        b'    DEMO    ' if st['demo'] else \
        M.EVENT_TEXT[st['event'] - 1].center(12).encode() if st['event'] and st['level_t'] < 45 else b''
    for k, ch in enumerate(msg):
        put([[v] for v in glyphs[ch]], (40 - 12) // 2 + k, 96, 'sta')
    if st['pick_t']:
        for k, ch in enumerate(M.RAIL_TEXT[st['pick_msg']]):
            put([[v] for v in glyphs[ord(ch)]], 36 + k % 4, 160 + 8*(k // 4), 'sta')
    want = None
    if not st['game_over']:
        if st['ship_state']:
            if st['ship_state'] > M.DEATH_T - 24:
                want = (st['ship_state'] >> 2 & 1) + 1
        else:
            protection = max(st['invul_t'], int.from_bytes(st['shield_t'], 'little'))
            want = 3 if protection > 30 or protection & 4 else 0
    if want is not None:
        x = st['ship_c']
        if want in (0, 3):
            rows = T['guard' if want else 'ship'][x % 7]
        else:
            rows = T['shipboom'][x % 7 * 2 + want - 1]
        put(rows, cell_byte(x), M.SHIP_Y, 'sta')
    if st['storm']:                                # lot 11: the gauge (STA), the bar
        if not st['ship_state']:
            col = cell_byte(st['ship_c']) + 3
            lit = st['m_speed'] >> 1
            for k in range(26):
                v = (0x08, 0x04)[col & 1] if k >= lit else \
                    (0x2A, 0x55, 0xAA, 0xD5)[(col & 1) | (2 if k < 8 else 0)]
                put([[v]], col, 190 - 2 * k, 'sta')
        flown = (M.M_DIST - (st['m_dist'][0] | st['m_dist'][1] << 8)) >> 5
        for k in range(144):
            put([[0xD5 if k < flown else 0x88]], 35, 32 + 143 - k, 'sta')
    for i in range(M.NALIENS):
        s, y = st['a_state'][i], st['a_y'][i]
        if (M.flying(s) or s == M.BOOM) and shown(i):
            x = st['a_x'][i]
            f = st['step_count'] >> 2 & 1
            if s == M.BOOM:
                ticks = st['a_timer'][i]
                frame = 0 if ticks >= 7 else 1 if ticks >= 4 else 2
                put(table(i)[14 + x % 7 * 3 + frame], cell_byte(x), y, 'eor')
            elif drawn_big(i):
                put(big[(x - 2) % 7 * 2 + f], cell_byte(x - 2), y - 8, 'eor')
            else:
                put(table(i)[x % 7 * 2 + f], cell_byte(x), y, 'eor')
    if st['hurry']:
        x = st['h_x']
        put(T['ufo'][x % 7], cell_byte(x), M.HURRY_Y, 'eor')
    for k in range(M.MAX_SHOTS):
        if st['shot_y'][k]:
            c = st['shot_c'][k]
            put(T['shot'][c % 7], cell_byte(c), st['shot_y'][k], 'eor')
    icons = [sprites.icon_bytes(k) for k in range(len(sprites.ICON_SHAPES))]
    for k in range(M.N_OBJ):
        if st['obj_y'][k]:
            put(icons[st['obj_kind'][k]], M.FIELD_COL + 2 * st['obj_k'][k], st['obj_y'][k], 'eor')
    if st['hit_t']:
        put([[v] for v in (0x2a, 0x1c, 0x7f, 0x1c, 0x2a)], st['hit_col'], st['hit_y'], 'eor')
    for k in range(M.E_SHOTS):
        if st['e_y'][k]:
            c = st['e_c'][k]
            kind = 1 if st['e_den'][k] else 2 if st['lkind'] == M.BOSS and k < 10 else 0
            put(sprites.bomb_rows(c % 7, kind, st['step_count'] & 4), cell_byte(c), st['e_y'][k], 'or')
    for i in reversed(range(M.NSTARS)):
        a = hgr_offset(st['star_y'][i]) + M.FIELD_COL + st['star_col'][i]
        if not page[a]:
            page[a] = 1 << (i * 3 % 7) | (i % 2) << 7
    if st['game_over']:
        points = st['score'][::-1].hex()
        level = st['level'] + 1 + st['loop'] * 100
        go_on = '    C   CONTINUE  ' if st['over_wait'] & 16 else '  > C   CONTINUE< '
        grazes = st['grazes'][::-1].hex()
        lines = [' ================ ', '    GAME OVER     ', ' '*18, f' SCORE   {points} ',
                 f' LEVEL {level:10d} ', f' GRAZES      {grazes} ', ' '*18, go_on,
                 '    R   RESTART   ', '   ESC  MENU      ', ' ================ ']
        for j, line in enumerate(lines):
            for i, ch in enumerate(line):
                put([[v] for v in glyphs[ord(ch)]], 11+i, 56+j*8, 'sta')
    return page


def _remix_seed():
    """A random number that gives level 10 an event."""
    for seed in range(1, 65536, 77):
        g = M.Game(9)
        g.remix, g.prng = 1, seed
        g.setup_level()
        if g.event:
            return seed


REMIX_SEED = _remix_seed()
M_OVER_WAIT = 60                 # game.s OVER_WAIT: fire counts from then
FIELDS = {'ship_c': 1, 'shot_limit': 1, 'shot_y': M.MAX_SHOTS, 'shot_c': M.MAX_SHOTS,
          'trigger': 1, 'ray_clock': 1, 'over_wait': 1, 'e_den': M.E_SHOTS, 'boss_y': 1, 'hit_y': 1, 'hit_t': 1, 'hit_col': 1,
          'star_y': M.NSTARS, 'star_col': M.NSTARS, 'a_state': M.NALIENS, 'a_x': M.NALIENS,
          'a_y': M.NALIENS, 'a_timer': M.NALIENS, 'row_anim': M.ROWS, 'e_y': M.E_SHOTS,
          'e_c': M.E_SHOTS, 'lives': 1, 'armour': 1, 'ship_state': 1, 'invul_t': 1,
          'game_over': 1, 'score': 4, 'credits': 2, 'obj_y': M.N_OBJ, 'obj_k': M.N_OBJ,
          'obj_kind': M.N_OBJ, 's_level': 1, 't_level': 1, 'extra_bits': 1, 'shield_t': 2,
          'level': 1, 'loop': 1, 'phase': 1, 'a_big': M.NALIENS, 'boss_hp': 1, 'boss_x': 1,
          'lkind': 1, 'mode': 1, 'boss_gun': 2, 'weapon': 1, 'boss_t': 1, 'chain': 1, 'nova_t': 1,
          'boss_boom': 1, 'hurry': 1, 'h_x': 1, 'storm': 1, 'm_wait': 1, 'm_speed': 1, 'm_dist': 2,
          'm_time': 2, 'm_held': 2, 'm_rel': 1,
          'demo': 1, 'pick_msg': 1, 'pick_t': 1, 'mult': 1, 'mult_t': 2, 'autofire_t': 2, 'freeze_t': 2,
          'rank': 1, 'marks': 1, 'hi_score': 4, 'event': 1, 'remix': 1, 'row_base': M.ROWS, 'level_t': 2, 'grazes': 2}


def check(disk, labels, frames=120, seed=1, every=7, start=None, hurry=False, cheats=(), demo=False, remix=False):
    """start: begin at that level with a cheating player (invulnerable,
    triple shot, 10 shots) who clears levels: teleports, LEVEL n, flypast
    and kamikaze aliens. hurry: the level has dragged (level_t near
    HURRY_T): the saucer comes out. demo: the attract mode (lot 9), from
    the title left alone, no key (a key would stop it)."""
    L = a2test.labels(labels, strip=True)
    T, glyphs = tables(), font()
    rng = random.Random(seed)
    blk = Block(L, FIELDS)
    steps = [*boot(L)]
    if start is not None:
        steps = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', start), L.until('game_tick', 3000),
                 L.poke('weapon', 2), L.poke('shot_limit', 10), L.poke('noshop', 1)]
        steps += [L.poke(n, v) for n, v in cheats]
        if remix:                                # GOLD rolled as the level opens again
            steps += [L.poke('mods', 255), L.poke('mods', 15, 1), L.poke('remix', 1), L.poke('prng_lo', REMIX_SEED & 255),
                      L.poke('prng_hi', REMIX_SEED >> 8), f'call:{L["setup_level"]:04X}:5', L.poke('level_t', 0)]
        if hurry:
            steps += [L.poke('level_t', M.HURRY_T - 40), L.poke('level_t', M.HURRY_T - 40 >> 8, 1)]
    if demo:
        steps = [L.until('main', 3000), L.until('demo_init', 3000), L.until('game_tick', 60)]
    samples = 0
    for k in range(frames * every):
        if start is not None and k % 20 == 0:
            steps += [L.poke('invul_t', 60), L.poke('fire_held', 0x80), L.poke('autofire_t', 255)]
        if k % 5 == 0 and not demo:
            steps.append('press:' + rng.choice(['\\<', '\\>', ' ', ' ', ' ', 'J', 'L']))
        if k % every == every - 1:
            steps += [L.until('render_done', 60), L.peek('page'), L.peek('step_count', 2),
                      *blk.peeks(), 'peek:2000:8192', 'peek:4000:8192']
            samples += 1
        else:
            steps.append(L.until('render', 60))
        steps.append(L.until('game_tick', 60))   # (until X twice: no progress)
        if k == frames * every // 2 and start is None and not demo:   # let the game end, then restart
            # Force the final explosion: the gentler opening must not make
            # rendering coverage depend on a random enemy hitting the ship.
            # over_wait holds GAME OVER on screen instead of returning.
            steps += [L.poke('lives', 0), L.poke('ship_state', M.DEATH_T), L.poke('armour', 0),
                      # no GAME BONUSES (lot 10): they could make a record, its initials
                      L.poke('credits', 0), L.poke('credits', 0, 1), L.poke('rank', 0), L.poke('perfects', 0)]
            steps += ['wait:100', L.poke('over_wait', 0)] * 30
            for _ in range(10):
                steps += [L.until('render_done', 60), L.peek('page'), L.peek('step_count', 2),
                          *blk.peeks(), 'peek:2000:8192', 'peek:4000:8192',
                          L.until('game_tick', 60)]
                samples += 1
            steps += [L.poke('over_wait', M_OVER_WAIT), 'key: ', L.until('front_main', 300),
                      L.until('fb_wait', 600), 'wait:30', 'key: ', L.until('fr_loop', 300),   # GAME BONUSES
                      'key: ', *launch(L), L.poke('remix', 0), 'wait:40', L.until('game_tick', 60)]
    r = a2test.run(disk, steps, iie=True, timeout=1800)
    bad = saucer = stormy = named = 0
    states = set()
    for n in range(samples):
        page = r.mem(L['page'], 1, n)[0]
        st = blk.read(r, n)
        for name in ('ship_c', 'shot_limit', 'lives', 'armour', 'ship_state', 'invul_t', 'game_over',
                     's_level', 't_level', 'extra_bits', 'level', 'loop', 'phase', 'boss_hp',
                     'boss_x', 'boss_boom', 'hurry', 'h_x', 'storm', 'm_wait', 'm_speed', 'demo',
                     'pick_msg', 'pick_t', 'mode', 'lkind', 'weapon', 'boss_t', 'chain', 'nova_t',
                     'trigger', 'ray_clock', 'over_wait', 'boss_y', 'hit_y', 'hit_t', 'hit_col', 'event', 'remix'):
            st[name] = st[name][0]
        st['level_t'] = int.from_bytes(st['level_t'], 'little')
        st['step_count'] = r.mem(L['step_count'], 2, n)[0]
        states.update(st['a_state'])
        saucer += st['hurry']
        stormy += st['storm']
        named += bool(st['event']) and st['level_t'] < 45 and not st['phase']
        got = r.mem(0x2000 + page * 0x2000, 8192, n if page == 0 else n)
        want = expected(st, T, glyphs)
        diff = [a for a in range(8192) if got[a] != want[a] and a % 128 < 120]
        if diff:
            bad += 1
            rows = sorted({next(y for y in range(192) if 0 <= a - hgr_offset(y) < 40) for a in diff})
            if bad == 1 and __import__('os').environ.get('WG2_DIFF'):
                for a in diff[:40]:
                    y = next(y for y in range(192) if 0 <= a - hgr_offset(y) < 40)
                    print(f'  row {y} col {a - hgr_offset(y)}: got {got[a]:02X} want {want[a]:02X}')
            print(f'FRAME {n}: page {page + 1}, {len(diff)} bytes differ, rows {rows[:12]}'
                  f'{"..." if len(rows) > 12 else ""}; game_over {st["game_over"]}')
            if bad >= 5:
                break
    assert not bad, f'{bad} frames differ from a redraw from scratch'
    assert saucer or not hurry, 'the hurry-up saucer never came out'
    assert named or not remix, 'an event named'
    what = (f'from level {start + 1}, cheating: teleports, flypast, kamikaze' if start is not None
            else 'play, GAME OVER, title, restart')
    if hurry:
        what = f'level dragging: the saucer in {saucer} of them'
    if demo:
        what = 'the demo, DEMO shown'
    if ('subgame', 1) in cheats:
        what = f'from level {start + 1}, then Meteor Storm in {stormy} of them'
        assert stormy, 'no frame in the storm'
    print(f'PASS screen invariant: {samples} frames ({what}) == redraw from scratch')
    return states


def protection(disk, labels):
    """The last 30 steps pulse only the guard. Either timer keeps it lit."""
    L = a2test.labels(labels, strip=True)
    steps = [*boot(L)]
    # Sample each page as actually drawn, including a shield with a zero low byte.
    cases = [(256, 0, 3), (32, 0, 3), (0, 32, 3), (24, 60, 3), (60, 24, 3),
             (24, 4, 0), (4, 24, 0), (20, 0, 3), (0, 8, 0), (0, 4, 3), (0, 0, 0)]
    for shield, invul, _ in cases:
        steps += [L.until('render', 10), L.poke('shield_t', shield & 255), L.poke('shield_t', shield >> 8, 1),
                  L.poke('invul_t', invul), L.until('render_done', 10), L.peek('page'), L.peek('ship_img', 2)]
    r = a2test.run(disk, steps, iie=True)
    for i, (shield, invul, want) in enumerate(cases):
        page = r.mem(L['page'], 1, i)[0]
        got = r.mem(L['ship_img'], 2, i)[page]
        assert got == want, (shield, invul, got, want)
    print('PASS ship always visible, guard warns only as both protections run out')


def instruments(disk, labels):
    """A weapon pickup alone must invalidate the HUD on both HGR pages."""
    L = a2test.labels(labels, strip=True)
    places, _, fields = hud.layout()
    steps = boot(L)
    # GUN alone changes at first. Then fill the five ticks and light
    # alternating EXTRA lamps. Finish by clearing both panels.
    cases = [(1, 0, gun, 0) for gun in (0, 1, 2)] + [(5, 5, 2, 21), (1, 0, 0, 0)]
    for speed, shots, gun, letters in cases:
        for _ in range(2):
            steps += [L.until('render', 10), L.poke('weapon', gun), L.poke('s_level', speed),
                      L.poke('shot_limit', M.B_MIN + shots), L.poke('extra_bits', letters),
                      L.until('render_done', 10)]
        steps += [L.peek('hud_seen', 2 * len(places))]
    r = a2test.run(disk, steps, iie=True)
    for k, (speed, shots, gun, letters) in enumerate(cases):
        seen = r.mem(L['hud_seen'], 2 * len(places), k)
        for page in (seen[:len(places)], seen[len(places):]):
            assert page[fields['gun']] == ord('1') + gun
            for name, count in (('sbar', speed), ('bbar', shots)):
                i = fields[name]
                want = hud.bar(count, 2) + [hud.GLYPH_TIP_ON if count == 5 else hud.GLYPH_TIP_OFF]
                assert page[i:i + 3] == bytes(want), (name, count)
            for i, letter in enumerate('EXTRA'):
                j = fields[f'extra{i}']
                assert page[j - 1] == ord(letter)
                assert page[j] == (hud.GLYPH_LIT if letters >> i & 1 else hud.GLYPH_SLOT)
    print('PASS both HUD pages track the weapon, five-tick upgrades and EXTRA lamps')


def combat_hud(disk, labels):
    """The two pages must agree even if the warning and NOVA overlap and
    the equipped gun changes while its label is hidden."""
    L = a2test.labels(labels, strip=True)
    places, _, fields = hud.layout()
    steps = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', 99), L.until('game_tick', 3000)]
    cases = [(1, 45, 10, 0), (3, 10, 9, 0), (4, 90, 8, 0), (4, 60, 25, 1),
             (4, 150, 25, 0), (4, 121, 25, 0), (4, 120, 25, 0), (4, 91, 9, 0),
             (4, 30, 9, 2), (4, 1, 1, 2), (0, 0, 25, 2)]
    for chain, remaining, spread, gun in cases:
        for _ in range(2):
            steps += [L.until('render', 12), L.poke('chain', chain), L.poke('nova_t', remaining),
                      L.poke('boss_t', spread), L.poke('weapon', gun), L.until('render_done', 12)]
        steps.append(L.peek('hud_seen', 2 * len(places)))
    r = a2test.run(disk, steps, iie=True)
    for k, (chain, remaining, spread, gun) in enumerate(cases):
        seen = r.mem(L['hud_seen'], 2 * len(places), k)
        for page in (seen[:len(places)], seen[len(places):]):
            lamps = (hud.GLYPH_WARN_L, hud.GLYPH_WARN_R) if spread <= 9 else (32, 32)
            assert page[18:22] == b'DOOM' and (page[17], page[22]) == lamps
            assert page[31:33] == (bytes(hud.bar(chain, 2)) if 0 < chain < 4 else b'  ')
            i = fields['gun'] - 3
            assert page[i:i + 4] == (b'NOVA' if chain == 4 else f'GUN{1 + gun}'.encode())
            if chain == 4:
                assert page[i - 4:i] == bytes(hud.timer(remaining, 150))
    print('PASS both pages: boss warning, chain, NOVA countdown and gun pickup underneath')


def countdowns(disk, labels):
    """Four bonuses switch independently between a meter and the last 3 s."""
    L = a2test.labels(labels, strip=True)
    places, _, fields = hud.layout()
    steps = boot(L)
    timers = [('mult_t', 'mbar'), ('autofire_t', 'abar'), ('shield_t', 'shbar'), ('freeze_t', 'fbar')]
    values = (2700, 257, 256, 91, 90, 61, 60, 31, 30, 1, 0)
    cases = [[values[(k + 2 * j) % len(values)] for j in range(4)] for k in range(len(values))]
    for times in cases:
        for _ in range(2):
            steps.append(L.until('render', 10))
            for (name, _), t in zip(timers, times):
                steps.extend(L.poke(name, t.to_bytes(2, 'little')))
            steps += [L.until('render_done', 10)]
        steps.append(L.peek('hud_seen', 2 * len(places)))
    r = a2test.run(disk, steps, iie=True)
    for k, times in enumerate(cases):
        seen = r.mem(L['hud_seen'], 2 * len(places), k)
        for (name, field), t in zip(timers, times):
            seconds = 1 if t <= 30 else 2 if t <= 60 else 3
            want = [hud.GLYPH_WARN_L, ord('0') + seconds, ord('S'), hud.GLYPH_WARN_R] \
                if 1 <= t <= 90 else hud.bar(min(8, (t + 255) // 256), 4)
            for base in (0, len(places)):
                i = base + fields[field]
                assert seen[i:i + 4] == bytes(want), (name, t, base, seen[i:i + 4])
    print('PASS 4 independent countdowns, all boundaries and both pages')


def right_edge(disk, labels):
    """Bug hunt 2026-10-30: at cell 105 the ship's third byte was the right
    wall's first; leaving, it cut a notch in it. Both pages' walls stay the
    texture after the ship went to SHIP_MAX and back."""
    L = a2test.labels(labels, strip=True)
    steps = [*boot(L), 'wait:100', L.poke('ship_c', M.SHIP_MAX), 'wait:60', L.poke('ship_c', 40),
             'wait:60', L.until('render_done', 60), 'peek:2000:8192', 'peek:4000:8192']
    r = a2test.run(disk, steps, iie=True)
    tile = walls.tile(0)
    for base in (0x2000, 0x4000):
        page = r.mem(base, 8192)
        for y in range(160, 192):
            if y // 8 in [r for c, r, _ in hud.WALL if c == hud.RIGHT]:   # (a HUD row there)
                continue
            want = bytes(tile[y - 128][4:])
            assert page[hgr_offset(y) + 36:hgr_offset(y) + 40] == want, (hex(base), y)
    print('PASS the right wall intact after the ship at the edge (SHIP_MAX)')


def messages(disk, labels):
    """LEVEL n for every size of n (bug hunt 6: the hundreds were loop mod
    10, wrong past level 1 000), up to the last loop (it saturates at 255)."""
    L = a2test.labels(labels, strip=True)
    cases = [(0, 0), (8, 0), (97, 0), (98, 0), (0, 9), (98, 9), (50, 120), (99, 254), (99, 255)]
    steps = [*boot(L)]
    for level, loop in cases:
        steps += [L.poke('phase', 0), 'wait:6', L.poke('level', level), L.poke('loop', loop),
                  L.poke('clear_t', 200), L.poke('phase', 1), 'wait:20', L.peek('msg_text', 12)]
    r = a2test.run(disk, steps, iie=True)
    for k, (level, loop) in enumerate(cases):
        got = r.mem(L['msg_text'], 12, k)
        want = level_text({'level': level, 'loop': loop})
        assert got == want, (level, loop, got, want)
    print(f'PASS LEVEL message: {", ".join(level_text(dict(level=l, loop=p)).decode().strip()[6:] for l, p in cases)}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--disk', type=Path, default=ROOT.parent / 'dist/WARGALAGAII.po')
    ap.add_argument('--labels', type=Path, default=GAME / 'build/game.lbl')
    ap.add_argument('--frames', type=int, default=120)
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    if not a2test.have_a2shot('screen invariant'):
        return
    right_edge(a.disk, a.labels)
    instruments(a.disk, a.labels)
    combat_hud(a.disk, a.labels)
    countdowns(a.disk, a.labels)
    protection(a.disk, a.labels)
    messages(a.disk, a.labels)
    check(a.disk, a.labels, a.frames, a.seed)
    assert M.PASS in check(a.disk, a.labels, 120, a.seed, every=9, start=7), 'flypast drawn'
    assert M.KAMI in check(a.disk, a.labels, 80, a.seed, every=9, start=3), 'kamikaze drawn'
    check(a.disk, a.labels, 80, a.seed, every=9, start=2)      # big aliens (sway, dives, shots)
    check(a.disk, a.labels, 30, a.seed, every=17, start=2, cheats=[('mode', M.EASY)])
    for level in (24, 74, 99):  # RAY opening, MOTH reinforcements, DOOM descent
        check(a.disk, a.labels, 75, a.seed, every=9, start=level, cheats=[('boss_hp', 20)])
    check(a.disk, a.labels, 240, a.seed, every=11, start=24)   # the boss, its fall
    check(a.disk, a.labels, 60, a.seed, every=5, start=0, hurry=True)   # the saucer
    # lot 14: remixed squadrons, an event's name (seed: one early on), every module
    check(a.disk, a.labels, 150, 3, every=11, start=9, remix=True)
    # Meteor Storm, all of it (lot 11: gauge, distance bar, prize, both wiped after)
    check(a.disk, a.labels, 330, a.seed, every=11, start=3, cheats=[('subgame', 1)])
    # A busy frame may advance logic twice. Leave headroom before the title.
    check(a.disk, a.labels, 120, a.seed, every=18, demo=True)


if __name__ == '__main__':
    main()
