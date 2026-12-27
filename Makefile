# pom2games — build every disk
#
#   make            -> dist/*.dsk et dist/*.po (demo disks in dist/demos/),
#                      plus dist/woz/: a .woz twin of each 140K one for the MiSTer core
#   make test       -> build, then the FAST tier: each program's `make test`
#                      plus the quick dev/ checks (libraries, tools, bench-check)
#   make test-long  -> the LONG tier: each program's `make test-long` (full
#                      campaigns, every level, journeys...)
#   make test-all   -> both tiers (what `make test` ran before the split)
#   make test-changed [BASE=<ref>] [LONG=1] [SOURCES_ONLY=1]
#                   -> only the programs the working tree changes vs BASE
#                      (default origin/main, else HEAD): their sources or
#                      their freshly built disk image differ; dev/ checks
#                      when dev/ changed (dev/tools/test_changed.py)
#   make check      -> rebuild every disk from scratch and fail if one differs
#                      from the committed dist/*.dsk et dist/*.po (sources and disks agree)
#   make clean      -> remove the build/ folders (the disks stay)
#   make distclean  -> remove the build/ folders and dist/*.dsk et dist/*.po
#
# Each folder builds on its own too: make -C games/chess [run], still into ./dist.
# Test tiers, the convention for every program (and a new game):
#   make -C <game> test       fast (a minute or two): run it after each change
#   make -C <game> test-long  long campaigns; may be empty
# test-<game> runs the first, test-<game>-long the second.

# Root targets share game build directories and test artifacts. In particular,
# test/test-long must not overlap each other or the global build under make -j.
# Sub-makes retain the jobserver and may parallelize their own dependencies.
.NOTPARALLEL:

PYTHON ?= python3

II_PLUS_GAMES := arkabreakout micro-sokoban chess maze3d snake pinball light3dball wilderness dirtbike rogue
IIE_PRODOS_GAMES := chromabreak wargalagaii robotspacestation
GAME_DIRS := $(addprefix games/,$(II_PLUS_GAMES) $(IIE_PRODOS_GAMES) cutrope neowilderness)
DEMO_DIRS := $(addprefix demos/,hgr dhgr perspective dhgr_action lander halfpipe rope catapult physics ezcolor)
DIRS := $(GAME_DIRS) $(DEMO_DIRS) dev/examples/hello
project = $(if $(filter physics ezcolor,$1),demos,games)/$1
# Programs whose own `make test` / `make test-long` belong to the root tiers.
TESTED := pinball chromabreak arkabreakout chess micro-sokoban light3dball wilderness dirtbike \
          wargalagaii snake robotspacestation rogue
TESTED += cutrope maze3d
# neowilderness: its XL suite, 74 tests in parallel (~1.5 min, ~2.5 min with a
# cold LZ cache; 8 min in sequence). physics: smoke test on //e and //c,
# NTSC and PAL (its disk stays in demos/physics/build/).
# ezcolor: the nine TMS9918 demos on POM2's E-Z Color card (~20 s).
TESTED += neowilderness physics ezcolor

all:
	@for d in $(DIRS); do $(MAKE) -C $$d || exit 1; done

.PHONY: games demos examples help test-games test-demos
games:
	@for d in $(GAME_DIRS); do $(MAKE) -C $$d || exit 1; done
demos:
	@for d in $(DEMO_DIRS); do $(MAKE) -C $$d || exit 1; done
examples:
	$(MAKE) -C dev/examples/hello
help:
	@echo "make games | demos | examples | test-games | test-demos | test | check"
test-games: games $(addprefix test-,$(filter-out physics ezcolor,$(TESTED)))
test-demos: demos dev/tools/a2run/a2run
	$(MAKE) -C dev/tools/a2shot
	@for d in $(DEMO_DIRS); do $(MAKE) -C $$d test || exit 1; done

# Quick dev/ checks: shared libraries, examples, tools, performance budgets.
DEV_CHECKS := test-hgr test-frame test-hgr-example test-assets bench-check \
              test-techniques test-tools test-minimal test-woz
DEV_CHECKS += test-dhgr-action
DEV_CHECKS += test-lander-example
DEV_CHECKS += test-halfpipe-example
DEV_CHECKS += test-rope-example test-catapult-example test-verlet-contact

# The dev/ checks run on the portable headless II+ (a fresh checkout has to
# build it first; the program Makefiles already list it, see apple2.mk).
A2RUN := dev/tools/a2run/a2run
$(A2RUN): $(wildcard dev/tools/a2run/*.[ch] dev/tools/a2run/Makefile)
	$(MAKE) -C dev/tools/a2run
$(DEV_CHECKS) test-dhgr: $(A2RUN)

test: all $(DEV_CHECKS) $(TESTED:%=test-%)
# LONG_SKIP=<programs> leaves their long tier out (CI runs wilderness's,
# half an hour, in a job of its own).
LONG_SKIP ?=
test-long: all $(patsubst %,test-%-long,$(filter-out $(LONG_SKIP),$(TESTED)))
test-all: test test-long
test-dev: $(DEV_CHECKS)

$(TESTED:%=test-%):
	$(MAKE) -C $(call project,$(@:test-%=%)) test
$(TESTED:%=test-%-long):
	$(MAKE) -C $(call project,$(@:test-%-long=%)) test-long

BASE ?=
test-changed:
	$(PYTHON) dev/tools/test_changed.py $(if $(BASE),--base $(BASE)) \
	    $(if $(LONG),--long) $(if $(SOURCES_ONLY),--sources-only) $(foreach p,$(TESTED),$(call project,$p))

.PHONY: test test-long test-all test-dev test-changed \
        $(TESTED:%=test-%) $(TESTED:%=test-%-long)

test-hgr:
	$(PYTHON) dev/tests/test_hgr_spr_control.py
	$(PYTHON) dev/tests/test_hgr_spr_control.py --iie
	$(PYTHON) dev/tests/test_gfx_cursor.py
	$(PYTHON) dev/tests/test_gfx_cursor.py --iie
	$(PYTHON) dev/tests/test_gfx_rect_entry.py
	$(PYTHON) dev/tests/test_gfx_rect_entry.py --iie
	$(PYTHON) dev/tests/test_gfx_outline_entry.py
	$(PYTHON) dev/tests/test_gfx_outline_entry.py --iie
	$(PYTHON) dev/tests/test_gfx_generic_line.py
	$(PYTHON) dev/tests/test_gfx_generic_line.py --iie
	$(PYTHON) dev/tests/test_gfx_circle_entry.py
	$(PYTHON) dev/tests/test_gfx_circle_entry.py --iie
	$(PYTHON) dev/tests/test_gfx_ellipse_offset.py
	$(PYTHON) dev/tests/test_gfx_ellipse_offset.py --iie
	$(PYTHON) dev/tests/test_gfx_ellipse_entry.py
	$(PYTHON) dev/tests/test_gfx_ellipse_entry.py --iie
	$(PYTHON) dev/tests/test_gfx_line_entry.py
	$(PYTHON) dev/tests/test_gfx_line_entry.py --iie
	$(PYTHON) dev/tests/test_asm_boundaries.py
	$(PYTHON) dev/tests/test_dos_reuse.py
	$(PYTHON) dev/tests/test_dosbin.py
	$(PYTHON) dev/tests/test_dos_append.py
	$(PYTHON) dev/tests/test_math.py
	$(PYTHON) dev/tests/test_math_decimal.py
	$(PYTHON) dev/tests/test_math_decimal.py --iie
	$(PYTHON) dev/tests/test_math_init.py
	$(PYTHON) dev/tests/test_math_init.py --iie
	$(PYTHON) dev/tests/test_rand16.py
	$(PYTHON) dev/tests/test_rand16.py --iie
	$(PYTHON) dev/tests/test_math_products.py
	$(PYTHON) dev/tests/test_math_products.py --iie
	$(PYTHON) dev/tests/test_math_pointer_alias.py
	$(PYTHON) dev/tests/test_verlet_cached_multiply.py --negative
	$(PYTHON) dev/tests/test_math_division.py
	$(PYTHON) dev/tests/test_math_division.py --iie
	$(PYTHON) dev/tests/test_verlet.py
	$(PYTHON) dev/tests/test_verlet_integrate_all.py
	$(PYTHON) dev/tests/test_verlet_integrate_all.py --iie
	$(PYTHON) dev/tests/test_verlet_sleep.py
	$(PYTHON) dev/tests/test_verlet_sleep.py --iie
	$(PYTHON) dev/tests/test_verlet_clamp.py
	$(PYTHON) dev/tests/test_verlet_clamp.py --iie
	$(PYTHON) dev/tests/test_verlet_corrections.py
	$(PYTHON) dev/tests/test_verlet_corrections.py --iie
	$(PYTHON) dev/tests/test_verlet_quarter_abs.py
	$(PYTHON) dev/tests/test_verlet_quarter_abs.py --iie
	$(PYTHON) dev/tests/test_verlet_helpers.py
	$(PYTHON) dev/tests/test_verlet_helpers.py --iie
	$(PYTHON) dev/tests/test_verlet_ground_probes.py
	$(PYTHON) dev/tests/test_verlet_ground_probes.py --iie
	$(PYTHON) dev/tests/test_verlet_ground_early.py
	$(PYTHON) dev/tests/test_verlet_ground_early.py --iie
	$(PYTHON) dev/tests/test_verlet_fixed_gain.py
	$(PYTHON) dev/tests/test_verlet_fixed_gain.py --iie
	$(PYTHON) dev/tests/test_verlet_constraint_shifts.py
	$(PYTHON) dev/tests/test_verlet_constraint_shifts.py --iie
	$(PYTHON) dev/tests/test_gfx_glyph_entry.py
	$(PYTHON) dev/tests/test_gfx_glyph_entry.py --iie
	$(PYTHON) dev/tests/test_gfx_number_entries.py
	$(PYTHON) dev/tests/test_gfx_number_entries.py --iie
	$(PYTHON) dev/tests/test_gfx_hex.py
	$(PYTHON) dev/tests/test_gfx_decimal.py
	$(PYTHON) dev/tests/test_gfx_decimal.py --iie
	$(PYTHON) dev/tests/test_rwts.py
	$(PYTHON) dev/tests/test_fm.py
	$(PYTHON) dev/tests/test_fm_c.py
	$(PYTHON) dev/tests/test_auxmem_chunked.py
	$(PYTHON) dev/tests/test_lib_options.py
	$(PYTHON) dev/tests/test_pt3_notes.py
	$(PYTHON) dev/tests/test_pt3_registers.py
	$(PYTHON) dev/tests/test_pt3_registers.py --conversion 0
	$(PYTHON) dev/tests/test_pt3_registers.py --conversion 1
	$(PYTHON) dev/tests/test_hgr_pages.py
	$(PYTHON) dev/tests/test_hgr_rows.py
	$(PYTHON) dev/tests/test_hgr_x7_tables.py
	$(PYTHON) dev/tests/test_joy_fast.py
	$(PYTHON) dev/tests/test_joy_x.py
	$(PYTHON) dev/tests/test_hgr_plot_hist.py
	$(PYTHON) dev/tests/test_stick_key.py
	$(PYTHON) dev/tests/test_initials.py
	$(PYTHON) dev/tests/test_rwts_sectors.py
	$(PYTHON) dev/tests/test_tune.py
	$(PYTHON) dev/tests/test_bcd.py
	$(PYTHON) dev/tests/test_aysong.py
	$(PYTHON) dev/tests/test_aysong_silent.py
	$(PYTHON) dev/tests/test_aysong_volume.py
	$(PYTHON) dev/tests/test_mb_irq.py
	$(PYTHON) dev/tests/test_mockingboard_native.py
	$(PYTHON) dev/tests/test_ezcolor.py
	$(PYTHON) dev/tests/test_pt3_import.py
	$(PYTHON) dev/tests/test_pt3_fixed.py
	$(PYTHON) dev/tests/test_savehdr.py
	$(PYTHON) dev/tests/test_vapor.py
	$(PYTHON) dev/tests/test_exit_modes.py
	$(PYTHON) dev/tests/test_hgr_host.py
	$(PYTHON) dev/tests/test_hgr_x2.py
	$(PYTHON) dev/tests/test_hgr_blit_x2_entry.py
	$(PYTHON) dev/tests/test_hgr_blit_x2_entry.py --iie
	$(PYTHON) dev/tests/test_hgr_x2_bytes.py
	$(PYTHON) dev/tests/test_hgr_x2_bytes.py --iie
	$(PYTHON) dev/tests/test_hgr_x2_bytes.py --reference
	$(PYTHON) dev/tests/test_hgr_x2_entry.py
	$(PYTHON) dev/tests/test_hgr_x2_entry.py --iie
	$(PYTHON) dev/tests/test_gfx_boundaries.py
	$(PYTHON) dev/tests/test_gfx_outlines.py
	$(PYTHON) dev/tests/test_hgr_line16_defaults.py
	$(PYTHON) dev/tests/test_hgr_glyph8.py
	$(PYTHON) dev/tests/test_hgr_glyph8_native.py --negative
	$(PYTHON) dev/tests/test_hgr_sprite_update.py
	$(PYTHON) dev/tests/test_video_memory.py
	$(PYTHON) dev/tests/test_lores_modes.py
	$(PYTHON) dev/tests/test_lores_pixels.py
	$(PYTHON) dev/tests/test_lores_spans.py
	$(PYTHON) dev/tests/test_a2test.py
	$(PYTHON) dev/tests/test_preshift_bounds.py
	$(PYTHON) dev/tests/test_preshift_bounds.py --folded
	$(PYTHON) dev/tests/test_preshift_setup.py
	$(PYTHON) dev/tests/test_sprmask_bounds.py
	$(PYTHON) dev/tests/test_sprmask_setup.py
	$(PYTHON) dev/tests/test_hgr_masked_rows.py
	$(PYTHON) dev/tests/test_sprite16_bounds.py
	$(PYTHON) dev/tests/test_text8_strings.py
	$(PYTHON) dev/tests/test_hgr_native.py
	$(PYTHON) dev/tests/test_lz4fh_native.py --negative
	$(PYTHON) dev/tests/test_hgr_wireframe.py
	$(PYTHON) dev/tests/test_hgr_lines.py
	$(PYTHON) dev/tests/test_hgr_hud_init.py
	$(PYTHON) dev/tests/test_hgr_hud.py
	$(PYTHON) dev/tests/test_hgr_hud.py --shared-font
	$(PYTHON) dev/tests/test_hgr_hud8_native.py --negative
	$(PYTHON) dev/tests/test_hgr_hud_controller_native.py --negative
	$(PYTHON) dev/tests/test_hgr_hud.py --compact
	$(PYTHON) dev/tests/test_presentation_strategies.py
	$(PYTHON) dev/tests/test_hgr.py
	$(PYTHON) dev/tests/test_hgr_pixels.py
	$(PYTHON) dev/tests/test_hgr_pixels.py --folded
	$(PYTHON) dev/tests/test_hgr_color.py
	$(PYTHON) dev/tests/test_hgr_rects.py
	$(PYTHON) dev/tests/test_hgr_rect_cold.py
	$(PYTHON) dev/tests/test_hgr_rect_cold.py --folded
	$(PYTHON) dev/tests/test_hgr_byte_rects.py
	$(PYTHON) dev/tests/test_hgr_bitmap.py
	$(PYTHON) dev/tests/test_hgr_bitmap.py --folded
	$(PYTHON) dev/tests/test_hgr_blit7.py
	$(PYTHON) dev/tests/test_hgr_blit7.py --folded
	$(PYTHON) dev/tests/test_hgr_glyphs.py
	$(PYTHON) dev/tests/test_hgr_text8_entry.py
	$(PYTHON) dev/tests/test_hgr_text8_entry.py --folded
	$(PYTHON) dev/tests/test_hgr_text16_entry.py
	$(PYTHON) dev/tests/test_hgr_text16_entry.py --folded
	$(PYTHON) dev/tests/test_hgr_unsigned_entry.py
	$(PYTHON) dev/tests/test_hgr_signed_entry.py
	$(PYTHON) dev/tests/test_hgr_hex_entry.py
	$(PYTHON) dev/tests/test_hgr_field_entry.py
	$(PYTHON) dev/tests/test_hgr_line_entry.py
	$(PYTHON) dev/tests/test_hgr_line_entry.py --folded
	$(PYTHON) dev/tests/test_hgr_axis_entry.py
	$(PYTHON) dev/tests/test_hgr_axes.py
	$(PYTHON) dev/tests/test_hgr_axes.py --folded
	$(PYTHON) dev/tests/test_hgr_glyph_addr.py
	$(PYTHON) dev/tests/test_hgr_text16.py
	$(PYTHON) dev/tests/test_hgr_text_cells.py
	$(PYTHON) dev/tests/test_hgr_signed.py
	$(PYTHON) dev/tests/test_hgr_number_fields.py
	$(PYTHON) dev/tests/test_hgr_number_fields.py --folded
	$(PYTHON) dev/tests/test_sprengine.py
	$(PYTHON) dev/tests/test_sprengine_move.py
	$(PYTHON) dev/tests/test_sprengine_move.py --iie
	$(PYTHON) dev/tests/test_sprengine_pool.py
	$(PYTHON) dev/tests/test_sprengine_pool.py --iie
	$(PYTHON) dev/tests/test_sprdamage_state.py
	$(PYTHON) dev/tests/test_sprdamage_state.py --iie
	$(PYTHON) dev/tests/test_sprengine_stress.py
	$(PYTHON) dev/tests/test_sprengine_dirty.py
	$(PYTHON) dev/tests/test_tilemap_init.py
	$(PYTHON) dev/tests/test_tilemap.py
	$(PYTHON) dev/tests/test_hgr_tile_rows.py --reads

test-frame:
	$(PYTHON) dev/tests/test_frame.py

test-hgr-example:
	$(PYTHON) dev/tests/test_hgr_example.py

test-dhgr:
	$(PYTHON) dev/tests/test_dhgr_state.py --negative
	$(PYTHON) dev/tests/test_dhgr_span_native.py --negative
	$(PYTHON) dev/tests/test_gfx_dhgr_color_entries.py
	$(PYTHON) dev/tests/test_gfx_dhgr_color_entries.py --iie
	$(PYTHON) dev/tests/test_gfx_dhgr_color_entries.py --reference
	$(PYTHON) dev/tests/test_gfx_dhgr_rect_entry.py --color --iie
	$(PYTHON) dev/tests/test_gfx_dhgr_rect_entry.py --color --axes --iie
	$(PYTHON) dev/tests/test_gfx_dhgr_rect_entry.py
	$(PYTHON) dev/tests/test_gfx_dhgr_rect_entry.py --iie
	$(PYTHON) dev/tests/test_gfx_dhgr_mono_entries.py
	$(PYTHON) dev/tests/test_gfx_dhgr_mono_entries.py --iie
	$(PYTHON) dev/tests/test_gfx_u16_digits.py
	$(PYTHON) dev/tests/test_dhgr_points.py
	$(PYTHON) dev/tests/test_dhgr_sprite_entry.py
	$(PYTHON) dev/tests/test_dhgr_sprite_entry.py --iie
	$(PYTHON) dev/tests/test_dhgr_transfer_entry.py
	$(PYTHON) dev/tests/test_dhgr_transfer_entry.py --iie
	$(PYTHON) dev/tests/test_dhgr_thin_entries.py
	$(PYTHON) dev/tests/test_dhgr_thin_entries.py --iie
	$(PYTHON) dev/tests/test_audio.py --iie
	$(PYTHON) dev/tests/test_perspective.py --iie
	$(PYTHON) dev/tests/test_perspective_bounds.py --iie
	$(PYTHON) dev/tests/test_perspective_entry.py --iie
	$(PYTHON) dev/tests/test_shufflepuck_example.py --iie
	$(MAKE) -C demos/dhgr test
	$(PYTHON) dev/tests/test_dhgr_extended.py
	$(PYTHON) dev/tests/test_dhgr_blocks.py
	$(PYTHON) dev/tests/test_dhgr_transfer_native.py --negative
	$(PYTHON) dev/tests/test_dhgr_sprite_native.py
	$(PYTHON) dev/tests/test_dhgr_cursor_rows.py
	$(PYTHON) dev/tests/test_dhgr_pages.py
	$(PYTHON) dev/tests/test_dhgr_pages.py --iie
	$(PYTHON) dev/tests/test_dhgr_axes_entry.py
	$(PYTHON) dev/tests/test_dhgr_axes_entry.py --iie
	$(PYTHON) dev/tests/test_dhgr_fill_color_entry.py
	$(PYTHON) dev/tests/test_dhgr_fill_color_entry.py --iie
	$(PYTHON) dev/tests/test_dhgr_fill_bits_entry.py
	$(PYTHON) dev/tests/test_dhgr_fill_bits_entry.py --iie
	$(PYTHON) dev/tests/test_dhgr_bit_rect_entry.py
	$(PYTHON) dev/tests/test_dhgr_bit_rect_entry.py --iie
	$(PYTHON) dev/tests/test_dhgr_spans.py
	$(PYTHON) dev/tests/test_dhgr_text.py
	$(PYTHON) dev/tests/test_dhgr_small_text.py
	$(PYTHON) dev/tests/test_dhgr_clear_rows_entry.py
	$(PYTHON) dev/tests/test_dhgr_clear_rows_entry.py --iie
	$(PYTHON) dev/tests/test_dhgr_clear_rows.py
	$(PYTHON) dev/tests/test_dhgr_spr.py
	$(PYTHON) dev/tests/test_dhgr_pack.py
	$(PYTHON) dev/tests/test_dhgr_overlay.py
	$(PYTHON) dev/tests/test_dhgr_merge.py
	$(PYTHON) dev/tests/test_gfx_dhgr_lines.py
	$(PYTHON) dev/tests/test_minimal_examples.py --dhgr
	$(PYTHON) dev/tests/test_stack_profile.py --iie
	$(PYTHON) dev/tests/test_hgr_hud_init.py --iie
	$(PYTHON) dev/tests/test_hgr_hud.py --iie
	$(PYTHON) dev/tests/test_sprmask_bounds.py --iie
	$(PYTHON) dev/tests/test_sprmask_setup.py --iie
	$(PYTHON) dev/tests/test_hgr_color.py --iie
	$(PYTHON) dev/tests/test_hgr_pixels.py --iie
	$(PYTHON) dev/tests/test_hgr_pixels.py --iie --folded
	$(PYTHON) dev/tests/test_hgr_text16.py --iie
	$(PYTHON) dev/tests/test_hgr_text_cells.py --iie
	$(PYTHON) dev/tests/test_hgr_signed.py --iie
	$(PYTHON) dev/tests/test_hgr_number_fields.py --iie
	$(PYTHON) dev/tests/test_hgr_number_fields.py --folded --iie
	$(PYTHON) dev/tests/test_hgr_field_entry.py --iie
	$(PYTHON) dev/tests/test_hgr_glyphs.py --iie
	$(PYTHON) dev/tests/test_hgr_glyph_addr.py --iie
	$(PYTHON) dev/tests/test_hgr_rects.py --iie
	$(PYTHON) dev/tests/test_hgr_byte_rects.py --iie
	$(PYTHON) dev/tests/test_hgr_bitmap.py --iie
	$(PYTHON) dev/tests/test_presentation_strategies.py --iie
	$(PYTHON) dev/tests/test_sprengine_dirty.py --iie
	$(PYTHON) dev/tests/test_frame.py --iie
	$(PYTHON) dev/tests/test_cadence.py
	$(PYTHON) dev/tests/test_game_cadence.py
	$(PYTHON) dev/tests/test_tilemap_init.py --iie
	$(PYTHON) dev/tests/test_tilemap.py --iie
	$(PYTHON) dev/tests/test_hgr_hud.py --compact --iie
	$(PYTHON) dev/tests/test_sprengine_dirty.py --damage --iie
	$(PYTHON) dev/tests/test_sprengine_damage.py
	$(PYTHON) dev/tests/test_hgr_example.py --iie

check: distclean
	$(MAKE) all
	@git diff --stat --exit-code -- dist || \
	    { echo "dist/*.dsk et dist/*.po differ from a fresh build: run make and commit dist/"; exit 1; }
	@test -z "$$(git ls-files --others --exclude-standard -- dist)" || \
	    { echo "untracked disks in dist/:"; git ls-files --others --exclude-standard -- dist; exit 1; }

clean:
	@for d in $(DIRS); do $(MAKE) -C $$d clean || exit 1; done

distclean:
	@for d in $(DIRS); do $(MAKE) -C $$d distclean || exit 1; done

.PHONY: all test test-hgr test-frame test-hgr-example test-dhgr check clean distclean

test-assets:
	$(PYTHON) dev/tools/fonts.py --check
	$(PYTHON) dev/tests/test_assets.py

bench:
	$(PYTHON) dev/bench/run.py

bench-dhgr:
	$(PYTHON) dev/bench/run.py --dhgr

bench-check:
	$(PYTHON) dev/bench/run.py --check

# Every 140K disk in dist/ has its MiSTer WOZ twin, byte for byte up to date
# (make skips a twin newer than its disk even when it was built from another).
test-woz:
	$(PYTHON) dev/tools/dsk2woz.py --check dist
	$(PYTHON) dev/tools/dsk2woz.py --check dist/demos

.PHONY: test-assets bench bench-dhgr bench-check test-woz

# All 16-bit numerators for every 8-bit divisor (normal suite samples 16 divisors).
test-math-division-full: $(A2RUN)
	$(PYTHON) dev/tests/test_math_division.py --full --alignments
	$(PYTHON) dev/tests/test_math_division.py --full --alignments --iie
.PHONY: test-math-division-full

test-hgr-spr-control-full: $(A2RUN)
	$(PYTHON) dev/tests/test_hgr_spr_control.py --archive
	$(PYTHON) dev/tests/test_hgr_spr_control.py --matrix
	$(PYTHON) dev/tests/test_hgr_spr_control.py --matrix --guards
	$(PYTHON) dev/tests/test_hgr_spr_control.py --negative-guard
	$(PYTHON) dev/tests/test_hgr_spr_control.py --full
	$(PYTHON) dev/tests/test_hgr_spr_control.py --full --reference
.PHONY: test-hgr-spr-control-full

test-hgr-masked-full: $(A2RUN)
	$(PYTHON) dev/tests/test_sprmask_setup.py --full --cold
	$(PYTHON) dev/tests/test_sprmask_setup.py --full --cold --iie
	$(PYTHON) dev/tests/test_sprmask_setup.py --full --cold --folded
	$(PYTHON) dev/tests/test_sprmask_setup.py --full --cold --folded --iie
	$(PYTHON) dev/tests/test_hgr_masked_rows.py
	$(PYTHON) dev/tests/test_hgr_masked_rows.py --folded
.PHONY: test-hgr-masked-full

test-dos-append-full: $(A2RUN)
	$(PYTHON) dev/tests/test_dos_append.py --full
.PHONY: test-dos-append-full

test-preshift-setup-full: $(A2RUN)
	$(PYTHON) dev/tests/test_preshift_setup.py --full
.PHONY: test-preshift-setup-full


profile-ii-plus:
	@for d in $(II_PLUS_GAMES); do $(MAKE) -C games/$$d || exit 1; done

profile-iie-prodos:
	@for d in $(IIE_PRODOS_GAMES); do $(MAKE) -C games/$$d || exit 1; done

.PHONY: profile-ii-plus profile-iie-prodos

test-techniques:
	$(MAKE) -C games/arkabreakout
	$(MAKE) -C games/micro-sokoban
	$(PYTHON) dev/tests/techniques/run.py

.PHONY: test-techniques

# Shared tools, graphics tables, disk construction and the ProDOS harness.
test-tools:
	$(PYTHON) dev/tests/test_root_make.py
	$(PYTHON) dev/tests/test_prodos_writer.py
	$(PYTHON) dev/tests/test_prodos_reader.py
	$(PYTHON) dev/tests/test_a2shot_hdd.py
	$(PYTHON) dev/tests/test_test_changed.py
	$(PYTHON) dev/tests/test_corridor.py --guarded
	$(PYTHON) dev/tests/test_audio.py
	$(PYTHON) dev/tests/test_perspective.py
	$(PYTHON) dev/tests/test_perspective_bounds.py
	$(PYTHON) dev/tests/test_perspective_entry.py
	$(PYTHON) dev/tests/test_shufflepuck_example.py
	$(PYTHON) dev/tests/test_stack_profile.py
	$(PYTHON) dev/tests/test_build_config.py
	$(PYTHON) dev/tests/test_prodos_video.py
	$(PYTHON) dev/tests/test_prodos_mli.py
	$(PYTHON) dev/tests/test_vbl_lifecycle.py
	$(PYTHON) dev/tests/test_prodos_file.py
	$(PYTHON) dev/tests/test_prodos_dir.py
	$(PYTHON) dev/tests/test_prodos_dir_native.py
	$(PYTHON) dev/tests/test_prodos_name.py
	$(PYTHON) dev/tests/test_prodos_name.py --iie
	$(PYTHON) dev/tests/test_kbd.py
	$(PYTHON) dev/tests/test_t80_bounds.py
	$(PYTHON) dev/tests/test_t80_init.py
	$(PYTHON) dev/tests/test_t80_scroll.py
	$(PYTHON) dev/tests/test_t80_flip.py
	$(PYTHON) dev/tests/test_prodos_sysreloc.py
	$(PYTHON) dev/tests/test_apple2game.py
	$(PYTHON) dev/tests/test_mouse_context.py
	$(PYTHON) dev/tests/test_mouse_noslot.py
	$(PYTHON) dev/tests/test_hgr_tables_disk.py
.PHONY: test-tools

bench-corridor:
	$(PYTHON) dev/bench/corridor_projection.py
.PHONY: bench-corridor

# Optional RGB and Mockingboard ASM primitives, with traced hardware buses.
test-tools: test-hardware
test-hardware:
	$(PYTHON) dev/tests/test_rgb_mockingboard.py
.PHONY: test-hardware

test-minimal:
	$(PYTHON) dev/tests/test_minimal_examples.py
.PHONY: test-minimal

# DHGR ACTION (demos/dhgr_action): the compositor on two pages,
# //e and //c (a2shot; skipped where it does not run).
test-dhgr-action:
	$(MAKE) -C demos/dhgr_action test
.PHONY: test-dhgr-action

# LANDER (demos/lander): its 6502 physics == tools/lander.py, and the
# disk in a2run (a landing, a crash).
test-lander-example:
	$(MAKE) -C demos/lander test
.PHONY: test-lander-example

# ROPE (demos/rope): its 6502 physics == tools/rope.py, and the disk in
# a2run (swing, floor, cut, reset, frame rates).
test-rope-example:
	$(MAKE) -C demos/rope test
.PHONY: test-rope-example

# CATAPULT (demos/catapult): its 6502 physics == tools/catapult.py
# (circle contacts, sleep), and the disk in a2run (a shot, a round).
test-catapult-example:
	$(MAKE) -C demos/catapult test
.PHONY: test-catapult-example

# lib/physics circle contacts (verlet_circ.asm) == dev/tools/verlet/contact.py.
test-verlet-contact:
	$(PYTHON) dev/tests/test_verlet_contact.py
	$(PYTHON) dev/tests/test_verlet_contact_all.py
	$(PYTHON) dev/tests/test_verlet_contact_all.py --iie
.PHONY: test-verlet-contact

# HALFPIPE (demos/halfpipe): its 6502 physics == tools/halfpipe.py, and
# the disk in a2run (pumping above a lip, a crash, R); lib/physics segments.
test-halfpipe-example:
	$(PYTHON) dev/tests/test_verlet_seg.py
	$(MAKE) -C demos/halfpipe test
.PHONY: test-halfpipe-example

# Compiler-derived shared-library usage and transitive build dependencies.
audit-libs:
	$(PYTHON) dev/tools/audit_lib_usage.py
.PHONY: audit-libs


test-hgr-tile-full: $(A2RUN)
	$(PYTHON) dev/tests/test_hgr_tile_rows.py --irq --negative --reads

.PHONY: test-hgr-tile-full
