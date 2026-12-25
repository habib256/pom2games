#!/usr/bin/env python3
"""HGR integration tests: actual cc65 code on portable a2run, both video pages.

The expected RAM is calculated per pixel in Python, including untouched bytes
and screen holes. No golden snapshots or host build of the target algorithm.
"""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
DEV = ROOT / 'dev'
sys.path.insert(0, str(DEV / 'tools'))
import fonts
import a2test
from a2test import hgr_offset as offset


def run(args, **kwargs):
    """Run a host command (cl65, make, an emulator...) and return its stdout."""
    p = subprocess.run([str(a) for a in args], capture_output=True, text=True, **kwargs)
    if p.returncode:
        raise RuntimeError(p.stdout + p.stderr)
    return p.stdout


def pixel(page, x, y, value, mode='set', white=False):
    if x >= 280 or y >= 192:
        return
    addr, bit = offset(y) + x // 7, 1 << (x % 7)
    if white:
        page[addr] &= 127
    if mode == 'xor':
        if value: page[addr] ^= bit
    elif value: page[addr] |= bit
    else: page[addr] &= 255 ^ bit


def rect(page, x0, y0, x1, y1, set=True):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    for y in range(y0, min(192, y1 + 1)):
        for x in range(x0, min(280, x1 + 1)):
            pixel(page, x, y, set, white=True)


def sprite(page, x, y, rows, width, mode='set'):
    for dy, bits in enumerate(rows):
        for dx in range(width):
            if bits & (1 << (width - 1 - dx)):
                pixel(page, x + dx, y + dy, 1, mode)


def text(page, font, x, y, s, scale):
    for ch in s:
        if x > (264 if scale == 2 else 273) or y > 192 - 8 * scale: break
        glyph = font[(ord(ch) - 32) * 8:(ord(ch) - 31) * 8]
        for dy, bits in enumerate(glyph):
            for dx in range(8):
                if bits & (1 << dx):
                    for sy in range(scale):
                        for sx in range(scale):
                            pixel(page, x + dx * scale + sx, y + dy * scale + sy, 1)
        x += 18 if scale == 2 else 8


def compile_source(source, obj, flags):
    # Keep compiler intermediates in the isolated test directory. cl65's
    # default adjacent .s would race other tests compiling the same library.
    source, obj = Path(source), Path(obj)
    if source.suffix == '.c':
        assembly = obj.with_suffix('.generated.s')
        run(['cl65', *flags, '-S', '-o', assembly, source])
        run(['cl65', *flags, '-c', '-o', obj, assembly])
    else:
        run(['cl65', *flags, '-c', '-o', obj, source])


def gfx_backend_sources(work, backend, vectors=False):
    """Resolve the selected archive family, retaining explicit custom C backends."""
    families={'gfx_backend_dhgr_mono_ref.c':'HGRC_DHGR_MONO_BACKEND',
              'gfx_backend_dhgr_color_ref.c':'HGRC_DHGR_COLOR_BACKEND'}
    if backend not in families:
        return [DEV/'lib/gfx'/name for name in ([backend,'gfx_line.s','gfx_rect.s'] if vectors else [backend])]
    family = families[backend]
    sources = '$(' + family + ')'
    if vectors:
        vector = family.replace('_BACKEND', '_VECTOR_SRCS')
        sources += ' $(or $(' + vector + '),$(HGRC_GENERIC_VECTOR_SRCS))'
    mk=work/'gfx_backend.mk'
    mk.write_text(f'HGRC := {DEV}/lib/hgrc\nGFX := {DEV}/lib/gfx\n'
                  f'include {DEV}/lib/hgrc/hgrc.mk\n'
                  'print:\n\t@echo '+sources+'\n')
    return [Path(s) for s in run(['make','-s','-f',mk,'print']).split()]


def build(work, fixture=None, extra_sources=(), gfx_backend=None, cflags=(), aflags=(), generic_line=False):
    # A tiny pre-shift bank: 10101 / 01110 / 11011, seven phases, two bytes/row.
    data = []
    for phase in range(7):
        for row in (0b10101, 0b01110, 0b11011):
            bits = sum(((row >> (4 - x)) & 1) << (phase + x) for x in range(5))
            data.extend((bits & 127, bits >> 7))
    (work / 'hgr_test_sprite.inc').write_text(
        'static const unsigned char test_bits[] = {' + ','.join(map(str, data)) + '};\n'
        'static const hgr_sprite_t test_sprite = {test_bits, 2, 3};\n')
    mk = work / 'sources.mk'
    mk.write_text(f'HGRC := {DEV}/lib/hgrc\nGFX := {DEV}/lib/gfx\n'
                  f'include {DEV}/lib/hgrc/hgrc.mk\n'
                  'print:\n\t@echo $(HGRC_ALL_SRCS)\n')
    sources = run(['make', '-s', '-f', mk, 'print']).split()
    if gfx_backend:
        sources = [s for s in sources if not Path(s).name.startswith('gfx_backend_hgr')
                   and Path(s).stem != 'gfx_line_hgr']
        # Keep the original archive order, including the shared gfx_rect.
        # This also makes placements comparable with generic reference builds.
        selected = gfx_backend_sources(work, gfx_backend, vectors=not generic_line)
        line = next((p for p in selected if p.stem.startswith('gfx_line')), DEV/'lib/gfx/gfx_line.s')
        sources.append(line)
        sources.extend(p for p in selected if p != line and p.stem != 'gfx_rect')
    sources.extend(extra_sources)
    objects = []
    for source in sources:
        source = Path(source)
        obj = work / (source.stem + '.o')
        compile_source(source, obj, ['-t', 'none', '-Oirs', *(cflags if source.suffix=='.c' else aflags), '-I', DEV / 'lib/hgrc',
             '-I', DEV / 'lib/apple2c', '-I', DEV / 'lib/gfx',
             '--asm-include-dir', DEV / 'lib/apple2',
             '--asm-include-dir', DEV / 'lib/hgrc'])
        objects.append(obj)
    archive = work / 'hgrc.lib'
    # ar65 'a' adds to an existing archive: a persistent work directory would
    # keep members whose source was deleted (duplicate exports at link time).
    archive.unlink(missing_ok=True)
    run(['ar65', 'a', archive, *objects])
    objects = []
    for source in (DEV / 'cc65/crt0_apple2.s', fixture or DEV / 'tests/hgr_fixture.c',
                   DEV / 'lib/apple2c/apple2io_asm.s'):
        obj = work / (source.stem + '.o')
        compile_source(source, obj, ['-t', 'none', '-Oirs', *(cflags if source.suffix=='.c' else ()), '-I', work, '-I', DEV / 'lib/hgrc',
             '-I', DEV / 'lib/apple2c', '-I', DEV / 'lib/gfx'])
        objects.append(obj)
    binary = work / 'test.bin'
    run(['cl65', '-t', 'none', '-C', DEV / 'cc65/apple2_hgr_c.cfg',
         '-m', work / 'test.map', '-Ln', work / 'test.lbl', '-o', binary, *objects, archive])
    return a2test.build_disk(work, 'TEST', binary)


def check_archive(work):
    cases = [
        ('page', 'hgr_set_draw_page(2);', 'hgr_set_draw_page.o',
         ('hgr_row.o', 'hgr_show_page.o', 'hgr_lores.o', 'hgr_columns.o')),
        ('row', 'return hgr_row(191) != 0;', 'hgr_build_rows.o',
         ('hgr_set_draw_page.o', 'hgr_show_page.o', 'hgr_rows_asm.o', 'hgr_lores.o', 'hgr_columns.o')),
        ('show', 'hgr_show_page();', 'hgr_show_page.o',
         ('hgr_set_draw_page.o', 'hgr_build_rows.o', 'hgr_row.o', 'hgr_rows_asm.o', 'hgr_lores.o')),
        ('lores_mode', 'hgr_lores_init();', 'hgr_lores_init_asm.o',
         ('hgr_mode_asm.o', 'hgr_mode_clear_asm.o', 'hgr_clear_asm.o', 'hgr_pixrect_asm.o')),
        ('lores_clear', 'hgr_lores_clear(5u);', 'hgr_lores_clear.o',
         ('hgr_lores.o', 'hgr_lores_setblock.o', 'hgr_lores_hlin.o', 'hgr_text8_asm.o')),
        ('lores_point', 'hgr_lores_setblock(39u,47u,5u);', 'hgr_lores.o',
         ('hgr_lores_clear.o', 'hgr_lores_hlin.o', 'hgr_lores_cell.o', 'hgr_lores_draw.o',
          'hgr_lores_getblock.o', 'hgr_text8_asm.o', 'hgr_pixrect_asm.o')),
        ('lores_read', 'return hgr_lores_getblock(39,47);', 'hgr_lores_getblock.o',
         ('hgr_lores_cell.o', 'hgr_lores_draw.o', 'hgr_lores_setblock.o', 'hgr_lores_clear.o')),
        ('lores_hline', 'hgr_lores_hlin(0,39,20,9);', 'hgr_lores_draw.o',
         ('hgr_lores_cell.o', 'hgr_lores_vlin.o', 'hgr_lores_rect.o', 'hgr_lores_clear.o')),
        ('lores_vline', 'hgr_lores_vlin(20,0,47,9);', 'hgr_lores_draw.o',
         ('hgr_lores_cell.o', 'hgr_lores_hlin.o', 'hgr_lores_rect.o', 'hgr_lores_clear.o')),
        ('lores_rect', 'hgr_lores_fill_rect(7,9,20,16,9);', 'hgr_lores_draw.o',
         ('hgr_lores_cell.o', 'hgr_lores_hlin.o', 'hgr_lores_vlin.o', 'hgr_lores_clear.o')),
        ('clear', 'hgr_clear(0u);', 'hgr_clear_asm.o',
         ('hgr_text16_asm.o', 'hgr_text8_asm.o', 'hgr_sprite_params.o', 'hgr_pixrect_asm.o',
          'hgr_set_draw_page.o', 'hgr_columns.o', 'hgr_masks.o', 'hgr_phases.o', 'hgr_tables.o')),
        ('text8', 'hgr_puts8(0u, 0u, "A");', 'hgr_text8_asm.o',
         ('hgr_set_draw_page.o', 'hgr_row.o', 'hgr_show_page.o', 'hgr_text16_asm.o', 'hgr_carrier_params.o', 'hgr_utoa_asm.o', 'hgr_pixrect_asm.o', 'hgr_sprite_params.o')),
        ('text16', 'hgr_puts(0u, 0u, "A");', 'hgr_text16_asm.o',
         ('hgr_text8_asm.o', 'hgr_utoa_asm.o', 'hgr_pixrect_asm.o', 'hgr_sprite_params.o')),
        ('tilemap_init', 'hgr_tilemap_t f; return hgr_tilemap_init(&f,(const unsigned char*)0x1000,(const unsigned char*)0x1800,256);',
         'hgr_tilemap.o', ('hgr_tile_restore.o', 'hgr_rows_asm.o', 'hgr_build_rows.o',
                           'hgr_columns.o', 'hgr_font.o', 'hgr_sprite_params.o')),
        ('hud8_init', 'hgr_hud8_field_t f; return hgr_hud8_init(&f,0,0,5);',
         'hgr_hud_init.o', ('hgr_hud.o', 'hgr_hud8_asm.o', 'hgr_hud_asm.o',
                           'hgr_text_addr.o', 'hgr_font.o', 'hgr_utoa_asm.o')),
        ('hud16_init', 'hgr_hud_field_t f; return hgr_hud_init(&f,0,0,14);',
         'hgr_hud_init.o', ('hgr_hud8.o', 'hgr_hud8_asm.o', 'hgr_hud_asm.o',
                           'hgr_text_addr.o', 'hgr_font.o', 'hgr_utoa_asm.o')),
        ('hud8', 'hgr_hud8_field_t f; hgr_hud8_init(&f,0,0,5); hgr_hud8_putu(&f,12345);',
         'hgr_hud8_asm.o', ('hgr_text_params.o', 'hgr_text_addr.o', 'hgr_font.o',
                           'hgr_text8_asm.o', 'hgr_text16_asm.o', 'hgr_hud_asm.o')),
        ('hud16', 'hgr_hud_field_t f; hgr_hud_init(&f,0,0,5); hgr_hud_putu(&f,12345);',
         'hgr_hud_asm.o', ('hgr_font.o', 'hgr_text_addr.o', 'hgr_text_params.o', 'hgr_text8_asm.o', 'hgr_text16_asm.o',
                            'hgr_hud8_asm.o', 'hgr_hud8_digits.o')),
        ('hud8_text', 'hgr_hud8_field_t f; hgr_hud8_init(&f,0,0,5); hgr_hud8_putu(&f,12345); hgr_puts8(0,16,"A");',
         'hgr_text_addr.o', ('hgr_text16_asm.o', 'hgr_hud_asm.o')),
        ('gfx_plot', 'gfx_plot(139,95);', 'hgr_pixel_asm.o',
         ('hgr_unplot.o', 'hgr_pixel_raw.o', 'hgr_hline.o', 'hgr_vline.o', 'hgr_fill_span.o', 'gfx_backend_hgr.o')),
        ('unplot', 'hgr_unplot(279,191);', 'hgr_unplot.o',
         ('hgr_plot.o', 'hgr_pixel_raw.o', 'gfx_backend_hgr_plot.o')),
        ('raw_point', 'hgr_build_tables(); hgr_p_x=279; hgr_p_y=191; hgr_plot_asm();',
         'hgr_pixel_raw.o', ('hgr_plot.o', 'hgr_unplot.o', 'gfx_backend_hgr_plot.o')),
        ('gfx_hline', 'gfx_hline(65535u,0,191);', 'hgr_hline.o',
         ('hgr_pixel_asm.o', 'hgr_vline.o', 'gfx_backend_hgr.o')),
        ('gfx_vline', 'gfx_vline(279,255,0);', 'hgr_vline.o',
         ('hgr_pixel_asm.o', 'hgr_hline.o', 'gfx_backend_hgr.o')),
        ('gfx_dimensions', 'return gfx_width == 280u && gfx_height == 192u;', 'gfx_backend_hgr.o',
         ('hgr_pixel_asm.o', 'hgr_hline.o', 'hgr_vline.o', 'hgr_fill_span.o', 'hgr_build_rows.o')),
        ('gfx_position', 'gfx_gotoxy(255,255);', 'gfx_gotoxy.o',
         ('gfx_text.o', 'gfx_putc.o', 'gfx_cell_glyph_hgr.o', 'hgr_font.o', 'hgr_text8_asm.o')),
        ('gfx_character', 'gfx_putc(65);', 'gfx_putc.o',
         ('gfx_text.o', 'gfx_gotoxy.o', 'gfx_putu.o', 'gfx_puti.o', 'gfx_putx.o')),
        ('gfx_string', 'gfx_text("A");', 'gfx_text.o',
         ('gfx_gotoxy.o', 'gfx_putu.o', 'gfx_puti.o', 'gfx_putx.o')),
        ('gfx_clear', 'gfx_clear(255);', 'hgr_clear_asm.o',
         ('gfx_backend_hgr_rect.o', 'hgr_pixrect_asm.o', 'hgr_columns.o', 'hgr_masks.o')),
        ('rectangle', 'gfx_filled_rect(0u, 0u, 279u, 191u);', 'hgr_pixrect_asm.o',
         ('hgr_text_params.o', 'hgr_cell_asm.o', 'hgr_carrier_params.o', 'hgr_sprite_params.o',
          'gfx_backend_hgr_clear.o', 'hgr_clear_asm.o')),
        ('byte_rectangle', 'hgr_fill_rect(191,1,39,1,255);', 'hgr_rect.o',
         ('hgr_pixrect.o', 'hgr_cell.o', 'hgr_pixrect_asm.o', 'hgr_columns.o', 'hgr_masks.o')),
        ('pixel_rectangle', 'hgr_fill_pixrect(279,191,1,1);', 'hgr_pixrect.o',
         ('hgr_rect.o', 'hgr_cell.o', 'hgr_cell_asm.o', 'hgr_phases.o')),
        ('cell', 'hgr_cell(34,23,255);', 'hgr_cell.o',
         ('hgr_rect.o', 'hgr_pixrect.o', 'hgr_phases.o')),
        ('horizontal', 'hgr_hline(65535u,7,191);', 'hgr_hline.o',
         ('hgr_vline.o', 'hgr_line.o', 'hgr_line_asm.o', 'hgr_phases.o')),
        ('vertical', 'hgr_vline(279,255,0);', 'hgr_vline.o',
         ('hgr_hline.o', 'hgr_line.o', 'hgr_line_asm.o', 'hgr_phases.o')),
        ('colorize', 'hgr_colorize(279,191,1,1,HGR_ORANGE);', 'hgr_colorize.o',
         ('hgr_pixrect_asm.o', 'hgr_byte_rect_asm.o', 'hgr_cell.o', 'hgr_masks.o',
          'hgr_phases.o', 'hgr_text16_asm.o')),
        ('sprite7', 'hgr_blit7(0u, 0u, 1u, 1u, bits, HGR_SET);', 'hgr_blit7_asm.o',
         ('hgr_bitmap_asm.o', 'hgr_preshift_asm.o', 'hgr_text_params.o', 'hgr_pixrect_asm.o',
          'hgr_masks.o', 'hgr_phases.o', 'hgr_tables.o')),
        ('inflate_x2', 'unsigned char out[4]; hgr_inflate_x2(bits,1,1,1,out);', 'hgr_inflate_x2_asm.o',
         ('hgr_blit_x2.o', 'hgr_blit7_asm.o', 'hgr_pixel_asm.o', 'hgr_font.o', 'hgr_build_rows.o')),
        ('blit_x2', 'hgr_blit_x2(0,0,bits,1,1,1,HGR_SET);', 'hgr_blit_x2.o',
         ('hgr_bitmap_asm.o', 'hgr_pixel_asm.o', 'hgr_font.o')),
        ('bitmap', 'hgr_blit(279u,191u,1u,1u,bits,HGR_SET);', 'hgr_bitmap_asm.o',
         ('hgr_bitmap_mask.o', 'hgr_blit7.o', 'hgr_blit7_asm.o', 'hgr_preshift_asm.o', 'hgr_pixrect_asm.o',
          'hgr_phases.o', 'hgr_tables.o')),
        ('preshift', 'static const hgr_sprite_t s={bits,1,1}; hgr_sprite(0,0,&s,HGR_SET);',
         'hgr_preshift_validate.o', ('hgr_preshift_xor.o', 'hgr_blit7.o', 'hgr_bitmap_asm.o', 'hgr_masks.o')),
        ('preshift_xor', 'static const hgr_sprite_t s={bits,1,1}; hgr_sprite_xor(0,0,&s);',
         'hgr_blit7_xor.o', ('hgr_preshift.o', 'hgr_blit7.o', 'hgr_blit7_asm.o',
                             'hgr_bitmap_asm.o', 'hgr_masks.o')),
        ('number8', 'hgr_putu8(0,0,65535u);', 'hgr_num_prepare.o',
         ('hgr_num_unsigned.o', 'hgr_text16_asm.o', 'gfx_num_dec.o')),
        ('number16', 'hgr_putu(0,0,65535u);', 'hgr_num_prepare.o',
         ('hgr_num_small.o', 'hgr_text8_asm.o', 'gfx_num_dec.o')),
        ('number_field', 'hgr_putu_field(0,0,42,5);', 'hgr_num_field.o',
         ('gfx_num_dec.o', 'hgr_num_prepare.o', 'hgr_num_unsigned.o', 'hgr_num_small.o', 'hgr_num_signed.o', 'hgr_num_hex.o')),
        ('number_hex', 'hgr_putx(0,0,65535u);', 'hgr_num_hex.o',
         ('hgr_num_prepare.o', 'hgr_num_unsigned.o', 'hgr_num_small.o', 'hgr_num_signed.o', 'hgr_utoa_asm.o')),
        ('number_signed', 'hgr_puti(0,0,-32768);', 'hgr_num_signed.o',
         ('hgr_num_prepare.o', 'hgr_num_unsigned.o', 'hgr_num_small.o', 'hgr_num_hex.o')),
        ('numbers_both', 'hgr_putu(0,0,65535u); hgr_putu8(0,16,65535u);', 'hgr_num_prepare.o',
         ('gfx_num_dec.o', 'hgr_num_signed.o', 'hgr_num_hex.o')),
        ('decimal', 'char b[7]; gfx_utoa(b,65535u); gfx_itoa(b,-32767-1);', 'gfx_num_dec.o',
         ('hgr_text8_asm.o', 'hgr_text16_asm.o', 'hgr_sprite_params.o')),
        ('unsigned_decimal', 'char b[6]; gfx_utoa(b,65535u);', 'gfx_num_dec.o',
         ('gfx_num_signed.o', 'hgr_text8_asm.o', 'hgr_text16_asm.o')),
        ('cell_color', 'gfx_cell_color(255);', 'gfx_cell_color_hgr.o',
         ('gfx_cell_glyph_hgr.o', 'gfx_text_backend_hgr.o', 'gfx_text.o', 'hgr_font.o', 'hgr_text8_asm.o')),
        ('cell_dimensions', 'return gfx_text_cols+gfx_text_rows;', 'gfx_text_backend_hgr.o',
         ('gfx_cell_glyph_hgr.o', 'gfx_cell_color_hgr.o', 'gfx_text.o', 'hgr_font.o', 'hgr_text8_asm.o')),
        ('cell_glyph', 'gfx_cell_glyph(65,34,23);', 'hgr_text8_asm.o',
         ('hgr_text8.o', 'hgr_text8_run.o', 'hgr_text_params.o',
          'hgr_columns.o', 'hgr_phases.o', 'hgr_masks.o')),
        ('cell_plain', 'gfx_gotoxy(0u,0u); gfx_text("A");', 'gfx_text.o',
         ('gfx_num_dec.o', 'gfx_num_signed.o', 'gfx_num_hex.o')),
        ('cell_hex', 'gfx_putx(65535u);', 'gfx_num_hex.o',
         ('gfx_num_dec.o', 'gfx_num_signed.o')),
        ('cell_signed', 'gfx_puti(-32767-1);', 'hgr_utoa_asm.o',
         ('gfx_num_dec.o', 'gfx_num_signed.o', 'gfx_num_hex.o', 'gfx_putu.o')),
        ('celltext', 'gfx_gotoxy(0u,0u); gfx_text("A"); gfx_putu(42u);', 'gfx_text.o',
         ('gfx_num_dec.o', 'gfx_num_signed.o', 'gfx_num_hex.o', 'hgr_text16_asm.o',
          'hgr_sprite_params.o', 'hgr_pixrect_asm.o')),
        ('dhgr_draw_page', 'dhgr_draw_page(2);', 'dhgr_draw_page.o',
         ('dhgr_get_draw_page.o', 'dhgr_get_display_page.o', 'dhgr_flip.o', 'dhgr_asm.o')),
        ('dhgr_get_draw_page', 'return dhgr_get_draw_page();', 'dhgr_get_draw_page.o',
         ('dhgr_draw_page.o', 'dhgr_get_display_page.o', 'dhgr_flip.o', 'dhgr_asm.o')),
        ('dhgr_get_display_page', 'return dhgr_get_display_page();', 'dhgr_get_display_page.o',
         ('dhgr_draw_page.o', 'dhgr_get_draw_page.o', 'dhgr_flip.o', 'dhgr_asm.o')),
        ('dhgr_mode', 'dhgr_init();', 'dhgr_state.o',
         ('dhgr_pixel_asm.o', 'dhgr_fill.o', 'dhgr_block.o', 'dhgr_small_asm.o', 'gfx_u16_digits.o',
          'dhgr_clear_asm.o', 'dhgr_span_asm.o', 'dhgr_rows.o', 'dhgr_cells.o',
          'dhgr_address_state.o', 'dhgr_pattern_state.o', 'dhgr_span_state.o',
          'dhgr_legacy_params.o', 'dhgr_sprite_mask_state.o')),
        ('dhgr_pixel', 'dhgr_plot(1u,1u,1u);', 'dhgr_pixel_asm.o',
         ('dhgr_fill.o', 'dhgr_address_asm.o', 'dhgr_block.o', 'dhgr_small_asm.o', 'dhgr_getpixel_asm.o')),
        ('dhgr_color_dot', 'dhgr_color_dot(10u);', 'dhgr_plot_color_asm.o',
         ('dhgr_plot_color.o', 'dhgr_span_asm.o', 'dhgr_pixel_asm.o')),
        ('dhgr_plot_color', 'dhgr_plot_color(9u,10u,5u);', 'dhgr_plot_color.o',
         ('dhgr_span_asm.o', 'dhgr_pixel_asm.o')),
        ('dhgr_read', 'return dhgr_getpixel(1u,1u);', 'dhgr_getpixel_asm.o',
         ('dhgr_fill.o', 'dhgr_block.o', 'dhgr_span_asm.o', 'dhgr_pixel_asm.o')),
        ('dhgr_fill', 'dhgr_fill_rect(1u,1u,2u,2u,9u);', 'dhgr_fill.o',
         ('dhgr_pixel_asm.o', 'dhgr_address_asm.o', 'dhgr_block.o', 'dhgr_small_asm.o',
          'dhgr_clear.o', 'dhgr_clear_asm.o', 'dhgr_fill_bits.o', 'dhgr_bit_rect.o', 'dhgr_plot_color_asm.o')),
        ('dhgr_clear_rows', 'dhgr_clear_rows(191,255,255);', 'dhgr_clear_rows.o',
         ('dhgr_pixel_asm.o', 'dhgr_fill.o', 'dhgr_fill_bits.o', 'dhgr_bit_rect.o',
          'dhgr_span_asm.o', 'dhgr_small_asm.o', 'dhgr_clear.o', 'dhgr_clear_asm.o')),
        ('dhgr_clear', 'dhgr_clear(9u);', 'dhgr_clear_asm.o',
         ('dhgr_pixel_asm.o', 'dhgr_fill.o', 'dhgr_fill_bits.o', 'dhgr_bit_rect.o',
          'dhgr_span_asm.o', 'dhgr_small_asm.o', 'dhgr_rows.o', 'dhgr_cells.o')),
        ('dhgr_hline', 'dhgr_hline(559,0,191,1);', 'dhgr_hline.o',
         ('dhgr_vline.o', 'dhgr_fill.o', 'dhgr_fill_bits.o', 'dhgr_bit_rect.o',
          'dhgr_clear.o', 'dhgr_clear_asm.o', 'dhgr_pattern_asm.o')),
        ('dhgr_vline', 'dhgr_vline(559,191,0,1);', 'dhgr_vline.o',
         ('dhgr_hline.o', 'dhgr_fill.o', 'dhgr_fill_bits.o', 'dhgr_bit_rect.o',
          'dhgr_span_asm.o', 'dhgr_span_state.o',
          'dhgr_clear.o', 'dhgr_clear_asm.o', 'dhgr_pattern_asm.o')),
        ('dhgr_bits', 'dhgr_fill_bits(1u,1u,2u,2u,1u);', 'dhgr_span_asm.o',
         ('dhgr_pixel_asm.o', 'dhgr_fill.o', 'dhgr_clear.o', 'dhgr_clear_asm.o',
          'dhgr_pattern_asm.o', 'dhgr_plot_color_asm.o')),
        ('dhgr_small', 'dhgr_small_x=0; dhgr_small_y=0; dhgr_small_char(65u);', 'dhgr_small_asm.o',
         ('dhgr_small.o', 'dhgr_small_string.o', 'hgr_font.o', 'dhgr_fill.o',
          'dhgr_clear_asm.o', 'dhgr_span_asm.o', 'dhgr_rows.o', 'dhgr_cells.o')),
        ('dhgr_block', 'unsigned char b[1]; dhgr_read_block(0u,0u,1u,1u,b,1u);', 'dhgr_block.o',
         ('dhgr_pixel_asm.o', 'dhgr_fill.o', 'dhgr_sprite.o', 'dhgr_small_asm.o', 'dhgr_cells.o',
          'dhgr_address_asm.o', 'dhgr_write_block.o', 'dhgr_sprite_asm.o',
          'dhgr_pattern_state.o', 'dhgr_span_state.o', 'dhgr_legacy_params.o', 'dhgr_sprite_mask_state.o')),
        ('dhgr_sprite', 'dhgr_sprite(1u,0u,1u,1u,2u,bits,bits);', 'dhgr_sprite.o',
         ('dhgr_address_asm.o', 'dhgr_block.o', 'dhgr_read_block.o', 'dhgr_write_block.o', 'dhgr_pixel_asm.o', 'dhgr_block_asm.o',
          'dhgr_pattern_state.o', 'dhgr_span_state.o', 'dhgr_legacy_params.o')),
        ('dhgr_write_block', 'dhgr_write_block(0u,0u,1u,1u,bits,1u);', 'dhgr_block.o',
         ('dhgr_address_asm.o', 'dhgr_read_block.o', 'dhgr_pixel_asm.o', 'dhgr_sprite.o', 'dhgr_sprite_asm.o',
          'dhgr_pattern_state.o', 'dhgr_span_state.o', 'dhgr_legacy_params.o', 'dhgr_sprite_mask_state.o')),
        ('dhgr_transfer_setup', 'unsigned char b[1]; dhgr_read_block(0u,0u,1u,1u,b,1u);',
         'dhgr_block_setup.o', ('dhgr_sprite_asm.o',)),
        ('dhgr_sprite_setup', 'dhgr_sprite(1u,0u,1u,1u,2u,bits,bits);',
         'dhgr_block_setup.o', ('dhgr_block_asm.o',)),
    ]
    masked = {'hgr_ms_run': 'hgr_sprmask_draw.o', 'hgr_ms_save_run': 'hgr_sprmask_save.o',
              'hgr_ms_restore_run': 'hgr_sprmask_restore.o', 'hgr_msu_run': 'hgr_sprmask_save_draw.o'}
    for entry, member in masked.items():
        cases.append((entry, entry+'();', member,
                      tuple(other for other in masked.values() if other != member)))
    for name, call, required, excluded in cases:
        source = work / ('link_' + name + '.c')
        source.write_text('#include "hgr.h"\n#include "hgr_internal.h"\n#include "hgr_x2.h"\n#include "gfx.h"\n#include "dhgr.h"\n#include "dhgr_internal.h"\n'
                          'static const unsigned char bits[] = {127};\n'
                          'int main(void) {' + call + 'return 0;}\n')
        obj, binary, mapfile = source.with_suffix('.o'), source.with_suffix('.bin'), source.with_suffix('.map')
        compile_source(source, obj, ['-t', 'none', '-Oirs', '-I', DEV / 'lib/hgrc',
             '-I', DEV / 'lib/apple2c', '-I', DEV / 'lib/gfx'])
        run(['cl65', '-t', 'none', '-C', DEV / 'cc65/apple2_hgr_c.cfg',
             '-m', mapfile, '-Ln', binary.with_suffix('.lbl'), '-o', binary, work / 'crt0_apple2.o', obj, work / 'hgrc.lib'])
        linked = set(re.findall(r'hgrc\.lib\(([^)]+)\)', mapfile.read_text()))
        if name.startswith('lores_'):
            assert not linked.intersection(('hgr_set_draw_page.o', 'hgr_build_rows.o',
                                             'hgr_rows_asm.o', 'hgr_row.o')), (name, 'unexpected HGR tables/page manager')
        if not name.startswith('dhgr_'):
            assert not any(n.startswith('dhgr') for n in linked), (name, 'unexpected DHGR dependency')
        if name.startswith('dhgr_') and name != 'dhgr_flip':
            assert 'dhgr_flip.o' not in linked, (name, 'unused flip')
        if name == 'dhgr_clear':
            assert 'dhgr_asm.o' not in linked, (name, 'unused mode manager')
        if name in ('gfx_plot', 'gfx_hline', 'gfx_vline', 'gfx_clear'):
            labels = a2test.labels(binary.with_suffix('.lbl'))
            assert labels['_' + name] == labels['_hgr_' + name[4:]], (name, 'not a direct alias')
        assert required in linked, (name, 'missing kernel', required)
        assert not linked.intersection(excluded), (name, 'unwanted families', linked.intersection(excluded))
    print(f'HGR/DHGR archive: {len(cases)} minimal programs exclude unused code and zero-page families.')


def check_text_advances(work, font):
    source = work / 'text_advances.c'
    source.write_text('''#include "hgr.h"
int main(void) {
    unsigned char page, phase;
    for (page=1; page<=2; ++page) {
        hgr_set_draw_page(page); hgr_clear(170u);
        for (phase=0; phase<7; ++phase) {
            hgr_puts8(phase,phase*24u,"ABCD9?");
            hgr_puts8(250u+phase,phase*24u,"ABCD9?");
            hgr_puts(phase,phase*24u+8u,"ABCD9?");
            hgr_puts(250u+phase,phase*24u+8u,"ABCD9?");
        }
    }
    apple2_getkey();
    for (;;) {}
    return 0;
}
''')
    build(work, source)
    L = a2test.labels(work / 'test.lbl', strip=True)
    result = a2test.run(None, a2test.bin_steps(work / 'test.bin') +
                        [L.until('apple2_getkey', 10000), 'peek:2000:16384'])
    expected = bytearray([170]) * 8192
    for phase in range(7):
        for x in (phase, 250 + phase):
            text(expected, font, x, phase*24, 'ABCD9?', 1)
            text(expected, font, x, phase*24+8, 'ABCD9?', 2)
    assert result.mem(0x2000, 16384) == expected * 2, 'text pen advance or edge clipping'
    print('HGR text advance: native/doubled strings, seven phases, right clipping and both pages OK.')


def check_cell_grid(work):
    source = work / 'cell_grid.c'
    source.write_text('''#include "hgr.h"
int main(void) {
    unsigned x, y;
    unsigned char page;
    for (page=1; page<=2; ++page) {
        hgr_set_draw_page(page); hgr_clear(170u);
        for (y=0; y<24; ++y)
            for (x=0; x<35; ++x) hgr_cell(x,y,(x+y+page)&1u);
        /* Every invalid byte coordinate must leave the screen alone. */
        for (x=35; x<256; ++x) hgr_cell(x,0u,1u);
        for (y=24; y<256; ++y) hgr_cell(0u,y,1u);
    }
    apple2_getkey();
    for (;;) {}
    return 0;
}
''')
    disk = build(work, source)
    L = a2test.labels(work / 'test.lbl', strip=True)
    result = a2test.run(None, a2test.bin_steps(work / 'test.bin') +
                        [L.until('apple2_getkey', 10000), 'peek:2000:16384'])
    expected = bytearray()
    for page in (1, 2):
        view = bytearray([170]) * 8192
        for y in range(24):
            for x in range(35):
                rect(view, x*8, y*8, x*8+5, y*8+5, bool((x+y+page) & 1))
        expected.extend(view)
    assert result.mem(0x2000, 16384) == expected, 'cell grid, clipping or screen holes'
    print('HGR cells: all 840 positions on both pages, invalid byte coordinates and holes OK.')


def check_cell_text(work, font):
    disk = build(work, DEV / 'tests/gfx_text_fixture.c')
    steps = ['wait:1100']
    for _ in range(4):
        steps += ['peek:1000:1','peek:2000:16384','key: ','wait:60']
    output = run([DEV / 'tools/a2run/a2run','--disk',disk,*steps])
    blocks = re.split(r'(?m)^1000:',output)[1:]
    assert len(blocks) == 4
    page1, page2 = bytes([42])*8192, bytearray(8192)
    for stage, block in enumerate(blocks):
        assert int(block.splitlines()[0],16) == stage
        if stage == 1:
            for x,y,ch in ((272,0,'A'),(0,8,'B'),(0,16,'C'),(0,16,'D')):
                text(page2,font,x,y,ch,1)
        elif stage == 2:
            for y,value in ((24,'65535'),(32,'-32768'),(40,'ABCD')):
                text(page2,font,16,y,value,1)
        elif stage == 3:
            text(page2,font,272,184,'Z',1)
            text(page2,font,0,184,'Q',1)
        lines = re.findall(r'(?m)^[2345][0-9A-F]{3}: ([0-9A-F ]+)$',block)
        actual = bytes.fromhex(' '.join(lines))
        assert actual == page1 + page2, ('gfx cell text scene',stage)
    print('GFX text: 4 scenes passed; page 2, wrap/newline/carriage return,')
    print('decimal/signed/hex, white cells and edge clamping.')


def main():
    run(['make', '-C', DEV / 'tools/a2run'])
    font = bytes(fonts.glyphs(0x20, 0x7F))
    with tempfile.TemporaryDirectory(prefix='pom2-hgr-') as work:
        work = Path(work)
        disk = build(work)
        check_archive(work)
        steps = ['wait:1100']
        for stage in range(21):
            steps += ['peek:1000:1', 'peek:2000:16384', 'key: ', 'wait:300']
        output = run([DEV / 'tools/a2run/a2run', '--disk', disk, *steps])
        blocks = re.split(r'(?m)^1000:', output)[1:]
        assert len(blocks) == 21, 'missing checkpoints'
        page = bytearray([128]) * 8192
        page2 = bytearray([42]) * 8192
        rows = (0x297, 0x16A, 0x3FC)  # 10 leftmost bits of A5 C0 / 5A 80 / FF 00
        for stage, block in enumerate(blocks):
            assert int(block.splitlines()[0], 16) == stage, (stage, 'guest did not finish')
            if stage == 1: rect(page, 0, 0, 255, 3)
            elif stage == 2: rect(page, 0, 5, 279, 8)
            elif stage == 3: rect(page, 65535, 255, 100, 180)
            elif stage == 5:
                rect(page, 3, 15, 12, 16)
                rect(page, 275, 189, 529, 443)
            elif stage == 6: rect(page, 6, 15, 9, 15, False)
            elif stage == 7:
                for x in range(280): pixel(page, x, x % 192, 1)
                for x in range(0, 280, 3): pixel(page, x, x % 192, 0)
            elif stage == 8:
                page[offset(190) + 39] |= 0x12
                page[offset(191) + 39] |= 0x61
            elif stage == 9:
                for p in range(7): sprite(page, p * 22, 50, rows, 10)
                sprite(page, 276, 191, rows, 10)
            elif stage in (11, 12):
                for p in range(7): sprite(page, p * 22, 80, (21, 14, 27), 5, 'xor')
                sprite(page, 276, 191, (21, 14, 27), 5, 'xor')
                if stage == 12:
                    for dy, bits in enumerate((21, 14, 27)):
                        for dx in range(5):
                            if bits & (1 << (4 - dx)): pixel(page, 200 + dx, 80 + dy, 0)
            elif stage == 13:
                text(page, font, 13, 120, 'Hi!', 1)
                text(page, font, 150, 120, 'AB', 2)
                text(page, font, 273, 184, 'AB', 1)
            elif stage == 14:
                for y in range(100, 104):
                    for col in range(6): page[offset(y) + col] = 128 | (0x2A if col % 2 == 0 else 0x55)
            elif stage == 15:
                for x, y, ch, high in ((6, 136, 'C', 128), (15, 154, 'D', 0)):
                    glyph = bytearray(8192)
                    text(glyph, font, x, y, ch, 2)
                    for yy in range(y, y + 16):
                        for col in range(40):
                            addr = offset(yy) + col
                            if glyph[addr]:
                                carrier = 0x2A if col % 2 == 0 else 0x55
                                page[addr] |= (glyph[addr] & carrier) | high
            elif stage == 16:
                rect(page, 50, 20, 137, 35, False)
                text(page, font, 122, 20, '9', 2)
                text(page, font, 0, 20, '0', 2)
                text(page, font, 150, 20, '-32768', 2)
                text(page, font, 0, 40, 'ABCD', 2)
                text(page, font, 220, 60, '65535', 1)
            elif stage == 17: rect(page, 272, 184, 277, 189)
            elif stage == 18: rect(page, 272, 184, 277, 189, False)
            elif stage == 19: rect(page2, 279, 191, 0, 0)
            lines = re.findall(r'(?m)^[2345][0-9A-F]{3}: ((?:[0-9A-F]{2} ?)+)$', block)
            actual, expected = bytes.fromhex(' '.join(lines)), page + page2
            assert len(actual) == 16384, (stage, len(actual))
            if actual != expected:
                i = next(i for i, (a, b) in enumerate(zip(actual, expected)) if a != b)
                raise AssertionError(f'stage {stage}: ${0x2000+i:04X} = {actual[i]:02X}, expected {expected[i]:02X}')
        print('HGR: 21 checkpoints passed (rectangles 256/280, clipping, both pages,')
        print('pixels, sprites SET/CLEAR/XOR and 7 phases, text, numbers, cells, colorization).')
        check_cell_text(work, font)
        check_cell_grid(work)
        check_text_advances(work, font)


if __name__ == '__main__':
    main()
