# Apple II demos

Run `make demos` or `make test-demos` from the repository root. Tests use the headless Apple II runners, including a2shot on macOS arm64 or Linux x86-64. Build one demo with `make -C demos/lander`.

| Demo | What to try | Disk |
| --- | --- | --- |
| [HGR](hgr/) | Move three sprites with the arrow keys | [HGR.dsk](../dist/demos/HGR.dsk) |
| [DHGR](dhgr/) | Compare the 16 colours and the two memory banks | [DHGR.dsk](../dist/demos/DHGR.dsk) |
| [DHGR Action](dhgr_action/) | Double buffering and moving sprites | Local build |
| [Perspective](perspective/) | Perspective grid and pulse-width modulation audio | Local build |
| [Lander](lander/) | Thrust and touchdown | Local build |
| [Halfpipe](halfpipe/) | Ride a curved track | Local build |
| [Rope](rope/) | Swing a weight on linked segments | Local build |
| [Catapult](catapult/) | Launch a ball at stacked boxes | Local build |
| [E-Z Color](ezcolor/) | Nine TMS9918 demos from POM1, for the E-Z Color card | [EZCOLOR.dsk](../dist/demos/EZCOLOR.dsk) |
| [Physics](physics/) | Observe ball collisions on the //e and //c | Local build |

[WOZ images](../dist/demos/woz/) accompany HGR, DHGR and EZCOLOR. Other disks stay in each demo’s `build/` folder. See also the [games](../games/) and the [starter examples](../dev/examples/).
