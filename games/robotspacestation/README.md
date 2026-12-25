# ROBOT SPACE STATION

An original logic-wiring game for the Apple //e enhanced and //c (128 KB,
ProDOS, double hi-res, mouse). Stranded on an abandoned space station, a
technician programs maintenance drones with logic gates and chips of their
own making, walking into the drones to wire them.

<p align="center">
<img src="screenshots/title.png" width="280" alt="The repair drone and orbital station above the mission list">
<img src="screenshots/brief.png" width="280" alt="A mission's briefing: the goal, what is new, the hints asked for">
</p>
<p align="center">
<img src="screenshots/relay.png" width="280" alt="The technician and drones A and B on opposite sides of the tunnel in The Relay">
<img src="screenshots/rooms.png" width="280" alt="The room key showing doors, walls, objects and both drones">
</p>
<p align="center">
<img src="screenshots/drone.png" width="280" alt="Drone A showing AND inputs 0 and 1 and the inactive wire to the claw">
<img src="screenshots/lab.png" width="280" alt="All five gates in the lab with the SET, RESET and output levels of MEM">
</p>
<p align="center">
<img src="screenshots/cell.png" width="280" alt="Mission 4: the energy cell brought back to the charger">
<img src="screenshots/victory.png" width="280" alt="Bravo! A one-gate record and the next mission's goal">
</p>

Status: a title screen, the **chip lab**, the **test zone** and a first
twenty **missions**, saved on the disk. Everything on screen is in English.

- **Winning a mission** saves your progress and shows BRAVO! with your
  gate count, any new record and the next goal. After about 2.5 seconds
  the next room opens automatically with your wiring intact and the
  motors stopped. This works from inside either drone. Completing mission
  20 returns you to the mission list.
- **Briefings** open when you select a mission on the title screen.
  Use GOAL in a room or press H in a room or drone to read the full
  instructions. HINT reveals two hints in order and GATES opens
  the electronics course.
- **[An electronics course](screenshots/help.png)** in the help covers signals (1 orange, 0 blue), the
  sensors, the power, the motors, the toolbox step by step, each gate with
  its truth table, the memory (MEM) and the one-turn delay, recipes, the
  lab and chips, the keys. NEXT, BACK, DONE.
- **Power**: the "+" terminal, bottom left of every board, is always 1:
  one wire from + to MOTOR E and the drone flies east. Inside a burned chip,
  + is the board's own power.
- **The bottom line explains**: whatever the pointer is over (a sensor, a
  motor, a part, a pin, a button, a door, a plate...) is described there;
  over nothing, it says what to do next.
- **Read a circuit** in the lab or inside either drone. Each gate carries
  its toolbox name and colour. A live wire (1) is orange with yellow dashes
  and bright pins at both ends. An inactive wire (0) is solid blue.
  Point at a gate or one of its pins to see the current inputs and output
  below the buttons. A dash marks an unwired input, which counts as 0.
- **Trace a wire** by pointing anywhere along it. A white line shows its
  path, with orange or blue dashes for the signal. The key at the top
  underlines **0 OFF** or **1 ON** as the signal changes. Point at an output
  pin to trace every branch. At a crossing, the unbroken horizontal wire
  passes over the vertical one. Move up or down to trace the vertical wire.
- **Build a chip** in the lab. Place AND, OR, XOR, NOT, MEM (memory) or
  burned chips on the 5 × 5 grid and wire them together. Click inputs 1–4
  to switch their wires immediately. STEP advances the signal through one
  layer of gates and RUN keeps it moving. BURN saves your design in one of
  eight slots. Press O and select a slot to reopen it.
- **Test zone**: click the drone and the technician walks into it, wire its sensors,
  motors and claw (and your chips) from the inside, run it, watch it fly,
  get out: he steps out behind it, out of its way. Motors are named by
  where they send the drone: MOTOR E drives it east. The drones and the
  technician turn to face the way they move. The technician returns to
  the yellow door below the motors after each edit to leave the wires
  visible. Click again at any point to send him straight to the next part.
- **Missions**: twenty rooms, from "fly straight to the charger" to doors
  and pressure plates where the technician and the drone open the way for
  each other, two drones talking by radio, a crate carried onto a plate, a
  shaft whose openings must be counted, a spiral, and floors where an XOR
  keeps the heading. Burned chips, boards and progress are saved in
  `RSS.SAVE`.

The [title artwork and ImageGen prompt](art/README.md) are in `art/`.
The build converts the local PNG into two 35 × 72 DHGR panels in FRONT.

The missions' rooms are read from the disk (`RSS.ROOMS`) when a mission
starts, and every text (`tools/gen_text.py`: briefings, hints, help,
descriptions) is loaded at boot from `RSS.TEXT1/2` into auxiliary memory:
adding missions or words costs disk space, not main memory. The code of
the room and drones (PLAY) and of the title, help, briefings and chip burner (FRONT) is
kept there too (`RSS.OVL`) and copied into the unused DHGR page 2 when a
screen of the other group opens (`src/overlay.s`, 0.11 s).

The room is drawn by the flicker-free DHGR compositor (`dev/lib/hgrc`
`dhgr_spr_*`): tiles, objects, drones, the technician and the pointer's
rows in the room are composed off screen (in the idle ProDOS buffer) and
every changed screen byte is written once with its final value — nothing
is erased first. Its core runs in the PLAY overlay. The memory map and
remaining space are in [docs/SPEC.md](docs/SPEC.md#mémoire).
In a 150-frame run of `tests/speed.py`, a drone turn took about 4.4, 5.2
and 7.9 frames on the //e in missions 1, 4 and 7 respectively. On the //c
the same missions took 3.6, 3.9 and 6.3 frames per turn.

Rules and screens: [docs/SPEC.md](docs/SPEC.md) (French). The Python model
`tools/model.py` is the reference: the 6502 code matches it byte for byte.

```
make            # ../../dist/ROBOTSTATION.po
make run        # POM2, //e enhanced, AppleMouse in slot 4
make run-iic    # POM2, //c
make test       # model, then lab and missions on //e and //c with a2shot (~1 min)
                # (with the compositor's write-once check over 120 updates)
make test-long  # the whole campaign (each mission's solution in C == the model), then
                # random boards and drones against the model, //e and //c
```

Mouse or keyboard: arrows move the pointer, SPACE/RETURN clicks, ESC drops
what you hold, M run/pause, P one step, G burn and O open a chip (in the lab), 1-9 and 0
pick a mission (in the room), H the
mission's briefing and hints (on the title: the help pages, also the HELP
button), V fast, S sound on/off, Ctrl-Q quits.
