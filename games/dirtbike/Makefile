# DIRTBIKE — Apple II+ 48 KB / DOS 3.3 build
#
#   make            -> ../../dist/DIRTBIKE.dsk
#   make run        -> boot it in POM2 as an Apple II+
#   make test       -> the 30 tracks have solutions, 6502 physics == model,
#                      game checks
#   tools/solver.py --all tests/solutions.txt   after changing tracks or physics
#   make clean / distclean
#
# The shared rules and tool variables come from ../../dev/cc65/apple2.mk.

DEV ?= ../../dev
DIST ?= ../../dist
include $(DEV)/cc65/apple2.mk
include $(DEV)/cc65/fhpack.mk

DISK := $(DIST)/DIRTBIKE.dsk
GEN  := src/physconst.inc src/sprites.inc src/music.inc src/pages.inc
SRCS := src/dirtbike.s src/input.inc src/physics.inc src/render.inc \
        src/menu.inc src/loader.inc src/tricks.inc src/hof.inc src/title.inc src/mainmenu.inc
TRACKS := $(foreach k,01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 17 18 19 20 \
            21 22 23 24 25 26 27 28 29 30,$(BUILD)/tracks/T$(k).bin)

all: $(DISK)

src/physconst.inc: tools/physconst.py tools/physics.py
	$(PYTHON) tools/physconst.py $@

src/music.inc $(BUILD)/tune.bin: tools/music.py $(DEV)/tools/audio/tune.py $(DEV)/tools/audio/notes.py
	@mkdir -p $(BUILD)
	$(PYTHON) tools/music.py src/music.inc $(BUILD)/tune.bin

src/pages.inc $(BUILD)/pages.bin: tools/pages.py
	@mkdir -p $(BUILD)
	$(PYTHON) tools/pages.py src/pages.inc $(BUILD)/pages.bin

src/sprites.inc: tools/sprites.py $(DEV)/tools/apple2img.py
	$(PYTHON) tools/sprites.py $@

# One run writes the 30 files and menu_data.inc (no "&:": macOS ships make 3.81)
$(BUILD)/tracks/menu_data.inc: tools/packtrack.py tools/tracks.py tools/track.py \
		tools/trackcheck.py tests/solutions.txt $(FHPACK)
	$(PYTHON) tools/packtrack.py $(FHPACK) $(BUILD)/tracks
$(TRACKS): $(BUILD)/tracks/menu_data.inc ;

$(BUILD)/title.hgr: tools/title.py $(DEV)/tools/apple2img.py
	@mkdir -p $(BUILD)
	$(PYTHON) tools/title.py $@

$(BUILD)/TITLE.bin: $(BUILD)/title.hgr $(BUILD)/tune.bin $(BUILD)/pages.bin $(BUILD)/dirtbike.bin \
		tools/titlefile.py $(FHPACK)
	$(FHPACK) -c -9 -h $< $(BUILD)/title.lz4
	$(PYTHON) tools/titlefile.py $@ $(BUILD)/tune.bin $(BUILD)/pages.bin $(BUILD)/menu.bin $(BUILD)/title.lz4

$(BUILD)/hof.bin: tools/hof.py
	@mkdir -p $(BUILD)
	$(PYTHON) tools/hof.py $@

$(BUILD)/dirtbike.o: $(SRCS) $(GEN) $(BUILD)/tracks/menu_data.inc $(A2_ASM_DEPS)
	@mkdir -p $(BUILD)
	$(CA65) -t none -g $(A2_INCS) -I $(BUILD)/tracks -l $(BUILD)/dirtbike.lst -o $@ $<

$(BUILD)/dirtbike.bin: $(BUILD)/dirtbike.o src/dirtbike.cfg
	$(LD65) -C src/dirtbike.cfg -m $(BUILD)/dirtbike.map -Ln $(BUILD)/dirtbike.lbl -o $@ \
		$(BUILD)/dirtbike.o

$(BUILD)/boot.o: $(BUILD)/dirtbike.bin src/boot.s $(APPLE2)/rwts.asm
	$(CA65) -t none -g -I $(APPLE2) -D GAME_BYTES=$$(wc -c < $< | tr -d ' ') -o $@ src/boot.s

$(BUILD)/boot.bin: $(BUILD)/boot.o
	$(LD65) -t none -S 0x1000 -Ln $(BUILD)/boot.lbl -o $@ $<

$(DISK): $(BUILD)/boot.bin $(BUILD)/dirtbike.bin $(TRACKS) $(BUILD)/TITLE.bin $(BUILD)/hof.bin $(DOS33_DEPS) $(DOS33PATCH_DEPS)
	@mkdir -p $(DIST)
	$(DOS33) --bin BOOT=$(BUILD)/boot.bin@0x1000 --bin DIRTBIKE=$(BUILD)/dirtbike.bin@$(LOAD) \
		--bin TITLE=$(BUILD)/TITLE.bin@0x9600 --bin DIRTHOF=$(BUILD)/hof.bin@0xB500 \
		$(foreach t,$(TRACKS),--bin $(basename $(notdir $(t)))=$(t)@0x9600)
	$(DOS33PATCH) $@ BOOT $(BUILD)/boot.lbl --sectors RWTS_SEC_T RWTS_SEC_S DIRTBIKE
	$(DOS33PATCH) $@ DIRTBIKE $(BUILD)/dirtbike.lbl \
		--tslist trackdir_t trackdir_s $(basename $(notdir $(TRACKS))) \
		--tslist titledir_t titledir_s TITLE --sectors hof_t hof_s DIRTHOF

test: all $(A2RUN)
	$(PYTHON) tests/test_boot.py
	$(PYTHON) tools/trackcheck.py
	$(PYTHON) tests/test_physics.py
	$(PYTHON) tests/test_input.py
	$(PYTHON) tests/test_tracks.py
	$(PYTHON) tests/test_attract.py
	$(PYTHON) tests/test_hof.py

# Long tier (convention of ../../dev/cc65/apple2.mk): nothing slow yet.
test-long:
	@echo "dirtbike: no long tests"
.PHONY: test-long

.PHONY: test
