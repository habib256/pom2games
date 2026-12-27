# WARGALAGA II — Apple //e enhanced / //c 128 KB, ProDOS 8, HGR double buffer.
#
#   make            -> ../../dist/WARGALAGAII.po
#   make run        -> POM2, //e enhanced (clock: VBL $C019)
#   make run-iic    -> POM2, //c (clock: VBL interrupt of the mouse firmware)
#   make test       -> fast tier: difficulty, generator checks, volume, boot,
#                      cadence, screen, audio, shop, sub-games, title, //c clock
#   make test-long  -> make test, then autopilot levels 1/25/100, worst levels
#
# Game in 65C02 assembly (src/game.s + src/timing.s), linked behind cc65's
# ProDOS crt0 with the ProDOS (/RAM claim) and mouse (//c clock) libraries.

DEV ?= ../../dev
APPLE2_PRESET := iie
APPLE2_RUN_FLAGS :=
DIST ?= ../../dist
include $(DEV)/cc65/apple2.mk
include $(APPLE2C)/apple2c.mk
PRODOS := $(DEV)/lib/prodos
MOUSE  := $(DEV)/lib/mouse
include $(PRODOS)/prodos.mk
include $(MOUSE)/mouse.mk
include $(DEV)/cc65/fhpack.mk

DISK := $(DIST)/WARGALAGAII.po
ASFLAGS := --cpu 65c02 -g -I src -I $(HGR) -I $(APPLE2) -I $(MATH) -I $(FONT) -I $(PRODOS)
OBJS := $(BUILD)/crt0_prodos.o $(BUILD)/game.o $(BUILD)/timing.o $(BUILD)/music.o
PT3 := $(APPLE2)/pt3
LIB_OBJS := $(BUILD)/mli.o $(BUILD)/video.o $(BUILD)/mouse.o $(BUILD)/apple2frame.o $(BUILD)/apple2vbl.o

all: $(DISK)

src/sprites.inc: tools/sprites.py tools/fleet.py
	$(PYTHON) tools/sprites.py
src/paths.inc: tools/paths.py
	$(PYTHON) tools/paths.py
src/sound.inc: tools/sound.py
	$(PYTHON) tools/sound.py
src/bonus.inc: tools/bonus.py tools/model.py tools/paths.py tools/fleet.py
	cd tools && $(PYTHON) bonus.py
src/hud.inc: tools/hud.py tools/model.py
	$(PYTHON) tools/hud.py
src/demo.inc: tools/demo.py tools/autopilot.py tools/model.py tools/paths.py
	$(PYTHON) tools/demo.py

# The title picture (LZ4FH) and the new disk's HIGHSCORES, in the overlay.
$(BUILD)/title.lz4: tools/title.py tools/sprites.py tools/fleet.py $(FHPACK)
	@mkdir -p $(@D)
	$(PYTHON) tools/title.py $(BUILD)/title.hgr
	$(FHPACK) -c -9 -h $(BUILD)/title.hgr $@ > /dev/null
	$(FHPACK) -d $@ $(BUILD)/title.check.hgr > /dev/null
	cmp $(BUILD)/title.hgr $(BUILD)/title.check.hgr
$(BUILD)/HIGHSCORES: tools/records.py
	@mkdir -p $(@D)
	$(PYTHON) tools/records.py $@

$(BUILD)/game.o: src/game.s src/logic.s src/render.s src/sound.s src/shop.s src/memory.s src/storm.s src/front.s src/demo.s src/combat.s src/draft.s src/titlex.s src/ending.s $(APPLE2)/duet.asm $(APPLE2)/mb_irq.asm $(APPLE2)/lz4fh.asm $(PRODOS)/file.asm src/sprites.inc src/paths.inc src/sound.inc src/bonus.inc src/hud.inc src/demo.inc $(BUILD)/title.lz4 $(BUILD)/HIGHSCORES $(A2_ASM_DEPS)
$(BUILD)/%.o: src/%.s
	@mkdir -p $(@D)
	$(CA65) $(ASFLAGS) --bin-include-dir $(BUILD) -o $@ $<
$(BUILD)/crt0_prodos.o: $(DEV)/cc65/crt0_prodos.s
	@mkdir -p $(@D)
	$(CA65) -g -o $@ $<
$(BUILD)/mli.o $(BUILD)/video.o: $(BUILD)/%.o: $(PRODOS)/%.s
	@mkdir -p $(@D)
	$(CA65) -g -o $@ $<
$(BUILD)/mouse.o: $(MOUSE)/mouse.s
	@mkdir -p $(@D)
	$(CA65) -g -o $@ $<
$(BUILD)/apple2frame.o: $(APPLE2C)/apple2frame.s
	@mkdir -p $(@D)
	$(CA65) -g -o $@ $<
# The music interrupt scans the //e clock too: edges read again under SEI.
$(BUILD)/apple2vbl.o: $(APPLE2C)/apple2vbl.s
	@mkdir -p $(@D)
	$(CA65) -g -D A2_VBL_SCAN_SEI=1 -o $@ $<

# PT3 data below the trampoline, with the player at aux $2000.
$(BUILD)/song.pt3: tools/pt3.py tools/sound.py src/music.s
	@mkdir -p $(@D)
	cd tools && $(PYTHON) pt3.py $(abspath $@)
	@touch $@
$(BUILD)/music.o: src/music.s $(BUILD)/song.pt3 $(wildcard $(PT3)/*.s $(PT3)/*.inc)
	$(CA65) -g -I $(APPLE2) --bin-include-dir $(BUILD) -o $@ $<

$(BUILD)/game.bin: $(OBJS) $(LIB_OBJS) src/game.cfg
	$(LD65) -C src/game.cfg -m $(BUILD)/game.map -Ln $(BUILD)/game.lbl -o $@ \
		$(OBJS) $(LIB_OBJS) none.lib
$(BUILD)/WG2.SYS: $(BUILD)/game.bin src/startup.s $(PRODOS_SYS_CFG) $(PRODOS_SYSRELOC_DEPS)
	$(CA65) --bin-include-dir $(BUILD) -I $(PRODOS) -o $(BUILD)/startup.o src/startup.s
	$(LD65) -C $(PRODOS_SYS_CFG) -o $@ $(BUILD)/startup.o

# WG2.AUX: combat.s (for $0A00) at $0800, PT3 score at $1000, titlex.s at $1BB0, player at $2000, ending.s at $2A80, the four ships at $2F00, packs at $3000, the dives at $6D00, the
# overlay (shop, Memory Station, title) at $7000, the demo's player (for
# $0800) at $9000, Meteor Storm's code (for $0A00) at $9200, the resident data for $1C40 at
# $9800, the level records at $9C00, the walls' textures at $A200, the
# four bosses at $AA00, the storm's small and big rocks at $B100, the
# pickup texts at $B600, the code and data for $0200 at $B900, the module
# draft at $BB00 (tools/auxfile.py pads each to the next).
$(BUILD)/WG2.AUX.walls: tools/sprites.py tools/walls.py art/panels.png $(DEV)/tools/apple2img.py
	@mkdir -p $(@D)
	$(PYTHON) tools/walls.py --aux $@
$(BUILD)/WG2.AUX.boss: tools/sprites.py tools/fleet.py $(DEV)/tools/apple2img.py
	@mkdir -p $(@D)
	$(PYTHON) tools/sprites.py --boss $@
$(BUILD)/WG2.AUX: tools/sprites.py tools/fleet.py tools/auxfile.py $(BUILD)/WG2.AUX.walls $(BUILD)/WG2.AUX.boss $(BUILD)/game.bin
	@mkdir -p $(@D)
	$(PYTHON) tools/sprites.py --aux $@.packs
	$(PYTHON) tools/sprites.py --storm $@.storm
	$(PYTHON) tools/sprites.py --ships $@.ships
	$(PYTHON) tools/auxfile.py $@ 0800:$(BUILD)/game.bin.combat 1000:$(BUILD)/game.bin.score \
		1BB0:$(BUILD)/game.bin.titlex \
		2000:$(BUILD)/game.bin.mus 2A80:$(BUILD)/game.bin.ending 2F00:$@.ships 3000:$@.packs 6D00:$(BUILD)/game.bin.fly 7000:$(BUILD)/game.bin.shop 9000:$(BUILD)/game.bin.low \
		9200:$(BUILD)/game.bin.storm 9800:$(BUILD)/game.bin.hi 9C00:$(BUILD)/game.bin.lv A200:$@.walls \
		AA00:$@.boss B100:$@.storm B600:$(BUILD)/game.bin.pick B900:$(BUILD)/game.bin.low2 \
		BB00:$(BUILD)/game.bin.draft
$(DISK): $(BUILD)/WG2.SYSTEM $(BUILD)/WG2.SYS $(BUILD)/WG2.AUX $(BUILD)/HIGHSCORES $(PRODOS_VOLUME_DEPS)
	$(call prodos_volume,$@,WARGALAGAII,$(BUILD)/WG2.SYSTEM=WG2.SYSTEM#FF2000 \
		$(BUILD)/WG2.SYS=WG2.SYS#FF2000 $(BUILD)/WG2.AUX=WG2.AUX#060000 \
		$(BUILD)/HIGHSCORES=HIGHSCORES#060000)

# Two tiers (convention of ../../dev/cc65/apple2.mk): `test` stays fast.
test: all $(if $(A2SHOT_HOST),$(BUILD)/iic_probe)
	$(PYTHON) tests/test_difficulty.py
	$(PYTHON) tools/sprites.py --check
	$(PYTHON) tools/hud.py --check
	$(PYTHON) tools/paths.py --check
	$(PYTHON) tools/sound.py --check
	cd tools && $(PYTHON) bonus.py --check
	$(PYTHON) tools/demo.py --check
	$(PYTHON) tests/test_game.py --disk $(DISK) --labels $(BUILD)/game.lbl
	$(PYTHON) tests/test_builds.py --disk $(DISK) --labels $(BUILD)/game.lbl
	$(PYTHON) tests/test_screen.py --disk $(DISK) --labels $(BUILD)/game.lbl
	$(PYTHON) tests/test_audio.py --disk $(DISK) --labels $(BUILD)/game.lbl
	$(PYTHON) tests/test_shop.py --disk $(DISK) --labels $(BUILD)/game.lbl
	$(PYTHON) tests/test_subgames.py --disk $(DISK) --labels $(BUILD)/game.lbl
	$(PYTHON) tests/test_front.py --disk $(DISK) --labels $(BUILD)/game.lbl
	$(PYTHON) tests/test_ending.py --disk $(DISK) --labels $(BUILD)/game.lbl
	$(PYTHON) tests/test_flights.py --disk $(DISK) --labels $(BUILD)/game.lbl
ifneq ($(A2SHOT_HOST),)
	$(PYTHON) tests/test_iic.py --probe $(BUILD)/iic_probe --roms $(DEV)/tools/a2shot/roms --disk $(DISK) --labels $(BUILD)/game.lbl
endif
test-long: test
	$(PYTHON) tests/test_long.py --disk $(DISK) --labels $(BUILD)/game.lbl


.PHONY: test test-long
