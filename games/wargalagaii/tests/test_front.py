#!/usr/bin/env python3
"""WARGALAGA II lot 9: the title screen, the attract mode, the records.

    title       page 1 = tools/title.py's picture over the menu; J switches
                keyboard / joystick, H the help, another key the menu
    idle        menu, then the high scores, then the demo
    demo        the attract mode's game == tools/model.py fed src/demo.inc,
                from level 1 to its end (then the title); a key or a button
                stops it at once, and the demo's score is no record
    record      a game's score enters the table (tools/records.py's rules):
                initials typed, HIGHSCORES written then read back; with the
                stick (letters picked up / down, the button), on a
                write-protected disk (an error, the table kept in memory)

    tests/test_front.py --disk ../../dist/WARGALAGAII.po --labels build/game.lbl
"""
import argparse
import os
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / 'wargalagaii'
sys.path.insert(0, str(ROOT.parent / 'dev/tools'))
sys.path.insert(0, str(GAME / 'tools'))
import a2test
from boot import launch
from block import Block
from hgr_tables import hgr_offset
import demo
import model as M
import records as R
import sprites
import test_screen

PANEL_TOP = 88                       # front.s
MENU, SCORES, HELP, ENTRY = range(4)
GLYPHS = test_screen.font()
# Until the menu waits (fr_loop): the first HIGHSCORES read takes ~60 frames,
# more or less a disk turn depending on where the code before it sits.
START = lambda L: [L.until('main', 3000), L.until('front_main', 3000), L.until('fr_loop', 300), 'wait:2']


def text_at(page, line, col, text):
    """True when page 1 shows text at (line, column), glyphs as glyph_sta."""
    return all(page[hgr_offset(8 * line + r) + col + k] == GLYPHS[ord(ch)][r]
               for k, ch in enumerate(text) for r in range(8))


def records_model():
    t = R.DEFAULTS
    assert [s for _, s, _ in t] == sorted((s for _, s, _ in t), reverse=True)
    assert R.rank(t, 50001) == 0 and R.rank(t, 50000) == 1, 'an equal score goes below'
    assert R.rank(t, 2000) is None and R.rank(t, 2001) == 7
    new = R.insert(t, 'XYZ', 19999, 7)
    assert new[4] == ('XYZ', 19999, 7) and new[5] == t[4] and len(new) == R.REC_N
    assert R.decode(R.encode(new, 1)) == (new, 1)
    assert R.level_reached(6, 0) == 7 and R.level_reached(99, 2) == 255 and R.level_reached(54, 2) == 255
    assert R.level_reached(53, 2) == 254
    print('PASS records rules: order, ties below, insert, file round trip, level reached')


def title(disk, L):
    hgr = (GAME / 'build/title.hgr').read_bytes()
    steps = START(L) + [L.peek('fr_panel'), 'peek:2000:8192', 'peek:C01A', 'peek:C01C', 'peek:C01D',
                        'key:J', 'wait:20', L.peek('joy_mode'), 'peek:2000:8192',
                        'key:H', 'wait:20', L.peek('fr_panel'), 'peek:2000:8192',
                        'key:Q', 'wait:20', L.peek('fr_panel'), 'key:J', 'wait:20', L.peek('joy_mode')]
    r = a2test.run(disk, steps, iie=True)
    page = r.mem(0x2000, 8192, 0)
    assert r.mem(L['fr_panel'], 1, 0)[0] == MENU
    assert not r.mem(0xC01A, 1)[0] & 0x80 and not r.mem(0xC01C, 1)[0] & 0x80 and r.mem(0xC01D, 1)[0] & 0x80, \
        'HGR page 1 shown'
    for y in range(PANEL_TOP):
        a = hgr_offset(y)
        assert page[a:a + 40] == hgr[a:a + 40], f'title row {y}'
    assert text_at(page, 12, 6, 'RETURN OR FIRE TO PLAY') and text_at(page, 14, 22, 'KEYBOARD')
    assert text_at(page, 13, 6, '1-4  BOSS PRACTICE  25/50/75/100')
    assert text_at(page, 15, 22, 'ON ') and text_at(page, 20, 9, 'WAR     50000  L 10')
    assert r.mem(L['joy_mode'], 1, 0)[0] == 1 and text_at(r.mem(0x2000, 8192, 1), 14, 22, 'JOYSTICK')
    help_page = r.mem(0x2000, 8192, 2)
    assert r.mem(L['fr_panel'], 1, 1)[0] == HELP and text_at(help_page, 11, 2, '<- -> OR J L MOVE, Z X FINE AIM')
    assert text_at(help_page, 23, 2, 'STICK HALF WAY FOR FINE AIM')
    assert text_at(help_page, 14, 2, '4 FAST KILLS FOR NOVA, HOLD FIRE')
    assert text_at(help_page, 20, 2, 'GAME OVER: R RESTART, C CONTINUE')
    assert text_at(page, 17, 22, 'FALCON') and text_at(page, 18, 11, 'BALANCED')
    assert text_at(help_page, 19, 2, 'BREAK ITS SIDE GUNS OR HIT THE CORE')
    assert text_at(r.mem(0x2000, 8192, 2), 13, 2, 'HOLD TO FIRE IN EASY OR WITH AUTO')
    assert text_at(r.mem(0x2000, 8192, 2), 21, 2, 'P OR BUTTON 1    PAUSE / RESUME')
    assert r.mem(L['fr_panel'], 1, 2)[0] == MENU and r.mem(L['joy_mode'], 1, 1)[0] == 0
    print('PASS title: the picture (LZ4FH) on page 1, the menu, J joystick / keyboard, H help, a key: menu')


def guide(disk, L):
    """All three pages should be readable using the actual game graphics."""
    steps = START(L) + [L.peek('fi_order', 36)]
    for key in 'Bbbb':
        steps += ['key:' + key, 'wait:22', L.peek('fr_panel'), 'peek:2000:8192']
    r = a2test.run(disk, steps + ['key:\\e', 'wait:20', L.peek('fr_panel')], iie=True, timeout=600)
    order = r.mem(L['fi_order'], 36)
    assert sorted(order) == [*range(len(M.KINDS)), 255]
    assert len(set(tuple(sum(sprites.icon_bytes(i), [])) for i in range(len(M.KINDS)))) == len(M.KINDS)
    assert [r.mem(L['fr_panel'], 1, i)[0] for i in range(5)] == [5, 6, 7, 5, MENU]
    for i, kind in enumerate(order):
        if kind == 255:
            continue
        page = r.mem(0x2000, 8192, i // 12)
        x, y = 2 + 20 * (i // 6 % 2), 97 + 16 * (i % 6)
        assert text_at(page, 11, 3, 'BONUS ' + str(1 + i // 12) + '/3')
        for row, pixels in enumerate(sprites.icon_bytes(kind)):
            addr = hgr_offset(y + row) + x
            assert page[addr:addr+2] == bytes(pixels), (kind, row)
        name = M.PICK_TEXT[kind].center(12)
        for row in range(8):
            addr = hgr_offset(y + 3 + row) + x + 3
            assert page[addr:addr+12] == bytes(GLYPHS[ord(ch)][row] for ch in name), (name, row)
    assert r.mem(0x2000, 8192, 0) == r.mem(0x2000, 8192, 3)
    print('PASS B cycles all 35 pickup icons and labels, ESC returns to the menu')


def practice(disk, L):
    """Each number opens one boss. Quitting, losing and winning return to
    the menu without records or unlocks, even with a qualifying score."""
    steps = START(L) + [L.peek('rec_buf', R.REC_SIZE)]
    for key in '1234':
        steps += ['key:' + key, L.until('game_tick', 600), L.peek('level'), L.peek('boss_hp'),
                  L.peek('boss_gun', 2), L.peek('practice'), L.poke('score', 0x95, 2),
                  L.until('render_done', 60), L.peek('iobuf', 1008), L.peek('cur_big', 756)]
        if key == '1':
            steps += [L.poke('boss_hp', 1), L.poke('shot_y', M.BOSS_Y + M.SHOT_DY),
                      L.poke('shot_c', M.BOSS_X0 + M.BOSS_CORE0), 'wait:110', L.peek('msg_text', 12)]
        elif key == '3':
            steps += [L.poke('ship_state', 1), L.poke('lives', 0)]
        else:
            steps += ['wait:20', 'key:\\e']
        steps += [L.until('front_main', 800), L.until('fr_loop', 400), 'wait:12', L.peek('fr_panel'),
                  L.peek('rec_buf', R.REC_SIZE), L.peek('start_level')]
    steps += ['key:\\r', *launch(L), L.peek('level'), L.peek('practice')]
    r = a2test.run(disk, steps, iie=True, timeout=600)
    assert r.mem(L['msg_text'], 12) == b' BOSS DOWN  '
    for i, level in enumerate(M.BOSS_LEVELS):
        assert r.mem(L['level'], 1, i)[0] == level
        assert r.mem(L['practice'], 1, i)[0] == 1
        assert r.mem(L['boss_hp'], 1, i)[0] == 60 + 20 * i
        assert r.mem(L['boss_gun'], 2, i) == bytes([M.GUN_HP] * 2)
        got = r.mem(L['iobuf'], 1008, i) + r.mem(L['cur_big'], 756, i)
        want = bytes(b for shift in sprites.boss_shapes(i)[1] for row in shift for b in row)
        assert got == want, ('boss', level + 1, 'seven shifts')
        assert r.mem(L['fr_panel'], 1, i)[0] == MENU and r.mem(L['start_level'], 1, i)[0] == 0
        assert r.mem(L['rec_buf'], R.REC_SIZE, i + 1) == r.mem(L['rec_buf'], R.REC_SIZE)
    assert r.mem(L['level'], 1, 4)[0] == r.mem(L['practice'], 1, 4)[0] == 0
    print('PASS 1-4 practise each boss, BOSS DOWN / ESC / loss return, records and modes intact, restart at L1')


def idle(disk, L):
    """Nobody: menu (~10 s), scores (~8 s), the demo."""
    r = a2test.run(disk, START(L) + ['wait:700', L.peek('fr_panel'), 'peek:2000:8192',
                                     L.until('demo_init', 900), L.peek('demo')], iie=True)
    page = r.mem(0x2000, 8192)
    assert r.mem(L['fr_panel'], 1)[0] == SCORES and text_at(page, 11, 10, 'HIGH SCORES  EASY')
    for k, (name, score, level) in enumerate(R.DEFAULTS):
        assert text_at(page, 13 + k, 6, f'{k + 1}. {name}  {score:8d}  L{level:3d}'), (k, name)
    print('PASS idle title: menu, then the high scores (defaults), then the demo')


def state_names(L):
    names = [n for n in M.Game().state() if n != 'prng']
    return names, Block(L, {n: len(v) for n, v in M.Game().state().items() if n != 'prng'})


def demo_oracle(disk, L):
    """The whole demo == the model: the script's moves, fire held, then the
    steps past its end (no input) until the title."""
    names, blk = state_names(L)
    checkpoints = []
    # Sample inside the second flypast, away from the gap between waves.
    for refreshes in (400, 800, 900, 820, 1080):
        checkpoints += [f'wait:{refreshes}', L.peek('level'), L.peek('lkind'), L.peek('a_state', M.NALIENS)]
    r = a2test.run(disk, [L.until('main', 3000), L.until('demo_init', 4000), L.peek('step_count', 2),
                          *checkpoints,
                          L.until('front_main', 7000), L.peek('step_count', 2),
                          *blk.peeks(), L.peek('prng_lo', 2), L.peek('demo_end'),
                          'wait:60', L.peek('fr_panel'), 'key: ', 'wait:40',
                          L.peek('level'), L.peek('demo')], iie=True, timeout=600)
    assert [r.mem(L['level'], 1, k)[0] for k in range(5)] == [0, 2, 3, 7, 24]
    assert [r.mem(L['lkind'], 1, k)[0] for k in range(5)] == [M.NORMAL, M.BIG, M.KAMIKAZE, M.BONUS, M.BOSS]
    assert M.PASS in r.mem(L['a_state'], M.NALIENS, 3), 'the bonus stage actually displays passing aliens'
    assert r.mem(L['level'], 1, 5) == b'\0' and r.mem(L['demo'], 1) == b'\0', 'a real game starts at level 1'
    n = int.from_bytes(r.mem(L['step_count'], 2, 1), 'little') - int.from_bytes(r.mem(L['step_count'], 2, 0), 'little')
    script = demo.decode(bytes(int(v[1:], 16) for line in (GAME / 'src/demo.inc').read_text().split('demo_script:')[1].splitlines()
                               if line.strip().startswith('.byte') for v in line.split()[1].split(',')))
    assert len(script) == demo.DEMO_STEPS and r.mem(L['demo_end'], 1)[0] == 1
    assert demo.DEMO_STEPS < n <= demo.DEMO_STEPS + 2, n
    game = M.Game(0)
    kinds = set()
    for k in range(n):
        if k < len(script):
            demo.play(game, script[k])
        else:
            game.step(0, False, False)
        kinds.add(game.lkind)
    got, state = blk.read(r), game.state()
    for name in names:
        have = got[name]
        assert have == state[name], f'{name}: 6502 {have.hex()} model {state[name].hex()}'
    assert r.mem(L['prng_lo'], 2) == state['prng']
    assert r.mem(L['fr_panel'], 1)[0] == MENU, 'the demo is no record'
    assert kinds == {M.NORMAL, M.BIG, M.KAMIKAZE, M.BONUS, M.BOSS} and not game.game_over, kinds
    print(f'PASS demo: {n} steps == model (level {game.level + 1}, score {game.score}, '
          f'{game.lives} lives), then the title')


def demo_stop(disk, L):
    for refreshes, how in ((300, ['key:A']), (300, ['btn:0,1', 'wait:4', 'btn:0,0']),
                           (300, ['btn:1,1', 'wait:4', 'btn:1,0']),
                           (2950, ['key:A']), (2950, ['btn:0,1', 'wait:4', 'btn:0,0'])):
        r = a2test.run(disk, [L.until('main', 3000), L.until('demo_init', 4000), f'wait:{refreshes}', *how,
                              L.until('front_main', 30), 'wait:60', L.peek('fr_panel'), L.peek('score', 4)],
                       iie=True)
        assert r.mem(L['fr_panel'], 1)[0] == MENU and r.mem(L['score'], 4) != b'\0\0\0'
    print('PASS demo stopped by a key, by the button: the title, no record')


def play_and_quit(L, score, level, loop='rn_loop'):
    """From the menu: play, poke the score and level, ESC: the title, until
    its loop (the initials': rn_loop; the menu's: fr_loop). (Not a fixed
    wait: reading HIGHSCORES again takes ~60 frames.)"""
    return ['key:\\r', *launch(L), 'wait:30', L.poke('score', score & 255),
            L.poke('score', score >> 8 & 255, 1), L.poke('score', score >> 16, 2), L.poke('level', level),
            'key:\\e', L.until('front_main', 300), L.until('fb_wait', 300), 'key: ',   # GAME BONUSES
            L.until(loop, 300)]


def record_keyboard(disk, L):
    want = R.encode(R.insert(R.DEFAULTS, 'XYZ', 19999, 7))
    steps = START(L) + play_and_quit(L, 0x019999, 6) + [L.peek('fr_panel'), 'peek:2000:8192']
    steps += ['key:X', 'wait:6', 'key:Q', 'wait:6', 'key:\\<', 'wait:6', 'key:Y', 'wait:6', 'key:Z',
              'wait:200', L.peek('fr_panel'),
              L.peek('rec_buf', R.REC_SIZE), L.peek('rec_err'), 'peek:2000:8192']
    # read back: the table in memory spoilt, then a game (score 0) and ESC
    steps += [L.poke('rec_state', 0), L.poke('rec_buf', 0), L.poke('rec_buf', ord('Q'), 3)]
    steps += play_and_quit(L, 0, 0, 'fr_loop') + [L.peek('fr_panel'), L.peek('rec_buf', R.REC_SIZE)]
    r = a2test.run(disk, steps, iie=True, timeout=300)
    assert r.mem(L['fr_panel'], 1, 0)[0] == ENTRY
    page = r.mem(0x2000, 8192, 0)
    assert text_at(page, 12, 14, 'NEW RECORD!') and text_at(page, 14, 14, '   19999  L  7'), 'entry panel'
    assert r.mem(L['fr_panel'], 1, 1)[0] == SCORES and text_at(r.mem(0x2000, 8192, 1), 17, 6, '5. XYZ     19999  L  7')
    assert r.mem(L['rec_buf'], R.REC_SIZE, 0) == want and r.mem(L['rec_err'], 1)[0] == 0
    assert r.mem(L['fr_panel'], 1, 2)[0] == MENU, 'score 0: no record'
    assert r.mem(L['rec_buf'], R.REC_SIZE, 1) == want, 'HIGHSCORES read back'
    print('PASS record, keyboard: 19999 at level 7 -> 5th, X Q <- Y Z typed (XYZ), HIGHSCORES written and read back')


def record_stick(disk, L):
    """Joystick chosen on the title; a write-protected disk: the controls
    and the record can't be saved (error $2B), the table stays in memory."""
    want = R.encode(R.insert(R.DEFAULTS, 'BZA', 123456, 100), 1, medals=0b11011)
    down = ['joy:0,1', 'wait:4', 'joy:0,0', 'wait:4']
    up = ['joy:0,-1', 'wait:4', 'joy:0,0', 'wait:4']
    btn = ['btn:0,1', 'wait:4', 'btn:0,0', 'wait:4']
    steps = START(L) + ['key:J', 'wait:20'] + play_and_quit(L, 0x123456, 99)
    steps += [L.peek('rec_err'), L.peek('fr_panel')] + down + btn + up + btn + btn
    steps += ['wait:200', L.peek('fr_panel'), L.peek('rec_buf', R.REC_SIZE), L.peek('rec_err')]
    # A fresh sync must retry the unsaved record, even without another edit.
    steps += [L.poke('rec_err', 0), 'key:\\r', *launch(L), L.peek('rec_err')]
    os.environ['POM2_MEDIA_WRITE_DEFAULT'] = 'protected'   # (a2shot has no --wp)
    try:
        r = a2test.run(disk, steps, iie=True, timeout=300)
    finally:
        del os.environ['POM2_MEDIA_WRITE_DEFAULT']
    assert r.mem(L['rec_err'], 1, 0)[0] == 0x2B, 'the controls: write-protected'
    assert r.mem(L['fr_panel'], 1, 0)[0] == ENTRY and r.mem(L['fr_panel'], 1, 1)[0] == SCORES
    assert r.mem(L['rec_buf'], R.REC_SIZE) == want, r.mem(L['rec_buf'], R.REC_SIZE)
    assert r.mem(L['rec_err'], 1, 1)[0] == 0x2B
    assert r.mem(L['rec_err'], 1, 2)[0] == 0x2B, 'the next game retries the failed save'
    print('PASS record, stick: B Z A picked, 1st at level 100; write-protected disk: error $2B, '
          'table kept in memory')


def legacy_scores(disk, L, version):
    """Put a previous one-board file on a private disk and upgrade on save."""
    import tempfile
    table = [('OLD', 998877, 255)] + R.DEFAULTS[1:]
    legacy = b'W\x01\x0a' + b''.join(name.encode() + R.bcd(score)[:3] + bytes([level])
                                      for name, score, level in table)
    legacy = legacy.ljust(64, b'\0')
    if version == 2:
        legacy = b'W\x02' + R.encode(table, 10)[2:67]
    if version == 3:
        legacy = b'W\x03' + R.encode(table, 10)[2:R.REC_MEDALS]
    assert R.decode(legacy) == (table, 10)
    data = bytearray(disk.read_bytes())
    # A ProDOS seedling file. Follow its directory key, not the copy in WG2.AUX.
    entry = data.index(b'\x1aHIGHSCORES', 1024, 1536)
    block = int.from_bytes(data[entry+17:entry+19], 'little') * 512
    assert data[block:block+R.REC_SIZE] == R.encode(R.DEFAULTS)
    data[entry+21:entry+24] = len(legacy).to_bytes(3, 'little')
    data[block:block+len(legacy)] = legacy
    with tempfile.TemporaryDirectory() as tmp:
        old = Path(tmp) / 'legacy.po'
        old.write_bytes(data)
        steps = START(L) + [L.peek('rec_buf', R.REC_SIZE), L.peek('mode'), 'key:M', 'wait:20',
                            'key:\\r', *launch(L), L.peek('hi_score', 4), 'wait:12',
                            L.poke('rec_state', 0), L.poke('rec_buf', 0), 'key:\\e', L.until('fb_wait', 600),
                            'key: ', L.until('fr_loop', 600), L.peek('rec_buf', R.REC_SIZE)]
        r = a2test.run(old, steps, iie=True, timeout=300)
    assert r.mem(L['rec_buf'], R.REC_SIZE, 0) == R.encode(table, 10)
    assert r.mem(L['mode'], 1)[0] == M.NORMAL
    assert r.mem(L['hi_score'], 4) == R.bcd(R.DEFAULTS[0][1]), 'HARD has its own table'
    boards, settings = R.decode_all(r.mem(L['rec_buf'], R.REC_SIZE, 1))
    assert settings == 18 and boards == [R.DEFAULTS, table, R.DEFAULTS, R.DEFAULTS]
    print(f'PASS v{version} migration: names, levels and settings preserved on the NORMAL board')


def arcade_controls(disk, L):
    """Latch fire in NORMAL, steer, then retry with a seven-digit record."""
    steps = START(L) + ['key:M', 'wait:20', 'key:\\r', *launch(L),
                        'key:A', 'wait:18', L.peek('trigger'), L.peek('ship_c'), 'press:L', 'wait:12',
                        L.peek('ship_c'), L.peek('shot_y', 10), L.peek('hud_seen', 128),
                        'press:J', 'wait:12', L.peek('ship_c'), 'key:A', 'wait:8', L.peek('trigger'),
                        L.poke('game_over', 1), L.poke('score', 0x01, 3), 'key:R', L.until('rn_loop', 600),
                        'key:A', 'wait:6', 'key:B', 'wait:6', 'key:C', *launch(L, 900),
                        L.peek('rec_buf', R.REC_SIZE), L.peek('hi_score', 4), L.peek('score', 4),
                        L.peek('lives'), L.peek('mode'), L.peek('retry')]
    r = a2test.run(disk, steps, iie=True, timeout=300)
    assert r.mem(L['trigger'], 1, 0)[0] and not r.mem(L['trigger'], 1, 1)[0]
    assert r.mem(L['hud_seen'], 128)[34] == ord('A') and any(r.mem(L['shot_y'], 10))
    a, b, c = [r.mem(L['ship_c'], 1, i)[0] for i in range(3)]
    assert a < b > c
    assert r.mem(L['rec_buf'], R.REC_SIZE) == R.encode(R.insert(R.DEFAULTS, 'ABC', 1000000, 1), 8, medals=1 << 9)
    assert r.mem(L['hi_score'], 4) == R.bcd(1000000) and r.mem(L['score'], 4) == bytes(4)
    assert r.mem(L['lives'], 1)[0] == M.LIVES and r.mem(L['mode'], 1)[0] == M.NORMAL
    assert not r.mem(L['retry'], 1)[0]
    print('PASS A locks fire through steering, R records 1000000 before restarting in NORMAL')


def distinct_records(disk, L):
    """Make two records, then force a fresh ProDOS read of all four boards."""
    steps = START(L) + play_and_quit(L, 0x098765, 6)
    steps += ['key:Z', 'wait:6', 'key:A', 'wait:6', 'key:P', 'wait:200',
              'key:Q', 'wait:20', 'key:M', 'wait:20']
    steps += play_and_quit(L, 0x065432, 3)
    steps += ['key:R', 'wait:6', 'key:A', 'wait:6', 'key:Y', 'wait:200',
              L.peek('rec_err'), 'peek:2000:8192', L.poke('rec_state', 0), L.poke('rec_buf', 0)]
    steps += play_and_quit(L, 0, 0, 'fr_loop') + [L.peek('rec_buf', R.REC_SIZE)]
    r = a2test.run(disk, steps, iie=True, timeout=300)
    assert not r.mem(L['rec_err'], 1)[0]
    assert text_at(r.mem(0x2000, 8192), 11, 10, 'HIGH SCORES  NORMAL')
    boards, settings = R.decode_all(r.mem(L['rec_buf'], R.REC_SIZE))
    assert settings == 8
    assert boards == [R.insert(R.DEFAULTS, 'ZAP', 98765, 7), R.insert(R.DEFAULTS, 'RAY', 65432, 4),
                      R.DEFAULTS, R.DEFAULTS]
    print('PASS records: distinct EASY and NORMAL winners survive reload, HARD and ACE intact')


def repeat_fire(disk, L):
    """Sample logic steps, including the first one, without consuming keypress time."""
    for kind in ('demo', 'latched', 'easy', 'auto'):
        if kind == 'demo':
            steps = [L.until('main', 3000), L.until('demo_init', 4000), L.until('game_tick', 80)]
        else:
            steps = START(L)
            if kind != 'easy':
                steps += ['key:M', 'wait:20']
            steps += ['key:\\r', *launch(L), 'btn:0,1' if kind == 'easy' else 'press:A']
            if kind == 'auto':
                steps += [L.poke('autofire_t', 65)]
        steps += [L.until('logic_step', 15), L.until('logic_done', 15), L.peek('shot_y', M.MAX_SHOTS)] * 19
        r = a2test.run(disk, steps, iie=True)
        shots = [k+1 for k in range(19) if M.SHOT_Y0 in r.mem(L['shot_y'], M.MAX_SHOTS, k)]
        assert shots == ([1, 5, 9, 13, 17] if kind == 'auto' else [1, 7, 13, 19]), (kind, shots)
    print('PASS immediate shot, demo / A / EASY every six steps, AUTO FIRE every four')


def retry_fire(disk, L):
    for key, level in (('1', 24), ('\\r', 0)):
        start = [L.until('game_tick', 600)] if level else launch(L)
        steps = START(L) + ['key:' + key, *start, 'key:A', 'wait:16',
                            L.until('game_tick', 10), L.poke('game_over', 1), 'key:R',
                            L.until('front_main', 600), *start, L.peek('trigger'),
                            L.peek('level'), L.until('logic_done', 10), L.peek('shot_y', M.MAX_SHOTS)]
        r = a2test.run(disk, steps, iie=True)
        assert r.mem(L['trigger'], 1)[0] and r.mem(L['level'], 1)[0] == level
        assert M.SHOT_Y0 in r.mem(L['shot_y'], M.MAX_SHOTS)
    print('PASS R keeps A and fires immediately in a practice rematch and a new game')


def modes(disk, L):
    """The first disk offers every mode. Persist NORMAL and reload it."""
    steps = START(L) + [L.peek('mode'), 'peek:2000:8192', L.poke('rec_dirty', 255)]
    for _ in range(5):
        steps += ['key:M', 'wait:20', L.peek('mode'), 'peek:2000:8192']
    steps += [L.peek('rec_dirty'), 'key:\\r', *launch(L), 'wait:30',
              L.peek('dive_gap'), L.peek('rec_dirty'), L.poke('rec_state', 0), L.poke('rec_buf', 0, 2),
              'key:\\e', L.until('front_main', 300), L.until('fb_wait', 600), 'key: ',
              L.until('fr_loop', 300), L.peek('mode'), L.peek('rec_buf', 3)]
    r = a2test.run(disk, steps, iie=True, timeout=300)
    for k, name in enumerate(('EASY', 'NORMAL', 'HARD', 'ACE', 'EASY', 'NORMAL')):
        assert r.mem(L['mode'], 1, k)[0] == M.MODES[k % 4]
        assert text_at(r.mem(0x2000, 8192, k), 16, 22, name.ljust(6)), name
    assert r.mem(L['rec_dirty'], 1, 0)[0] and not r.mem(L['rec_dirty'], 1, 1)[0], 'dirty until saved'
    assert r.mem(L['dive_gap'], 1)[0] == M.level_params(0, 0)[0]
    assert r.mem(L['mode'], 1, 6)[0] == M.NORMAL and r.mem(L['rec_buf'], 3)[2] == 8
    print('PASS modes: all four selectable from boot, NORMAL used in play and read back')


def bonuses(disk, L):
    """Lot 10, GAME BONUSES (Warblade's end of game): credits x 10, rank x
    10 000, perfect bonus levels x 5 000, added to the score before the
    records: 1 000 + 1 230 + 70 000 + 10 000 = 82 230, a record (1st)."""
    steps = START(L) + ['key:\\r', *launch(L), 'wait:30', L.poke('score', 0x00),
                        L.poke('score', 0x10, 1), L.poke('score', 0, 2), L.poke('credits', 0x23),
                        L.poke('credits', 0x01, 1), L.poke('rank', 7), L.poke('perfects', 2)]
    retry = steps + [L.poke('game_over', 1), 'key:R', L.until('rn_loop', 600),
                     L.peek('score', 4), 'peek:2000:8192']
    steps += ['btn:0,1', 'key:\\e', L.until('front_main', 300), L.until('fb_wait', 600), 'wait:10',
              L.peek('fr_panel'), 'peek:2000:8192', L.peek('score', 4), 'btn:0,0', 'wait:6', 'btn:0,1',
              L.until('rn_loop', 300), L.peek('fr_panel')]
    r = a2test.run(disk, steps, iie=True, timeout=300)
    page = r.mem(0x2000, 8192)
    assert r.mem(L['fr_panel'], 1, 0)[0] == 4 and text_at(page, 11, 14, 'GAME BONUSES')
    def line(label, count, times, amount):     # front.s: columns 4, 17-20, 22, 30-37
        return f'{label:<13}{count:>4} {times:<7} {amount:>8}'
    for row, text in ((13, line('CASH LEFT', '123', 'X 10', '1230')),
                      (14, line('RANK', '7', 'X 10000', '70000')),
                      (15, line('PERFECTS', '2', 'X 5000', '10000')),
                      (17, line('BONUS POINTS', '', '', '81230')), (19, line('SCORE', '', '', '82230'))):
        assert text_at(page, row, 4, text), (row, text)
    assert r.mem(L['score'], 4) == bytes([0x30, 0x22, 0x08, 0x00]), r.mem(L['score'], 4).hex()
    assert r.mem(L['fr_panel'], 1, 1)[0] == ENTRY, 'a record with the bonuses'
    quick = a2test.run(disk, retry, iie=True, timeout=300)
    assert quick.mem(L['score'], 4) == r.mem(L['score'], 4), 'retry pays the same bonuses'
    assert text_at(quick.mem(0x2000, 8192), 12, 14, 'NEW RECORD!')
    print('PASS GAME BONUSES: 123 credits, rank 7, 2 perfects: +81 230, score 82 230 -> a record')


def hi_at_start(disk, L):
    """Bug hunt 2026-10-30: HI started every game at 000000 (hi_score was in
    game_vars, cleared by new_game): it is the best record (WAR 50000)."""
    r = a2test.run(disk, START(L) + ['key:\\r', *launch(L), 'wait:10', L.peek('hi_score', 4)],
                   iie=True)
    assert r.mem(L['hi_score'], 4) == bytes((0x00, 0x00, 0x05, 0x00)), r.mem(L['hi_score'], 4).hex()
    print('PASS HI at the start of a game: the best record (50000)')


def ships(disk, L):
    """V goes round the four ships, kept in HIGHSCORES; each starts a game as
    in the model, its modules aboard; a drill keeps the plain ship."""
    look = [L.peek(n) for n in ('lives', 's_level', 'weapon', 'armour')] + [L.peek('mods', 2), L.peek('remix')]
    steps = START(L) + [L.peek('rec_buf', 3), 'peek:2000:8192']
    for _ in range(4):
        steps += ['key:V', 'wait:20', L.peek('rec_buf', 3), 'peek:2000:8192']
    r = a2test.run(disk, steps, iie=True)
    for k in range(5):
        name, *_, text = M.SHIPS[k % 4]
        page = r.mem(0x2000, 8192, k)
        assert r.mem(L['rec_buf'], 3, k)[2] >> 5 & 3 == k % 4
        assert text_at(page, 17, 22, name.ljust(6)) and text_at(page, 18, 11, text.ljust(26)), name
    for k, (name, lives, s_level, weapon, armour, mods, _) in enumerate(M.SHIPS):
        r = a2test.run(disk, START(L) + ['key:V', 'wait:20'] * k + ['key:\\r', L.until('dr_loop', 600), *look,
                                                                   'peek:2000:8192'], iie=True)
        got = [r.mem(L[n], 1)[0] for n in ('lives', 's_level', 'weapon', 'armour')]
        assert got == [lives, s_level, weapon, armour], (name, got)
        assert int.from_bytes(r.mem(L['mods'], 2), 'little') == mods and r.mem(L['remix'], 1) == b'\1', name
        page = r.mem(0x2000, 8192)
        for i, mod in enumerate(M.MODULES):       # draft.s: the build, 3 columns of 4
            if mods >> i & 1:
                assert text_at(page, 16 + i % 4, (3, 15, 27)[i // 4], mod), (name, mod)
    r = a2test.run(disk, START(L) + ['key:V', 'wait:20', 'key:1', L.until('game_tick', 600), *look], iie=True)
    assert r.mem(L['s_level'], 1) == b'\1' and r.mem(L['mods'], 2) == bytes(2) and r.mem(L['remix'], 1) == b'\0'
    print('PASS ships: V goes round ' + ', '.join(s[0] for s in M.SHIPS) + '; lives, S, gun, armour and modules == model')


def keep_going(disk, L):
    """C at GAME OVER: the record first, then the pack again with everything
    carried, a level drawn as the model draws it; not in a drill."""
    put = {'level': 22, 'loop': 1, 's_level': 4, 't_level': 3, 'weapon': 2, 'shot_limit': 9, 'marks': 5,
           'mark_dark': 1, 'extra_bits': 9, 'continues': 1, 'rank': 6}
    fields = [n for n in M.Game().state() if n not in ('prng', 'step_count')]
    blk = Block(L, {n: len(v) for n, v in M.Game().state().items() if n != 'prng'})
    steps = START(L) + ['key:V', 'wait:20', 'key:\\r', *launch(L), 'wait:20', *[L.poke(n, v) for n, v in put.items()],
                        L.poke('credits', 0x35), L.poke('credits', 0x12, 1), L.poke('mods', 0x21), L.poke('mods', 2, 1),
                        L.poke('score', 0), L.poke('score', 0, 1), L.poke('score', 0, 2),
                        L.poke('lives', 0), L.poke('game_over', 1), 'wait:10', 'key:C',
                        L.until('rn_loop', 600), 'key:\\r', L.until('run_start', 900), L.peek('prng_lo', 2),
                        L.until('render_init', 60), *blk.peeks(), L.peek('prng_lo', 2), L.peek('continues'),
                        L.peek('draft'), L.until('game_tick', 60), 'wait:60', L.peek('game_over')]
    r = a2test.run(disk, steps, iie=True, timeout=300)
    old = M.Game()
    for n, v in put.items():
        setattr(old, n, v)
    old.credits, old.mods = 1235, 0x221
    g = M.Game(mode=M.EASY)                      # (a new disk's mode)
    g.prng = int.from_bytes(r.mem(L['prng_lo'], 2, 0), 'little')
    g.carry(old, ship=1)
    got, want = blk.read(r), g.state()
    for n in fields:
        assert got[n] == want[n], f'{n}: 6502 {got[n].hex()} model {want[n].hex()}'
    assert r.mem(L['prng_lo'], 2, 1) == want['prng'] and g.level == 20 and g.score == 2 and g.lives == M.SHIPS[1][1]
    assert r.mem(L['continues'], 1)[0] == 2 and r.mem(L['draft'], 1) == r.mem(L['game_over'], 1) == b'\0'
    r = a2test.run(disk, START(L) + ['key:1', L.until('game_tick', 600), 'wait:20', L.poke('game_over', 1), 'wait:10',
                                     'key:C', 'wait:20', L.peek('game_over'), L.peek('retry'), 'peek:2000:8192'], iie=True)
    assert r.mem(L['game_over'], 1) == b'\1' and r.mem(L['retry'], 1) == b'\0', 'no C in a drill'
    page = r.mem(0x2000, 8192)
    assert not text_at(page, 14, 19, 'CONTINUE') and text_at(page, 15, 19, 'RESTART')
    print('PASS C: level 23 lost, level 21 again with build, guns, credits and marks == model, score 2 (continues); '
          'not in a drill')


def medals(disk, L):
    """Random ends of games: the medals == the model; told, shown, saved."""
    rng = random.Random(14)
    kinds = dict(level=(0, 11, 12, 15, 16, 24, 25, 49, 50, 99), loop=(0, 0, 0, 1, 2, 7), mode=(255, 0, 1, 2),
                 continues=(0, 0, 3), mods=(0, 0, 1, 0xFF, 0x7F, 0xFFF, 0x802), grazes=(0, 39, 40, 100, 4321),
                 novas=(0, 59, 60, 200), score=(0, 999990, 1000000, 34567890), credits=(0, 999, 1000, 9999), ship=range(4))
    cases = [{n: rng.choice(v) for n, v in kinds.items()} for _ in range(40)]
    steps = START(L)
    for c in cases:
        steps += [L.poke(n, c[n]) for n in ('level', 'loop', 'mode', 'continues', 'novas')]
        steps += [L.poke('mods', c['mods'] >> 8 * b & 255, b) for b in range(2)]
        steps += [L.poke('grazes', v, b) for b, v in enumerate(M.bcd(c['grazes'], 2))]
        steps += [L.poke('credits', v, b) for b, v in enumerate(M.bcd(c['credits'], 2))]
        steps += [L.poke('score', v, b) for b, v in enumerate(M.bcd(c['score'], 4))]
        steps += [L.poke('rec_buf', c['ship'] << 5, 2), L.poke('rec_buf', 0, R.REC_MEDALS),
                  L.poke('rec_buf', 0, R.REC_MEDALS + 1), f'call:{L["md_check"]:04X}:5',
                  L.peek('rec_buf', R.REC_SIZE), L.peek('md_new')]
    r = a2test.run(disk, steps, iie=True)
    seen = 0
    for k, c in enumerate(cases):
        g = M.Game()
        for n, v in c.items():
            setattr(g, n, v)
        want = M.medals_won(g, c['ship'])
        got = R.medals(r.mem(L['rec_buf'], R.REC_SIZE, k))
        assert got == want, (c, f'{got:012b}', f'{want:012b}')
        assert r.mem(L['md_new'], 1, k)[0] == bin(want).count('1')
        seen |= want
    assert seen == (1 << len(M.MEDALS)) - 1, f'{seen:012b}'
    # A game that wins two, its bonuses, the page, the file read again.
    steps = START(L) + ['key:\\r', *launch(L), 'wait:20', L.poke('novas', 60), L.poke('grazes', 1, 1), 'key:\\e',
                        L.until('front_main', 300), L.until('fb_wait', 600), 'wait:5', 'peek:2000:8192', 'key: ',
                        'wait:60', 'key:T', 'wait:30', 'peek:2000:8192', 'key:Q', 'wait:20', 'key:\\r', *launch(L),
                        L.poke('rec_state', 0), L.poke('rec_buf', 0), 'key:\\e', L.until('fb_wait', 900), 'wait:5',
                        'peek:2000:8192', L.peek('rec_buf', R.REC_SIZE), L.peek('rec_err')]
    r = a2test.run(disk, steps, iie=True, timeout=300)
    told, page, again = (r.mem(0x2000, 8192, k) for k in range(3))
    assert text_at(told, 21, 7, 'NEW ON THE MEDALS PAGE (T)') and text_at(told, 21, 5, '2')
    won = 1 << 7 | 1 << 8
    assert text_at(page, 11, 5, 'MEDALS') and text_at(page, 11, 15, '2')
    for i, (_, _, text) in enumerate(M.MEDALS):
        assert text_at(page, 12 + i, 5, text) and text_at(page, 12 + i, 3, '>' if won >> i & 1 else ' '), text
    assert R.medals(r.mem(L['rec_buf'], R.REC_SIZE)) == won and r.mem(L['rec_err'], 1) == b'\0'
    assert not text_at(again, 21, 7, 'NEW ON THE'), 'won once'
    print(f'PASS medals: {len(cases)} ends of games == model, all {len(M.MEDALS)} won; told, listed, saved, read back')


def after_a_game(disk, L):
    """A drill or the demo after a real game is the one a boot gives (remix
    leaked into its first level, 2026-12-26); the first hand follows the time
    spent on the title (it was always the same)."""
    names = ('dive_gap', 'max_divers', 'fire_gap', 'bomb_dy', 'kami_dy', 'route', 'event', 'remix', 'mods')
    look = [L.until('render_init', 900), *[L.peek(n) for n in names]]
    game = ['key:\\r', *launch(L), 'wait:20', 'key:\\e', L.until('front_main', 300), L.until('fb_wait', 600), 'key: ',
            L.until('fr_loop', 600), 'wait:10']
    for what, go in (('drill', ['key:3']), ('demo', [L.poke('fr_panel', SCORES), L.poke('fr_t', 1), L.poke('fr_t', 0, 1)])):
        boot = a2test.run(disk, START(L) + go + look, iie=True)
        then = a2test.run(disk, START(L) + game + go + look, iie=True)
        for n in names:
            assert boot.mem(L[n], 1) == then.mem(L[n], 1), (what, n, boot.mem(L[n], 1), then.mem(L[n], 1))
        assert then.mem(L['remix'], 1) == b'\0'
    hands = []
    for wait in (5, 37, 90, 180):
        r = a2test.run(disk, START(L) + [f'wait:{wait}', 'key:\\r', L.until('dr_loop', 900), L.peek('d_card', 3)], iie=True)
        hands.append(r.mem(L['d_card'], 3))
    assert len(set(hands)) >= 3, hands
    print('PASS a drill and the demo after a real game == after a boot; the first hand depends on the time on the title')


def final_score(disk, L):
    """The medals look at the score with its bonuses; C takes the credits
    along unpaid."""
    put = [L.poke('score', 0x50, 1), L.poke('score', 0x99, 2), L.poke('credits', 0, 0), L.poke('credits', 9, 1)]
    r = a2test.run(disk, START(L) + ['key:\\r', *launch(L), 'wait:20', *put, 'key:\\e', L.until('front_main', 300),
                                     L.until('fb_wait', 600), L.peek('score', 4), L.peek('rec_buf', R.REC_SIZE)], iie=True)
    assert r.mem(L['score'], 4)[3] == 1, r.mem(L['score'], 4).hex()
    million = next(i for i, m in enumerate(M.MEDALS) if m[0] == M.MV_SCORE)
    assert R.medals(r.mem(L['rec_buf'], R.REC_SIZE)) >> million & 1, 'the bonuses made the million'
    for key, paid in (('C', 0), ('R', 9000)):
        r = a2test.run(disk, START(L) + ['key:\\r', *launch(L), 'wait:20', *[L.poke('score', 0, k) for k in range(4)],
                                         L.poke('rank', 9), L.poke('credits', 0, 0), L.poke('credits', 9, 1),
                                         L.poke('lives', 0), L.poke('game_over', 1), 'wait:10', 'key:' + key,
                                         L.until('rn_loop', 900), L.peek('score', 4)], iie=True)
        assert int(r.mem(L['score'], 4)[::-1].hex()) == 90000 + paid, (key, r.mem(L['score'], 4).hex())
    print('PASS final score: the million medal counts the bonuses; C pays rank but not the credits it carries, R pays both')


def no_key_lost(disk, L):
    """A key struck just after $C000 was read as empty: it was wiped by the
    $C010 that followed (2026-12-26), in play and on the menu."""
    r = a2test.run(disk, START(L) + ['wait:30', L.until('fi_btn', 60), 'key:H', 'wait:20', L.peek('fr_panel'), 'key:Q',
                                     'wait:20', 'key:\\r', *launch(L), 'wait:30', L.until('no_key', 60), 'key:\\e',
                                     L.until('front_main', 60)], iie=True)
    assert r.mem(L['fr_panel'], 1)[0] == HELP
    print('PASS a key struck between the two keyboard reads is kept, in play and on the menu')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--disk', type=Path, default=ROOT.parent / 'dist/WARGALAGAII.po')
    ap.add_argument('--labels', type=Path, default=GAME / 'build/game.lbl')
    a = ap.parse_args()
    records_model()
    if not a2test.have_a2shot('title screen'):
        return
    L = a2test.labels(a.labels, strip=True)
    title(a.disk, L)
    guide(a.disk, L)
    practice(a.disk, L)
    idle(a.disk, L)
    demo_stop(a.disk, L)
    record_keyboard(a.disk, L)
    record_stick(a.disk, L)
    bonuses(a.disk, L)
    modes(a.disk, L)
    for version in (1, 2, 3):
        legacy_scores(a.disk, L, version)
    arcade_controls(a.disk, L)
    distinct_records(a.disk, L)
    repeat_fire(a.disk, L)
    retry_fire(a.disk, L)
    hi_at_start(a.disk, L)
    demo_oracle(a.disk, L)
    ships(a.disk, L)
    keep_going(a.disk, L)
    medals(a.disk, L)
    no_key_lost(a.disk, L)
    after_a_game(a.disk, L)
    final_score(a.disk, L)


if __name__ == '__main__':
    main()
