# LIGHT3DBALL — changelog

## 2026-12-27, second lot

- **Ball shadow**: a white stroke on the floor under the ball shows its depth;
  nearer panels hide or cut it.
- **Faster paddle**: it saves, draws and restores only the bytes it changes.
  A still image went from about 31,000 to 21,000 cycles before padding, an
  image that moves the player from 65,800 to 52,600 on average (15 to 19 per
  second).
- **Pace**: six ball substeps after a corridor redraw instead of eight, and
  still images padded without VBL sync. A ball tick averages 34,050 cycles
  whether the player advances or not.
- The test pilot can bounce the ball off a wall it cannot aim away from.

## 2026-12-27

- **Floor and ceiling panels, vertical doors**: an opening is now a rectangle
  (`aperture_l/r/t/b`). Collisions, player clearance, hidden lines, corridor
  diagonals and ball clipping work on both axes. New `levels.json` kinds:
  `U` (opening at the top), `B` (at the bottom), `V` (door moving vertically).
- **Levels 2 to 5** use them; level 1 stays an introduction with side walls.
- **Bonus life**: one marked square per level, hit it with the ball. Lives
  above four carry over to the next level.
- **Even ball speed**: an image that redraws the corridor lasts about two
  still ones, so the ball and doors take two simulation ticks after it.
- The HUD redraws only the line that changed. `MOVE UP` / `MOVE DOWN` added.
- `dev/lib/hgr/hgr_wireframe.asm`: optional `HGR_WIRE_CLIP_Y` row window.
