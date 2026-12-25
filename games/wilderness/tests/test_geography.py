#!/usr/bin/env python3
"""Exercise every terrain bank with either native samples or an offline map."""
import sys
import tempfile
from pathlib import Path
from common import HERE, L, a2test, disk_with, fp, text_screen
from dos33 import catalog
from mkmap import FOREST_BYTES, MAP_BYTES
from test_adventure import original_map
from test_overlay_codec import verify_modules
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


def river(narrow=False):
    header = bytearray((HERE/'build/map.bin').read_bytes()[:64])
    header[2:10] = bytes((0, 10, 0, 40, 140, 0, 100, 70))
    header[16] = header[24] = 0
    header[22:24] = bytes((4, 100))
    header[37] = 1
    terrain = header + bytes([10]) * (MAP_BYTES-64) + bytes(FOREST_BYTES)
    row = bytearray([10]) * 224
    row[21:25] = bytes([128+10]) * 4
    row[26] = 15
    if narrow:
        # A swim cut short in this channel can continue toward the north
        # bank, but the next point to the east is still in the current.
        cells = bytearray([10]) * (224*168)
        cells[80*224:81*224] = row
    else:
        cells = row * 168
    return terrain + cells + bytes(28*168)


def crossing():
    """Follow a four-unit river crossing and a long uphill step at the bank."""
    terrain = river()

    # Keyboard only. SWIM charges the last stroke but leaves the player
    # at x=24. Then WALK pays 9 + (20 + 20) minutes for just two steps.
    cases = (
        # command, elapsed, x, steps, interval, pending, wetness
        ('WALK 1 H', 9, 21, 1, 15, 9, 0),
        ('SWIM 2 H', 45, 24, 5, 20, 9, 2),
        ('WALK 49 MIN', 94, 26, 7, 93, 20, 1),
        ('REST 1 H', 154, 26, 7, 240, 30, 0),
    )
    steps = [L.until('idle', 30000)]
    for key, *_ in cases:
        steps += ['key:'+key+'\\r', 'wait:1', L.until('idle', 90000),
                  L.peek('s_elap', 5), L.peek('px', 4), L.peek('journey_steps', 2),
                  L.peek('health_period'), L.peek('health_minutes', 2), L.peek('wet_mode')]
    with tempfile.TemporaryDirectory() as tmp:
        raw = a2test.run(disk_with(tmp, terrain), steps, timeout=900).data
    assert len(raw) == 15 * len(cases)
    for i, (key, elapsed, x, count, interval, pending, wet) in enumerate(cases):
        state = raw[15*i:15*(i+1)]
        assert abs(fp(state[:5])*60-elapsed) < .0001, (key, state)
        assert state[5:9] == (x*128).to_bytes(2, 'little') + bytes((0, 40)), (key, state)
        assert state[9:] == bytes((count, 0, interval, pending, 0, wet)), (key, state)
    print('  River, landing, split climb and wet clothing: seven steps and four clock checks OK')


def wooded_banks():
    """A vertical river cuts an unbroken TOPO woodland span in two."""
    m = bytearray(river())
    start = MAP_BYTES + FOREST_BYTES
    m[start:] = bytes([10]) * (224*168) + bytes([255]) * (28*168)
    for y in range(168):
        m[start + y*224 + 23] = 128 + 10
    # Refusals without inline durations must go directly back to the
    # command prompt. The crossing is timed, the rejected probes are not.
    cases = (
        # command, minutes, x, habitat, message
        ('SWIM', 0, 20, None, 'NO WATER'),
        ('WALK 9 MIN', 9, 21, 20, ''),
        ('WALK 1 H', 18, 22, 10, 'LEAVING THE FOREST'),
        ('WALK 9 MIN', 27, 23, 30, 'USE SWIM'),
        ('WALK', 27, 23, 30, 'USE SWIM'),
        ('LOOK W', 27, 23, 30, ''),
        ('SWIM', 27, 23, 30, 'NO WATER'),
        ('LOOK N', 27, 23, 30, ''),
        ('SWIM', 27, 23, 30, 'RIVER BLOCKED'),
        ('LOOK E', 27, 23, 30, ''),
        ('SWIM 1 H', 36, 23, 10, 'REACHED LAND'),
        ('WALK 9 MIN', 45, 24, 10, ''),
    )
    fields = [('px', 6), ('s_elap', 5), ('weather_seed', 4), ('s_health', 5),
              ('s_spent', 5), ('health_minutes', 2), ('journey_steps', 2)]
    idle = L.until('idle', 30000)
    observe = [L.peek(name, size) for name, size in fields]
    steps = [idle] + observe
    for key, *_ in cases:
        steps += ['key:'+key+'\r', 'wait:1', idle, *observe,
                  L.peek('fauna_env', 6), 'peek:0400:1024']
    with tempfile.TemporaryDirectory() as tmp:
        r = a2test.run(disk_with(tmp, m), steps, timeout=900)
    for i, (key, elapsed, x, habitat, message) in enumerate(cases):
        assert round(fp(r.mem(L['s_elap'], 5, i+1))*60) == elapsed, key
        pos = r.mem(L['px'], 6, i+1)
        assert pos[:4] == (x*128).to_bytes(2, 'little') + bytes((0, 40)), (key, pos)
        if habitat is not None:
            assert r.mem(L['fauna_env'], 6, i)[2] == habitat, key
        page = '\n'.join(text_screen(r.mem(0x400, 1024, i))[20:])
        assert message in page, (key, page)
        if key in ('WALK', 'SWIM'):
            for name, size in fields:
                assert r.mem(L[name], size, i+1) == r.mem(L[name], size, i), (key, name)
    print('  Woodland, bank and channel habitats, four atomic refusals and a crossing OK')


def interrupted_crossing():
    """No duration, time, turn, medical change or random draw on a refusal."""
    keys = ('WALK 1 H', 'SWIM 9 MIN', 'WALK', 'RUN 1 H', 'SWIM', 'LOOK N',
            'SWIM 1 H', 'WALK 1 H')
    fields = [('s_elap', 5), ('px', 6), ('journey_steps', 2), ('health_period', 1),
              ('health_minutes', 2), ('wet_mode', 1), ('native_afloat', 1),
              ('weather_seed', 4), ('s_health', 5), ('s_spent', 5)]
    steps = [L.until('idle', 30000)]
    for key in keys:
        steps += ['key:'+key+'\r', 'wait:1', L.until('idle', 90000)]
        steps += [L.peek(name, size) for name, size in fields]
        steps.append('peek:0400:1024')
    with tempfile.TemporaryDirectory() as tmp:
        result = a2test.run(disk_with(tmp, river(narrow=True)), steps, timeout=900)
    for i, key in enumerate(keys):
        state = {name: result.mem(L[name], size, i) for name, size in fields}
        elapsed = round(fp(state['s_elap'])*60)
        assert elapsed == (9, 18, 18, 18, 18, 18, 45, 108)[i], (key, elapsed)
        assert state['native_afloat'][0] == int(1 <= i <= 5)
        assert state['wet_mode'][0] == (0, 2, 2, 2, 2, 2, 2, 1)[i]
        if i == 1:
            midstream = state
        if 2 <= i <= 4:
            assert state == midstream, key
            page = '\n'.join(text_screen(result.mem(0x400, 1024, i))[20:])
            assert ('RIVER BLOCKED' if key == 'SWIM' else 'USE SWIM') in page, page
        if i == 6:
            assert state['px'][:4] == bytes((0, 11, 0, 40))
            assert state['health_minutes'] == bytes((12, 0))
        if i == 7:
            assert state['px'][:4] == bytes((0, 11, 128, 43))
    print('  Three midstream refusals, turn, 27-minute stroke and wet departure OK')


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
        entries = catalog(disk.read_bytes())
        names = {row[0] for row in entries}
        assert not names.intersection(('WILDSAV', 'WSAVE.A', 'WSAVE.B'))
        assert all('WILDG'+chr(65+i) in names for i in range(24))
        if offline:
            verify_modules(disk, {2: 'wildscr.bin', 16: 'wildsta.bin', 17: 'wildmed.bin'})
            print('  24 banks, three extra DOS modules decoded,',
                  31*16 - sum(entry[3] for entry in entries), 'sectors free')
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
    if offline:
        crossing()
        interrupted_crossing()
    wooded_banks()


if __name__=='__main__': main()
