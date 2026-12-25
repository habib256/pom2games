#!/usr/bin/env python3
"""Thermal ROM arithmetic, original branch fixtures and playable clothing effects."""
import math, tempfile
from common import HERE, L, DISK, a2test, disk_with, fp, text_screen
from gendata import fp as encode, ITEMS


def poke(name, value):
    return L.poke(name, encode(value))


def call(targets):
    addr = L['idle']
    code = bytearray()
    for target in targets:
        a = L[target]
        code += bytes((0x20, a & 255, a >> 8))
    code += bytes((0x4C, addr & 255, addr >> 8))
    return a2test.pokes(addr, code)


def scalar(air, index, metabolic):
    r = math.sqrt(metabolic / 1.65)
    threshold = r * (20 + (max(air, 0) / 10) ** 3) / 6
    if threshold > index:
        return abs(.2 - 55 * .0006058 * max(air, 0) * r / math.sqrt(index)), 1
    if 9 * threshold < index:
        return -.0006058 * math.sqrt(index) * abs(air - 80), 2
    return 0, 0


def native_clothing_transfers():
    from mkmap import FOREST_BYTES
    from test_input import flat
    m = flat() + bytes(FOREST_BYTES)
    m[37] = 1
    m += bytes([10]) * (224 * 168) + bytes(28 * 168)
    idle = L.until('idle', 20000)
    steps = [idle]
    for destination in ('REMOVE', 'PACK', 'CARRY'):
        steps += ['key:WEAR PARKA\r', 'wait:1', idle, L.peek('s_insul', 5),
                  L.poke('health_period', 240), f'key:{destination} PARKA\r',
                  'wait:1', idle, L.peek('s_insul', 5), L.peek('health_period'),
                  L.peek('it_place', 1, 2)]
    with tempfile.TemporaryDirectory() as tmp:
        # Match the other thermal runs on busy hosts. Each individual change
        # must still return to idle within the same 20,000 emulated frames.
        r = a2test.run(disk_with(tmp, m), steps, emulator=a2test.A2SHOT, timeout=1800)
    for i, place in enumerate((0, 2, 3)):
        assert r.mem(L['it_place'] + 2, 1, i) == bytes([place])
        assert r.mem(L['health_period'], 1, i) == bytes([15])
        assert r.mem(L['s_insul'], 5, 2*i) != r.mem(L['s_insul'], 5, 2*i+1)
        assert r.mem(L['s_insul'], 5, 2*i+1) == r.mem(L['s_insul'], 5, 1)


def main():
    C = a2test.Checker('THERMAL')
    check = C.check
    idle = L.until('idle', 20000)
    done = f'until:{L["idle"]+3:04X}:6000'
    # Load the real thermal overlay once through its resident wrapper.
    steps = [idle] + call(['thermal']) + poke('s_metabolic',1.65) + poke('s_step',0)
    steps += [done, idle] + call(['thermal_rate'])
    cases = []
    for index in (10,47,180):
        for metabolic in (1.65,5.2,8.25):
            for air in (-20,0,20,42,60,80,120):
                cases.append((air,index,metabolic))
                steps += poke('s_insul',index) + poke('s_metabolic',metabolic) + poke('s_body',98.6)
                steps += [L.poke('felt_temp',air), L.poke('felt_temp',air >> 8,1), done, L.peek('s_therm_rate',5),L.peek('thermal_zone'), idle]
    r = a2test.run(DISK,steps,emulator=a2test.A2SHOT,timeout=1800)
    bad=[]
    for k,(air,index,m) in enumerate(cases):
        rate,zone=scalar(air,index,m)
        if abs(fp(r.mem(L['s_therm_rate'],5,k))-rate)>2e-7 or r.mem(L['thermal_zone'],1,k)[0]!=zone:
            bad.append((air,index,m))
    check('63 scalar cases: signed air, clothing, activity, thresholds',not bad)
    if bad: print('   ',bad)

    # Independent dry-layer calculation, including rounding and empty slots.
    losses={2:20,3:60,4:120,5:100,6:120,7:60,8:60,12:500,14:200,
            15:150,16:200,18:200,19:200,20:150}
    outfits=[(),(3,4,5,6,7,8,14),(2,3,4,5,6,7,8,14),tuple(losses),
             (14,15,18,19,20),(3,4,6,7,8)]
    steps=[idle]+call(['thermal'])+poke('s_metabolic',1.65)+poke('s_step',0)+[done,idle]
    steps+=call(['thermal_clothes'])
    expected=[]
    for outfit in outfits:
        parts=[500,200,500,500,500]
        for i in sorted(outfit):
            part=ITEMS[i-1][7]-2
            parts[part]=int(parts[part]*losses[i]/(parts[part]+losses[i])+.5)
        q=sum(p*a for p,a in zip(parts,(2638,2100,790,255,260)))/6058
        expected.append(max(10,int(500*q/(500+q)+.5)))
        for i in range(2,21):
            steps.append(L.poke('it_place',1 if i in outfit else 0,i))
        steps+=[done,L.peek('s_insul',5),idle]
    r=a2test.run(DISK,steps,emulator=a2test.A2SHOT,timeout=1800)
    check('six outfits: layer rounding, body areas and empty slots',all(
        abs(fp(r.mem(L['s_insul'],5,k))-v)<1e-6 for k,v in enumerate(expected)))

    # Measured from original m0B2 on the same ROM, via re_thermal_probe.py.
    fixtures=[(98.6,-.2,98.6),(98.6,-.3,98.3),(98.6,-.4,98.2),
              (97,-.2,97),(97,.2,97.2),(100,-.2,99.8),(100,.2,100),
              (98.5,-.4,98.1),(98.5,.4,98.6),(98.7,-.4,98.6),(98.7,.4,99.1)]
    steps=[idle]+call(['thermal'])+poke('s_metabolic',1.65)+poke('s_step',0)+[done,idle]
    steps+=call(['thermal_integrate'])
    for temp,rate,result in fixtures:
        steps+=poke('s_body',temp)+poke('s_therm_rate',rate)+poke('s_step',60)
        steps+=[L.poke('thermal_zone',1 if rate>0 else 2),done,L.peek('s_body',5),idle]
    r=a2test.run(DISK,steps,emulator=a2test.A2SHOT,timeout=1800)
    check('11 original integration fixtures, including exact .3 boundary',all(
        abs(fp(r.mem(L['s_body'],5,k))-result)<3e-7 for k,(_,_,result) in enumerate(fixtures)))

    # Neutral recovery uses its own minute factor and cannot overshoot.
    steps=[idle]+call(['thermal'])+poke('s_metabolic',1.65)+poke('s_step',0)+[done,idle]
    steps+=call(['thermal_rate','thermal_integrate','thermal_condition'])
    end=f'until:{L["idle"]+9:04X}:6000'
    for temp,mins in ((97,60),(100,60),(97,2400),(100,2400),(98.6,60)):
        steps+=poke('s_insul',47)+poke('s_metabolic',1.65)+poke('s_body',temp)+poke('s_step',mins)
        steps+=[L.poke('felt_temp',42),L.poke('felt_temp',0,1),end,L.peek('s_body',5),L.peek('s_therm_factor',5),idle]
    r=a2test.run(DISK,steps,emulator=a2test.A2SHOT,timeout=1800)
    check('neutral recovery: proportional step and no crossing 98.6 F',all(
        abs(fp(r.mem(L['s_body'],5,k))-v)<3e-7 for k,v in enumerate((97.1632,99.8572,98.6,98.6,98.6))))
    check('cold/hot health factors match untreated quadratic losses',all(
        abs(fp(r.mem(L['s_therm_factor'],5,k))-v)<3e-7
        for k,v in enumerate((.95,.99,1,1,1))))

    # Actual commands on a controlled cold, dry map. Disable encounter
    # interruptions so these fixtures measure the full requested exposure.
    mapbin=bytearray((HERE/'build/map.bin').read_bytes())
    mapbin[10]=0; mapbin[13]=mapbin[14]=0
    mapbin[64:]=bytes(112*84)
    cold=[]
    with tempfile.TemporaryDirectory() as tmp:
        disk=disk_with(tmp,mapbin)
        for hours, dressed in ((3, False), (3, True), (8, False), (8, True)):
            steps=[idle,L.poke('nature_frequency',0)]
            if dressed:
                steps+=['key:WEAR PARKA\r','wait:1',idle]
            else:
                for name in ('BALACLAVA','PANTS','BOOTS','WOOL SOCKS','MITTENS','SWEATER','JERSEY'):
                    steps += [f'key:DROP {name}\r','wait:1',idle]
            fatal = hours == 8 and not dressed
            steps+=['key:REST','press:\r',L.until('number_idle',6000),f'key:{hours}\r','wait:1',
                    L.until('ending_key',60000) if fatal else idle, L.peek('s_elap',5),
                    L.peek('s_body',5),L.peek('s_insul',5),L.peek('s_health',5),L.peek('dead')]
            if not fatal:
                steps+=['key:STATUS\r',L.until('wait_key',6000)]
            steps+=['peek:0400:1024']
            r=a2test.run(disk,steps,emulator=a2test.A2SHOT,timeout=1800)
            cold.append([fp(r.mem(L[n],5)) for n in ('s_body','s_insul','s_health')])
            screen='\n'.join(text_screen(r.mem(0x400,1024)))
            elapsed = round(60 * fp(r.mem(L['s_elap'],5)))
            if fatal:
                check('unprotected cold stops REST at 390 minutes, zero health',
                      r.mem(L['dead'],1)==b'\1' and cold[-1][2]==0 and elapsed == 390
                      and 'BODY TEMP 100' in screen and 'LOST IN THE WILDERNESS' in screen)
                continue
            if not dressed:
                check('STATUS shows actual temperature and SHIVERING',
                      f'TEMP {cold[-1][0]:.1f}F' in screen and 'SHIVERING' in screen and 'HYPOTHERMIA' in screen)
            check(f'cold REST {hours} ({"parka" if dressed else "no clothes"}): alive',
                  r.mem(L['dead'],1)==b'\0' and elapsed == 60 * hours)
    check('wearing the parka reduces loss and preserves body heat and health',
          cold[1][1]<cold[0][1] and cold[1][0]>cold[0][0] and cold[1][2]>cold[0][2])
    hotmap=bytearray(mapbin)
    with tempfile.TemporaryDirectory() as tmp:
        # A mild penalty is below the STATUS warning threshold. Confirm
        # the warning, survival at 24 h and the eventual thermal death.
        for hours in (6, 12, 24, 48):
            hotmap[13]=hotmap[14]=100 if hours==6 else 110
            disk=disk_with(tmp,hotmap)
            steps=[idle,L.poke('nature_frequency',0),'key:WEAR PARKA\r','wait:1',idle,'key:REST','press:\r',
                   L.until('number_idle',6000),f'key:{hours}\r','wait:1']
            if hours<48:
                steps += [L.until('idle',120000),'key:STATUS\r',L.until('wait_key',6000),'peek:0400:1024']
            else:
                steps += [L.until('ending_key',120000),'peek:0400:1024']
            steps += [L.peek('s_body',5),L.peek('s_health',5),L.peek('s_elap',5),L.peek('dead'),
                      L.peek('s_therm_factor',5)]
            r=a2test.run(disk,steps,emulator=a2test.A2SHOT,timeout=1800)
            screen='\n'.join(text_screen(r.mem(0x400,1024)))
            elapsed = round(60 * fp(r.mem(L['s_elap'],5)))
            factor = round(100 * fp(r.mem(L['s_therm_factor'],5)))
            if hours<48:
                check(f'hot REST {hours}: temperature, penalty and warning threshold',
                      r.mem(L['dead'],1)==b'\0' and elapsed == 60 * hours
                      and fp(r.mem(L['s_body'],5))>100 and 'SWEATING' in screen
                      and factor == {6:98, 12:67, 24:49}[hours]
                      and ('HYPERTHERMIA' in screen) == (factor < 95))
            else:
                check('extreme heat: health reaches zero and REST stops at 32 hours',
                      r.mem(L['dead'],1)==b'\x01' and fp(r.mem(L['s_health'],5))<.3
                      and elapsed == 1920 and factor == 0 and 'BODY TEMP 100' in screen)

    native_clothing_transfers()
    C.done()


if __name__=='__main__': main()
