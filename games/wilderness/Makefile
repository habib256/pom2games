# Wilderness: A Survival Adventure (Electric Transit, 1985), reimplementation.
#
#   make            -> build/WILDERNESS.dsk (Apple II+ 48 KB, DOS 3.3)
#   make ART=journey -> local reference artwork, for comparison only
#   make run        -> boot the build image in POM2
#   make play       -> play a permanent copy outside build/ (one per map)
#   make transfer   -> migrate records to a new player disk without overwriting
#   make preview    -> reproducible local DSK + WOZ archive, seed 1985 level 4
#   make preview-nodos -> tracks 3-34 and an offline installer for a local DOS
#   make check-preview -> play the archived disks through victory and death
#   make test-pom2-cli -> cold restore in the standalone POM2 executable
#   make release-check -> offline II+ checks, including all ten levels
#   make test-routes -> replay recorded wins and a late loss
#   make test-maps  -> cold saves and cross-map refusals at all difficulties
#   make test-endurance -> compare both trips with a reboot after each action
#   make profile-journey -> compare prompted and inline bearings through victory
#   make test-original -> strict paired scenarios on optional local media
#   make test-sierra-route -> keyboard victory on the local reference alone
#   make test       -> fast tier in a2shot (about a minute): boot, map, the
#                      view bit for bit against tools/view_ref.py, overlays,
#                      weather and swimming arithmetic
#   make test-long  -> every other scenario (timing depends on host): random positions and
#                      commands against a model of the player, the simulation
#                      (tests/test_sim.py), journey, items, sites, pans...
#   make fuzz       -> longer random positions / synthetic maps
#
# Analysis of the original (docs/ANALYSE.md). Its images are copyrighted and
# stay out of git (original/ is ignored): `make originals` fetches them from
# archive.org, `make extract` decodes them into build/.

DEV ?= ../../dev
DIST ?= ../../dist
include $(DEV)/cc65/apple2.mk

DISK := $(BUILD)/WILDERNESS.dsk
BIN  := $(BUILD)/wild.bin
MAPBIN := $(BUILD)/map.bin
SEED ?= 1985
LEVEL ?= 4
ART ?= local

all: $(DISK)

# A rebuild or "make clean" must leave the player's disk alone. This copy
# keeps the engine it was started with as well as both DOS save records.
PLAYDISK := parties/WILDERNESS-$(SEED)-$(LEVEL).dsk
# Select the matching master for a new file, even with spaces or a mixed
# case extension. An existing player disk always keeps its own engine.
PLAYER_EXT := $(suffix $(lastword $(PLAYDISK)))
PLAYER_WOZ := $(filter .woz,$(subst W,w,$(subst O,o,$(subst Z,z,$(PLAYER_EXT)))))
.PHONY: play playdisk
playdisk: $(if $(PLAYER_WOZ),$(BUILD)/WILDERNESS.woz,$(DISK))
	@mkdir -p parties
	@if test ! -e "$(PLAYDISK)"; then cp -n "$<" "$(PLAYDISK)"; fi
	@test -s "$(PLAYDISK)"
	@echo "Player disk: $(PLAYDISK)"

play: playdisk
	$(POM2) --preset $(APPLE2_PRESET) $(APPLE2_RUN_FLAGS) "$(PLAYDISK)"

NEW_DISK ?= parties/WILDERNESS-$(SEED)-$(LEVEL)-updated.dsk
.PHONY: transfer
transfer: $(DISK)
	@mkdir -p parties
	$(PYTHON) -I tools/transfer_save.py "$(PLAYDISK)" "$(NEW_DISK)" --base "$(DISK)"

$(BUILD)/WILDERNESS.woz: $(DISK) $(DSK2WOZ_DEPS)
	$(PYTHON) $(DEV)/tools/dsk2woz.py $< $@

# Local testing only. Never pick up the optional Journey artwork or copy a
# player's saves into the archive. Keep the published XL disk separate.
.PHONY: preview preview-nodos check-preview
preview: $(BUILD)/WILDERNESS.woz
	$(PYTHON) -I tools/preview.py

preview-nodos: $(BUILD)/WILDERNESS.woz
	$(PYTHON) -I tools/preview.py --no-dos

check-preview: preview preview-nodos $(A2SHOT) $(A2RUN)
	$(PYTHON) -I tests/test_installer.py
	$(PYTHON) tests/test_preview.py
	$(PYTHON) tests/test_checkpoint.py
	$(PYTHON) tests/test_expedition.py
	$(PYTHON) tests/test_defeat.py

# Optional external host. The offline release suite uses the vendored core.
POM2_ROOT ?= ../../../pom2
.PHONY: test-pom2-cli
test-pom2-cli: preview
	$(PYTHON) -u tests/test_pom2_cli.py --root "$(POM2_ROOT)"

.PHONY: test-maps
test-maps: all $(A2RUN)
	$(PYTHON) tests/test_save_maps.py

.PHONY: test-endurance
test-endurance: preview $(A2RUN)
	$(PYTHON) tests/test_endurance.py

.PHONY: profile-journey
profile-journey: preview $(A2RUN)
	$(PYTHON) tests/profile_journey.py --out $(BUILD)/journey-profile.json

.PHONY: test-routes
test-routes: all $(A2RUN)
	$(PYTHON) tests/test_routes.py

# These targets write to the same build and time cache. Run them in order,
# even under make -j. TEST_JOBS still parallelizes each emulator suite.
.PHONY: release-check
release-check:
ifeq ($(A2SHOT_HOST),)
	$(error release-check requires a2shot on macOS arm64 or Linux x86_64)
endif
ifneq ($(ART)/$(SEED)/$(LEVEL),local/1985/4)
	$(error release-check expects ART=local SEED=1985 LEVEL=4)
endif
	$(MAKE) check-preview
	$(MAKE) test
	$(MAKE) test-maps
	$(MAKE) test-routes
	$(MAKE) test-endurance
	$(MAKE) test-long

$(BUILD)/wild.o: src/medical.s src/hazards.s src/care.s
$(BUILD)/wild.o: src/clock.inc
$(BUILD)/wild.o: src/overlay_codec.s
$(BUILD)/wild.o: src/geography.s
$(BUILD)/wild.o: src/water.s

$(BUILD)/tables.inc $(BUILD)/rowtab.inc: tools/gentables.py
	@mkdir -p $(@D)
	$(PYTHON) -I $< $(BUILD)/tables.inc $(BUILD)/rowtab.inc

# map.args changes only when SEED or LEVEL do, so the map follows them.
$(BUILD)/map.args: FORCE
	@mkdir -p $(@D)
	@echo "$(SEED) $(LEVEL)" | cmp -s - $@ || echo "$(SEED) $(LEVEL)" > $@

$(MAPBIN): tools/mkmap.py tools/topo.py $(BUILD)/map.args
	@mkdir -p $(@D)
	$(PYTHON) -I $< --seed $(SEED) --level $(LEVEL) $@ $(BUILD)/map.png

$(BUILD)/gamedata.inc: tools/gendata.py
	@mkdir -p $(@D)
	$(PYTHON) -I $< $@

$(BUILD)/hud.inc: tools/genhud.py $(DEV)/tools/fonts.py $(DEV)/lib/font/bbfont_glyphs.inc
	@mkdir -p $(@D)
	$(PYTHON) -I $< $@

$(BUILD)/summary_font.inc: tools/gen_summary_font.py $(DEV)/tools/fonts.py
	$(PYTHON) -I $< $@

$(BUILD)/sky_ephemeris.inc: tools/sky_ephemeris.py
	$(PYTHON) -I $< $@

$(BUILD)/forest_profiles.inc: tools/genforest.py
	$(PYTHON) -I $< $@

$(BUILD)/wild.o: src/wild.s src/adventure.s src/outdoor.s src/game.s src/input.s src/weather.s src/travel.s src/survival.s src/sprites.s src/thermal.s src/sites.s src/project.s src/fauna.s src/hud.s src/sky.s src/forest.s src/tree.s src/status.s src/inventory.s src/summary.s src/ui_monitor.s src/transitions.s src/messages.inc $(BUILD)/tables.inc $(BUILD)/rowtab.inc $(BUILD)/gamedata.inc $(BUILD)/hud.inc $(BUILD)/summary_font.inc $(BUILD)/sky_ephemeris.inc $(BUILD)/forest_profiles.inc $(A2_ASM_DEPS) Makefile
	$(CA65) -g -t none $(A2_INCS) -I $(BUILD) -l $(BUILD)/wild.lst -o $@ $<

$(BIN): $(BUILD)/wild.o src/wild.cfg
	$(LD65) -C src/wild.cfg -m $(BUILD)/wild.map -Ln $(BUILD)/wild.lbl -o $@ $<

SPRITE_NAMES := wreck bear cougar rattlesnake cabin
SPRITE_BINS := $(addprefix $(BUILD)/sprites/,$(addsuffix .bin,$(SPRITE_NAMES)))

# The normal build is offline. Keep reference extractions separate so that
# an old file cannot leak into a later local build or its alternate maps.
ifeq ($(ART),local)
SPRITE_SOURCE := tools/scenery.py
DRAW_SPRITES = $(PYTHON) -I tools/scenery.py $(BUILD)/sprites
else ifeq ($(ART),journey)
SPRITE_SOURCE := $(BUILD)/original_graphics/.done
DRAW_SPRITES = cp $(addprefix $(BUILD)/original_graphics/,$(addsuffix .bin,$(SPRITE_NAMES))) $(BUILD)/sprites/
else
$(error ART must be local or journey)
endif

$(BUILD)/art.args: FORCE
	@mkdir -p $(@D)
	@echo "$(ART)" | cmp -s - $@ || echo "$(ART)" > $@

$(BUILD)/sprites/.done: $(BUILD)/art.args $(SPRITE_SOURCE) Makefile
	@mkdir -p $(@D)
	$(DRAW_SPRITES)
	@touch $@

$(SPRITE_BINS): $(BUILD)/sprites/.done
	@test -f "$@" || $(DRAW_SPRITES)
	@touch "$@"

# GNU make 3.81 on macOS: one extraction, then timestamp its five outputs.
$(BUILD)/original_graphics/.done: tools/re_graphics.py tools/smalldos.py $(BUILD)/JOURNEY.dsk
	$(PYTHON) tools/re_graphics.py
	@touch $@

# Comparison builds use an existing local disk. Only the explicit
# analysis targets below fetch reference material.
$(BUILD)/JOURNEY.dsk:
	@test -f "$(JOURNEY_A2R)" || { echo "ART=journey requires local $@ or $(JOURNEY_A2R)"; exit 1; }
	@mkdir -p $(@D)
	$(PYTHON) -I $(DEV)/tools/re6502/flux2dsk.py "$(JOURNEY_A2R)" $@

$(BUILD)/boot.o: src/boot.s $(BIN) $(A2_ASM_DEPS)
	@mkdir -p $(@D)
	$(CA65) -g -t none $(A2_INCS) -o $@ $<

$(BUILD)/boot.bin: $(BUILD)/boot.o src/boot.cfg
	$(LD65) -C src/boot.cfg -m $(BUILD)/boot.map -Ln $(BUILD)/boot.lbl -o $@ $<

$(BUILD)/save_api.inc: $(BIN) tools/save_layout.py
	$(PYTHON) -I tools/save_layout.py $(BUILD)/wild.lbl $@

$(BUILD)/save.o: src/save.s $(BUILD)/save_api.inc $(DEV)/lib/apple2/fm.asm
	$(CA65) -g -t none $(A2_INCS) -I $(BUILD) -l $(BUILD)/save.lst -o $@ $<

$(BUILD)/wildsav.bin: $(BUILD)/save.o src/save.cfg
	$(LD65) -C src/save.cfg -m $(BUILD)/save.map -Ln $(BUILD)/save.lbl -o $@ $<

$(DISK): $(BIN) $(MAPBIN) $(BUILD)/boot.bin $(BUILD)/wildsav.bin $(SPRITE_BINS) $(DOS33_DEPS) tools/build_disk.py tools/graphical_topo.py tools/pack_boot.py tools/pack_overlay.py tools/smalldos.py Makefile
	@mkdir -p $(BUILD)
	$(PYTHON) -I tools/build_disk.py --out $(DISK) --build $(BUILD) --master $(SYSTEM)

# Both tiers run their scripts in parallel (dev/tools/run_tests.py, longest
# first from build/test_times.json); TEST_JOBS=1 runs them in
# sequence. The scripts share no output file (build/boot-packages is
# rewritten only when it changes, through a rename).
TEST_JOBS ?=
FAST_TESTS := \
	'tests/test_reference_flux.py' \
	'tests/test_scenery.py' \
	'tests/test_boot.py' \
	'tests/test_mapgen.py' \
	'tests/test_transitions.py' \
	'tests/test_render_memory.py' \
	'tests/test_view.py' \
	'tests/test_overlays.py' \
	'tests/test_memory_cache.py' \
	'tests/test_exposure.py' \
	'tests/test_temperature_wave.py' \
	'tests/test_weather_cycle.py' \
	'tests/test_weather_frequency.py' \
	'tests/test_swim_energy.py' \
	'tests/test_swim_raster.py'
LONG_TESTS := \
	'tests/test_animal_reactions.py' \
	'tests/test_replay.py' \
	'tests/test_transfer.py' \
	'tests/test_interrupt.py' \
	'tests/test_splint.py' \
	'tests/test_camp.py' \
	'tests/test_geography.py --synthetic' \
	'tests/test_rations.py' \
	'tests/test_boil.py' \
	'tests/test_save.py' \
	'tests/test_trip.py' \
	'tests/test_release.py' \
	'tests/test_resource_random.py' \
	'tests/test_journey.py' \
	'tests/test_pack_boot.py' \
	'tests/test_overlay_codec.py' \
	'tests/test_optimizations.py' \
	'tests/test_fast_duration.py' \
	'tests/test_input.py' \
	'tests/test_sleep.py' \
	'tests/test_clock.py' \
	'tests/test_feedback.py' \
	'tests/test_forest.py' \
	'tests/test_tree.py' \
	'tests/test_fauna.py' \
	'tests/test_fauna_steps.py' \
	'tests/test_boundary.py' \
	'tests/test_walk.py' \
	'tests/test_map_swap.py' \
	'tests/test_compass.py' \
	'tests/test_hud.py' \
	'tests/test_interface.py' \
	'tests/test_sky.py' \
	'tests/test_moonlight.py' \
	'tests/test_site_directions.py' \
	'tests/test_projection.py' \
	'tests/test_graphical_topo.py' \
	'tests/test_sites.py' \
	'tests/test_scene_render.py' \
	'tests/test_sprites.py' \
	'tests/test_pan.py' \
	'tests/test_fuzz.py 1 3 8' \
	'tests/test_play.py 1 30' \
	'tests/test_play.py 2 30' \
	'tests/test_sim.py' \
	'tests/test_items.py' \
	'tests/test_load.py' \
	'tests/test_thermal.py' \
	'tests/test_temperature_health.py' \
	'tests/test_medical.py' \
	'tests/test_care.py' \
	'tests/test_wind_energy.py' \
	'tests/test_weather_front.py' \
	'tests/test_front_event.py' \
	'tests/test_swim_cadence.py' \
	'tests/test_shore.py' \
	'tests/test_wet.py'

# Fast tier (about a minute): boot, map generation, the view bit for bit,
# overlays, render memory, transitions, weather and swimming arithmetic.
test: all $(if $(A2SHOT_HOST),$(A2SHOT))
ifeq ($(A2SHOT_HOST),)
	@echo "wilderness: SKIP tests, they need a2shot (macOS arm64 or Linux x86_64)"
else
	$(PYTHON) $(DEV)/tools/run_tests.py $(if $(TEST_JOBS),-j $(TEST_JOBS)) --python $(PYTHON) \
	    --times $(BUILD)/test_times.json $(FAST_TESTS)
endif

# Long tier: every other emulator scenario (journey, inventory, sites,
# projection, pans, simulation, random commands, fuzz...).
test-long: all $(if $(A2SHOT_HOST),$(A2SHOT) $(A2RUN))
ifeq ($(A2SHOT_HOST),)
	@echo "wilderness: SKIP long tests, they need a2shot (macOS arm64 or Linux x86_64)"
else
	$(PYTHON) $(DEV)/tools/run_tests.py $(if $(TEST_JOBS),-j $(TEST_JOBS)) --python $(PYTHON) \
	    --times $(BUILD)/test_times.json $(LONG_TESTS)
endif

# Only use local sources for the optional Sierra comparison.
.PHONY: prepare-original
prepare-original: all $(A2SHOT)
	$(PYTHON) -I tools/reference.py --prepare

# Reference only. No generated map, no port and no network access.
.PHONY: test-sierra-route
test-sierra-route: all $(A2SHOT)
	$(PYTHON) -I tools/reference.py
	$(PYTHON) tests/test_sierra_route.py

# This is strict: known gameplay differences and unfinished commands fail.
test-original: all $(A2SHOT) $(A2RUN)
	$(PYTHON) -I tools/reference.py
	$(PYTHON) ../../dev/tests/test_a2shot_session.py
	$(PYTHON) tests/test_medical.py --original
	$(PYTHON) tests/test_care.py --original
	$(PYTHON) tests/test_exposure.py --original
	$(PYTHON) tests/test_temperature_wave.py --original
	$(PYTHON) tests/test_temperature_health.py --original
	$(PYTHON) tests/test_weather_cycle.py --original
	$(PYTHON) tests/test_weather_front.py --original
	$(PYTHON) tests/test_front_event.py --original
	$(PYTHON) tests/test_weather_frequency.py --original
	$(PYTHON) tests/test_resource_random.py --original
	$(PYTHON) tests/test_geography.py
	$(PYTHON) tools/re_animal_reactions_probe.py
	$(PYTHON) tests/test_swim_energy.py --original
	$(PYTHON) tests/test_swim_cadence.py --original
	$(PYTHON) tests/test_swim_raster.py --original
	$(PYTHON) tests/test_adventure.py --scenario all

FUZZ_SEED ?= 2
fuzz: all $(A2SHOT)
	$(PYTHON) tests/test_fuzz.py $(FUZZ_SEED) 6 16

.PHONY: test test-long test-original fuzz originals extract run-original dump-game topo FORCE
FORCE:

# ---------------------------------------------------------------- analysis
IA := https://archive.org/download
WOZADAY := $(IA)/wozaday_Wilderness_A_Survival_Adventure
DEMO_ID := Wilderness_A_Survival_Adventure_Demonstration_Disk_Apple_II_Series_Electric_Tran

PROGRAM_WOZ := original/WILDERNESS.woz
JOURNEY_A2R := original/extras/Wilderness - Journey.a2r
DEMO_DSK := original/WILDERNESS_DEMO.dsk

originals: $(PROGRAM_WOZ) $(DEMO_DSK) original/extras/.done

$(PROGRAM_WOZ):
	mkdir -p original
	curl -sfLo $@ "$(WOZADAY)/00playable.woz"

$(DEMO_DSK):
	mkdir -p original
	curl -sfLo $@ "$(IA)/$(DEMO_ID)/Wilderness_A_Survival_Adventure_Demonstration_Disk_Apple_II_Series_Electric_Transit.dsk"

original/extras/.done:
	mkdir -p original/extras
	curl -sfLo original/extras.zip "$(WOZADAY)/Wilderness-%20A%20Survival%20Adventure%20extras%20(woz-a-day%20collection).zip"
	unzip -qjo original/extras.zip -d original/extras && rm original/extras.zip
	touch $@

# build/SIERRA.dsk  program side (boots only from the .woz: copy protection)
# build/JOURNEY.dsk data side (no catalog, read by track/sector)
# build/files/      SMALLDOS files of the program side
extract: originals
	mkdir -p build
	python3 -I $(DEV)/tools/re6502/flux2dsk.py $(PROGRAM_WOZ) build/SIERRA.dsk
	python3 -I $(DEV)/tools/re6502/flux2dsk.py "$(JOURNEY_A2R)" build/JOURNEY.dsk
	cp $(PROGRAM_WOZ) build/SIERRA.woz
	python3 -I tools/smalldos.py build/SIERRA.dsk --extract build/files
	python3 -I tools/smalldos.py $(DEMO_DSK) --extract build/demo

# Boot the original to the main menu and dump the menu program.
run-original: extract
	$(A2SHOT) --disk build/SIERRA.woz wait:5400 shot:build/menu.png peek:0000:0xC000 2>/dev/null \
	  | python3 -I $(DEV)/tools/re6502/peek2bin.py > build/menu.bin
	python3 -I -c 'import sys; sys.path.insert(0, "$(DEV)/tools"); import applesoft as A; \
	  m = open("build/menu.bin", "rb").read(); e = m[0x69] | m[0x6A] << 8; \
	  print("\n".join(A.listing(m[0x800:e])))' > build/MENU.bas

# Start a first journey (menu 1, swap in the Journey disk, skip the intro)
# and dump RAM with the first view on screen.
dump-game: extract
	$(A2SHOT) --disk build/SIERRA.woz wait:5400 key:"1\r" wait:3000 insert:build/JOURNEY.dsk \
	  key:"\r" wait:3000 key:"\r" wait:600 key:"\r" wait:1800 shot:build/game.png \
	  peek:0000:0xC000 2>/dev/null | python3 -I $(DEV)/tools/re6502/peek2bin.py > build/game.bin

# Decoded supplied map and the first view from the crash site (heading 128).
topo: extract
	python3 -I tools/topo.py build/files/TOPO.B build/topo.png
	python3 -I tools/view3d.py build/files/TOPO.B 23 86 128 build/view.png

