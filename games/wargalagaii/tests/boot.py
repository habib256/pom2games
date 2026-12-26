"""Shared start of the //e tests: boot past the title (lot 9).

front_skip (poked at _main) sends the boot straight into a game with SEED,
as before the title existed; the title has its own tests (test_front.py)."""


def boot(L):
    return [L.until('main', 3000), L.poke('front_skip', 1), L.until('game_tick', 3000)]


def launch(L, timeout=600, until='game_tick'):
    """After the key that starts a real game: its first module (lot 14:
    test_builds.py), card 1 taken then taken back, and the first step."""
    return [L.until('dr_loop', timeout), 'wait:12', 'key:1', L.until(until, 60), L.poke('mods', 0), L.poke('mods', 0, 1)]
