#!/usr/bin/env python3
"""Opening composition, completion and pressure across all 100 stages."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import model as M


def steering():
    for storm, limit in ((False, M.SHIP_MAX), (True, M.M_SHIP_MAX)):
        for gauge in range(M.S_MAX + 1):
            g = M.Game()
            if storm:
                g.storm_start()
            g.s_level = gauge
            for move in (-2, -1, 0, 1, 2):
                for start in (0, 2, 52, limit - 2, limit):
                    g.ship_c = start
                    g.step(move)
                    delta = move // 2 if abs(move) == 2 else move * (gauge + 1)
                    want = min(limit, max(0, start + delta))
                    assert g.ship_c == want, (storm, gauge, move, start, g.ship_c)
    print('PASS fine and full steering at each speed, including both walls and the storm gauge')


def firing():
    # A tap fires now. A held button repeats in EASY and with the upgrade
    # (the latter at full speed in every mode), counting from that shot.
    for mode in M.MODES:
        for upgrade in (False, True):
            g = M.Game(mode=mode)
            g.shot_limit = M.MAX_SHOTS
            g.autofire_t = 100 if upgrade else 0
            fired = []
            for step in range(20):
                g.step(fire=step == 0, held=True)
                if M.SHOT_Y0 in g.shot_y:
                    fired.append(step)
            want = [0, 4, 8, 12, 16] if upgrade else [0, 6, 12, 18] if mode == M.EASY else [0]
            assert fired == want, (mode, upgrade, fired)
            g.step(fire=True)
            assert M.SHOT_Y0 in g.shot_y, 'a new press still fires manually'

    # No room on press. The last of the next three steps still counts.
    for delay in (1, 3, 4):
        g = M.Game()
        g.shot_y[:g.shot_limit] = [M.FIELD_TOP + delay * M.SHOT_DY] * g.shot_limit
        g.step(fire=True)
        assert g.fire_buf == 3
        for _ in range(delay):
            g.step(move_dir=1)
        assert g.shot_y.count(M.SHOT_Y0) == int(delay <= 3), delay
        if delay <= 3:
            assert g.shot_c[g.shot_limit - 1] == g.ship_c + 3
        assert not g.fire_buf
    print('PASS fire: manual taps, EASY repeat, faster AUTO FIRE, three-step buffer')


def nova():
    for mode in M.MODES:
        g = M.Game(mode=mode)
        for i in range(4):
            g.shot_kill(i)
            g.ship_timers()
            assert g.chain == i + 1
            if i < 3:
                # The last step of the window still accepts a kill.
                for _ in range(M.NOVA_WINDOW - 1):
                    g.ship_timers()
                assert g.nova_t == 1
        assert g.nova_t == 90
        for _ in range(M.AUTO_GAP):
            g.fire_weapon(False, True)
            g.ship_timers()
        assert g.shot_y.count(M.SHOT_Y0) == 3
        g.shot_kill(4)
        assert g.nova_t == 90 - M.AUTO_GAP, 'kills during NOVA cannot extend it'
        g.phase = 1
        g.ship_timers()
        assert g.nova_t == 90 - M.AUTO_GAP, 'teleport keeps the remaining time'
        g.kill()
        g.shot_kill(5)
        assert not g.chain and not g.nova_t, 'no NOVA from a dead ship'
    print('PASS NOVA in all four modes, last-step chains, no self-recharge, teleport and death')


def pacing():
    for level in range(M.LEVELS):
        g = M.Game(level)
        g.freeze_t = M.duration(M.T_MAX)
        for _ in range(60):
            g.step()
            if g.freeze_target():
                break
        assert g.freeze_target(), (level + 1, 'frozen empty field')
        still = (g.a_x[:], g.a_y[:], g.boss_x)
        for _ in range(10):
            g.step()
        assert still == (g.a_x, g.a_y, g.boss_x) and not any(g.e_y)

    g = M.Game()
    g.entry_w = M.ROWS
    g.obj_y[0], g.obj_k[0], g.obj_kind[0] = 10, 10, M.K['c50']
    g.shield_t = g.autofire_t = g.freeze_t = g.mult_t = 200
    g.e_y[0] = 30
    g.step(fire=True)
    assert g.phase and not any(g.e_y) and not any(g.shot_y)
    for t in range(1, 100):
        g.step(move_dir=int(g.ship_c < 70), fire=True)
        if g.level:
            break
    assert t == 79 and g.credits == 50 and not any(g.shot_y), (t, g.credits)
    assert g.shield_t == g.autofire_t == g.freeze_t == g.mult_t == 199
    g.step()
    assert M.ENTER in g.a_state, 'the first pair follows the banner immediately'

    # The shorter banner must never open the shop or unlock a new mode
    # while the player's last ship is still exploding.
    g = M.Game(3)
    g.credits, g.entry_w, g.ship_state, g.lives = 50, M.ROWS, M.DEATH_T, 0
    for _ in range(M.DEATH_T):
        g.step()
    assert g.game_over and not g.shop and g.level == 3
    print('PASS pacing: FREEZE on all 100 openings, safe collection during teleport, final death')


def boss_targets():
    for level in M.BOSS_LEVELS:
        for offset in range(M.BOSS_CELLS):
            g = M.Game(level)
            hp = g.boss_hp
            g.shot_y[0], g.shot_c[0] = M.BOSS_Y + M.BOSS_H - 1, g.boss_x + offset
            g.shoot(0)
            assert not g.shot_y[0]
            assert g.boss_hp == hp - (9 <= offset <= 14)
            assert g.boss_gun == [6 - (offset < 6), 6 - (offset >= 18)], (level, offset)
        # A full bomb pool with one slot left always lets the core fire first.
        g.e_y = [20] * M.E_SHOTS
        g.e_y[2], g.boss_t = 0, 1
        g.boss_move()
        assert g.e_y[2] == M.BOSS_Y + M.BOSS_H and g.e_c[2] == g.boss_x + 12
        assert g.e_dx[2] == 0
    print('PASS all 24 target columns at each boss, core priority with one free bomb slot')


def main():
    boss_targets()
    steering()
    firing()
    nova()
    pacing()
    assert [M.level_kind(i) for i in range(8)] == [
        M.NORMAL, M.NORMAL, M.BIG, M.KAMIKAZE,
        M.NORMAL, M.NORMAL, M.BIG, M.BONUS]
    expected = [16, 23, 26, 40, 20, 25, 28, 40]     # (lot 10: shaped formations)
    for level in range(100):
        g = M.Game(level)
        for _ in range(1000):
            g.launch()           # isolate spawning: no kills, no movement
        count = sum(s != M.DEAD for s in g.a_state)
        rows, masks = M.level_form(level)[:2]
        want = 16 if g.lkind == M.BOSS else sum(bin(m).count('1') for m in masks[:rows])
        assert count == want, (level + 1, count, want)
        if level < 8:
            assert count == expected[level], (level + 1, count)
        for i, state in enumerate(g.a_state):
            if state:
                route = M.FLYPAST if g.lkind == M.BONUS else M.ENTRIES[M.paths.entry_index(level, i // M.COLS)]
                assert g.a_route[i] == route, (level + 1, i, 'wrong wave script')
        assert g.entry_w == M.ROWS and g.entry_k == 0
        # Sparse formations must be able to dive and finish normally.
        if g.lkind in (M.NORMAL, M.BIG):
            g.a_state = [M.FORM if s else M.DEAD for s in g.a_state]
            g.dive_t = 1
            g.dive()
            assert M.DIVE in g.a_state, level + 1
        g.a_state = [M.DEAD] * M.NALIENS
        g.boss_hp = g.boss_boom = 0
        g.level_step()
        assert g.phase, (level + 1, 'cannot finish')
        previous = M.level_params(level, 0)
        for loop in (1, 5, 20, 255):
            current = M.level_params(level, loop)
            assert 8 <= current[0] <= previous[0]
            assert previous[1] <= current[1] <= 7
            assert 5 <= current[2] <= previous[2]
            assert previous[3] <= current[3] <= 7
            assert previous[4] <= current[4] <= 7
            previous = current
        assert previous == (8, 7, 5, 7, 7), (level, previous)
    # the modes (2026-10-30): EASY easier than NORMAL everywhere, HARD and
    # ACE harder, each its loop's step
    for level in range(M.LEVELS):
        easy, normal, hard, ace = (M.level_params(level, 0, m) for m in M.MODES)
        for a, b in ((easy, normal), (normal, hard), (hard, ace)):
            assert a[0] >= b[0] and a[1] <= b[1] and a[2] >= b[2] and a[3] <= b[3] and a[4] <= b[4], (level, a, b)
        assert easy[0] >= normal[0] * 3 // 2 and easy[2] >= normal[2] * 3 // 2, level
        assert hard == M.level_params(level, 1) and ace == M.level_params(level, 2)
    assert M.level_params(0, 0, M.EASY) == (90, 1, 90, 2, 2)
    assert M.level_params(0, 0) == (60, 1, 60, 2, 3)
    assert M.level_params(1, 0) == (52, 1, 52, 2, 3)
    # The first squadron is mirrored on each new loop, without changing
    # its route or inventing a different PRNG draw.
    g = M.Game()
    h = M.Game()
    h.loop = 1
    for _ in range(M.ENTRY_FIRST):
        g.launch()
        h.launch()
    for i in (3, 4):
        assert g.a_mirror[i] != h.a_mirror[i]
        assert g.a_x[i] + h.a_x[i] == M.ALIEN_MAX
        assert g.a_route[i] == h.a_route[i]
    for level in range(4):
        g = M.Game(level)
        g.a_y[3], g.a_x[3] = 100, 60
        before = g.prng
        g.drop(3)
        assert g.prng == before and g.obj_kind[-1] == M.K['c50'] and g.obj_y[-1] == 100
        # A full pool must not erase another pickup to force the coin in.
        g.obj_y = [100] * M.N_OBJ
        g.obj_kind = [M.K['shield']] * M.N_OBJ
        g.drop(3)
        assert g.obj_kind == [M.K['shield']] * M.N_OBJ
    g = M.Game(4)
    g.prng = 0xFFFF
    g.a_y[3] = 100
    g.drop(3)
    assert not any(g.obj_y), 'guaranteed carriers only belong to the first pack'
    # Catch one gold coin, rather than granting cash automatically: this
    # is enough to enter the first shop and buy Extra Speed.
    g = M.Game(3)
    g.obj_kind[-1], g.obj_k[-1], g.obj_y[-1] = M.K['c50'], 9, M.SHIP_Y
    g.ship_c = 63
    g.pickups()
    assert g.credits == M.SHOP_MIN
    g.teleported()
    assert g.draft and not g.shop, 'the first pack: a module, then the shop'
    g.draft_exit()
    assert g.shop and g.can_buy(0)
    print('PASS difficulty: all 100 spawns/clears, scripted routes, mirrored loops, gold carriers and first purchase')


if __name__ == '__main__':
    main()
