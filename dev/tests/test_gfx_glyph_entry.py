#!/usr/bin/env python3
"""GFX HGR cells: complete byte domains, wrap rules and glyph selection."""
import argparse
import tempfile
from pathlib import Path
from test_hgr import DEV, build, run, a2test, fonts, text, compile_source


def batches():
    for high in range(256):yield [(65,high,v) for v in range(256)]
    for high in range(256):yield [(high,v,32) for v in range(256)]
    for high in range(256):yield [(high,34,v) for v in range(256)]
    for case in ((0,0,0),(65,34,23),(255,255,255),(90,35,32)):yield [case]*256


def check_cold_glyph(iie):
    # The parameter probe below cannot see writes made by the real blitter.
    font = bytes(fonts.glyphs(0x20, 0x7F))
    for folded in (False, True):
        with tempfile.TemporaryDirectory(prefix='gfx-glyph-cold-') as directory:
            work = Path(directory)
            fixture = work/'cold.c'
            fixture.write_text('''#include "gfx.h"
#include "apple2io.h"
int main(void) {
    unsigned char i;
    for (i=0;i<35;++i) gfx_cell_glyph('A'+i,i,i+32u);
    gfx_cell_glyph('Z', 34, 23);
    gfx_cell_glyph('!', 0, 64);
    gfx_cell_glyph('X', 35, 1);
    gfx_cell_glyph('X', 32, 24);
    gfx_cell_glyph(0, 2, 1);
    gfx_cell_glyph(10, 3, 1);
    gfx_cell_glyph((char)255, 4, 1);
    apple2_getkey();
    return 0;
}
''')
            flags = ('--asm-define','HGRC_X7_FOLDED=1') if folded else ()
            disk = build(work,fixture,aflags=flags)
            labels = a2test.labels(work/'test.lbl')
            background = work/'video.bin'
            screen = bytearray([0x80])*16384
            background.write_bytes(screen)
            steps = [labels.until('_main'),f'load:{background}@2000',
                     labels.until('_apple2_getkey'),'peek:2000:16384']
            actual = a2test.run(disk,steps,iie=iie)
            for col in range(35):
                text(screen,font,8*col,(8*col)&255,chr(65+col),1)
            text(screen,font,272,184,'Z',1)
            text(screen,font,0,0,'!',1)
            assert actual.dumps == [screen], ('cold glyph',iie,folded)
    print('GFX glyph with real HGR renderer, lazy independent and folded tables OK.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iie',action='store_true')
    parser.add_argument('--reference', action='store_true', help='probe the portable C adapter')
    args=parser.parse_args()
    check_cold_glyph(args.iie)
    with tempfile.TemporaryDirectory(prefix='gfx-glyph-entry-') as directory:
        work=Path(directory);source=work/'entry.c'
        source.write_text('''#include "gfx.h"
void page_done(void);void finished(void);void align_call(void);
unsigned char records[6][256],index,align_mode;
static void prepare(void) {
    unsigned char j;records[0][index]=0;for(j=1;j<6;++j)records[j][index]=0xA5u;
}
int main(void) {
    unsigned value;unsigned char mode;
    volatile unsigned guard=0xA55Au;
    if(gfx_text_cols!=35 || gfx_text_rows!=24)for(;;) {}
    for(mode=0;mode<3;++mode) {
        value=0;
        do {
            index=(unsigned char)value;prepare();gfx_cell_color(index);
            if(mode==0)gfx_cell_glyph(65,(unsigned char)(value>>8),index);
            if(mode==1)gfx_cell_glyph((char)(value>>8),index,32);
            if(mode==2)gfx_cell_glyph((char)(value>>8),34,index);
            if(guard!=0xA55Au)for(;;) {}
            ++value;if((unsigned char)value==0)page_done();
        } while(value);
    }
    for(align_mode=0;align_mode<4;++align_mode) {
        for(value=0;value<256;++value) {
            index=(unsigned char)value;prepare();align_call();
            if(guard!=0xA55Au)for(;;) {}
        }
        page_done();
    }
    finished();for(;;) {}return 0;
}
''')
        marker=work/'marker.s';marker.write_text('.export _page_done, resume, _finished\n.code\n_page_done: nop\nresume: rts\n_finished: rts\n')
        align=work/'align.s';align.write_text('''.export _align_call
.import _index, _align_mode, _gfx_cell_glyph
.importzp sp
.rodata
chars: .byte 0,65,255,90
cols: .byte 0,34,255,35
rows: .byte 0,23,255,32
.bss
saved_sp: .res 2
.code
_align_call:
 lda sp
 sta saved_sp
 lda sp+1
 sta saved_sp+1
 lda _index
 sta sp
 lda #$91
 sta sp+1
 ldx _align_mode
 ldy #0
 lda cols,x
 sta (sp),y
 iny
 lda chars,x
 sta (sp),y
 iny
 lda #$a5
 sta (sp),y
 iny
 sta (sp),y
 lda rows,x
 jsr _gfx_cell_glyph
 clc
 lda _index
 adc #2
 tax
 lda #$91
 adc #0
 cmp sp+1
 bne fail
 cpx sp
 bne fail
 ldy #0
 lda (sp),y
 cmp #$a5
 bne fail
 iny
 lda (sp),y
 cmp #$a5
 bne fail
 lda saved_sp
 sta sp
 lda saved_sp+1
 sta sp+1
 rts
fail: jmp fail
''')
        build(work,source,extra_sources=(marker,align))
        stub='''.export _hgr_blit_glyph8
.import _records, _index
.importzp _hgr_g_col, _hgr_g_bit, _hgr_g_y, _hgr_g_glyph
.importzp ptr1, ptr2, ptr3, ptr4, tmp1, tmp2, tmp3, tmp4
.code
_hgr_blit_glyph8:
 ldx _index
 lda _records,x
 bne fail
 lda #1
 sta _records,x
 lda _hgr_g_col
 sta _records+256,x
 lda _hgr_g_bit
 sta _records+512,x
 lda _hgr_g_y
 sta _records+768,x
 lda _hgr_g_glyph
 sta _records+1024,x
 lda _hgr_g_glyph+1
 sta _records+1280,x
 lda #$a5
'''
        for name in ('ptr1','ptr1+1','ptr2','ptr2+1','ptr3','ptr3+1','ptr4','ptr4+1','tmp1','tmp2','tmp3','tmp4'):
            stub+=f' sta {name}\n'
        stub+=' tax\n tay\n rts\nfail: jmp fail\n'
        sink=work/'sink.s';sink.write_text(stub);obj=work/'sink.o';run(['ca65','-o',obj,sink])
        reference=[]
        if args.reference:
            reference=[work/'reference.o']
            compile_source(DEV/'lib/gfx/gfx_text_backend_hgr_ref.c',reference[0],
                           ['-t','none','-Oirs','-I',DEV/'lib/hgrc','-I',DEV/'lib/gfx'])
        run(['cl65','-t','none','-C',DEV/'cc65/apple2_hgr_c.cfg',
             '-Ln',work/'test.lbl','-o',work/'test.bin',work/'crt0_apple2.o',work/'entry.o',
             work/'apple2io_asm.o',work/'marker.o',work/'align.o',obj,*reference,work/'hgrc.lib'])
        labels=a2test.labels(work/'test.lbl');disk=a2test.build_disk(work,'TEST',work/'test.bin')
        cases=list(batches());steps=[]
        for _ in cases:steps += [labels.until('_page_done'),labels.peek('_records',1536),labels.until('resume')]
        steps += [labels.until('_finished')]
        result=a2test.run(disk,steps,iie=args.iie)
        assert len(result.dumps)==len(cases)
        def expected(ch,col,row):
            x, y = col*8, (row*8)&255
            if ch==0 or x>273 or y>184:
                return (0,)+(0xA5,)*5
            addr = labels['_hgr_font'] + 8*(ch-32 if 32<=ch<128 else 0)
            return (1,x//7,x%7,y,addr&255,addr>>8)

        for batch,values in enumerate(cases):
            planes=zip(*(expected(*case) for case in values))
            assert result.dumps[batch]==b''.join(map(bytes,planes)),('glyph arguments',batch)
        print(f'GFX HGR glyph: 197,632 calls, all col/row, char/col and char/row pairs, '
              f'full-width x and wrapped y, glyph addresses, no-op colors, scratch/caller guards '
              f'and 1,024 stack placements; IIe={args.iie}, C reference={args.reference}.')


if __name__=='__main__':main()
