# Wilderness — next development steps

The game has the terrain engine, the basic commands, the simulation, object
and load management, dry/immersed thermals and five local drawings.
The cabin and tent are usable and TOPO shows the sites. The Sierra
wildlife filters and rates are ported, but its movements, how long it stays
and its reactions are still provisional.

The current state and its limits are described in the [README](README.md).
Porting details and tests are in
[IMPLEMENTATION.md](docs/IMPLEMENTATION.md); the evidence on the original
stays in [ANALYSE.md](docs/ANALYSE.md) and [docs/logic/](docs/logic/ENGINE.md).
The history of the steps is in [CHANGELOG.md](CHANGELOG.md).
The lots below give the proposed order of work.

## Release checks for the generated map

- [x] Keep the printed cabin fixed, let non-interactive discoveries pass
  without an interruption and show a response when an animal interrupts.
- [x] Exercise outdoor encounters away from the crash, shelter, NATURE 0/1/100,
  actual rest credit, the civil calendar and the BASIC prompt after each exit.
- [x] Measure the cost of running over 3 and 13 steps, with a lighter pack,
  on a slope and from a cold start. Keep a direct victory test at NATURE 1.
- [x] Add persistent SAVE and RESTORE including failed writes and cold startup.
  Complete a trip from the archived DSK across an emulator restart.
- [x] Add water treatment, a portable tent and treatment of arm/leg fractures.
- [x] Provide a reproducible offline playtest archive with locally drawn
  scenery, DSK, WOZ, instructions and checksums. See `make check-preview`.
- [x] Offer an alternative kit without DOS system tracks. Check that the
  offline installer reproduces both images using the user's own DOS.
- [x] Keep the pending water step across commands and saves at an oblique
  bank. Check an attempted walk, changing direction and swimming on restore.
- [x] Display the health reductions at defeat and test them on a WOZ.
  Complete a second expedition with a night in the cabin, a tent, water
  treatment, five reboots and two crossings. Verify saves at levels 1–10.
- [x] Record keyboard routes to the rangers for seed 1985 at all ten
  difficulties. Keep the failed level-seven attempt as a control.
- [x] Reserve 100% for arrival on generated maps. Show cells remaining
  and exercise both outcomes on level seven. Keep the historical score
  on the local comparison disk only.
- [x] Restart from the result screen, recover a save, win again and
  return to DOS. Transfer WLS 1 records to a new disk of the same map.
- [x] Group offline tests in `make release-check`. Require both emulators
  and reject custom build options before running the suite.
- [x] Use magnetic degrees on MAP. Keep contrasting site labels on TOPO
  on every level, including by the edge of the sheet.
- [x] Reopen POM2's actual DSK and WOZ writes in a second process.
  Exercise protected media and WLS 1 transfers across both formats.
- [x] Compare every displayed stop and the cabin save with an earlier
  build. Keep the travel map in memory and restore every scan-line routine
  on arrival, interruption or cancellation.
- [x] Allow a one-line compass bearing and retain the original prompt.
  Verify that a refused bearing preserves the heading and random stream.
- [ ] Observe a first playthrough by someone unfamiliar with the route.
  Evaluate navigation, travel time, energy costs and incentives to camp.
- [ ] Confirm redistribution terms for all inputs, including the DOS tracks.
  Test a writable disk on a physical II+ and persistence on each target host.
- [x] Boot Sierra from the local program capture and parse the Journey
  data with `make prepare-original`. Check the 37,632 terrain samples.
- [ ] Match a full crash-to-rangers expedition against Sierra.

## Priority: a complete adventure compared with the original

The `make test-original` driver runs the original on ROM and the port with
the same commands. It keeps the observations and fails on every
difference, without ignoring an unfinished command. The five short scenarios,
the native walk to x70/y86 and the encounter sequence to x109/y102 cover
272 checkpoints. Arrival at the rangers remains to be compared.
See [ADVENTURE_TESTS.md](docs/ADVENTURE_TESTS.md).

- [x] Check a storm interruption, overnight hydration, a failed bear
  response, water collection, a crossing, wet clothes and an uphill step
  split across a health check. Compare the next magnetic bearings.
- [x] Reach the dry bank after the second swim. Check refusals, further
  crossings, the exhausted walk, forest entry and the next water break.
- [x] Check food expiry, poisoning and its effects on the following
  overnight stop and cougar response on the local comparison disk.
- [ ] Check the nutrition balance and illness recovery after command 157.
  The next raisin meal is the first differing health and hunger update.
- [x] Keep odd terrain samples and establish a reproducible 279-command
  crash-to-rangers route on the reference alone (`make test-sierra-route`).
- [ ] Compare the rest of the expedition including animals, provisions,
  overnight stops, river banks, native sites and the final score.
  Keep both players on keyboard commands without moving them in memory.
- [ ] Add variants for death, injuries/treatment and resuming a save.

The Python model suite (`make test`) is still needed, but its passing
does not validate that the two games are identical.

## 3. Replace the provisional encounters with the original wildlife

- [ ] Establish the animals' position, duration and movements;
  replace their arbitrary 60-minute expiry.
- [ ] Complete the native reactions: movement, delays, other means,
  critical fifth-degree branch, duration of bites, hunting/carcass
  and indoor/search context.
- [ ] Link the consequences to the health conditions and treatments:
  FIRSTAID KIT, SNAKEBITE KIT and the injuries concerned.

**Validation:** deterministic scenarios for each species, no
encounter outside the criteria, state kept across loads,
and transitions between observation, action, injury and treatment.
`re_fauna_probe.py` runs 162 filtering cases and 45 probabilities in the
original code. `test_fauna.py` checks them in the port and covers the
exclusions, the diagonal slope, the three species and the NATURE setting.
`re_fauna_accept_probe.py` checks 36 keeps/replacements and the original
interruption flags. `test_fauna_steps.py` checks the steps of a
rest without a draw, walking interruptions, replacement refusals and the shelter.

## 4. Complete the thermal environment: weather, rain and fire

- [ ] Compare weather-front timing and stops in adverse conditions throughout
  a trip. In particular, reproduce the rest after the Sierra encounter fixture.
- [ ] Check wetness and raincoat protection over transitions out of the rain.
- [ ] Port the lighting, fuel, duration and extinction of the fire.
- [ ] Combine air, wind, immersion, shelter and fire correctly; complete
  the triggers and treatments of thermal conditions 20–21.
- [ ] Adapt the view's visibility to the weather and show the sun
  according to the time. The weather ray budget, the masking by clouds and
  the seasonal sun are present; their full fidelity to the original
  remains to be compared. The night-time moon dated 1985 is a documented
  extension.

**Validation:** the same dry, rain, immersed, sheltered and near-fire
scenarios; compare with the original routines and keep the cold/heat tests,
the shivering calories and the recovery towards 98.6 °F.

## 5. Complete the survival actions and risks

- [ ] Terrain: forests, banks, slope (`SLOPE`), falls and dangerous moves.
- [ ] Establish the original's walking speeds and early stops,
  the injury/equipment modifiers when swimming and the timing
  of the load recalculation.
- [ ] Establish the exact accounting of containers, the load limits
  and their effect on walking; replace the calibrated additive model.
- [ ] Complete the triggers from injuries, contamination and malaria,
  the thermal treatments and the transactions specific to USE
  (placing objects, sterilising the kit).
- [ ] Compare collection, contamination, water treatment and splinting with
  the original. Add hunting, fishing and gathering.
- [ ] Port crafting by object family: shelters, tools and weapons
  (HUT, IGLOO, TRENCH, BOW, SPEAR…), with consumption and action times.
- [ ] Complete HELP, the messages and the inputs specific to the new actions.

**Validation:** each action respects time, load, accessibility
and quantities; refusals keep the state and the health effects are
checked with and without treatment.

## 6. Allow long games and several regions

- [x] Version saves on generated maps. Bind the state to the map and restore
  ground objects, simulation, weather, wildlife and random generators.
- [x] Check identical warm and cold resumes, interrupted writes and read errors.
- [ ] Plan storage for saves alongside the full native geography.
- [ ] Integrate the six regions: climate parameters, wildlife, sprites and maps.
- [ ] Complete the effects of the ten difficulty levels.
- [ ] Evaluate the second scenario and CLUE once the
  crash → ranger station route is stable.

## Rendering and map improvements

This work can go along with the previous lots once its benefit is measured.

- [ ] Compare the hydrological generation with the original TMAKE; keep
  the fine detail of the banks with a full-resolution map format.
- [ ] Extend the sprites to the other sites/objects and the other regions.
- [ ] Show several sites in the same view and smooth the size steps,
  measuring the memory and disk reads needed.
- [ ] Profile representative views and moves with `tools/profile.py`,
  separating rendering and disk reads; keep the rendering bit-exact.
- [ ] Reassess the unrolled division called as a subroutine if a memory
  margin becomes available. Earlier measurements and leads are kept in
  [IMPLEMENTATION.md](docs/IMPLEMENTATION.md#performance).

## Checks to keep

`make test` covers the sprites, the terrain, the random commands,
the simulation, the objects, the load, the disk modules and the thermals.
Extend the tests of the modified subsystem, then run the full suite
before considering a lot done. The reconstructed rules must stay
identified as such until they are compared with the original.
