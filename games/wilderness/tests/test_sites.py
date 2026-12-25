#!/usr/bin/env python3
"""Find the cabin through MAP, walk there, rest inside, exit and return."""
import tempfile
import re
from common import HERE, L, DISK, a2test, disk_with, fp, text_screen, view_rows
from test_thermal import call, poke, scalar

IDLE = L.until('idle', 20000)


def command(text):
    return [f'key:{text}\r', 'wait:1', IDLE]


def hours(text, value):
    return [f'key:{text}\r', 'wait:1', L.until('wait_key', 6000),
            f'key:{value}\r', 'wait:1', IDLE]


def mapbin():
    m = bytearray((HERE / 'build/map.bin').read_bytes())
    m[2:8] = bytes((0,4,0,4,140,0))
    m[8:12] = bytes((20,4,0,90))
    m[13:16] = bytes((0,0,20))
    m[16:22] = bytes((1,7,4,140,0,11))
    m[23] = 100  # Keep encounters outside this deterministic shelter route.
    m[24] = 0  # Isolate cabin/terrain here; magnetic MAP headings have dedicated UI tests.
    m[64:] = bytes([10])*9408
    m[64+6*112+9] |= 128          # water visible on MAP, outside the route
    return bytes(m)


def playable(disk):
    snap = [L.peek('px',6), L.peek('s_hour',5), L.peek('shelter_inside')]
    steps = [IDLE, 'peek:2000:8192'] + snap
    steps += command('ENTER SHELTER') + snap + ['peek:0400:1024']
    steps += command('ENTER HUT') + snap
    steps += ['key:MAP\r', 'wait:1', L.until('topo_key',20000),
              'peek:0400:1024', 'peek:2000:8192']
    for key, count in [('D',12),('W',20),('A',20),('S',20)]:
        for _ in range(count):
            steps += [f'key:{key}','wait:1',L.until('topo_key',6000)]
        steps += [L.peek('topo_x'), L.peek('topo_y'), 'peek:0400:1024']
    steps += ['key:\r','wait:1',IDLE,'peek:2000:8192']
    steps += command('WALK 54 MIN') + snap + ['peek:2000:8192']
    steps += command('ENTER SHELTER') + snap + ['peek:2000:8192','peek:0400:1024']
    steps += command('ENTER SHELTER') + snap
    steps += command('WALK') + snap + ['peek:0400:1024']
    steps += command('SWIM') + snap
    steps += command('LOOK R') + [L.peek('shelter_inside'),'peek:2000:8192']
    steps += ['key:STATUS\r','wait:1',L.until('wait_key',6000), 'peek:0400:1024',
              'key: ','wait:1',IDLE]
    steps += hours('REST',2) + [L.peek('s_body',5), L.peek('s_hour',5),
                              L.peek('shelter_inside'),L.peek('animal_kind'),'peek:2000:8192']
    steps += ['key:MAP\r','wait:1',L.until('topo_key',20000),
              'key:\x1b','wait:1',IDLE,L.peek('shelter_inside'),'peek:2000:8192']
    steps += command('EXIT SHELTER') + snap + ['peek:2000:8192']
    # Ordinary commands leave the cabin cell, return to it and enter again.
    # REST changes health and therefore walking pace. Two short admitted
    # half-steps leave the cabin cell; the same two steps return to it.
    steps += command('LOOK L') + command('WALK 9 MIN') * 2 + [L.peek('px',6)]
    steps += command('LOOK B') + command('WALK 9 MIN') * 2
    steps += command('ENTER SHELTER') + snap
    r = a2test.run(disk, steps, emulator=a2test.A2SHOT, timeout=1800)
    dumps = iter(r.dumps)
    def take(): return next(dumps)
    def state(): return take(),fp(take()),take()[0]
    initial_hgr = take()
    initial = state()
    assert state() == initial
    assert 'NO SHELTER HERE' in '\n'.join(text_screen(take()))
    assert state() == initial, 'ENTER HUT must not create or enter a found cabin'
    screen = text_screen(take())
    assert screen[0].startswith('MAP P YOU')
    rows = screen[4:18]
    assert rows[13-4][4] == 'P' and rows[13-4][7] == 'H' and rows[13-4][20] == 'R'
    assert rows[13-6][9] == '='
    assert take() == initial_hgr, 'MAP must preserve the HGR page'
    origins = [(80,0),(80,70),(0,70),(0,0)]
    for x,y in origins:
        assert take() == bytes((x,y)), 'MAP scrolling must clamp to the grid'
        screen=text_screen(take())
        assert screen[2].startswith(f'WINDOW {x},{y}')
        assert len(screen[4:18]) == 14
    assert take() == initial_hgr
    at_cabin = state()
    assert at_cabin[0] == bytes((0,7,0,4,140,0)) and at_cabin[2] == 0
    assert abs(at_cabin[1]-initial[1]-.9) < 1e-6, 'MAP and refused commands consume no time'
    assert any(view_rows(take()))
    inside = state()
    assert inside[:2] == at_cabin[:2] and inside[2] == 1
    assert view_rows(take()) == bytes(6400)
    assert 'INSIDE THE CABIN' in '\n'.join(text_screen(take()))
    assert state() == inside, 'entering twice must preserve clock and position'
    assert state() == inside, 'WALK inside must not ask for hours or move'
    assert 'EXIT SHELTER BEFORE' in '\n'.join(text_screen(take()))
    assert state() == inside, 'SWIM inside must not alter immersion or position'
    assert take()[0] == 1 and view_rows(take()) == bytes(6400)
    assert 'INSIDE SHELTER' in '\n'.join(text_screen(take()))
    temperature, hour = fp(take()), fp(take())
    assert abs(hour-at_cabin[1]-2) < 1e-6
    assert take()[0] == 1 and take()[0] == 0, 'indoor REST cannot spawn fauna'
    assert view_rows(take()) == bytes(6400)
    assert take()[0] == 1 and view_rows(take()) == bytes(6400)
    exited = state()
    assert exited[2] == 0 and exited[1] == hour
    assert any(view_rows(take())), 'exit must restore the outdoor scene'
    assert take()[:4] == bytes((0,8,0,4)), 'outward walk must leave the cabin cell'
    returned = state()
    assert returned[0][:4] == at_cabin[0][:4] and returned[2] == 1
    assert next(dumps,None) is None
    print('  MAP relief, water, markers, scrolling bounds and HGR preservation: OK')
    print('  walk to cabin, enter, refusals, STATUS, REST, exit and return: OK')

    # Same route, equipment and clock, but rest outside instead of entering.
    steps = [IDLE] + command('WALK 54 MIN') + hours('REST',2) + [L.peek('s_body',5)]
    outside = a2test.run(disk,steps,emulator=a2test.A2SHOT,timeout=900)
    assert temperature > fp(outside.dumps[0]) + .1, (temperature,fp(outside.dumps[0]))
    print('  shelter retains more body heat than the same cold outdoor rest: OK')


def topo_refresh(disk):
    """Reopen after browsing/travel: read live position, bearing and map cells."""
    ready = L.until('topo_show', 20000)
    snap = [L.peek('topo_x'), L.peek('topo_y'), 'peek:0400:1024']
    steps = [IDLE, 'peek:2000:8192', 'key:MAP', 'press:\\r', ready] + snap
    steps += [L.until('topo_key', 20000)]
    for key in ('D', 'D', 'W', 'W'):
        steps += [f'key:{key}', 'wait:1', L.until('topo_key', 20000)]
    steps += ['key:\\r', 'wait:1', IDLE] + command('WALK 54 MIN')
    steps += [L.peek('px', 6), 'peek:2000:8192']
    # Change a visible terrain cell and markers while the map is closed.
    # MAP must read the live map, even when its overlay was previously used.
    steps += [f'poke:{0x7040+6*112+9:04X}:40', 'poke:7008:0A', 'poke:7011:0B',
              'key:MAP', 'press:\\r', ready] + snap
    steps += [L.until('topo_key', 20000), 'key:\\r', 'wait:1', IDLE]
    steps += command('LOOK B') + ['peek:2000:8192', 'key:MAP', 'press:\\r', ready] + snap
    steps += [L.until('topo_key', 20000), 'key:\\r', 'wait:1', IDLE, 'peek:2000:8192']
    r = a2test.run(disk, steps, emulator=a2test.A2SHOT, timeout=900)
    initial, origin, screen = r.dumps[0], r.dumps[1], text_screen(r.dumps[2])
    assert origin == bytes((0, 0))
    assert screen[4+13-4][4] == 'P' and screen[4+13-6][9] == '='
    assert screen[1].startswith('CELL 4,4   HEAD 90 DEG E')
    position, after_walk = r.dumps[3:5]
    assert position[:4] == bytes((0, 7, 0, 4))
    assert after_walk != initial
    assert r.dumps[5] == bytes((0, 0)), 'reopening must discard the old scrolled window'
    screen = text_screen(r.dumps[6])
    assert screen[1].startswith('CELL 7,4   HEAD 90 DEG E')
    row = screen[4+13-4]
    assert row[4] == 'C' and row[7] == 'P' and row[10] == 'R' and row[11] == 'H'
    assert row[20] == '.', 'old ranger marker must disappear'
    assert screen[4+13-6][9] == '+', 'terrain must be reread when MAP opens'
    turned = r.dumps[7]
    assert r.dumps[8] == bytes((0, 0))
    assert text_screen(r.dumps[9])[1].startswith('CELL 7,4   HEAD 270 DEG W')
    assert r.dumps[10] == turned, 'opening/closing MAP must preserve current HGR and compass'
    print('  MAP ready before display; reopen after scrolling/travel/turn refreshes position, window, terrain and markers: OK')


def cardinal_walks():
    """North on the compass moves north on MAP, with the crash as an anchor."""
    from test_hud import header, expected as compass_pixels
    m = bytearray(mapbin())
    m[2:8] = bytes((0,40,0,40,0,0))
    m[8:10] = bytes((60,60))
    m[13:16] = bytes((70,70,0))
    m[16:19] = bytes((1,42,44))
    m[24] = 0                   # true and magnetic north coincide in this fixture
    with tempfile.TemporaryDirectory() as tmp:
        disk = disk_with(tmp,m)
        steps = [IDLE,L.poke('nature_frequency',0)]
        cases = [('N',0,3,0),('E',3,0,140),('S',0,-3,280),('W',-3,0,420)]
        for name,dx,dy,heading in cases:
            for label,value in [('px',40*256),('py',40*256)]:
                steps += [L.poke(label,value),L.poke(label,value>>8,1)]
            steps += command('LOOK '+name)+command('WALK 54 MIN')
            steps += [L.peek('px',6),L.peek('s_hour',5),'peek:2000:8192',
                      'key:MAP','press:\\r',L.until('topo_show',20000),'peek:0400:1024',
                      L.until('topo_key',20000),'key:\\r','wait:1',IDLE,L.peek('s_hour',5),'peek:2000:8192']
        result = a2test.run(disk,steps,emulator=a2test.A2SHOT,timeout=900)
    for i,(name,dx,dy,heading) in enumerate(cases):
        pos,hour,view,maptext,returned_hour,returned_view = result.dumps[i*6:i*6+6]
        want=((40+dx)*256,(40+dy)*256,heading)
        assert tuple(int.from_bytes(pos[j:j+2],'little') for j in (0,2,4))==want,name
        assert header(view)==compass_pixels(heading,0),name
        rows=text_screen(maptext)[4:18]
        marks={c:(x,y) for y,row in enumerate(rows) for x,c in enumerate(row[:32]) if c in 'PC'}
        assert set(marks)=={'P','C'},(name,marks)
        px_,py_=marks['P'];cx_,cy_=marks['C']
        assert (px_-cx_,py_-cy_)==(dx,-dy), (name,marks)
        assert hour==returned_hour and view==returned_view, 'MAP must spend no time and preserve the current compass/view'
    print('  real WALK N/E/S/W: compass, world displacement and north-up MAP agree; WALK follows the facing direction: OK')


def temperatures():
    done=f'until:{L["idle"]+3:04X}:6000'
    steps=[IDLE]+call(['thermal'])+poke('s_metabolic',1.65)+poke('s_step',0)+[done,IDLE]
    steps += call(['thermal_rate'])
    cases=[]
    for air in (-20,0,42,100,127):
        for inside in (0,1):
            cases.append((air,inside))
            felt=air-20
            steps += poke('s_insul',47)+poke('s_metabolic',1.65)+poke('s_body',98.6)
            steps += [L.poke('airtemp',air), L.poke('felt_temp',felt),
                      L.poke('felt_temp',felt>>8,1),L.poke('shelter_inside',inside),done,
                      L.peek('s_therm_rate',5),L.peek('thermal_zone'),IDLE]
    r=a2test.run(DISK,steps,emulator=a2test.A2SHOT,timeout=900)
    for k,(air,inside) in enumerate(cases):
        rate,zone=scalar(air+15 if inside else air-20,47,1.65)
        assert abs(fp(r.dumps[2*k])-rate)<2e-7, (air,inside,fp(r.dumps[2*k]),rate)
        assert r.dumps[2*k+1][0] == zone
    print('  original ambient + 15 F shelter rule, outdoor wind and signed limits: OK')


def overnight(disk):
    steps=[IDLE]+command('WALK 54 MIN')+command('ENTER SHELTER')+hours('REST',12)
    steps += [L.peek('night',2),L.peek('dead'),'peek:2000:8192']
    steps += command('LOOK R')+[L.peek('shelter_inside'),'peek:2000:8192']
    steps += command('LEAVE SHELTER')+[L.peek('shelter_inside'),'peek:0400:1024']
    steps += command('ENTER SHELTER')+[L.peek('shelter_inside'),'peek:2000:8192']
    r=a2test.run(disk,steps,emulator=a2test.A2SHOT,timeout=900)
    assert r.dumps[0:2] == [b'\1\1',b'\0']
    assert view_rows(r.dumps[2]) == bytes(6400)
    assert r.dumps[3] == b'\1' and view_rows(r.dumps[4]) == bytes(6400)
    assert r.dumps[5] == b'\0'
    assert 'NOT ENOUGH LIGHT' in '\n'.join(text_screen(r.dumps[6]))
    assert r.dumps[7] == b'\1' and view_rows(r.dumps[8]) == bytes(6400)
    print('  overnight shelter, indoor turns, night exit and re-entry: OK')


def topo_delta(disk):
    with a2test.Session(disk) as s:
        s.step(IDLE)
        for step in ('key:MAP', 'press:\\r', L.until('topo_key',20000)):
            s.step(step)
        for key in ('A','S','D','W','A','S','A','S'):
            before = s.step('peek:0400:1024').data
            s.step(f'press:{key}')
            s.step(L.until('topo_redraw',6000))
            profile = s.step(f'pcprof:{L["topo_key"]:04X}:6000')
            after = s.step('peek:0400:1024').data
            pcs = {int(a,16): int(c) for a,c in re.findall(r'^pc ([0-9A-F]{4}) (\d+)$', profile.out, re.M)}
            writes = sum(pcs.get(L[label],0)//6 for label in ('topo_store','topo_clear_store'))
            changes = sum(before[o+c] != after[o+c]
                          for row in range(24)
                          for o in [a2test.text_offset(row)]
                          for c in range(40))
            assert writes == changes, (key,writes,changes)
            if key in ('A','S') and before == after:
                assert writes == 0, 'clamped scroll must not write a single screen character'
        s.step('key:\\r')
        s.step(IDLE)
    print('  MAP scroll: exactly one write per changed character; unchanged/clamped map: zero writes OK')


def bearings():
    # Check every tick of the assembled overlay up to the call to print_u16.
    # The integration checks above exercise the surrounding MAP screen.
    # Use the same relocated map instructions as the real SITES loader.
    # This isolated bearing loop does not boot DOS or the renderer.
    start = L['__MAPCODE_LOAD__'] - 0x5800
    data = (HERE / 'build/wildsit.bin').read_bytes()
    steps = a2test.pokes(L['__MAPCODE_RUN__'], data[start:start+L['__MAPCODE_SIZE__']])
    for angle in range(560):
        steps += L.poke('ang', angle.to_bytes(2, 'little'))
        steps += [f'go:{L["topo_degrees"]:04X}', L.until('print_u16', 3),
                  L.peek('num', 2), L.peek('ang', 2)]
    raw = a2test.run(None, steps).data
    assert len(raw) == 560*4
    for angle in range(560):
        pos = 4*angle
        degrees = int.from_bytes(raw[pos:pos+2], 'little')
        assert degrees == int(angle*360/560 + 0.5), (angle, degrees)
        assert int.from_bytes(raw[pos+2:pos+4], 'little') == angle
    print('  MAP displays all 560 magnetic bearings in degrees without changing the angle')


def main():
    bearings()
    cardinal_walks()
    with tempfile.TemporaryDirectory() as tmp:
        disk=disk_with(tmp,mapbin())
        topo_refresh(disk)
        topo_delta(disk)
        playable(disk)
        overnight(disk)
    temperatures()
    assert 0 < (HERE/'build/wildsit.bin').stat().st_size <= 2048
    print('Cabin and MAP: OK')


if __name__ == '__main__':
    main()
