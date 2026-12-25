#!/usr/bin/env python3
"""Check all pixels and the projection contract of the offline drawing set."""
from common import HERE
from scenery import CLEAR, SPRITES
from re_graphics import decode


def main():
    local = (HERE / 'build/art.args').read_text().strip() == 'local'
    for draw, width, base in zip(SPRITES, (119, 39, 52, 33, 61), (158, 168, 151, 150, 152)):
        sprite = draw()
        encoded = sprite.encode()
        pixels, end = decode(encoded)
        assert len(pixels[0]) == width and end == len(encoded) <= 2048
        top = base + 1 - len(sprite.rows)
        assert pixels[top:base+1] == sprite.rows
        assert all(c == CLEAR for line in pixels[:top]+pixels[base+1:] for c in line)
        selected = (HERE / 'build/sprites' / (draw.__name__+'.bin')).read_bytes()
        if local:
            assert selected == encoded, draw.__name__
        pixels, end = decode(selected)
        assert len(pixels[0]) == width and end == len(selected) <= 2048
        assert max(y for y, row in enumerate(pixels) if max(row) >= 0) == base
        print(f'  {draw.__name__}: {len(selected)} bytes, width {width}, base {base} OK')


if __name__ == '__main__':
    main()
