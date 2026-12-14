# Epoch Clock · circuit boards

Two boards for the clock: a main board with the NodeMCU, its level shifter and the power inputs, and a display board with the three displays and the two MAX7219s that drive them. A 7-wire strip of Dupont jumper wires joins them. The circuit is the one in [`wiring.svg`](../wiring.svg), plus headers for the cable between the boards (J2 on each), the pot (J5) and the GPS module (J6).

Both boards are written in [tscircuit](https://tscircuit.com), as React/TypeScript, and take their connections from the clock's netlist, [`tools/netlist.json`](../tools/netlist.json). KiCad checks them and writes the fab files.

They began as a pad-for-pad re-creation of the KiCad boards first drawn in `pcb/` by scripts in `tools/`, which were removed once these boards passed the same checks, and are in Git history. The MAX7219s have since moved from the main board to the display board.

| Board | Size | Holds |
|---|---|---|
| Main | 66.35 × 49.5 mm | NodeMCU (on female headers), with R3–R8 under it; U6 74AHCT125, C5, C6, a 7-pin header J2 for the cable, a second 5 V input J4 with diodes D1 and D2, header J5 for the brightness pot, female header J6 for an optional GPS module, which hangs off the right edge |
| Display | 141.4 × 44.7 mm | U5 5261AS, U3/U4 5641AS on the front; on the back, U1/U2 MAX7219, R1, R2 and C1–C4 above the displays, and the 7-pin header J2 and C7 below them |

Both boards are 2-layer, through-hole only, with an M3 mounting hole at each corner. On the main board the two left-hand holes sit beside the NodeMCU, clear of it, so it doesn't have to come out to reach their screws. The main board is well inside JLCPCB's 100 × 100 mm price limit. Its USB end faces the back panel, and the NodeMCU's antenna end overhangs its bottom edge by about 9 mm. The display board has to be wider than 100 mm to fit ten digits in a row, so it costs more than the $2 tier. It extends 14.6 mm above the displays and 11.1 mm below them. With about 24 mm from the displays to the enclosure's ceiling and floor, that leaves about 9 mm above the board and 13 mm below it, clear of the rubber-feet mounts on the floor.

<div align=center>
  <img width="600px" src="renders/main-top.jpg">
  <div>
    <img width="49%" src="renders/display-back.jpg">
    <img width="49%" src="renders/display-front.jpg">
  </div>
</div>

Each board also has a schematic, drawn by `tsci build --schematic-png` into `dist/<board>/schematic.png`. J2 appears on both. The main schematic shows the pot RV1 and the GPS module U7 only as the headers they plug into, J5 and J6.

## Checked against the parts

The boards hard-wire the display pinouts and the NodeMCU's pin rows, so both were checked against the parts on hand before ordering.

1. **Display pinouts.** The pin names in [`tools/netlist.json`](../tools/netlist.json) match the XLITX datasheets ([5641AS](http://www.xlitx.com/datasheet/5641AS.pdf), [5261AS](http://www.xlitx.com/datasheet/5261AS.pdf)) pin for pin, digit commons included: on the 5641AS, pin 1 is e and 12 the leftmost digit; on the 5261AS, pin 1 is c and 8 the left digit. The 5261AS datasheet also covers an 18-pin version; the part on hand has 10 pins in two rows of 5, as the footprint expects. Measured with calipers, the 5641AS is 50.44 × 19.08 mm and the 5261AS 25.09 × 19.08 mm, against 50.3 × 19.0 and 25.0 × 19.0 in the datasheets, so the displays sit 0.34 and 0.36 mm apart on the display board. The pinouts weren't probed with a multimeter; if a display shows wrong segments, see the table under [Bring-up](../README.md#bring-up).
2. **The NodeMCU's pin rows.** The footprint has the rows 27.94 mm (1.1 in) apart, the LoLin V3 size; narrow "Amica" boards (22.86 mm) won't fit. The board on hand measures 27.66 mm between the pin tips, varying by about 0.2 mm along the board, so its headers lean slightly inward. The 1.0 mm holes and the assembly order (plug the female headers onto the NodeMCU, then solder them in) take that up. Its silkscreen next to A0 reads A0, G, VU, as the footprint has it; a board with VU and G swapped would short USB 5 V to ground. The footprint also assumes the first pin is about 10.5 mm from the USB end, measured from a photo, which only affects how far the USB socket sits from the board edge.

Using J4 and USB at the same time depends on the NodeMCU's VIN pin, which hasn't been measured; see [Power](../README.md#power).

## Ordering from JLCPCB

Upload each zip in [`fab/`](fab/) separately at jlcpcb.com (Order now → Add Gerber file):

- `fab/epoch-clock-main-jlcpcb.zip`
- `fab/epoch-clock-display-jlcpcb.zip`

The viewer should show the board as in the renders above. Pick these options and leave the rest at their defaults:

| Option | Choice |
|---|---|
| Base material, layers | FR-4, 2 |
| PCB qty | 5 (the minimum) |
| Delivery format | Single PCB |
| PCB thickness | 1.6 mm |
| PCB colour, silkscreen | Any. Green with white silkscreen is cheapest and fastest. |
| Surface finish | HASL (with lead) or LeadFree HASL |
| Outer copper weight | 1 oz |
| Via covering | Tented |
| Mark on PCB | Order number, specify position. Both boards have a `JLCJLCJLCJLC` placeholder on the back for it. |
| PCB assembly | Off. Everything is through-hole and easy to hand-solder. |

Each zip holds the copper, solder mask, silkscreen and outline Gerbers plus separate plated and non-plated Excellon drill files. They are exported with the settings in JLCPCB's KiCad guide: Protel file extensions, no X2 attributes, and silkscreen clipped by the solder mask.

**Cost.**
- The main board falls in the $2-for-5 tier.
- The display board is priced by size, so expect a few dollars more. JLCPCB's quote shows the exact amount.
- Shipping is usually the biggest part of the bill.
- JLCPCB collects Norway's 25% VAT at checkout, so the carrier won't charge anything on delivery.

## Parts

The parts by type. Put a ✓ in the Have column for each part on hand; the ones already ticked were on hand when the boards were designed. LCSC sells everything from the IC sockets to the capacitors by the piece, and the [LCSC parts](#lcsc-parts) below the tables are the ones picked so far. Some cheap LCSC parts come in minimum lots of a few pieces.

LCSC can ship its parts in the same parcel as the JLCPCB boards. Place both orders, then email support@lcsc.com with both order numbers, as described on LCSC's help page "Combine LCSC and JLCPCB Orders in One Shipment".

### Modules and displays

| Have | Qty | Part | Where |
|---|---|---|---|
| ✓ | 1 | NodeMCU LoLin V3 (ESP-12E, CH340) | Main J1 |
| ✓ | 2 | 5641AS, red, 4-digit, common cathode | Display U3, U4 |
| ✓ | 1 | 5261AS, red, 2-digit, common cathode, 10-pin | Display U5 |
| ✓ | 1 | GY-GPS6MV2 GPS module, with its patch antenna (optional) | Plugs into main J6 |

### Chips and sockets

| Have | Qty | Part | Where |
|---|---|---|---|
| ✓ | 2 | MAX7219CNG, narrow (0.3 in) DIP-24 | Display U1, U2 |
| ✓ | 1 | 74AHCT125, DIP-14 (for example SN74AHCT125N); 74HCT125 also works | Main U6 |
| ✓ | 2 | IC socket DIP-24, narrow (0.3 in) | Display U1, U2 |
| ✓ | 1 | IC socket DIP-14 | Main U6 |

### Resistors

All ¼ W, 10.16 mm (0.4 in) between holes.

| Have | Qty | Part | Where |
|---|---|---|---|
| ✓ | 2 | 22 kΩ | Display R1, R2 |
| ✓ | 3 | 10 kΩ | Main R3, R4, R5 |
| ✓ | 3 | 330 Ω | Main R6, R7, R8 |

### Capacitors

The electrolytics are polarised. C6 and C7 must be low-ESR, from the same series.

| Have | Qty | Part | Where |
|---|---|---|---|
| ✓ | 3 | 100 nF (0.1 µF, marked 104) ceramic, 5 mm lead spacing (2.54 mm parts fit if their leads are bent out) | Display C2, C4; main C5 |
|  | 2 | 10 µF electrolytic, 10 V or more, 5 mm diameter, 2.0 mm lead spacing | Display C1, C3 |
|  | 1 | 220 µF electrolytic, low-ESR, 10 V or more, 6.3 mm diameter, 2.5 mm lead spacing | Display C7 |
|  | 1 | 470 µF electrolytic, low-ESR, 10 V or more, 8 mm diameter, 3.5 mm lead spacing | Main C6 |

### Diodes

| Have | Qty | Part | Where |
|---|---|---|---|
| ✓ | 2 | 1N5817 Schottky diode, DO-41, 10.16 mm between holes | Main D1, D2 |

### Connectors and cables

| Have | Qty | Part | Where |
|---|---|---|---|
| ✓ | 2 | Female header 1×15, 2.54 mm | Main J1, which the NodeMCU plugs into |
|  | 1 | Female header 1×4, 2.54 mm, standard 8.5 mm tall (optional, for the GPS module) | Main J6 |
| ✓ | 1 | Male pin header strip 1×40, 2.54 mm, straight: cut into 1×7 (2), 1×3 and 1×2 | J2 on both boards; main J5 and J4 |
| ✓ | 1 | Dupont jumper wire strip, female to female, 2.54 mm, 10 wires or more, long enough to reach between the boards (20 cm is common) | The cable (7 wires, see [Cable](#cable)) and the pot (3 wires) |

### Controls

| Have | Qty | Part | Where |
|---|---|---|---|
| ✓ | 1 | Potentiometer, 100 kΩ linear (B100K), and a knob (see [Brightness pot](#brightness-pot)) | On the box, wired to main J5 |

### Mounting

The boards mount on 3D-printed parts; [`enclosure/README.md`](../enclosure/README.md#board-mounts) has the STLs and how they go together.

| Have | Qty | Part | Where |
|---|---|---|---|
|  | 1 | `main-board-mount.stl`, printed | Main board, glued to the floor |
|  | 1 | `display-mount.stl`, printed (four pads) | Display board, glued to the front panel |
|  | 4 | M3 × 10 low-head socket cap screw, DIN 7984 (JLCMC EDLF-S1-M3-L10) | Main board |
|  | 4 | M3 × 12 hex-head bolt, fully threaded, DIN 933 (JLCMC ESLA-S2-M3-L12) | Display board studs |
|  | 12 | M3 thin hex nut, DIN 439 (JLCMC EMLA-S2W-B1L1-M3) | 4 in the main board's mount, 8 on the display studs |

### LCSC parts

- DIP-24 socket, BOOMELE IC-24P (Narrow): https://www.lcsc.com/product-detail/C5302.html
  - Alternative, Ckmtw Z-ICS0S24P-NG00: https://www.lcsc.com/product-detail/C146581.html
- DIP-14 socket, BOOMELE IC-14P: https://www.lcsc.com/product-detail/C2325.html
- 100 nF, Fenghua CT4-0805B104K500F3 (50 V X7R, 5.08 mm): https://www.lcsc.com/product-detail/C84772.html
- 10 µF, Chengx KM106M016D11RR0VH2FP0 (16 V, 5 × 11 mm): https://www.lcsc.com/product-detail/C43799.html
- 220 µF, Panasonic EEUFR1C221 (FR, 16 V, 6.3 × 11.2 mm): https://www.lcsc.com/product-detail/C264061.html
  - Alternative, Rubycon 16ZLH220MEFC6.3X11 (ZLH, 94 mΩ): https://www.lcsc.com/product-detail/C338177.html
  - Alternative, AISHI ERS1CM221E11OT (210 mΩ, cheapest): https://www.lcsc.com/product-detail/C106643.html
- 470 µF, Panasonic EEUFR1C471 (FR, 16 V, 8 × 11.5 mm): https://www.lcsc.com/product-detail/C242145.html
  - Rubycon 16ZLH470MEFC8X11.5 is listed among this page's alternative parts, without an LCSC number of its own found yet.

## Cable

The cable is a strip of seven female-to-female Dupont jumpers, peeled off a longer strip. Keep it joined, so the wires stay in order.

Each header is a single row, so the strip plugs straight on: wire N goes on pin N at both ends. Pin 1 is the square pad at the left end, labelled GND on both boards; on the display board that is the left end as seen from the back. Put the same colour on pin 1 at both ends, then check the wires by their pin labels, which are the same on both boards.

| Pin | Net | |
|---|---|---|
| 1 | GND | |
| 2 | DIN | from U6 pin 6 through R7 to U1 pin 1 |
| 3 | 5V | |
| 4 | LOAD | from U6 pin 3 through R6 to pin 12 of both MAX7219s |
| 5 | 5V | |
| 6 | CLK | from U6 pin 8 through R8 to pin 13 of both MAX7219s |
| 7 | GND | |

The MAX7219s take their supply over the cable, up to about 0.6 A at full brightness, shared by two 5 V and two ground wires. Each logic line runs between two supply wires, which screen it. The display board's ground pours return the current to the ground wires, and C7 next to the header covers the chips' current steps (see [Power](../README.md#power)).

Dupont plugs have no key, so nothing stops the strip going on back to front or one pin off. The order is chosen so that neither shorts the supply:
- **Back to front:** DIN and CLK swap, so the display shows nothing or nonsense. 5 V still meets 5 V, and GND meets GND.
- **One pin off:** a supply wire lands on a logic pin. R6–R8 limit the current into U6 to 15 mA, and the display stays dark.
- **Two pins off** would join 5 V to ground. The end pins are then left hanging off the header, which is easy to see.

Check both plugs by their GND labels before powering up. Dupont plugs hold by friction only. Once the clock works, a strip of tape or a dab of hot glue along each row keeps them on.

## Brightness pot

The pot mounts on the box, and three wires join it to J5 on the main board: pot pin 1 to J5 pin 1 (GND), the middle pin to pin 2 (POT), pin 3 to pin 3 (3V3). Clockwise is then brighter. Peel three wires off the Dupont strip. Panel pots usually have solder lugs that a Dupont plug won't grip. Cut the wires, solder the cut ends to the lugs and plug the other ends onto J5.

[Brightness](../README.md#brightness) explains which pin is which, and why the B100K is the one to use.

## GPS module

The GY-GPS6MV2 is optional. Without it, J6 stays empty.

The module plugs straight into J6 by its own male pins, component side up: top to bottom GND, TX, RX, VCC, as labelled next to J6. It then lies to the right of J6, about 11 mm up, off the board, by the top right corner, so at the end that faces the back panel. The main board draws its outline as a PCB note, which shows in tscircuit's preview but isn't in the Gerbers. That outline assumes the pins are centred on one of the module's short edges, about 2 mm in from it. The order assumes that, seen from above with the pins on the left, the module's pins run GND to VCC downwards. Check that on the module before soldering J6. A module with them the other way round would have to lie over the board, which is now too small for it, so use the cable instead.

- **Sides:** the module measures 26.3 × 35.3 mm and reaches about 31 mm past the board's right edge. The top right mounting hole is under it, with plenty of room for a screw head. Its upper edge is about 1 mm below the board's top edge, and its lower edge about 2 mm above the Dupont plug on J4.
- **Height:** a standard 8.5 mm female header plus the 2.5 mm plastic strip on the module's pins puts its underside about 11 mm up.
- **Support:** the module hangs from one row of four pins, with nothing of the board under its far end. Prop that end up from whatever sits below it in the box, for example with a stack of double-sided foam tape.
- **On a cable instead:** if it doesn't fit, or the antenna needs a better spot, four female-to-female Dupont wires join J6 to the module, wire N to pin N (pin 1, VCC, is the square pad at the bottom), like the pot on J5.
- **Reception:** the MAX7219s and their switching LED current are on the display board. The NodeMCU's WiFi is the nearest source of noise: the ESP-12E is about 30 mm from the module's corner. If reception is poor, compare it with the module on a cable away from the board. [`gps-test`](../sketches/gps-test/) shows the signal strength, and [GPS](../README.md#gps) covers where to put the antenna.

## Assembly

**Main board.** Solder the lowest parts first.
1. The resistors R3–R8, which lie under the NodeMCU, and the ceramic capacitor. Check each resistor's value before going on: once the NodeMCU is in, they're hidden.
2. U6's DIP socket, notch to the left to match the silkscreen. Pin 1 is the square pad at the bottom left.
3. The electrolytic: the + lead goes in the square pad marked +. The diodes: the banded end goes in the pad marked K, at the band drawn on the silkscreen.
4. The pin headers J2, J4 and J5, and the female header J6, plastic on the top side.
5. The NodeMCU's female headers: plug them onto the NodeMCU, set it in place and solder, so they line up.

The NodeMCU goes in component side up, with its USB socket at the board's top edge, opposite the display cable, and its antenna end overhanging the bottom edge.

**Display board.**
Everything except the displays goes in from the back and is soldered on the front, above or below where the displays go. Fit those parts first, lowest first:
1. R1, R2, C2 and C4.
2. The two DIP-24 sockets, notch toward the end marked on the back's silkscreen: seen from the back, U1's notch points right and U2's left. Pin 1 is the square pad. Turned this way, both chips read the right way up from the back.
3. C1, C3 and C7: the + lead goes in the square pad marked +.
4. J2, plastic strip on the back.
5. Then fit the displays on the front, decimal points at the bottom right. Pin 1 is the square pad at the bottom left of each display.
6. Trim the display leads on the back.

Then follow [Bring-up](../README.md#bring-up).

## Files

| File | Purpose |
|---|---|
| `main.circuit.tsx` | The main board |
| `display.circuit.tsx` | The display board |
| `lib/parts.tsx` | The chips and displays with their pin names, and the library footprints both boards use |
| `lib/footprints.tsx` | Footprints written out in TSX: the NodeMCU, the 5261AS and the 5641AS |
| `lib/netlist.ts` | Reads `tools/netlist.json` and gives each part its `connections` and unconnected pins |
| `netlist.json` | A link to `../tools/netlist.json`: `pnpm dev` serves the browser only the files inside this folder |
| `lib/connectors.ts` | Pin maps of the cable header and the NodeMCU |
| `lib/layout.ts`, `lib/silkscreen.tsx` | Board coordinates; silkscreen text, pin labels and the diodes' outlines |
| `routes/`, `lib/routes.tsx` | Each board's tracks, which every build lays instead of autorouting again |
| `route.sh`, `save_routes.py` | Route a board afresh and save its tracks to `routes/` |
| `check.sh` | Builds both boards and runs the checks below |
| `fab.sh` | Runs the checks, then writes the JLCPCB zips to `fab/` and the renders to `renders/` |
| `kicad/` | The KiCad design rules the boards are checked and plotted with |
| `kicad_zones.py` | Gives a board exported to KiCad one ground zone per layer, for KiCad to fill |
| `kicad_drc.py` | Summarises KiCad's design rules check of an exported board |
| `kicad_models.py` | Links an exported board to KiCad's 3D models, for the renders |
| `verify_netlist.py` | Joins both boards through the cables and compares them with `tools/netlist.json` |

## Using it

```sh
pnpm install
pnpm dev                      # live preview of the main board at http://localhost:3020
pnpm dev:display              # the same for the display board
pnpm check                    # build both boards and check them; needs KiCad 10
pnpm route                    # route both boards afresh (or: pnpm route main)
pnpm fab                      # check, then write the zips in fab/ and the renders
```

`pnpm-workspace.yaml` turns off pnpm's `blockExoticSubdeps`: tscircuit's preview UI, `@tscircuit/runframe`, installs `@tscircuit/pcb-stackup-viewer` from a GitHub commit instead of npm. tscircuit is pinned to one version, since its autorouter and footprints change between versions.

`tsci build` writes each board's Circuit JSON to `dist/<board>/circuit.json`. Footprints named `kicad:…` are KiCad's standard ones, which tscircuit fetches online on the first build and then caches in `.tscircuit/`.

## How the boards are written

- **Under the NodeMCU.** Its footprint's courtyard covers only its two header strips, not the board between them, since the NodeMCU sits about 11 mm up on its headers. That leaves room for R3–R8, which stand about 3 mm tall. Its silkscreen outline stops level with the headers' ends, at the board's edge.
- **Positions** are millimetres from the board's top-left corner, y down, mostly in steps of 0.635 mm (`g(n)`). `placer()` in `lib/layout.ts` turns them into tscircuit's coordinates, which run from the board's centre with y up. A part's position is its pad 1, as in KiCad. On the back, tscircuit mirrors a part left to right in its own frame and then turns it, where KiCad turns it the other way, so the display board's header turns 270° where KiCad's would turn 90°. `refAt(…, { bottom: true })` places a back-side part's reference accordingly. tscircuit 0.0.3346 doesn't turn a KiCad footprint's fab rectangle with its part; that is why the DIP sockets are written out (below).
- **Footprints** are KiCad's own wherever KiCad's library has them (`kicad:Connector_PinHeader_2.54mm/…` and so on). Four are written out in `lib/footprints.tsx`, and the diodes use one of tscircuit's:
  - The NodeMCU and the 5261AS aren't in KiCad's library. tscircuit can import `.kicad_mod` files, but it turns their pin names into reference designators and leaves the NodeMCU's fab outline unrotated.
  - The DIP-14 and DIP-24 sockets are KiCad's `DIP-n_W7.62mm_Socket_LongPads`: the same pads, outlines and notch, and KiCad's 3D model. Imported from KiCad's library, the socket's outer outline comes in as a fab rectangle that tscircuit doesn't turn with the part, so U1, U2 and U6, turned 90°, showed a second outline across the first in previews and 3D views. Their reference stands in the middle, along the chip.
  - The 5641AS uses KiCad's CC56-12 pads with a courtyard 0.1 mm outside the body, as the 5261AS has. KiCad's courtyards for U3 and U4 touch exactly, which KiCad allows and tscircuit counts as an overlap. It then refuses to route the board.
  - The DO-41 diodes use `axial_p10.16mm_id1.1mm_od2.2mm_nosilkscreen`: KiCad's holes, pad size and pitch, but a round cathode pad where KiCad's is square. With KiCad's footprint, tscircuit joins pad 1, the cathode, to the diode's anode. With any footprint other than such a string (TSX, a `.kicad_mod` file or `kicad:`), the diode loses its schematic symbol once another part uses a `kicad:` footprint. `silkscreen().Diode` in `lib/silkscreen.tsx` draws KiCad's outline, cathode band and K on the board instead.
- **Nets** are read from `tools/netlist.json`: `wiring("U1")` in `lib/netlist.ts` gives U1 its `connections`, and `openPins()` lists the pins that stay unconnected. tscircuit's net names can't start with a digit or contain `+`, so `+5V` is `V5` and `3V3` is `V3_3`. The NodeMCU's pins are named in the netlist (`D7`, `G`, …) and turn into pads through `NODEMCU_PADS`. The pot (RV1) and GPS module (U7) plug into J5 and J6. Only the cable header J2 is wired from `lib/connectors.ts`, as the netlist has no cables.
- **Tracks** are 0.3 mm, or 0.5 mm on the 5 V and ground nets where they fit (see [The tracks](#the-tracks)); vias are 0.6 mm with a 0.3 mm drill, set as the boards' minimums. Clearances are KiCad's defaults: 0.2 mm of copper to pads and between vias (0.5 mm between via holes), and 0.5 mm to the board edge.
- **Ground.** The main board has ground pours on both layers, joined by stitching vias on a 12 mm grid wherever there is room (`enableViaStitching`). On a board this full there is room for only 3, so the pours are mostly joined through the ground pads and the ground tracks' vias. Every ground pad also has a track. The ESP-12E's antenna overhangs the board, so there is no copper under it. The display board has the same pours and stitching (18 vias); its ground reaches the main board's through the cable's two ground wires.
- **Schematics** are laid out in sections: on the main board the NodeMCU with its buffer and pulls, the 5 V supply, the cable with R6–R8, and the off-board parts; on the display board one section per MAX7219 with its displays, and the cable with every decoupling capacitor in one row.

## The tracks

The autorouter's result depends on the order parts and connections are declared in, and on the tscircuit version, so the boards don't route afresh on every build. `routes/main.json` and `routes/display.json` hold their tracks and vias, and each board lays them through `<autoroutingphase pcbTracePaths>`. A build from a fresh clone, with no `.tscircuit/` cache, lays exactly the same copper, and Git shows any change to a track.

After moving a part or changing a net, run `pnpm route`. It builds the board with `reroute` set (`tsci build --inject-props '{"reroute":true}'`), which leaves the saved tracks out and lets the autorouter route the whole board. `save_routes.py` then saves the result. Review the new tracks in `dist/<board>/pcb.png` and run `./check.sh` before committing them. Saved tracks that no longer meet their pads fail the build.

The autorouter gives a net's `nominalTraceWidth` only to the short connections it lays in a straight line; the longer ones come out at the default 0.3 mm. `save_routes.py` widens the 5 V and ground tracks to 0.5 mm wherever they still keep 0.2 mm from every other net's copper and 0.5 mm from the board edge. On the main board 128 of their 165 track points are 0.5 mm, and on the display board 68 of 135; the rest run between pins too close together.

## Fab files

`pnpm fab` runs `check.sh` and stops if any check fails. It then plots the board KiCad just checked, `dist/<board>/kicad/<board>.kicad_pcb`, with its ground zones filled by KiCad:
- Gerbers of both copper layers, solder mask, silkscreen and the outline, with Protel file extensions and without X2 attributes.
- Separate Excellon drill files for plated and unplated holes.

It also renders both sides of both boards to `renders/`, with KiCad's 3D models linked by `kicad_models.py`. The NodeMCU and the 5261AS have no KiCad model.

`tsci build` exports poured copper to KiCad in pieces: the pour, its holes as extra outlines, and the islands inside them. KiCad refills zones from their outlines, and a sliver of island crossing a hole is a DRC error, so `kicad_zones.py` keeps one board-sized ground zone per layer, which KiCad fills with its own clearances. `tsci export -f gerbers` would write Gerbers straight from tscircuit, but those have tscircuit's own pour, which KiCad hasn't checked.

## What `check.sh` checks

1. **tscircuit's build**, which fails on any error it records. Every connection has to be routed, and placement has to be clean, with no overlapping parts.
2. **KiCad's design rules check** of each board, exported from tscircuit to KiCad (`kicad_drc.py`), with the design rules in `kicad/`: KiCad's default clearances, well within JLCPCB's limits, a 0.2 mm minimum track, and on the main board a custom rule (`main.kicad_dru`) that lets a GND pad's thermal relief have a single spoke, because every GND pad also has a track. Results: 0 errors and 0 unconnected items on both boards.
   - Its warnings only say the exported footprints aren't linked to KiCad's libraries.
   - The first routing passed tscircuit's own checks with 0.2 mm vias, tracks narrowed to 0.15 mm, and a via 0.16 mm from a pad. KiCad caught all three, which is why the via and track sizes are now set. A later routing put vias 0.11 mm apart, hence the via-to-via clearance.
3. **Both boards together** (`verify_netlist.py`). It joins the two J2s pin for pin as the cable does, then compares every resulting net with `tools/netlist.json`, with J5 standing in for the pot and J6 for the GPS module. This catches a wrong cable pinout or NodeMCU pad, which the per-board checks can't. Result: all 46 nets match.

Also checked by hand:
- `tsci check shorts` finds no shorts between nets on either board, and `tsci check schematic-placement` no issues on either schematic.
- **Hole counts:** the drill files match the parts, for example 62 × 0.8 mm holes on the display board for the DIP sockets, resistors and capacitors.
- **The MAX7219s' pin order on the back:** seen from the back, where the chips go in, each socket's pins run anticlockwise from pin 1, as on a DIP seen from above. KiCad's check finds every pad where tscircuit routed to it.
- **No copper under the antenna:** the main board ends where the ESP-12E's antenna begins, so its ground copper doesn't detune it. Where the antenna begins is measured from a photo, about ±1 mm.

Not checked: the displays' pinouts with a multimeter (only against the datasheets; see [Checked against the parts](#checked-against-the-parts)), where the GPS module's pins sit on its edge, and their order, against the J6 layout, the NodeMCU's VIN pin ([Power](../README.md#power)), and JLCPCB's own production review, which runs when you upload.

## Changing the circuit

Change the circuit in `tools/netlist.json`; [`tools/wiring.py`](../tools/wiring.py) redraws `wiring.svg` from it. Both boards follow on the next build. Place any new part in its board's `.tsx` file, run `pnpm route` if a part moved or a net changed, then `pnpm fab`, which runs every check above and rewrites the zips and renders.
