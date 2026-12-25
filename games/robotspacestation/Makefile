# ROBOT SPACE STATION — Apple //e enhanced / //c 128 KB, ProDOS 8, DHGR, mouse.
#
#   make            -> ../../dist/ROBOTSTATION.po
#   make run        -> POM2, //e enhanced with an AppleMouse in slot 4
#   make run-iic    -> POM2, //c (built-in mouse)
#   make test       -> reference model, then the lab and the missions on //e and //c (a2shot)
#   make test-long  -> the whole campaign, each mission's solution in C == the model, and random
#                      boards' turns == the model's Sim, random drones in the rooms ==
#                      its Zone (//e, //c)
#
# C (cc65) on the shared DHGR, gfx, ProDOS and mouse libraries; the logic
# simulation follows tools/model.py bit for bit (docs/SPEC.md).
DEV ?= ../../dev
APPLE2_PRESET := iie
APPLE2_RUN_FLAGS := --slot 4=mouse
DIST ?= ../../dist
include $(DEV)/cc65/apple2.mk
include $(HGRC)/hgrc.mk
include $(APPLE2C)/apple2c.mk
PRODOS := $(DEV)/lib/prodos
MOUSE := $(DEV)/lib/mouse
include $(PRODOS)/prodos.mk
include $(MOUSE)/mouse.mk

DISK := $(DIST)/ROBOTSTATION.po
SRCS := src/main.c src/ui.c src/board_ui.c src/zone.c src/sim.c src/title.c src/help.c src/hover.c src/sprites.c src/symbol.s \
        src/pointer.s src/swap.s src/text.s src/overlay.s src/sprites_asm.s src/dhgr_tables.s
LIB_SRCS := $(sort $(HGRC_DHGR_SRCS) $(HGRC_DHGR_SMALL_TEXT_SRCS) $(HGRC_DHGR_SPR_SRCS)) $(HGRC_DHGR_COLOR_BACKEND) \
            $(HGRC_DHGR_COLOR_VECTOR_SRCS) $(APPLE2C_SRCS) $(APPLE2C_FRAME_SRCS) $(APPLE2C_VBL_GATE_SRCS) \
            $(APPLE2C_AUX_SRCS) $(APPLE2C_AUXFETCH_SRCS) \
            $(PRODOS_SRCS) $(PRODOS_FILE_AUX_AT_SRCS) $(MOUSE_SRCS)
# (the speaker's tone right after crt0: its timed loops must not cross a
# page, wherever the game's code grows; dev/lib/apple2/sound.asm asserts it)
OBJS := $(BUILD)/crt0_prodos.o $(BUILD)/apple2tone.o $(addprefix $(BUILD)/,$(notdir $(SRCS:.c=.o)))
OBJS := $(OBJS:.s=.o)
LIB_OBJS := $(addprefix $(BUILD)/,$(notdir $(LIB_SRCS:.c=.o)))
LIB_OBJS := $(LIB_OBJS:.s=.o)
GAME_LIB := $(BUILD)/platform.lib
CFLAGS := -t none --cpu 65c02 -Ors -D DHGR_SPR_MAX=7 -I src $(HGRC_INCS) $(APPLE2C_INCS) $(PRODOS_INCS) $(MOUSE_INCS)
vpath %.c src $(HGRC) $(APPLE2C) $(GFX)
vpath %.s src $(GFX) $(DEV)/cc65 $(HGRC) $(APPLE2C) $(PRODOS) $(MOUSE)

all: $(DISK)

# Select the native backend sources explicitly (the portable C references
# are named *_ref.c, so vpath never falls back to them).
GFX_BACKEND_OBJS := $(addprefix $(BUILD)/,$(notdir $(HGRC_DHGR_COLOR_BACKEND:.s=.o) $(HGRC_DHGR_COLOR_VECTOR_SRCS:.s=.o)))
$(GFX_BACKEND_OBJS): $(BUILD)/%.o: $(GFX)/%.s Makefile $(HGRC)/hgrc.mk $(HGRC_ASM_DEPS)
	@mkdir -p $(@D)
	$(CA65) -t none $(HGRC_AFLAGS) -o $@ $<

# The missions: count and goals in src/room.h, the rooms in RSS.ROOMS.
src/room.h $(BUILD)/RSS.ROOMS: tools/gen_room.py tools/model.py
	@mkdir -p $(BUILD)
	$(PYTHON) tools/gen_room.py $(BUILD)/RSS.ROOMS
$(BUILD)/zone.o: src/room.h
# The two title illustrations live in FRONT, already packed for DHGR.
$(BUILD)/orbit.h: art/orbit.png tools/gen_title.py $(DEV)/tools/apple2img.py
	$(PYTHON) tools/gen_title.py $@
$(BUILD)/title.o: $(BUILD)/orbit.h
$(BUILD)/title.o: CFLAGS += -I $(BUILD)
# Every text (tools/gen_text.py): ids in src/text.h, the bank in RSS.TEXT1/2.
src/text.h $(BUILD)/RSS.TEXT1 $(BUILD)/RSS.TEXT2: tools/gen_text.py tools/model.py
	@mkdir -p $(BUILD)
	$(PYTHON) tools/gen_text.py $(BUILD)

$(BUILD)/%.o: %.c $(wildcard src/*.h) $(HGRC_HEADERS) $(wildcard $(PRODOS)/*.h $(MOUSE)/*.h)
	@mkdir -p $(@D)
	$(CL65) $(CFLAGS) -c -o $@ $<
$(BUILD)/%.o: %.s $(HGRC_ASM_DEPS)
	@mkdir -p $(@D)
	$(CA65) -t none $(SPR_AFLAGS) -I $(HGRC) -I $(APPLE2) -I $(PRODOS) -o $@ $<
# The DHGR compositor (dev/lib/hgrc dhgr_spr_*: the room, its sprites and
# the pointer's rows in the room; src/pointer.s draws the rows outside it):
# 7 slots, rectangles only, the overlay inside the area only (no save-under
# member). In the PLAY overlay but the calls and the overlay (resident:
# PLAY is full). Its objects are rebuilt when these options change.
SPR_DEFS := -D DHGR_SPR_MAX=7 -D DHGR_SPR_RECTS_ONLY=1 -D DHGR_SPR_OVERLAY_INSIDE=1 -D DHGR_SPR_CANVAS=1
SPR_PLAY_OBJS := $(addprefix $(BUILD)/,dhgr_spr_update.o dhgr_spr_asm.o dhgr_cv_asm.o \
    dhgr_cv_bitmap.o dhgr_spr_cells.o)
SPR_RES_OBJS := $(addprefix $(BUILD)/,dhgr_spr_api.o dhgr_spr_overlay.o dhgr_spr_cursor.o)
$(SPR_PLAY_OBJS): SPR_AFLAGS := $(SPR_DEFS) -D DHGR_SPR_CODE_SEGMENT=1
$(SPR_RES_OBJS): SPR_AFLAGS := $(SPR_DEFS)
$(SPR_PLAY_OBJS) $(SPR_RES_OBJS): Makefile
$(BUILD)/file_aux_at.o: $(PRODOS_FILE_AUX_AT_DEPS)
$(BUILD)/apple2aux.o $(BUILD)/apple2auxfetch.o: $(APPLE2C_AUX_DEPS)
$(BUILD)/main.o: $(APPLE2C)/apple2aux.h
$(GAME_LIB): $(LIB_OBJS) Makefile $(HGRC)/hgrc.mk
	$(PYTHON) -c 'from pathlib import Path; Path("$@").unlink(missing_ok=True)'
	$(AR65) a $@ $(LIB_OBJS)
# The overlays in $4000-$5FFF (src/game.cfg, src/overlay.s): PLAY and
# FRONT; hover.c resident in L8 at $0C40.
$(BUILD)/zone.o $(BUILD)/sprites.o: CFLAGS += --code-name PLAYCODE --rodata-name PLAYDATA
$(BUILD)/title.o $(BUILD)/help.o: CFLAGS += --code-name FRONTCODE --rodata-name FRONTDATA
$(BUILD)/hover.o: CFLAGS += --code-name L8CODE --rodata-name L8DATA
$(BUILD)/game.bin.ovl: $(BUILD)/game.bin
$(BUILD)/game.bin: $(OBJS) $(GAME_LIB) src/game.cfg
	$(CL65) -t none -C src/game.cfg -m $(BUILD)/game.map -Ln $(BUILD)/game.lbl -o $@ $(OBJS) $(GAME_LIB)
$(BUILD)/RSS.SYS: $(BUILD)/game.bin src/startup.s $(PRODOS_SYS_CFG) $(PRODOS_SYSRELOC_DEPS)
	$(CA65) --bin-include-dir $(BUILD) -I $(PRODOS) -o $(BUILD)/startup.o src/startup.s
	$(LD65) -C $(PRODOS_SYS_CFG) -o $@ $(BUILD)/startup.o
$(DISK): $(BUILD)/RSS.SYS $(BUILD)/game.bin.ovl $(BUILD)/RSS.SYSTEM $(BUILD)/RSS.ROOMS $(BUILD)/RSS.TEXT1 $(BUILD)/RSS.TEXT2 $(PRODOS_VOLUME_DEPS)
	$(call prodos_volume,$@,ROBOT.STATION,$(BUILD)/RSS.SYSTEM=RSS.SYSTEM#FF2000 \
		$(BUILD)/RSS.SYS=RSS.SYS#FF2000 $(BUILD)/RSS.ROOMS=RSS.ROOMS#060000 \
		$(BUILD)/RSS.TEXT1=RSS.TEXT1#060000 $(BUILD)/RSS.TEXT2=RSS.TEXT2#060000 \
		$(BUILD)/game.bin.ovl=RSS.OVL#060000)

# the tests play on a fresh copy each (the game writes RSS.SAVE: never into dist/)
TESTDISK := $(BUILD)/test.po
FRESH = cp $(DISK) $(TESTDISK) &&

test: all
	$(PYTHON) tests/test_model.py
	$(FRESH) $(PYTHON) tests/test_lab.py --disk $(TESTDISK) --labels $(BUILD)/game.lbl
	$(FRESH) $(PYTHON) tests/test_zone.py --disk $(TESTDISK) --labels $(BUILD)/game.lbl
	$(FRESH) $(PYTHON) tests/test_lab.py --disk $(TESTDISK) --labels $(BUILD)/game.lbl --iic
	$(FRESH) $(PYTHON) tests/test_zone.py --disk $(TESTDISK) --labels $(BUILD)/game.lbl --iic

test-long: all
	$(FRESH) $(PYTHON) tests/test_campaign.py --disk $(TESTDISK) --labels $(BUILD)/game.lbl
	$(FRESH) $(PYTHON) tests/test_campaign.py --iic --disk $(TESTDISK) --labels $(BUILD)/game.lbl
	$(FRESH) $(PYTHON) tests/test_fuzz.py --disk $(TESTDISK) --labels $(BUILD)/game.lbl
	$(FRESH) $(PYTHON) tests/test_fuzz.py --iic --disk $(TESTDISK) --labels $(BUILD)/game.lbl
	$(FRESH) $(PYTHON) tests/test_zone_fuzz.py --disk $(TESTDISK) --labels $(BUILD)/game.lbl
	$(FRESH) $(PYTHON) tests/test_zone_fuzz.py --iic --disk $(TESTDISK) --labels $(BUILD)/game.lbl

.PHONY: test test-long
