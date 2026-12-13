# Epoch Clock · boards in tscircuit

Both circuit boards of [`pcb/`](../pcb/), re-created in [tscircuit](https://tscircuit.com) as React/TypeScript. The parts, footprints, positions, nets, mounting holes, board outlines and silkscreen are the KiCad boards'. The tracks aren't: tscircuit's autorouter lays its own.

The KiCad boards in `pcb/` remain the ones to order. These haven't been through JLCPCB's review or been made.

| File | Purpose |
|---|---|
| `main.circuit.tsx` | Main board, 99.9 × 79.9 mm: NodeMCU, 74AHCT125, both MAX7219s, the cable headers J2 and J3, the power input, and the headers for the pot and GPS module |
| `display.circuit.tsx` | Display board, 141.4 × 32 mm: the three displays on the front, the cable headers on the back |
| `lib/parts.tsx` | The chips and displays with their pin names, and the KiCad library footprints both boards use |
| `lib/footprints.tsx` | Footprints written out in TSX: the NodeMCU and the 5261AS (as `tools/footprints.py` draws them) and the 5641AS |
| `lib/netlist.ts` | Reads `tools/netlist.json` and gives each part its `connections` and unconnected pins |
| `lib/connectors.ts` | Pin maps of the cable headers and the NodeMCU, from `tools/connectors.py` |
| `lib/layout.ts`, `lib/silkscreen.tsx` | Turn the KiCad scripts' coordinates into tscircuit's; silkscreen text and pin labels |
| `routes/` | Each board's tracks, which every build lays instead of autorouting again |
| `lib/routes.tsx` | Loads a board's `routes/<board>.json` |
| `route.sh`, `save_routes.py` | Route a board afresh and save its tracks to `routes/` |
| `check.sh` | Builds both boards and runs the checks below |
| `fab.sh` | Runs the checks, then writes the JLCPCB Gerber and drill zips to `fab/` and 3D renders to `renders/` |
| `kicad_models.py` | Links an exported board to KiCad's 3D models, for the renders |
| `kicad/` | The KiCad design rules the boards are checked and plotted with, from `pcb/` |
| `compare_kicad.py` | Compares a built board with its KiCad board, pad by pad |
| `kicad_zones.py` | Gives a board exported to KiCad one ground zone per layer, for KiCad to fill |
| `kicad_drc.py` | Summarises KiCad's design rules check of a board tscircuit exported |
| `verify_netlist.py` | Joins both boards through the cables and compares them with `tools/netlist.json` |

## Using it

```sh
pnpm install
pnpm dev                      # live preview of the main board at http://localhost:3020
pnpm dev:display              # the same for the display board
pnpm check                    # build both boards and check them; needs KiCad 10
pnpm route                    # route both boards afresh (or: pnpm route main)
pnpm fab                      # check, then write fab/epoch-clock-{main,display}-jlcpcb.zip
```

`pnpm-workspace.yaml` turns off pnpm's `blockExoticSubdeps`: tscircuit's preview UI, `@tscircuit/runframe`, installs `@tscircuit/pcb-stackup-viewer` from a GitHub commit instead of npm.

`tsci build` writes each board's Circuit JSON to `dist/<board>/circuit.json`. Footprints named `kicad:…` are KiCad's standard ones, which tscircuit fetches online on the first build and then caches in `.tscircuit/`.

## How it maps to the KiCad boards

- **Positions** are written as `tools/main_board.py` and `tools/display_board.py` write them: millimetres from the board's top-left corner, y down, mostly in steps of 0.635 mm (`g(n)`). `placer()` in `lib/layout.ts` turns them into tscircuit's coordinates, which run from the board's centre with y up. A part's position is its pad 1, as in KiCad, and rotations carry over. The one exception is the back side: tscircuit doesn't mirror a part there the way KiCad does, so the display board's headers turn 270° where KiCad's turn 90°.
- **Footprints** are KiCad's own wherever KiCad's library has them (`kicad:Package_DIP/…` and so on), so their pads are identical. Three are written out in `lib/footprints.tsx`, and the diodes use one of tscircuit's:
  - The NodeMCU and the 5261AS aren't in KiCad's library. tscircuit can import the project's `.kicad_mod` files, but it turns their pin names into reference designators and leaves the NodeMCU's fab outline unrotated.
  - The DO-41 diodes use `axial_p10.16mm_id1.1mm_od2.2mm_nosilkscreen`: KiCad's holes, pad size and pitch, but a round cathode pad where KiCad's is square. With KiCad's footprint, tscircuit joins pad 1, the cathode, to the diode's anode. With any footprint other than such a string (TSX, a `.kicad_mod` file or `kicad:`), the diode loses its schematic symbol once another part uses a `kicad:` footprint. `silkscreen().Diode` in `lib/silkscreen.tsx` draws KiCad's outline, cathode band and K on the board instead.
  - The 5641AS uses KiCad's CC56-12 pads with a courtyard 0.1 mm outside the body, as the 5261AS has. KiCad's courtyards for U3 and U4 touch exactly, which KiCad allows and tscircuit counts as an overlap. It then refuses to route the board.
- **Nets** are read from `tools/netlist.json`: `wiring("U1")` in `lib/netlist.ts` gives U1 its `connections`, and `openPins()` lists the pins that stay unconnected. tscircuit's net names can't start with a digit or contain `+`, so `+5V` is `V5` and `3V3` is `V3_3`. The NodeMCU's pins are named in the netlist (`D7`, `G`, …) and turn into pads through `NODEMCU_PADS`. The pot (RV1) and GPS module (U7) plug into J5 and J6. Only the cable headers J2 and J3 are wired from `lib/connectors.ts`, as the netlist has no cables.
- **Tracks** are 0.3 mm, or 0.5 mm on the 5 V and ground nets where they fit (below); vias are 0.6 mm with a 0.3 mm drill. These are the KiCad boards' sizes, set as the boards' minimums. Clearances are KiCad's defaults: 0.2 mm of copper to pads and between vias (0.5 mm between via holes), and 0.5 mm to the board edge.
- **The main board** has ground pours on both layers and a keepout with no copper under the ESP-12E's antenna, as in KiCad. The GPS module's outline is a PCB note, not in the Gerbers, where KiCad has it on the fab layer.

## The tracks

The autorouter's result depends on the order parts and connections are declared in, and on the tscircuit version, so the boards don't route afresh on every build. `routes/main.json` and `routes/display.json` hold their tracks and vias, and each board lays them through `<autoroutingphase pcbTracePaths>`. A build from a fresh clone, with no `.tscircuit/` cache, lays exactly the same copper, and Git shows any change to a track.

After moving a part or changing a net, run `pnpm route`. It builds the board with `reroute` set (`tsci build --inject-props '{"reroute":true}'`), which leaves the saved tracks out and lets the autorouter route the whole board. `save_routes.py` then saves the result. Review the new tracks in `dist/<board>/pcb.png` and run `./check.sh` before committing them. Saved tracks that no longer meet their pads fail the build.

The autorouter gives a net's `nominalTraceWidth` only to the short connections it lays in a straight line; the longer ones come out at the default 0.3 mm. `save_routes.py` widens the 5 V and ground tracks to 0.5 mm, as on the KiCad boards, wherever they still keep 0.2 mm from every other net's copper and 0.5 mm from the board edge. On the main board 199 of their 341 track points are 0.5 mm; the rest run between pins too close together. The display board has no 5 V or ground tracks.

`tsci build` exports poured copper to KiCad in pieces: the pour, its holes as extra outlines, and the islands inside them. KiCad refills zones from their outlines, and a sliver of island crossing a hole is a DRC error, so `kicad_zones.py` keeps one board-sized ground zone per layer. KiCad then fills it with its own clearances, as it fills the KiCad boards' zones.

## Fab files

`pnpm fab` runs `check.sh` and stops if any check fails. It then plots the board KiCad just checked, `dist/<board>/kicad/<board>.kicad_pcb`, with its ground zones filled by KiCad, using `tools/build_pcb.sh`'s settings for JLCPCB:
- Gerbers of both copper layers, solder mask, silkscreen and the outline, with Protel file extensions and without X2 attributes.
- Separate Excellon drill files for plated and unplated holes.

The zips hold the same drills as the KiCad boards' zips: every pad hole and the four 3.2 mm mounting holes. Only the via count differs (see below).

It also renders both sides of both boards to `renders/`, with KiCad's 3D models linked by `kicad_models.py`. As on the KiCad boards, the NodeMCU and the 5261AS have no model.

`tsci export -f gerbers` would write Gerbers straight from tscircuit, but those have tscircuit's own pour, which KiCad hasn't checked.

## What `check.sh` checks

1. **tscircuit's build**, which fails on any error it records. Every connection has to be routed, and placement has to be clean, with no overlapping parts.
2. **Against the KiCad boards** (`compare_kicad.py`). For every pad of the KiCad board, it looks for the tscircuit pad of the same part within 0.01 mm. It then checks that pad's drill, copper size and net, followed by the mounting holes and the board size. Results: all 153 pads on 43 nets of the main board and all 60 pads on 26 nets of the display board match.
3. **KiCad's design rules check** of each board, exported from tscircuit to KiCad (`kicad_drc.py`), with the KiCad boards' design rules from `kicad/`. The first routing passed tscircuit's own checks with 0.2 mm vias, tracks narrowed to 0.15 mm, and a via 0.16 mm from a pad. KiCad caught all three, which is why the via and track sizes are now set. A later routing put vias 0.11 mm apart, hence the via-to-via clearance. Results: 0 errors and 0 unconnected items on both boards.
   - The one error it ignores is expected: tscircuit exports the antenna keepout as keeping out footprints too, so the NodeMCU sits in it.
   - Its warnings only say the exported footprints aren't linked to KiCad's libraries.

4. **Both boards together** (`verify_netlist.py`). It joins J2 and J3 pin for pin as the cables do, then compares every resulting net with `tools/netlist.json`. This catches a wrong cable pinout or NodeMCU pad, which the per-board checks can't. Result: all 43 nets match.

`tsci check shorts` also finds no shorts between nets on either board.

## Differences from the KiCad boards

- **The tracks.** tscircuit's autorouter laid them, so they take different paths from the KiCad router's, with a different number of vias: 89 against 76 on the main board, and 30 against 19 on the display board.
- **Ground stitching.** Both main boards join their two ground pours with vias on a 12 mm grid wherever there is room: 15 on the KiCad board, 28 here (`enableViaStitching`), some of them under the NodeMCU on both. Both give every ground pad a track as well as the pour.
- **The schematics** are laid out in sections like the KiCad schematics' groups. The main board has the NodeMCU with its buffer and pulls, the 5 V supply with every decoupling capacitor in one row, one section per MAX7219 with its cable, and the off-board parts. The display board has one section per cable. `tsci check schematic-placement` reports no issues on either. The pot (RV1) and the GPS module (U7) appear only as the headers they plug into, J5 and J6.
- **Silkscreen** text is in tscircuit's font, so text lengths differ slightly. The reference designators of U1, U2, U6, C5, C6, J4–J6 and the displays sit where the KiCad scripts put them; the others sit where their footprints put them.

## Changing the circuit

Change the circuit in `tools/netlist.json`; `tools/wiring.py` redraws `wiring.svg` from it. Both boards follow on the next build. Place any new part in its board's `.tsx` file, then run `./check.sh`.
