#!/usr/bin/env python3
"""Exercise every terrain bank with either native samples or an offline map."""
import sys
import tempfile
from pathlib import Path
from common import HERE, L, a2test, disk_with, text_screen
from dos33 import catalog
from test_adventure import original_map
import topo


def synthetic():
    # Independent values on either side of every 7-row overlay boundary.
    # Heights over 63 are possible on dry land. In water bit 6 marks lakes.
    data = bytearray((HERE/'build/map.bin').read_bytes())
    data[37] = 1
    heights, types = bytearray(), bytearray()
    woods = [[(y % 50, 70+y % 50), (131+y % 40, 223)] for y in range(168)]
    bits = bytearray(28*168)
    for y in range(168):
        for x in range(224):
            kind = (0, 1, 128, 0)[(x+y) % 4]
            height = (x*17 + y*23) % (64 if kind else 128)
            heights.append(height)
            types.append(kind)
            data.append(height | {0: 0, 1: 192, 128: 128}[kind])
            if any(a <= x <= b for a, b in woods[y]):
                bits[y*28+x//8] |= 1 << (x % 8)
    return data+bits, heights, types, woods


def main():
    offline = '--synthetic' in sys.argv
    if offline:
        terrain, heights, types, woods = synthetic()
    else:
        terrain = original_map()
        heights = (HERE/'build/re_geography/heights.bin').read_bytes()
        types = (HERE/'build/re_geography/types.bin').read_bytes()
        woods = list(topo.woods((HERE/'build/files/TOPO.B').read_bytes()))
    start = L['idle']
    # The command loop is retired for this isolated exhaustive lookup probe.
    # Each row runs real cell_native, including DOS bank switches, then pauses.
    code = bytearray((0xA0,0,0xA2,0,0x20,L['cell_native']&255,L['cell_native']>>8,
                      0xAC,(start+1)&255,(start+1)>>8,0x99,0,0x20,
                      0xAD,L['geo_wooded']&255,L['geo_wooded']>>8,0x99,0,0x21,
                      0xAD,L['geo_water_kind']&255,L['geo_water_kind']>>8,0x99,0,0x22,
                      0xEE,(start+1)&255,(start+1)>>8,
                      0xAC,(start+1)&255,(start+1)>>8,0xC0,224))
    code += bytes((0xD0,(2-len(code)-2)&255))
    stop = start+len(code)
    code += bytes((0x4C,start&255,start>>8))
    steps = [L.until('idle',20000)]
    if offline:
        for key in ('SAVE', 'RESTORE', 'BOIL WATER'):
            steps += ['key:'+key, 'press:\r', 'wait:1', L.until('idle', 30000), 'peek:0400:1024']
    steps += a2test.pokes(start, code)
    for y in range(168):
        steps += [f'poke:{start+1:04X}:00',f'poke:{start+3:04X}:{y:02X}',
                  f'until:{stop:04X}:6000','peek:2000:224','peek:2100:224','peek:2200:224',
                  f'until:{start:04X}:1000']
    with tempfile.TemporaryDirectory() as tmp:
        disk = disk_with(tmp, terrain)
        names = {row[0] for row in catalog(disk.read_bytes())}
        assert not names.intersection(('WILDSAV', 'WSAVE.A', 'WSAVE.B'))
        assert all('WILDG'+chr(65+i) in names for i in range(24))
        r = a2test.run(disk,steps,emulator=a2test.A2SHOT,timeout=1800)
    if offline:
        for i in range(3):
            assert 'NOT IN THIS VERSION' in '\n'.join(text_screen(r.mem(0x400, 1024, i)))
    for y in range(168):
        expected = bytes(h | (128 if t in (1,128) else 0)
                         for h,t in zip(heights[y*224:(y+1)*224],types[y*224:(y+1)*224]))
        assert r.mem(0x2000,224,y) == expected, ('height/water',y)
        assert [bool(v) for v in r.mem(0x2100,224,y)] == [
            any(a<=x<=b for a,b in woods[y]) for x in range(224)], ('woodland',y)
        for x, kind in enumerate(types[y*224:(y+1)*224]):
            if kind in (1,128):
                assert r.mem(0x2200,224,y)[x] == (64 if kind == 1 else 0), ('river/lake',x,y)
    print('37632 terrain and woodland samples OK:', 'offline fixture' if offline else 'native ROM')


if __name__=='__main__': main()
