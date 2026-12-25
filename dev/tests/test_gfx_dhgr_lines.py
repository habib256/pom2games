#!/usr/bin/env python3
"""Check both DHGR pages, including ordered diagonal and mono vertical stores."""
from pathlib import Path
import random
import tempfile
from test_hgr import build
from test_dhgr import pixel, color_pixel, offset
import a2test


def cases(width):
    yield from [(0,0,width-1,191),(width-1,191,0,0),
                (0,191,width-1,0),(width-1,0,0,191),
                (0,80,width-1,80),(width-1,0,width-1,191),
                (1,1,1,1),(65535,70,2,70),(width-1,255,width-1,3),
                (7,5,6,6),(6,2,7,1),(10,10,42,26),(42,26,10,10),
                (width-1,191,width-3,0),(1,191,6,0),
                (0,0,width-1,1),(width-1,1,0,0)]
    for invalid in (width, 256 if width == 140 else 768, 65535):
        yield invalid,0,0,1
        yield 1,2,invalid,3
    yield 0,192,1,0
    yield 0,1,1,255
    if width == 560:
        for delta in (254,255,256,257,510,511,512,513):
            yield 0,191,delta,0
            yield 559,1,559-delta,128
    rng = random.Random(6502)
    for _ in range(20):
        yield rng.randrange(width),rng.randrange(192),rng.randrange(width),rng.randrange(192)
    if width == 560:
        # Every bit in both banks, high-byte transitions and clipped endpoints.
        for x in (*range(14), 255, 256, 511, 512, 558, 559, 560, 65535):
            yield x,255,x,0
        yield 1,192,1,255
        yield 0,191,0,255


def points(width, x0, y0, x1, y1):
    if x0 != x1 and y0 != y1 and (max(x0,x1) >= width or max(y0,y1) >= 192):
        return
    if y0 == y1:
        x0,x1 = sorted((x0,x1))
        x1 = min(width-1,x1)
        if x0 > x1 or y0 >= 192:
            return
    elif x0 == x1:
        y0,y1 = sorted((y0,y1))
        y1 = min(191,y1)
        if y0 > y1 or x0 >= width:
            return
    dx,dy = abs(x1-x0),abs(y1-y0)
    sx,sy = (1 if x0 <= x1 else -1),(1 if y0 <= y1 else -1)
    err = dx-dy
    while True:
        yield x0,y0
        if (x0,y0) == (x1,y1):
            break
        e2 = 2*err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy


def check(work, mono, generic):
    width = 560 if mono else 140
    backend = 'mono' if mono else 'color'
    lines = list(cases(width))
    fixture = work/'lines.c'
    fixture.write_text('''#include "dhgr.h"
#include "gfx.h"
void seed(void);
void begin(void);
void end(void);
unsigned char state[6];
static const struct { unsigned x0; unsigned char y0; unsigned x1; unsigned char y1; } lines[] = {
''' + ','.join('{%d,%d,%d,%d}'%c for c in lines) + '''
};
int main(void) {
    unsigned char page, i;
    if (!dhgr_init()) return 1;
    seed();
    for (page = 1; page <= 2; ++page) {
        dhgr_draw_page(page);
        dhgr_show_page(3-page);
        for (i = 0; i < sizeof(lines)/sizeof(lines[0]); ++i) {
            dhgr_set_color((i+page) & ''' + ('1' if mono else '15') + ''');
            if (page == 1) asm("cli"); else asm("sei");
            begin();
            gfx_line(lines[i].x0,lines[i].y0,lines[i].x1,lines[i].y1);
            end();
        }
    }
    return 0;
}
''')
    probe = work/'probe.s'
    probe.write_text('''.export _seed, _begin, _end, _ready
.importzp sp
.import _state
.code
_seed:
    php
    sei
    ldx #0
@loop:
    lda #$a5
    .repeat 64,P
        sta $2000+P*256,x
    .endrepeat
    lda #$da
    sta $c005
    .repeat 64,P
        sta $2000+P*256,x
    .endrepeat
    sta $c004
    inx
    beq :+
    jmp @loop
:   plp
    rts
_begin:
    lda sp
    sta _state
    lda sp+1
    sta _state+1
    tsx
    stx _state+2
    rts
_end:
    lda sp
    sta _state+3
    lda sp+1
    sta _state+4
    tsx
    stx _state+5
    php
    pla
    sta $1000
_ready:
    rts
''')
    disk = build(work,fixture,extra_sources=[probe],gfx_backend=f'gfx_backend_dhgr_{backend}_ref.c',
                 generic_line=generic)
    linked = (work/'test.map').read_text().split('Segment list:')[0]
    module = 'gfx_line' if generic else 'gfx_line_dhgr_'+backend
    assert module+'.o):' in linked and 'gfx_line_hgr.o):' not in linked
    assert 'hgr_line_asm.o):' not in linked
    if not generic:
        assert 'gfx_line.o):' not in linked and f'gfx_backend_dhgr_{backend}_plot.o):' not in linked
    labels = a2test.labels(work/'test.lbl')
    steps = []
    expected = [[bytearray([v])*8192 for v in (0xA5,0xDA)] for _ in range(2)]
    stores = []
    for page in range(2):
        for x0,y0,x1,y1 in lines:
            steps += [labels.until('_begin')]
            if y0 != y1 and (mono or x0 != x1):
                steps.append('storewatch:2000:5FFF')
            steps += [labels.until('_ready'),'unstorewatch',labels.peek('_state',6),
                      'peek:1000:1','peek:C013:2','peek:C01C:1','peek:2000:16384',
                      'poke:C003:0','peek:2000:16384','poke:C002:0']
    result = a2test.run(disk,steps,iie=True,timeout=300)
    for stage in range(2*len(lines)):
        page,index = divmod(stage,len(lines))
        x0,y0,x1,y1 = lines[index]
        pen = (index+page+1) & (1 if mono else 15)
        for x,y in points(width,x0,y0,x1,y1):
            (pixel if mono else color_pixel)(expected[page],x,y,pen)
            if y0 != y1 and (mono or x0 != x1):
                first,last = (x,x) if mono else (4*x,4*x+3)
                for byte in range(first//7,last//7+1):
                    bank = 1-byte%2
                    addr = offset(y)+byte//2
                    # The vertical kernel masks IRQs for each read/modify/write.
                    masked = bool(page or bank or x0 == x1)
                    stores.append((8192*(page+1)+addr,bank,expected[page][bank][addr],masked))
        # Axis spans replace complete bytes, clearing bit 7. Diagonal
        # pixels and partial edges preserve all bits outside their mask.
        if y0 == y1 and y0 < 192:
            unit = 1 if mono else 4
            first = (min(x0,x1)*unit+6)//7
            end = min(width,max(x0,x1)+1)*unit//7
            for byte in range(first,end):
                expected[page][1-byte%2][offset(y0)+byte//2] &= 127
        state,irq,banks,display,main,aux = result.dumps[stage*6:stage*6+6]
        assert state[:3] == state[3:], (module,stage,'stack')
        assert bool(irq[0]&4) == bool(page), (module,stage,'IRQ')
        assert not any(v&128 for v in banks) and bool(display[0]&128) == (page == 0)
        for bank,actual in enumerate((main,aux)):
            assert actual == expected[0][bank]+expected[1][bank], (module,stage,lines[index],bank)
    actual = []
    for line in result.out.splitlines():
        if line.startswith('store '):
            fields = line.split()
            assert fields[9][-3:-1] == '00', line
            actual.append((int(fields[2],16),int(fields[9][-1]),int(fields[4][2:],16),
                           bool(int(fields[8][2:],16)&4)))
    assert actual == stores, (module,len(actual),len(stores),
                              next(((a,b) for a,b in zip(actual,stores) if a != b), None))
    print(module,backend,2*len(lines),'lines,',len(stores),'ordered stores, both pages/banks, stacks and IRQ mask OK.')


def main():
    for generic in (False,True):
        for mono in (False,True):
            with tempfile.TemporaryDirectory(prefix='gfx-dhgr-lines-') as directory:
                check(Path(directory),mono,generic)


if __name__ == '__main__':
    main()
