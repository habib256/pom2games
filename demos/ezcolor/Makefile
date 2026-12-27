# VERHILLE Arnaud — GPL-3.0 (see LICENSE at repository root).
# EZCOLOR.dsk: POM1's nine TMS9918 demos on the E-Z Color card, one menu.
#   make        -> ../../dist/demos/EZCOLOR.dsk (+ its .woz twin)
#   make run    -> POM2, ][+ with the card in slot 4 (Display > Card Monitor)
#   make test   -> every demo on POM2's card (a2shot), pictures in build/tests
DEV ?= ../../dev
DIST ?= ../../dist/demos
include $(DEV)/cc65/apple2.mk
DISK := $(DIST)/EZCOLOR.dsk
APPLE2_RUN_FLAGS := --slot 4=ezcolor

ASM_DEMOS := life mandel plasma vague nyan split stars
C_DEMOS   := screen1 animals
BINS      := $(patsubst %,$(BUILD)/%.bin,$(ASM_DEMOS) $(C_DEMOS))
TMS       := $(DEV)/lib/tms9918
INCS      := $(A2_INCS) -I $(TMS)
ASM_DEPS  := $(wildcard src/*.inc $(TMS)/*.inc $(TMS)/*.asm) $(A2_ASM_DEPS)
CFLAGS    := -t none -Ors -I src/tms9918c

all: $(DISK)

$(ASM_DEMOS:%=$(BUILD)/%.o) $(BUILD)/fauna.o: $(BUILD)/%.o: src/%.s $(ASM_DEPS)
	@mkdir -p $(@D)
	$(CA65) -g -t none $(INCS) -o $@ $<

$(ASM_DEMOS:%=$(BUILD)/%.bin): $(BUILD)/%.bin: $(BUILD)/%.o src/ezdemo.cfg
	$(LD65) -C src/ezdemo.cfg -m $(BUILD)/$*.map -Ln $(BUILD)/$*.lbl -o $@ $<

# C demos: crt0 first; __EXIT_RTS__ = 1, main's return goes back to the menu.
C_SRCS_screen1 := tms9918 screen1 screen1_input sprites c64font
C_SRCS_animals := tms9918 screen2_init screen2_text sprites c64font
C_LINK  = $(CL65) -t none -C $(A2_HGR_C_CFG) -Wl -D,__EXIT_RTS__=1 -m $(@:.bin=.map) -Ln $(@:.bin=.lbl) -o $@ $^

$(BUILD)/crt0_apple2.o: $(A2_CRT0)
	@mkdir -p $(@D)
	$(CA65) -t none -o $@ $<

$(BUILD)/c/ez_c.o: src/tms9918c/ez_c.s $(ASM_DEPS)
	@mkdir -p $(@D)
	$(CA65) -g -t none $(INCS) -o $@ $<

$(BUILD)/c/%.o: src/tms9918c/%.c $(wildcard src/tms9918c/*.h)
	@mkdir -p $(@D)
	$(CL65) $(CFLAGS) -c -o $@ $<

$(C_DEMOS:%=$(BUILD)/%.o): $(BUILD)/%.o: src/%.c $(wildcard src/tms9918c/*.h)
	@mkdir -p $(@D)
	$(CL65) $(CFLAGS) -c -o $@ $<

$(BUILD)/screen1.bin: $(BUILD)/crt0_apple2.o $(BUILD)/screen1.o $(BUILD)/c/ez_c.o $(C_SRCS_screen1:%=$(BUILD)/c/%.o)
	$(C_LINK)
$(BUILD)/animals.bin: $(BUILD)/crt0_apple2.o $(BUILD)/animals.o $(BUILD)/fauna.o $(BUILD)/c/ez_c.o $(C_SRCS_animals:%=$(BUILD)/c/%.o)
	$(C_LINK)

$(DISK): $(BINS) $(DOS33_DEPS)
	@mkdir -p $(DIST)
	$(DOS33) $(foreach d,LIFE MANDEL PLASMA VAGUE NYAN SPLIT STARS SCREEN1 ANIMALS,--bin $(d)=$(BUILD)/$(shell echo $(d) | tr A-Z a-z).bin@$(LOAD)) --catalog

test: all $(A2RUN)
	$(PYTHON) tests/test_ezcolor_demos.py

.PHONY: test
