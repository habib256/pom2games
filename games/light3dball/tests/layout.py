"""Reference model of levels.json for the tests: openings, bonus, phases."""
import json
from pathlib import Path

LEVELS = json.loads((Path(__file__).resolve().parents[1] / 'levels.json').read_text())
MOVING = 'DV'
CORNERS = [(40, 40), (88, 40), (40, 88), (88, 88)]


def opening(obstacle, phase=0):
    """(left, right, top, bottom, moving) of a wall; the full section if None."""
    if obstacle is None:
        return 0, 127, 0, 127, 0
    kind, width = obstacle['kind'], obstacle['width']
    if kind in MOVING:
        t = (phase + 2*obstacle['phase']) & 31
        low = 8 + 4*(t if t < 16 else 31-t)
        span = low, low+width
    else:
        span = (0, width) if kind in 'RU' else (128-width, 127)
    if kind in 'RLD':
        return *span, 0, 127, int(kind in MOVING)
    return 0, 127, *span, int(kind in MOVING)


def phases(obstacle):
    return range(32) if obstacle and obstacle['kind'] in MOVING else (0,)
