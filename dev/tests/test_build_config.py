#!/usr/bin/env python3
"""Exercise incremental archive builds with colliding C/ASM basenames."""
import json
import re
import time
from pathlib import Path
import tempfile
from test_hgr import DEV, run, gfx_backend_sources


def check_native_backends():
    # Consumer vpaths must not prefer the portable C file sharing a native
    # stem, or cl65 can overwrite/delete that assembler source as a temporary.
    with tempfile.TemporaryDirectory(prefix='dhgr-native-build-') as directory:
        work=Path(directory)
        sources=gfx_backend_sources(work,'gfx_backend_dhgr_color_ref.c')
        native_vectors=[DEV/'lib/gfx/gfx_line_dhgr_color.s',DEV/'lib/gfx/gfx_rect.s']
        assert gfx_backend_sources(work,'gfx_backend_dhgr_color_ref.c',vectors=True)==sources+native_vectors
        native_circle=[DEV/'lib/gfx/gfx_circle.s']
        saved={source:source.read_bytes() for source in sources+native_vectors+native_circle}
        expected={'':'_gfx_width _gfx_height','set_color':'_dhgr_set_color',
                  'plot':'_gfx_plot','hline':'_gfx_hline','vline':'_gfx_vline',
                  'rect':'_gfx_filled_rect','clear':'_gfx_clear'}
        for name,consumer in (('demo',DEV.parent / 'demos/dhgr'),('rss',DEV.parent / 'games/robotspacestation')):
            build=work/name
            selected=sources+(native_vectors if name=='rss' else native_circle)
            objects=[build/(source.stem+'.o') for source in selected]
            run(['make','-s','-C',consumer,f'BUILD={build}',*objects])
            for source,obj in zip(selected,objects):
                suffix=source.stem.removeprefix('gfx_backend_dhgr_color').removeprefix('_')
                exports=set(re.findall(r'Name:\s+"([^"]+)"',run(['od65','--dump-exports',obj])))
                wanted=expected[suffix] if source in sources else '_'+source.stem.removesuffix('_dhgr_color')
                assert exports==set(wanted.split()),(consumer,source,exports)
            assert saved=={source:source.read_bytes() for source in sources+native_vectors+native_circle},'native source overwritten'
    print('DHGR demo/Robot Station: selected native backend objects, exact exports and source preservation OK.')


def main():
    with tempfile.TemporaryDirectory(prefix='hgr-build-') as directory:
        work = Path(directory)
        for name in ('first', 'second', 'third'):
            (work / name).mkdir()
        (work / 'first/same.c').write_text(
            '#ifndef OPTION\n#define OPTION 1\n#endif\nint first(void) {return OPTION;}\n')
        (work / 'second/same.c').write_text('int second(void) {return 7;}\n')
        (work / 'first/same.s').write_text(
            '.ifndef ASM_OPTION\nASM_OPTION=3\n.endif\n.export _third\n.code\n'
            '_third: lda #ASM_OPTION\nldx #0\nrts\n')
        (work / 'main.c').write_text(
            'int first(void); int second(void); int third(void);\n'
            'int main(void) {return first()+second()+third();}\n')
        sources = ' '.join(str(work / name) for name in
                           ('first/same.c', 'second/same.c', 'first/same.s'))
        mk = work / 'Makefile'
        mk.write_text(f'DEV := {DEV}\nHGRC := {DEV}/lib/hgrc\n'
                      f'HGRC_ALL_SRCS := {sources}\nHGRC_BUILD := {work}/build\n'
                      f'HGRC_LIB := {work}/build/lib.lib\n'
                      'all: $(HGRC_LIB)\n'
                      f'include {DEV}/lib/hgrc/hgrc_build.mk\n')
        command = ['make', '-s', '-f', mk]
        original_asm = (work / 'first/same.s').read_bytes()
        run(command)
        assert (work / 'first/same.s').read_bytes() == original_asm, 'C compilation overwrote ASM source'
        archive = work / 'build/lib.lib'
        config = work / 'build/config.json'
        objects = list((work / 'build').glob('*.o'))
        assert len(objects) == 3 and len({p.name for p in objects}) == 3
        stamps = {p: p.stat().st_mtime_ns for p in (*objects, archive, config)}
        run(command)
        assert stamps == {p: p.stat().st_mtime_ns for p in stamps}, 'no-op rebuilt archive'
        cobj = next(p for p in objects if 'first__same.c' in p.name)
        aobj = next(p for p in objects if 'same.s' in p.name)
        old_c, old_a = cobj.read_bytes(), aobj.read_bytes()
        binary = work / 'fixture.bin'
        link = ['cl65', '-t', 'none', '-o', binary, work / 'main.c', archive]
        run(link)
        original_binary = binary.read_bytes()
        run([*command, 'HGRC_CFLAGS=-t none -Oirs -D OPTION=2',
             'HGRC_ASMFLAGS=-t none -D ASM_OPTION=4'])
        assert cobj.read_bytes() != old_c and aobj.read_bytes() != old_a, (cobj.read_bytes()!=old_c, aobj.read_bytes()!=old_a, config.read_text())
        assert json.loads(config.read_text())['HGRC_CFLAGS'].endswith('OPTION=2')
        # Link all three members: ar65 must not replace equal source basenames.
        run(link)
        assert binary.read_bytes() != original_binary
        # Returning to defaults must invalidate objects as well.
        run(command)
        run(link)
        assert binary.read_bytes() == original_binary
        time.sleep(1.05)
        # Neither include lives in the library's known header directories.
        deep = work / 'third/deep.h'
        outer = work / 'first/outer.h'
        deep.write_text('#define INCLUDED_VALUE 1\n')
        outer.write_text('#include "../third/deep.h"\n')
        (work / 'first/same.c').write_text('#include "outer.h"\nint first(void) {return INCLUDED_VALUE;}\n')
        inc = work / 'third/deep.inc'
        inc.write_text('INCLUDED_ASM = 3\n')
        (work / 'first/same.s').write_text('.include "../third/deep.inc"\n.export _third\n.code\n_third: lda #INCLUDED_ASM\nldx #0\nrts\n')
        # GNU make 3.81 uses whole seconds for source dependencies.
        time.sleep(1.05)
        run(command)
        run(link)
        included_binary = binary.read_bytes()
        old_c, old_a = cobj.read_bytes(), aobj.read_bytes()
        time.sleep(1.05)
        deep.write_text('#define INCLUDED_VALUE 9\n')
        inc.write_text('INCLUDED_ASM = 5\n')
        run(command)
        assert cobj.read_bytes() != old_c, 'nested external C header did not rebuild'
        assert aobj.read_bytes() != old_a, 'external assembler include did not rebuild'
        run(link)
        assert binary.read_bytes() != included_binary
        stamps = {p: p.stat().st_mtime_ns for p in (*objects, archive, config)}
        run(command)
        assert stamps == {p:p.stat().st_mtime_ns for p in stamps}, 'dependency build not stable'
    check_native_backends()
    check_no_shared_stems()
    print('Archive build: distinct C/ASM members, no-op, flags and configuration rollback and transitive external C/ASM dependencies OK.')


def check_no_shared_stems():
    # `cl65 -c dir/x.c` writes its intermediate dir/x.s NEXT TO THE SOURCE and
    # deletes it afterwards: a hand-written dir/x.s would be lost (2026-11-07,
    # gfx_ellipse.s). C references therefore never share a stem with asm.
    tracked=run(['git','-C',DEV.parent,'ls-files','*.c','*.s']).split()
    asm={f[:-2] for f in tracked if f.endswith('.s')}
    shared=sorted(f for f in tracked if f.endswith('.c') and f[:-2] in asm)
    assert not shared,f'C sources sharing a stem with tracked asm (rename to *_ref.c): {shared}'
    print('No tracked .c shares its stem with a tracked .s.')


if __name__ == '__main__':
    main()
